"""
seed.py — заполняет базу тестовыми данными.

Запуск: python seed.py
(должен быть запущен когда приложение доступно, т.е. внутри контейнера или локально)
"""

import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy import select

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.db.database import Base
from app.models.models import User, Restaurant, Hall, Table, UserRole, TableStatus
from app.core.security import get_password_hash
from app.core.config import settings


async def seed():
    engine = create_async_engine(settings.DATABASE_URL, echo=False)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    AsyncSession = async_sessionmaker(engine, expire_on_commit=False)

    async with AsyncSession() as db:
        # ── Администратор ─────────────────────────────────────────────
        existing_admin = await db.execute(
            select(User).where(User.email == "admin@restaurant.ru")
        )
        if not existing_admin.scalars().first():
            admin = User(
                email="admin@restaurant.ru",
                full_name="Администратор",
                phone="+7 900 000-00-00",
                hashed_password=get_password_hash("admin123"),
                role=UserRole.ADMIN,
            )
            db.add(admin)
            print("✅ Создан администратор: admin@restaurant.ru / admin123")

        # ── Тестовый клиент ───────────────────────────────────────────
        existing_client = await db.execute(
            select(User).where(User.email == "client@test.ru")
        )
        if not existing_client.scalars().first():
            client = User(
                email="client@test.ru",
                full_name="Тестовый Клиент",
                phone="+7 900 123-45-67",
                hashed_password=get_password_hash("client123"),
                role=UserRole.CLIENT,
            )
            db.add(client)
            print("✅ Создан клиент: client@test.ru / client123")

        await db.flush()

        # ── Рестораны ─────────────────────────────────────────────────
        restaurants_data = [
            {
                "name": "La Bella Italia",
                "description": "Уютный итальянский ресторан с настоящей пиццей из дровяной печи",
                "address": "ул. Арбат, 12, Москва",
                "phone": "+7 495 123-45-67",
                "latitude": 55.7494,
                "longitude": 37.5921,
                "open_time": "11:00",
                "close_time": "23:00",
            },
            {
                "name": "Sakura Garden",
                "description": "Японская кухня: суши, роллы, рамен в атмосфере настоящей Японии",
                "address": "пр. Мира, 88, Москва",
                "phone": "+7 495 987-65-43",
                "latitude": 55.7834,
                "longitude": 37.6326,
                "open_time": "12:00",
                "close_time": "22:00",
            },
            {
                "name": "Пельменная №1",
                "description": "Традиционная русская кухня. Лучшие пельмени в городе с 1987 года",
                "address": "ул. Тверская, 5, Москва",
                "phone": "+7 495 555-11-22",
                "latitude": 55.7647,
                "longitude": 37.6074,
                "open_time": "10:00",
                "close_time": "22:00",
            },
        ]

        for r_data in restaurants_data:
            existing = await db.execute(
                select(Restaurant).where(Restaurant.name == r_data["name"])
            )
            if existing.scalars().first():
                continue

            restaurant = Restaurant(**r_data)
            db.add(restaurant)
            await db.flush()

            # Залы
            main_hall = Hall(
                restaurant_id=restaurant.id,
                name="Основной зал",
                description="Главный зал ресторана",
                capacity=40,
            )
            terrace = Hall(
                restaurant_id=restaurant.id,
                name="Терраса",
                description="Летняя открытая терраса",
                capacity=20,
            )
            db.add_all([main_hall, terrace])
            await db.flush()

            # Столики в основном зале
            tables_main = [
                Table(hall_id=main_hall.id, number=i, seats=seats, pos_x=px, pos_y=py)
                for i, (seats, px, py) in enumerate([
                    (2, 15, 20), (2, 15, 45), (2, 15, 70),
                    (4, 40, 20), (4, 40, 50), (4, 40, 75),
                    (6, 70, 25), (6, 70, 60),
                    (8, 85, 40),
                ], start=1)
            ]

            # Столики на террасе
            tables_terrace = [
                Table(hall_id=terrace.id, number=i, seats=seats, pos_x=px, pos_y=py)
                for i, (seats, px, py) in enumerate([
                    (2, 20, 30), (2, 20, 70),
                    (4, 60, 30), (4, 60, 70),
                ], start=10)
            ]

            db.add_all(tables_main + tables_terrace)
            print(f"✅ Создан ресторан: {restaurant.name}")

        await db.commit()
        print("\n🎉 База данных успешно заполнена тестовыми данными!")
        print("\nДанные для входа:")
        print("  Администратор: admin@restaurant.ru / admin123")
        print("  Клиент:        client@test.ru / client123")


if __name__ == "__main__":
    asyncio.run(seed())
