
import asyncio
import logging
from datetime import datetime, timezone

from aiogram import Bot
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from bot.keyboards.reminder import reminder_keyboard
from bot.services.reminder_service import ReminderService
from database.session import async_session_factory
from bot.services.daily_summary_service import DailySummaryService


logger = logging.getLogger(__name__)


class ReminderScheduler:
    def __init__(self, bot: Bot) -> None:
        self.bot = bot
        self.scheduler = AsyncIOScheduler(timezone="UTC")
        self.lock = asyncio.Lock()

    async def check_reminders(self) -> None:
        if self.lock.locked():
            return

        async with self.lock:
            try:
                async with async_session_factory() as session:
                    service = ReminderService(session)
                    users = await service.get_users()

                    for user in users:
                        try:
                            reminder = await service.get_next_due(user)

                            if reminder is None:
                                extra = await service.get_extra_due(user)
                                if extra is not None:
                                    if extra["code"] in {
                                        "daily_summary",
                                        "weekly_summary",
                                    }:
                                        await DailySummaryService(session).upsert(
                                            user.telegram_id
                                        )
                                    await self.send_with_retry(
                                        chat_id=user.telegram_id,
                                        text=extra["text"],
                                    )
                                    await service.mark_processed(
                                        user_id=user.id,
                                        due_at=extra["due_at"],
                                        task_type=f"notify_{extra['code']}",
                                    )
                                continue

                            await self.send_with_retry(
                                chat_id=user.telegram_id,
                                text=(
                                    f"Время записать вес!\n\n"
                                    f"Измерение: {reminder['name']}\n"
                                    f"Дата: {reminder['date'].strftime('%d.%m.%Y')}\n\n"
                                    "Нажми кнопку ниже, чтобы внести вес."
                                ),
                                reply_markup=reminder_keyboard(
                                    reminder["button"],
                                    reminder["date"].strftime("%d.%m.%Y"),
                                ),
                            )

                            await service.mark_processed(
                                user_id=user.id,
                                due_at=reminder["due_at"],
                            )
                        except Exception:
                            logger.exception(
                                "Не удалось обработать напоминание для пользователя %s",
                                user.telegram_id,
                            )
            except Exception:
                logger.exception(
                    "Временная недоступность базы или планировщика напоминаний"
                )

    async def send_with_retry(
        self,
        chat_id: int,
        text: str,
        attempts: int = 3,
        reply_markup=None,
    ) -> None:
        for attempt in range(attempts):
            try:
                await self.bot.send_message(
                    chat_id=chat_id,
                    text=text,
                    **({"reply_markup": reply_markup} if reply_markup is not None else {}),
                )
                return
            except Exception:
                if attempt == attempts - 1:
                    raise
                await asyncio.sleep(0.05 * (attempt + 1))

    def start(self) -> None:
        self.scheduler.add_job(
            self.check_reminders,
            trigger="interval",
            seconds=30,
            id="weight_reminders",
            max_instances=1,
            coalesce=True,
            replace_existing=True,
        )

        self.scheduler.start()
        logger.info("Планировщик напоминаний запущен.")

    def shutdown(self) -> None:
        if self.scheduler.running:
            self.scheduler.shutdown(wait=False)
            logger.info("Планировщик напоминаний остановлен.")
