"""
Модели базы данных.

Каждый класс = одна таблица в PostgreSQL.
SQLAlchemy сама создаёт SQL из этих классов.
"""

import enum
from datetime import datetime
from typing import Optional, List

from sqlalchemy import (
    String, Integer, Float, Boolean, DateTime, Text,
    ForeignKey, Enum as SAEnum, func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class UserRole(str, enum.Enum):
    """Роли пользователей в системе."""
    ADMIN = "admin"       # Администратор ресторана
    MANAGER = "manager"   # Менеджер зала
    CLIENT = "client"     # Обычный клиент


class BookingStatus(str, enum.Enum):
    """Статусы бронирования."""
    PENDING = "pending"       # Ожидает подтверждения
    CONFIRMED = "confirmed"   # Подтверждено
    CANCELLED = "cancelled"   # Отменено
    COMPLETED = "completed"   # Завершено (клиент пришёл)
    NO_SHOW = "no_show"       # Клиент не явился


class TableStatus(str, enum.Enum):
    """Текущий статус столика."""
    FREE = "free"         # Свободен
    OCCUPIED = "occupied" # Занят
    RESERVED = "reserved" # Забронирован


# ─────────────────────────────────────────────
# Пользователи
# ─────────────────────────────────────────────

class User(Base):
    """Пользователи системы (клиенты и администраторы)."""
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(SAEnum(UserRole), default=UserRole.CLIENT)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    # Связь: один пользователь — много бронирований
    bookings: Mapped[List["Booking"]] = relationship("Booking", back_populates="user")


# ─────────────────────────────────────────────
# Рестораны
# ─────────────────────────────────────────────

class Restaurant(Base):
    """Ресторан."""
    __tablename__ = "restaurants"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    address: Mapped[str] = mapped_column(String(500), nullable=False)
    phone: Mapped[str] = mapped_column(String(20), nullable=False)

    # Координаты для Yandex Maps
    latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # Часы работы
    open_time: Mapped[str] = mapped_column(String(5), default="10:00")   # Формат "HH:MM"
    close_time: Mapped[str] = mapped_column(String(5), default="22:00")

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    # Связи
    halls: Mapped[List["Hall"]] = relationship("Hall", back_populates="restaurant")


class Hall(Base):
    """Зал ресторана (может быть несколько: основной, терраса, VIP и т.д.)."""
    __tablename__ = "halls"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    restaurant_id: Mapped[int] = mapped_column(Integer, ForeignKey("restaurants.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    capacity: Mapped[int] = mapped_column(Integer, default=0)

    # Связи
    restaurant: Mapped["Restaurant"] = relationship("Restaurant", back_populates="halls")
    tables: Mapped[List["Table"]] = relationship("Table", back_populates="hall")


class Table(Base):
    """Столик в зале."""
    __tablename__ = "tables"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    hall_id: Mapped[int] = mapped_column(Integer, ForeignKey("halls.id"), nullable=False)
    number: Mapped[int] = mapped_column(Integer, nullable=False)      # Номер столика
    seats: Mapped[int] = mapped_column(Integer, nullable=False)       # Количество мест
    status: Mapped[TableStatus] = mapped_column(SAEnum(TableStatus), default=TableStatus.FREE)

    # Позиция на карте зала (в процентах от размера зала, 0-100)
    pos_x: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    pos_y: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Связи
    hall: Mapped["Hall"] = relationship("Hall", back_populates="tables")
    bookings: Mapped[List["Booking"]] = relationship("Booking", back_populates="table")


# ─────────────────────────────────────────────
# Бронирования
# ─────────────────────────────────────────────

class Booking(Base):
    """Бронирование столика."""
    __tablename__ = "bookings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("users.id"), nullable=False)
    table_id: Mapped[int] = mapped_column(Integer, ForeignKey("tables.id"), nullable=False)

    # Дата и время бронирования
    booking_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    duration_minutes: Mapped[int] = mapped_column(Integer, default=120)  # Длительность в минутах

    guests_count: Mapped[int] = mapped_column(Integer, nullable=False)
    special_requests: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    status: Mapped[BookingStatus] = mapped_column(SAEnum(BookingStatus), default=BookingStatus.PENDING)

    # Уведомление отправлено?
    notification_sent: Mapped[bool] = mapped_column(Boolean, default=False)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    # Связи
    user: Mapped["User"] = relationship("User", back_populates="bookings")
    table: Mapped["Table"] = relationship("Table", back_populates="bookings")
