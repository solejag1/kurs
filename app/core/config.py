from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Название приложения
    APP_NAME: str = "Restaurant Booking System"
    DEBUG: bool = True

    # База данных
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/restaurant_booking"

    # JWT токены для авторизации
    SECRET_KEY: str = "change-me-in-production-min-32-characters"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # Email
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: int = 587
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None

    # Yandex Maps
    YANDEX_MAPS_API_KEY: str = ""

    model_config = {"env_file": ".env", "case_sensitive": True, "extra": "ignore"}


# Глобальный объект настроек — импортируем его везде где нужно
settings = Settings()
