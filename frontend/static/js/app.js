/**
 * app.js — основная логика приложения.
 * Управляет состоянием, рендерит данные, обрабатывает действия пользователя.
 */

// ─── Глобальное состояние ────────────────────────────────────────────
const state = {
    currentUser: null,       // Авторизованный пользователь
    restaurants: [],         // Список ресторанов
    selectedTable: null,     // Столик выбранный для бронирования
    searchParams: {},        // Параметры последнего поиска
};

// ─── Инициализация при загрузке страницы ────────────────────────────
document.addEventListener('DOMContentLoaded', async () => {
    // Минимальная дата = сейчас
    const dateInput = document.getElementById('searchDate');
    const now = new Date();
    now.setMinutes(now.getMinutes() - now.getTimezoneOffset());
    dateInput.min = now.toISOString().slice(0, 16);
    dateInput.value = now.toISOString().slice(0, 16);

    // Восстанавливаем сессию если есть токен
    const savedUser = localStorage.getItem('user');
    if (savedUser) {
        try {
            state.currentUser = JSON.parse(savedUser);
            updateAuthUI();
            // Проверяем что токен ещё валиден
            await AuthAPI.getMe();
        } catch {
            // Токен устарел — выходим
            logout(false);
        }
    }

    await loadRestaurants();
});

// ─── Утилиты интерфейса ──────────────────────────────────────────────
function openModal(id) {
    document.getElementById(id).classList.add('active');
}

function closeModal(id) {
    document.getElementById(id).classList.remove('active');
}

function switchModal(from, to) {
    closeModal(from);
    openModal(to);
}

function showToast(message, type = '') {
    const toast = document.getElementById('toast');
    toast.textContent = message;
    toast.className = `toast ${type ? `toast--${type}` : ''}`;
    toast.classList.remove('hidden');
    setTimeout(() => toast.classList.add('hidden'), 3500);
}

function scrollTo(id) {
    document.getElementById(id)?.scrollIntoView({ behavior: 'smooth' });
}

function showError(elementId, message) {
    const el = document.getElementById(elementId);
    el.textContent = message;
    el.classList.remove('hidden');
}

function hideError(elementId) {
    document.getElementById(elementId).classList.add('hidden');
}

function formatDate(isoString) {
    return new Date(isoString).toLocaleString('ru-RU', {
        day: '2-digit', month: '2-digit', year: 'numeric',
        hour: '2-digit', minute: '2-digit',
    });
}

function statusLabel(status) {
    const map = {
        pending: ['Ожидает', 'pending'],
        confirmed: ['Подтверждено', 'confirmed'],
        cancelled: ['Отменено', 'cancelled'],
        completed: ['Завершено', 'completed'],
        no_show: ['Не явился', 'cancelled'],
    };
    const [label, cls] = map[status] || [status, ''];
    return `<span class="status-badge status-${cls}">${label}</span>`;
}

// ─── Авторизация ─────────────────────────────────────────────────────
function updateAuthUI() {
    const user = state.currentUser;
    if (user) {
        document.getElementById('authBlock').classList.add('hidden');
        document.getElementById('userBlock').classList.remove('hidden');
        document.getElementById('userName').textContent = `👋 ${user.full_name.split(' ')[0]}`;
        // Показываем ссылку на админку если есть права
        if (user.role === 'admin' || user.role === 'manager') {
            document.getElementById('adminLink').style.display = '';
        }
    } else {
        document.getElementById('authBlock').classList.remove('hidden');
        document.getElementById('userBlock').classList.add('hidden');
    }
}

async function login() {
    hideError('loginError');
    const email = document.getElementById('loginEmail').value.trim();
    const password = document.getElementById('loginPassword').value;

    if (!email || !password) {
        return showError('loginError', 'Заполните все поля');
    }

    try {
        const data = await AuthAPI.login(email, password);
        setToken(data.access_token);
        state.currentUser = data.user;
        localStorage.setItem('user', JSON.stringify(data.user));
        updateAuthUI();
        closeModal('loginModal');
        showToast(`Добро пожаловать, ${data.user.full_name}!`, 'success');
    } catch (e) {
        showError('loginError', e.message);
    }
}

async function register() {
    hideError('registerError');
    const name = document.getElementById('registerName').value.trim();
    const email = document.getElementById('registerEmail').value.trim();
    const phone = document.getElementById('registerPhone').value.trim();
    const password = document.getElementById('registerPassword').value;

    if (!name || !email || !password) {
        return showError('registerError', 'Заполните обязательные поля');
    }

    try {
        const data = await AuthAPI.register(name, email, phone, password);
        setToken(data.access_token);
        state.currentUser = data.user;
        localStorage.setItem('user', JSON.stringify(data.user));
        updateAuthUI();
        closeModal('registerModal');
        showToast('Регистрация прошла успешно! 🎉', 'success');
    } catch (e) {
        showError('registerError', e.message);
    }
}

function logout(showMessage = true) {
    clearToken();
    state.currentUser = null;
    updateAuthUI();
    if (showMessage) showToast('Вы вышли из системы');
}

// ─── Рестораны ───────────────────────────────────────────────────────
async function loadRestaurants() {
    const container = document.getElementById('restaurantsList');
    const select = document.getElementById('searchRestaurant');

    try {
        state.restaurants = await RestaurantsAPI.list();

        // Рендерим карточки
        if (state.restaurants.length === 0) {
            container.innerHTML = '<p class="loading">Рестораны не найдены</p>';
            return;
        }

        container.innerHTML = state.restaurants.map(r => `
            <div class="restaurant-card" onclick="fillSearchRestaurant(${r.id})">
                <div class="restaurant-card__img">🍽️</div>
                <div class="restaurant-card__body">
                    <div class="restaurant-card__name">${r.name}</div>
                    <div class="restaurant-card__address">📍 ${r.address}</div>
                    <div class="restaurant-card__hours">🕐 ${r.open_time} – ${r.close_time}</div>
                    ${r.description ? `<p style="font-size:13px;color:var(--text-muted);margin-top:8px">${r.description}</p>` : ''}
                </div>
                <div class="restaurant-card__actions">
                    <button class="btn btn--primary btn--sm" onclick="event.stopPropagation();fillSearchRestaurant(${r.id})">
                        Забронировать
                    </button>
                    ${r.latitude ? `<button class="btn btn--outline btn--sm" onclick="event.stopPropagation();showOnMap(${r.id})">📍 На карте</button>` : ''}
                </div>
            </div>
        `).join('');

        // Заполняем select в форме поиска
        select.innerHTML = state.restaurants.map(r =>
            `<option value="${r.id}">${r.name}</option>`
        ).join('');

    } catch (e) {
        container.innerHTML = `<p class="loading">Ошибка загрузки: ${e.message}</p>`;
    }
}

function fillSearchRestaurant(restaurantId) {
    document.getElementById('searchRestaurant').value = restaurantId;
    scrollTo('booking');
}

// ─── Поиск доступных столиков ────────────────────────────────────────
async function searchAvailability() {
    const restaurantId = parseInt(document.getElementById('searchRestaurant').value);
    const dateValue = document.getElementById('searchDate').value;
    const guests = parseInt(document.getElementById('searchGuests').value);
    const duration = parseInt(document.getElementById('searchDuration').value);

    if (!restaurantId || !dateValue) {
        showToast('Выберите ресторан и дату', 'error');
        return;
    }

    state.searchParams = { restaurantId, bookingDate: dateValue + ':00', guests, duration };

    const resultsSection = document.getElementById('searchResults');
    const grid = document.getElementById('tablesGrid');
    const title = document.querySelector('.search-results__title');

    resultsSection.classList.remove('hidden');
    grid.innerHTML = '<div class="loading">Ищем свободные столики...</div>';
    title.textContent = '';

    try {
        const tables = await RestaurantsAPI.checkAvailability(
            restaurantId, dateValue + ':00', guests, duration
        );

        const restaurant = state.restaurants.find(r => r.id === restaurantId);
        title.textContent = `Найдено ${tables.length} ${pluralTables(tables.length)} в "${restaurant?.name}"`;

        if (tables.length === 0) {
            grid.innerHTML = `
                <div style="grid-column:1/-1;text-align:center;padding:40px;color:var(--text-muted)">
                    😔 На это время свободных столиков нет. Попробуйте другое время.
                </div>`;
            return;
        }

        grid.innerHTML = tables.map(t => `
            <div class="table-card" onclick="selectTable(${t.id}, ${t.number}, ${t.seats})">
                <div class="table-card__icon">🪑</div>
                <div class="table-card__number">Столик №${t.number}</div>
                <div class="table-card__seats">${t.seats} мест</div>
                <div class="table-card__badge">✅ Свободен</div>
            </div>
        `).join('');

        resultsSection.scrollIntoView({ behavior: 'smooth', block: 'start' });

    } catch (e) {
        grid.innerHTML = `<div class="loading">Ошибка: ${e.message}</div>`;
    }
}

function pluralTables(n) {
    if (n % 10 === 1 && n % 100 !== 11) return 'столик';
    if ([2, 3, 4].includes(n % 10) && ![12, 13, 14].includes(n % 100)) return 'столика';
    return 'столиков';
}

// ─── Бронирование ────────────────────────────────────────────────────
function selectTable(tableId, tableNumber, tableSeats) {
    if (!state.currentUser) {
        showToast('Войдите или зарегистрируйтесь для бронирования', 'error');
        openModal('loginModal');
        return;
    }

    state.selectedTable = { id: tableId, number: tableNumber, seats: tableSeats };
    const p = state.searchParams;
    const restaurant = state.restaurants.find(r => r.id === p.restaurantId);

    document.getElementById('bookingInfo').innerHTML = `
        <strong>Ресторан:</strong> ${restaurant?.name}<br>
        <strong>Столик №${tableNumber}</strong> (мест: ${tableSeats})<br>
        <strong>Дата и время:</strong> ${formatDate(p.bookingDate)}<br>
        <strong>Гостей:</strong> ${p.guests}<br>
        <strong>Длительность:</strong> ${p.duration} мин.
    `;
    hideError('bookingError');
    document.getElementById('bookingRequests').value = '';
    openModal('bookingModal');
}

async function confirmBooking() {
    if (!state.selectedTable) return;
    hideError('bookingError');

    const p = state.searchParams;
    const requests = document.getElementById('bookingRequests').value.trim();

    try {
        await BookingsAPI.create(
            state.selectedTable.id,
            p.bookingDate,
            p.duration,
            p.guests,
            requests,
        );
        closeModal('bookingModal');
        showToast('🎉 Бронирование создано! Ожидайте подтверждения.', 'success');
        // Обновляем доступность
        await searchAvailability();
    } catch (e) {
        showError('bookingError', e.message);
    }
}

// ─── Мои бронирования ────────────────────────────────────────────────
document.getElementById('myBookingsModal')?.addEventListener('click', async (e) => {
    // Загружаем при открытии
    if (e.target.closest('.modal__overlay')) return;
});

// Переопределяем открытие модала с загрузкой данных
const origOpen = window.openModal;
window.openModal = async function(id) {
    origOpen(id);
    if (id === 'myBookingsModal') {
        await loadMyBookings();
    }
};

async function loadMyBookings() {
    const container = document.getElementById('myBookingsList');
    container.innerHTML = '<div class="loading">Загрузка...</div>';

    try {
        const bookings = await BookingsAPI.myBookings();

        if (bookings.length === 0) {
            container.innerHTML = '<p style="text-align:center;color:var(--text-muted);padding:40px">У вас пока нет бронирований</p>';
            return;
        }

        container.innerHTML = bookings.map(b => `
            <div class="booking-item">
                <div class="booking-item__info">
                    <div class="booking-item__date">📅 ${formatDate(b.booking_date)}</div>
                    <div class="booking-item__details">
                        Столик №${b.table_id} · ${b.guests_count} гостей · ${b.duration_minutes} мин
                        ${b.special_requests ? `<br>💬 ${b.special_requests}` : ''}
                    </div>
                </div>
                <div style="display:flex;flex-direction:column;align-items:flex-end;gap:8px">
                    ${statusLabel(b.status)}
                    ${['pending', 'confirmed'].includes(b.status)
                        ? `<button class="btn btn--danger btn--sm" onclick="cancelBooking(${b.id})">Отменить</button>`
                        : ''}
                </div>
            </div>
        `).join('');
    } catch (e) {
        container.innerHTML = `<p class="loading">Ошибка: ${e.message}</p>`;
    }
}

async function cancelBooking(id) {
    if (!confirm('Отменить это бронирование?')) return;
    try {
        await BookingsAPI.cancel(id);
        showToast('Бронирование отменено', 'success');
        await loadMyBookings();
    } catch (e) {
        showToast(e.message, 'error');
    }
}
