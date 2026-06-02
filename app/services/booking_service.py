"""
Сервис бронирований.

Здесь вся бизнес-логика: проверка доступности, создание бронирования,
отправка уведомлений. Роутеры вызывают методы сервиса — так код не смешивается.
"""

from datetime import datetime, timedelta
from typing import List, Optional

from sqlalchemy import select, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from fastapi import HTTPException, status

from app.models.models import Booking, Table, BookingStatus, TableStatus, Hall, Restaurant, User
from app.schemas.schemas import BookingCreate, BookingUpdate
from app.services.notification_service import NotificationService


class BookingService:

    @staticmethod
    async def check_table_availability(
        db: AsyncSession,
        table_id: int,
        booking_date: datetime,
        duration_minutes: int,
        exclude_booking_id: Optional[int] = None,
    ) -> bool:
        """
        Проверяет, свободен ли столик в указанное время.

        Логика: новое бронирование пересекается с существующим, если:
        - начало нового < конец существующего
        - И конец нового > начало существующего
        """
        booking_end = booking_date + timedelta(minutes=duration_minutes)

        query = select(Booking).where(
            and_(
                Booking.table_id == table_id,
                Booking.status.in_([BookingStatus.PENDING, BookingStatus.CONFIRMED]),
                Booking.booking_date < booking_end,
                (Booking.booking_date +
                 # SQLAlchemy не умеет timedelta в WHERE, считаем через секунды
                 timedelta(minutes=duration_minutes)) > booking_date,
            )
        )

        if exclude_booking_id:
            query = query.where(Booking.id != exclude_booking_id)

        result = await db.execute(query)
        conflicting = result.scalars().first()
        return conflicting is None  # True = свободен

    @staticmethod
    async def get_available_tables(
        db: AsyncSession,
        restaurant_id: int,
        booking_date: datetime,
        guests_count: int,
        duration_minutes: int = 120,
    ) -> List[Table]:
        """Возвращает список доступных столиков в ресторане на указанное время."""

        booking_end = booking_date + timedelta(minutes=duration_minutes)

        # Находим все столики ресторана с достаточным количеством мест
        tables_query = (
            select(Table)
            .join(Hall)
            .join(Restaurant)
            .where(
                and_(
                    Restaurant.id == restaurant_id,
                    Table.seats >= guests_count,
                    Table.is_active == True,
                )
            )
        )
        result = await db.execute(tables_query)
        all_tables = result.scalars().all()

        # Находим занятые столики в этот промежуток времени
        busy_query = select(Booking.table_id).where(
            and_(
                Booking.status.in_([BookingStatus.PENDING, BookingStatus.CONFIRMED]),
                Booking.booking_date < booking_end,
                Booking.booking_date > booking_date - timedelta(minutes=duration_minutes),
            )
        )
        busy_result = await db.execute(busy_query)
        busy_table_ids = set(busy_result.scalars().all())

        # Возвращаем только свободные
        return [t for t in all_tables if t.id not in busy_table_ids]

    @staticmethod
    async def create_booking(
        db: AsyncSession,
        booking_data: BookingCreate,
        user_id: int,
    ) -> Booking:
        """Создаёт новое бронирование с проверкой всех условий."""

        # 1. Проверяем что столик существует
        table = await db.get(Table, booking_data.table_id)
        if not table or not table.is_active:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Столик не найден или неактивен"
            )

        # 2. Проверяем что мест достаточно
        if table.seats < booking_data.guests_count:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Столик вмещает {table.seats} человек, запрошено {booking_data.guests_count}"
            )

        # 3. Проверяем доступность по времени
        is_available = await BookingService.check_table_availability(
            db=db,
            table_id=booking_data.table_id,
            booking_date=booking_data.booking_date,
            duration_minutes=booking_data.duration_minutes,
        )
        if not is_available:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Столик уже забронирован на это время. Выберите другое время или столик."
            )

        # 4. Создаём бронирование
        booking = Booking(
            user_id=user_id,
            table_id=booking_data.table_id,
            booking_date=booking_data.booking_date,
            duration_minutes=booking_data.duration_minutes,
            guests_count=booking_data.guests_count,
            special_requests=booking_data.special_requests,
            status=BookingStatus.PENDING,
        )
        db.add(booking)
        await db.flush()  # flush даёт нам id без финального commit

        # 5. Загружаем связанные данные для уведомления
        await db.refresh(booking)

        # 6. Отправляем уведомление (асинхронно, не блокируем ответ)
        try:
            user = await db.get(User, user_id)
            if user:
                await NotificationService.send_booking_confirmation(user, booking, table)
                booking.notification_sent = True
        except Exception:
            pass  # Не прерываем бронирование из-за проблем с уведомлением

        return booking

    @staticmethod
    async def get_user_bookings(
        db: AsyncSession,
        user_id: int,
        skip: int = 0,
        limit: int = 20,
    ) -> List[Booking]:
        """Возвращает все бронирования пользователя."""
        query = (
            select(Booking)
            .options(selectinload(Booking.table))
            .where(Booking.user_id == user_id)
            .order_by(Booking.booking_date.desc())
            .offset(skip)
            .limit(limit)
        )
        result = await db.execute(query)
        return result.scalars().all()

    @staticmethod
    async def get_booking_by_id(
        db: AsyncSession,
        booking_id: int,
        user_id: Optional[int] = None,
    ) -> Optional[Booking]:
        """Получает бронирование по ID. Если передан user_id — проверяет права."""
        query = (
            select(Booking)
            .options(selectinload(Booking.table), selectinload(Booking.user))
            .where(Booking.id == booking_id)
        )
        if user_id:
            query = query.where(Booking.user_id == user_id)

        result = await db.execute(query)
        return result.scalars().first()

    @staticmethod
    async def cancel_booking(
        db: AsyncSession,
        booking_id: int,
        user_id: int,
    ) -> Booking:
        """Отменяет бронирование."""
        booking = await BookingService.get_booking_by_id(db, booking_id, user_id)

        if not booking:
            raise HTTPException(status_code=404, detail="Бронирование не найдено")

        if booking.status in [BookingStatus.COMPLETED, BookingStatus.CANCELLED]:
            raise HTTPException(
                status_code=400,
                detail=f"Нельзя отменить бронирование со статусом '{booking.status.value}'"
            )

        booking.status = BookingStatus.CANCELLED
        await db.flush()
        return booking

    @staticmethod
    async def get_restaurant_bookings(
        db: AsyncSession,
        restaurant_id: int,
        date: Optional[datetime] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> List[Booking]:
        """Получает все бронирования ресторана (для администратора)."""
        query = (
            select(Booking)
            .options(selectinload(Booking.user), selectinload(Booking.table))
            .join(Table)
            .join(Hall)
            .where(Hall.restaurant_id == restaurant_id)
            .order_by(Booking.booking_date)
            .offset(skip)
            .limit(limit)
        )
        if date:
            day_start = date.replace(hour=0, minute=0, second=0)
            day_end = date.replace(hour=23, minute=59, second=59)
            query = query.where(
                and_(Booking.booking_date >= day_start, Booking.booking_date <= day_end)
            )

        result = await db.execute(query)
        return result.scalars().all()
