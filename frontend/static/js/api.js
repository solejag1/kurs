/**
 * api.js — все запросы к бэкенду в одном месте.
 * Все функции возвращают Promise.
 * При ошибке бросают Error с человекочитаемым сообщением.
 */

const API_BASE = '/api/v1';

// ─── Токен авторизации ───────────────────────────────────────────────
function getToken() {
    return localStorage.getItem('token');
}

function setToken(token) {
    localStorage.setItem('token', token);
}

function clearToken() {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
}

// ─── Базовый fetch с авторизацией ────────────────────────────────────
async function apiFetch(path, options = {}) {
    const token = getToken();
    const headers = {
        'Content-Type': 'application/json',
        ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
        ...options.headers,
    };

    const response = await fetch(`${API_BASE}${path}`, {
        ...options,
        headers,
    });

    // Если ответ не JSON (например 204 No Content)
    if (response.status === 204) return null;

    const data = await response.json();

    if (!response.ok) {
        // FastAPI возвращает ошибки в поле detail
        const message = data.detail || `Ошибка ${response.status}`;
        throw new Error(Array.isArray(message)
            ? message.map(e => e.msg).join('; ')
            : message
        );
    }

    return data;
}

// ─── Аутентификация ──────────────────────────────────────────────────
const AuthAPI = {
    async register(fullName, email, phone, password) {
        return apiFetch('/auth/register', {
            method: 'POST',
            body: JSON.stringify({ full_name: fullName, email, phone, password }),
        });
    },

    async login(email, password) {
        return apiFetch('/auth/login', {
            method: 'POST',
            body: JSON.stringify({ email, password }),
        });
    },

    async getMe() {
        return apiFetch('/auth/me');
    },
};

// ─── Рестораны ───────────────────────────────────────────────────────
const RestaurantsAPI = {
    async list() {
        return apiFetch('/restaurants/');
    },

    async get(id) {
        return apiFetch(`/restaurants/${id}`);
    },

    async checkAvailability(restaurantId, bookingDate, guestsCount, durationMinutes) {
        return apiFetch('/restaurants/availability', {
            method: 'POST',
            body: JSON.stringify({
                restaurant_id: restaurantId,
                booking_date: bookingDate,
                guests_count: guestsCount,
                duration_minutes: durationMinutes,
            }),
        });
    },

    async listHalls(restaurantId) {
        return apiFetch(`/restaurants/${restaurantId}/halls`);
    },

    async listTables(restaurantId, hallId) {
        return apiFetch(`/restaurants/${restaurantId}/halls/${hallId}/tables`);
    },
};

// ─── Бронирования ────────────────────────────────────────────────────
const BookingsAPI = {
    async create(tableId, bookingDate, durationMinutes, guestsCount, specialRequests) {
        return apiFetch('/bookings/', {
            method: 'POST',
            body: JSON.stringify({
                table_id: tableId,
                booking_date: bookingDate,
                duration_minutes: durationMinutes,
                guests_count: guestsCount,
                special_requests: specialRequests || null,
            }),
        });
    },

    async myBookings(skip = 0, limit = 20) {
        return apiFetch(`/bookings/my?skip=${skip}&limit=${limit}`);
    },

    async get(id) {
        return apiFetch(`/bookings/${id}`);
    },

    async cancel(id) {
        return apiFetch(`/bookings/${id}/cancel`, { method: 'POST' });
    },
};
