from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from .models import Base
from config import DB_PATH
import asyncio
import logging

engine = create_async_engine(DB_PATH, echo=False)
AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

logger = logging.getLogger(__name__)

async def init_db():
    """Инициализация базы данных (создание таблиц)"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("База данных инициализирована")

async def get_session() -> AsyncSession:
    """Получение сессии для работы с БД"""
    async with AsyncSessionLocal() as session:
        yield session

async def cleanup_expired_ads_periodically():
    """Периодическая очистка истекших объявлений (запускать в фоне)"""
    while True:
        try:
            from database.crud import cleanup_expired_ads
            async for session in get_session():
                count = await cleanup_expired_ads(session)
                if count > 0:
                    logger.info(f"Очищено {count} истекших объявлений")
        except Exception as e:
            logger.error(f"Ошибка при очистке истекших объявлений: {e}")
        
        # Проверяем каждый час
        await asyncio.sleep(3600)