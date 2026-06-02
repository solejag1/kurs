"""
Точка входа в приложение.

Здесь создаётся FastAPI-экземпляр, подключаются роутеры,
настраивается CORS, создаются таблицы БД при старте.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.core.config import settings
from app.db.database import engine, Base
from app.api.v1.router import api_router

# Импортируем модели чтобы SQLAlchemy их "увидел" и создал таблицы
import app.models.models  # noqa


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Выполняется при старте и остановке приложения.
    При старте создаём все таблицы если их нет.
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("✅ База данных инициализирована")
    yield
    print("👋 Приложение остановлено")


app = FastAPI(
    title=settings.APP_NAME,
    description="API для системы бронирования столиков в ресторанах",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS — разрешаем запросы с любого источника (в продакшне укажите конкретные домены)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Подключаем все API роутеры
app.include_router(api_router)

# Статические файлы (CSS, JS) и HTML шаблоны
app.mount("/static", StaticFiles(directory="frontend/static"), name="static")


@app.get("/", include_in_schema=False)
async def serve_index():
    """Главная страница — отдаём HTML фронтенд."""
    return FileResponse("frontend/templates/index.html")


@app.get("/admin", include_in_schema=False)
async def serve_admin():
    """Страница администратора."""
    return FileResponse("frontend/templates/admin.html")


@app.get("/health")
async def health_check():
    """Проверка работоспособности сервиса (используется Docker healthcheck)."""
    return {"status": "ok", "app": settings.APP_NAME}
