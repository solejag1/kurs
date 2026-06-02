# 🍽️ Restaurant Booking System

Система бронирования столиков в ресторанах — курсовой проект по дисциплине «Методы и технологии программирования», вариант 31.

## Технологический стек

| Компонент | Технология |
|-----------|------------|
| Бэкенд | Python 3.12 + FastAPI |
| База данных | PostgreSQL 16 |
| ORM | SQLAlchemy 2.0 (async) |
| Миграции | Alembic |
| Авторизация | JWT (python-jose + bcrypt) |
| Контейнеризация | Docker + Docker Compose |
| Фронтенд | HTML + CSS + Vanilla JS |
| Карты | Yandex Maps API |
| Тесты | pytest |
| SAST | Bandit + Safety |
| CI/CD | GitHub Actions |

## Функциональность

- Регистрация и авторизация пользователей (JWT)
- Просмотр ресторанов с картой (Yandex Maps)
- Поиск свободных столиков по дате/времени/количеству гостей
- Бронирование с проверкой доступности
- Email-уведомления о бронировании
- Карта зала ресторана с расположением столиков
- Панель администратора: управление бронированиями, ресторанами, залами

## Быстрый старт

### 1. Клонируем репозиторий

```bash
git clone https://github.com/YOUR_USERNAME/restaurant-booking.git
cd restaurant-booking
```

### 2. Создаём .env файл

```bash
cp .env.example .env
# При необходимости отредактируйте .env
```

### 3. Запускаем через Docker Compose

```bash
docker-compose up --build
```

Приложение будет доступно по адресу: **http://localhost:8000**

### 4. Заполняем тестовыми данными

```bash
# В отдельном терминале, пока запущен docker-compose:
docker-compose exec app python seed.py
```

После этого доступны:
- **Администратор**: `admin@restaurant.ru` / `admin123`
- **Клиент**: `client@test.ru` / `client123`

## Запуск без Docker (для разработки)

```bash
# Создаём виртуальное окружение
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# Устанавливаем зависимости
pip install -r requirements.txt

# Запускаем PostgreSQL отдельно или меняем DATABASE_URL в .env

# Запускаем приложение
uvicorn app.main:app --reload
```

## Структура проекта

```
restaurant-booking/
├── app/
│   ├── api/v1/endpoints/   # API роутеры (auth, restaurants, bookings)
│   ├── core/               # Настройки, безопасность (JWT, bcrypt)
│   ├── db/                 # Подключение к БД
│   ├── models/             # SQLAlchemy модели (таблицы БД)
│   ├── schemas/            # Pydantic схемы (валидация данных)
│   ├── services/           # Бизнес-логика
│   └── main.py             # Точка входа FastAPI
├── frontend/
│   ├── static/             # CSS и JavaScript
│   └── templates/          # HTML страницы
├── tests/
│   └── unit/               # Модульные тесты
├── alembic/                # Миграции БД
├── docker-compose.yml
├── Dockerfile
├── seed.py                 # Заполнение тестовыми данными
└── requirements.txt
```

## API Документация

После запуска доступна автоматическая документация:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### Основные эндпоинты

| Метод | URL | Описание |
|-------|-----|----------|
| POST | `/api/v1/auth/register` | Регистрация |
| POST | `/api/v1/auth/login` | Вход |
| GET | `/api/v1/auth/me` | Текущий пользователь |
| GET | `/api/v1/restaurants/` | Список ресторанов |
| POST | `/api/v1/restaurants/availability` | Свободные столики |
| POST | `/api/v1/bookings/` | Создать бронирование |
| GET | `/api/v1/bookings/my` | Мои бронирования |
| POST | `/api/v1/bookings/{id}/cancel` | Отменить бронирование |

## Запуск тестов

```bash
pytest tests/ -v
```

## Настройка Yandex Maps

1. Получите API ключ на https://developer.tech.yandex.ru/
2. В файле `frontend/templates/index.html` замените `YOUR_API_KEY` на ваш ключ
3. Добавьте `YANDEX_MAPS_API_KEY=ваш_ключ` в `.env`

## Диаграмма базы данных

```
users ──────────────── bookings ──── tables ──── halls ──── restaurants
  id                      id            id          id           id
  email                   user_id       hall_id     restaurant_id name
  full_name               table_id      number      name         address
  role                    booking_date  seats       capacity     latitude
  hashed_password         status        status      ...          longitude
  ...                     guests_count  pos_x/pos_y              ...
                          ...
```
