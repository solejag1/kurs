"""Роутер бронирований."""

from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.models.models import User, UserRole
from app.schemas.schemas import (
    BookingCreate, BookingUpdate, BookingResponse,
    BookingDetailResponse, MessageResponse
)
from app.api.v1.endpoints.auth import get_current_user, require_admin
from app.services.booking_service import BookingService

router = APIRouter(prefix="/bookings", tags=["Бронирования"])


@router.post("/", response_model=BookingResponse, status_code=201)
async def create_booking(
    data: BookingCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Создать новое бронирование.
    Автоматически проверяет доступность столика и отправляет уведомление.
    """
    booking = await BookingService.create_booking(
        db=db,
        booking_data=data,
        user_id=current_user.id,
    )
    return booking


@router.get("/my", response_model=List[BookingResponse])
async def my_bookings(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Список всех бронирований текущего пользователя."""
    return await BookingService.get_user_bookings(
        db=db,
        user_id=current_user.id,
        skip=skip,
        limit=limit,
    )


@router.get("/{booking_id}", response_model=BookingDetailResponse)
async def get_booking(
    booking_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Получить детали бронирования."""
    # Обычный пользователь видит только свои бронирования
    user_id = None if current_user.role in [UserRole.ADMIN, UserRole.MANAGER] else current_user.id

    booking = await BookingService.get_booking_by_id(db, booking_id, user_id)
    if not booking:
        raise HTTPException(status_code=404, detail="Бронирование не найдено")
    return booking


@router.post("/{booking_id}/cancel", response_model=BookingResponse)
async def cancel_booking(
    booking_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Отменить бронирование."""
    booking = await BookingService.cancel_booking(
        db=db,
        booking_id=booking_id,
        user_id=current_user.id,
    )
    return booking


@router.patch("/{booking_id}", response_model=BookingResponse)
async def update_booking_status(
    booking_id: int,
    data: BookingUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Изменить статус бронирования (только для администраторов)."""
    booking = await BookingService.get_booking_by_id(db, booking_id)
    if not booking:
        raise HTTPException(status_code=404, detail="Бронирование не найдено")

    for field, value in data.model_dump(exclude_none=True).items():
        setattr(booking, field, value)

    await db.flush()
    return booking


# ─────────────────────────────────────────────
# Администраторские эндпоинты
# ─────────────────────────────────────────────

@router.get("/admin/restaurant/{restaurant_id}", response_model=List[BookingDetailResponse])
async def admin_get_restaurant_bookings(
    restaurant_id: int,
    date: Optional[datetime] = Query(None, description="Фильтр по дате (ISO формат)"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    """Все бронирования ресторана (для администраторов)."""
    return await BookingService.get_restaurant_bookings(
        db=db,
        restaurant_id=restaurant_id,
        date=date,
        skip=skip,
        limit=limit,
    )
