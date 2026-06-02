"""
Pydantic-схемы для валидации данных.

Схемы — это "форма" данных которые принимает и отдаёт API.
FastAPI автоматически валидирует входящие данные по этим схемам.
"""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, field_validator

from app.models.models import UserRole, BookingStatus, TableStatus


# ─────────────────────────────────────────────
# Пользователи
# ─────────────────────────────────────────────

class UserCreate(BaseModel):
    """Данные для регистрации нового пользователя."""
    email: EmailStr
    full_name: str
    phone: Optional[str] = None
    password: str

    @field_validator("password")
    @classmethod
    def password_min_length(cls, v: str) -> str:
        if len(v) < 6:
            raise ValueError("Пароль должен содержать минимум 6 символов")
        return v


class UserLogin(BaseModel):
    """Данные для входа."""
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    """Данные пользователя которые возвращаем клиенту (без пароля!)."""
    id: int
    email: str
    full_name: str
    phone: Optional[str]
    role: UserRole
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}  # Позволяет создавать из ORM-объектов


class Token(BaseModel):
    """JWT токен доступа."""
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# ─────────────────────────────────────────────
# Рестораны
# ─────────────────────────────────────────────

class RestaurantCreate(BaseModel):
    name: str
    description: Optional[str] = None
    address: str
    phone: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    open_time: str = "10:00"
    close_time: str = "22:00"


class RestaurantUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    address: Optional[str] = None
    phone: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    open_time: Optional[str] = None
    close_time: Optional[str] = None
    is_active: Optional[bool] = None


class RestaurantResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    address: str
    phone: str
    latitude: Optional[float]
    longitude: Optional[float]
    open_time: str
    close_time: str
    is_active: bool

    model_config = {"from_attributes": True}


# ─────────────────────────────────────────────
# Залы
# ─────────────────────────────────────────────

class HallCreate(BaseModel):
    name: str
    description: Optional[str] = None
    capacity: int = 0


class HallResponse(BaseModel):
    id: int
    restaurant_id: int
    name: str
    description: Optional[str]
    capacity: int

    model_config = {"from_attributes": True}


# ─────────────────────────────────────────────
# Столики
# ─────────────────────────────────────────────

class TableCreate(BaseModel):
    number: int
    seats: int
    pos_x: Optional[float] = None
    pos_y: Optional[float] = None


class TableUpdate(BaseModel):
    seats: Optional[int] = None
    status: Optional[TableStatus] = None
    pos_x: Optional[float] = None
    pos_y: Optional[float] = None
    is_active: Optional[bool] = None


class TableResponse(BaseModel):
    id: int
    hall_id: int
    number: int
    seats: int
    status: TableStatus
    pos_x: Optional[float]
    pos_y: Optional[float]
    is_active: bool

    model_config = {"from_attributes": True}


# ─────────────────────────────────────────────
# Бронирования
# ─────────────────────────────────────────────

class BookingCreate(BaseModel):
    table_id: int
    booking_date: datetime
    duration_minutes: int = 120
    guests_count: int
    special_requests: Optional[str] = None

    @field_validator("guests_count")
    @classmethod
    def guests_positive(cls, v: int) -> int:
        if v < 1:
            raise ValueError("Количество гостей должно быть не менее 1")
        return v

    @field_validator("booking_date")
    @classmethod
    def booking_in_future(cls, v: datetime) -> datetime:
        if v < datetime.now():
            raise ValueError("Дата бронирования должна быть в будущем")
        return v


class BookingUpdate(BaseModel):
    status: Optional[BookingStatus] = None
    special_requests: Optional[str] = None
    guests_count: Optional[int] = None


class BookingResponse(BaseModel):
    id: int
    user_id: int
    table_id: int
    booking_date: datetime
    duration_minutes: int
    guests_count: int
    special_requests: Optional[str]
    status: BookingStatus
    notification_sent: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class BookingDetailResponse(BookingResponse):
    """Расширенный ответ с данными о пользователе и столике."""
    user: UserResponse
    table: TableResponse


# ─────────────────────────────────────────────
# Общие схемы
# ─────────────────────────────────────────────

class MessageResponse(BaseModel):
    """Простой ответ с сообщением."""
    message: str


class AvailabilityRequest(BaseModel):
    """Запрос на проверку доступности столиков."""
    restaurant_id: int
    booking_date: datetime
    guests_count: int
    duration_minutes: int = 120
