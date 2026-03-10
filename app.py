import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.fsm.storage.memory import MemoryStorage
from config import BOT_TOKEN
from handlers import (
    common_router, buyer_router, seller_router, 
    request_router, admin_router, filter_router,
    mortgage_router  # НОВЫЙ ИМПОРТ
)
from database.core import init_db, cleanup_expired_ads_periodically

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

async def main():
    # Инициализация бота и диспетчера
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode="HTML")
    )
    storage = MemoryStorage()
    dp = Dispatcher(storage=storage)
    
    # Инициализация базы данных
    logger.info("Инициализация базы данных...")
    await init_db()
    
    # Подключаем роутеры
    dp.include_router(common_router)
    dp.include_router(seller_router)
    dp.include_router(buyer_router)
    dp.include_router(request_router)
    dp.include_router(admin_router)
    dp.include_router(filter_router)
    dp.include_router(mortgage_router)  # НОВЫЙ РОУТЕР
    
    # Запуск фоновой задачи для очистки истекших объявлений
    asyncio.create_task(cleanup_expired_ads_periodically())
    
    # Запуск бота
    logger.info("Бот запущен")
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Бот остановлен")