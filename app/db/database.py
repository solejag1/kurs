from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings

# Асинхронный движок — позволяет FastAPI не блокироваться при запросах к БД
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,  # В DEBUG режиме выводит все SQL запросы в консоль
    pool_size=10,
    max_overflow=20,
)

# Фабрика сессий
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    """Базовый класс для всех моделей БД."""
    pass


async def get_db() -> AsyncSession:
    """
    Dependency для FastAPI — предоставляет сессию БД в эндпоинты.
    
    Использование в роутере:
        async def my_endpoint(db: AsyncSession = Depends(get_db)):
            ...
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
