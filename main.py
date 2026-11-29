
import asyncio
import logging
from sqlalchemy import text

from aiogram import Bot, Dispatcher

from bot.config import settings
from bot.services.postgres_fsm_storage import PostgresFSMStorage
from bot.services.reminder_scheduler import ReminderScheduler
from database.session import close_database
from database.session import engine

from bot.handlers import (
    start_router,
    registration_router,
)
from bot.handlers.weight import router as weight_router
from bot.handlers.core import router as core_router


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )

    if settings.bot_token is None:
        raise RuntimeError("BOT_TOKEN не задан в .env")

    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
        logging.info("PostgreSQL доступна.")
    except Exception:
        logging.exception("PostgreSQL недоступна при запуске.")
        raise

    bot = Bot(token=settings.bot_token.get_secret_value())

    for attempt in range(3):
        try:
            await bot.get_me()
            break
        except Exception:
            if attempt == 2:
                logging.exception(
                    "Telegram API недоступна при запуске."
                )
                raise
            await asyncio.sleep(1 * (attempt + 1))

    storage = PostgresFSMStorage()
    dp = Dispatcher(storage=storage)

    dp.include_router(start_router)
    dp.include_router(registration_router)
    dp.include_router(weight_router)
    dp.include_router(core_router)

    reminder_scheduler = ReminderScheduler(bot)

    try:
        logging.info("Бот запускается...")

        reminder_scheduler.start()

        await dp.start_polling(bot)

    finally:
        reminder_scheduler.shutdown()

        await bot.session.close()
        await storage.close()
        await close_database()

        logging.info("Бот остановлен.")


if __name__ == "__main__":
    asyncio.run(main())
