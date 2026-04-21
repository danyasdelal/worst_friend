import asyncio
import logging
from aiogram import Bot, Dispatcher
from config import config
from database.database import init_db
from middlewares.role import RoleMiddleware
from handlers import start, dds, logistics, loaders, schedule, packing, admin
from utils.helpers import router as cancel_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)

async def main():
    # Инициализация базы данных
    await init_db()

    bot = Bot(token=config.bot_token)
    dp = Dispatcher()

    # Регистрация middleware
    dp.message.middleware(RoleMiddleware())
    dp.callback_query.middleware(RoleMiddleware())

    # Глобальный /cancel — регистрируем первым, чтобы он перехватывал состояния
    dp.include_router(cancel_router)

    # Регистрация роутеров модулей
    dp.include_router(start.router)
    dp.include_router(dds.router)
    dp.include_router(logistics.router)
    dp.include_router(loaders.router)
    dp.include_router(schedule.router)
    dp.include_router(packing.router)
    dp.include_router(admin.router)

    logging.info("Starting bot...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
