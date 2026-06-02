"""Роутер управления ресторанами и столиками."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.database import get_db
from app.models.models import Restaurant, Hall, Table
from app.schemas.schemas import (
    RestaurantCreate, RestaurantUpdate, RestaurantResponse,
    HallCreate, HallResponse,
    TableCreate, TableUpdate, TableResponse,
    AvailabilityRequest, MessageResponse
)
from app.api.v1.endpoints.auth import get_current_user, require_admin
from app.services.booking_service import BookingService

router = APIRouter(prefix="/restaurants", tags=["Рестораны"])


# ─────────────────────────────────────────────
# Рестораны
# ─────────────────────────────────────────────

@router.get("/", response_model=List[RestaurantResponse])
async def list_restaurants(db: AsyncSession = Depends(get_db)):
    """Список всех активных ресторанов (публичный эндпоинт)."""
    result = await db.execute(
        select(Restaurant).where(Restaurant.is_active == True)
    )
    return result.scalars().all()


@router.post("/", response_model=RestaurantResponse, status_code=201)
async def create_restaurant(
    data: RestaurantCreate,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_admin),
):
    """Создать ресторан (только для администраторов)."""
    restaurant = Restaurant(**data.model_dump())
    db.add(restaurant)
    await db.flush()
    await db.refresh(restaurant)
    return restaurant


@router.get("/{restaurant_id}", response_model=RestaurantResponse)
async def get_restaurant(restaurant_id: int, db: AsyncSession = Depends(get_db)):
    """Получить ресторан по ID."""
    restaurant = await db.get(Restaurant, restaurant_id)
    if not restaurant:
        raise HTTPException(status_code=404, detail="Ресторан не найден")
    return restaurant


@router.patch("/{restaurant_id}", response_model=RestaurantResponse)
async def update_restaurant(
    restaurant_id: int,
    data: RestaurantUpdate,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_admin),
):
    """Обновить данные ресторана."""
    restaurant = await db.get(Restaurant, restaurant_id)
    if not restaurant:
        raise HTTPException(status_code=404, detail="Ресторан не найден")

    for field, value in data.model_dump(exclude_none=True).items():
        setattr(restaurant, field, value)

    await db.flush()
    return restaurant


# ─────────────────────────────────────────────
# Залы
# ─────────────────────────────────────────────

@router.get("/{restaurant_id}/halls", response_model=List[HallResponse])
async def list_halls(restaurant_id: int, db: AsyncSession = Depends(get_db)):
    """Список залов ресторана."""
    result = await db.execute(
        select(Hall).where(Hall.restaurant_id == restaurant_id)
    )
    return result.scalars().all()


@router.post("/{restaurant_id}/halls", response_model=HallResponse, status_code=201)
async def create_hall(
    restaurant_id: int,
    data: HallCreate,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_admin),
):
    """Добавить зал в ресторан."""
    restaurant = await db.get(Restaurant, restaurant_id)
    if not restaurant:
        raise HTTPException(status_code=404, detail="Ресторан не найден")

    hall = Hall(restaurant_id=restaurant_id, **data.model_dump())
    db.add(hall)
    await db.flush()
    await db.refresh(hall)
    return hall


# ─────────────────────────────────────────────
# Столики
# ─────────────────────────────────────────────

@router.get("/{restaurant_id}/halls/{hall_id}/tables", response_model=List[TableResponse])
async def list_tables(
    restaurant_id: int,
    hall_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Список столиков в зале."""
    result = await db.execute(
        select(Table).where(Table.hall_id == hall_id, Table.is_active == True)
    )
    return result.scalars().all()


@router.post("/{restaurant_id}/halls/{hall_id}/tables", response_model=TableResponse, status_code=201)
async def create_table(
    restaurant_id: int,
    hall_id: int,
    data: TableCreate,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_admin),
):
    """Добавить столик в зал."""
    hall = await db.get(Hall, hall_id)
    if not hall or hall.restaurant_id != restaurant_id:
        raise HTTPException(status_code=404, detail="Зал не найден")

    table = Table(hall_id=hall_id, **data.model_dump())
    db.add(table)
    await db.flush()
    await db.refresh(table)
    return table


@router.patch("/tables/{table_id}", response_model=TableResponse)
async def update_table(
    table_id: int,
    data: TableUpdate,
    db: AsyncSession = Depends(get_db),
    _=Depends(require_admin),
):
    """Обновить столик."""
    table = await db.get(Table, table_id)
    if not table:
        raise HTTPException(status_code=404, detail="Столик не найден")

    for field, value in data.model_dump(exclude_none=True).items():
        setattr(table, field, value)
    await db.flush()
    return table


# ─────────────────────────────────────────────
# Проверка доступности
# ─────────────────────────────────────────────

@router.post("/availability", response_model=List[TableResponse])
async def check_availability(
    request: AvailabilityRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Возвращает список свободных столиков для указанного ресторана,
    даты/времени и количества гостей.
    """
    tables = await BookingService.get_available_tables(
        db=db,
        restaurant_id=request.restaurant_id,
        booking_date=request.booking_date,
        guests_count=request.guests_count,
        duration_minutes=request.duration_minutes,
    )
    return tables
