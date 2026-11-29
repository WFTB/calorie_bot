from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import User, WeightLog
from database.repositories.scheduler_repository import SchedulerRepository


REMINDER_SLOTS = {
    "morning": {
        "name": "Утро",
        "time": time(9, 0),
        "button": "🌅 Утро",
    },
    "afternoon": {
        "name": "День",
        "time": time(14, 0),
        "button": "☀️ День",
    },
    "evening": {
        "name": "Вечер",
        "time": time(21, 0),
        "button": "🌙 Вечер",
    },
}


class ReminderService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.scheduler_repository = SchedulerRepository(session)

    async def get_users(self) -> list[User]:
        result = await self.session.execute(
            select(User)
        )
        return list(result.scalars().all())

    async def get_next_due(
        self,
        user: User,
        now: datetime | None = None,
    ) -> dict | None:
        if not getattr(user, "notifications_enabled", True):
            return None
        try:
            user_timezone = ZoneInfo(user.timezone)
        except (ZoneInfoNotFoundError, TypeError):
            user_timezone = ZoneInfo("Europe/Warsaw")

        current_time = now or datetime.now(user_timezone)

        if current_time.tzinfo is None:
            current_time = current_time.replace(
                tzinfo=user_timezone
            )
        else:
            current_time = current_time.astimezone(
                user_timezone
            )

        quiet_start = getattr(user, "quiet_hours_start", None)
        quiet_end = getattr(user, "quiet_hours_end", None)
        if quiet_start and quiet_end:
            try:
                quiet_start_time = time.fromisoformat(quiet_start)
                quiet_end_time = time.fromisoformat(quiet_end)
                local_clock = current_time.time().replace(tzinfo=None)
                if quiet_start_time <= quiet_end_time:
                    if quiet_start_time <= local_clock < quiet_end_time:
                        return None
                elif local_clock >= quiet_start_time or local_clock < quiet_end_time:
                    return None
            except (TypeError, ValueError):
                pass

        checkpoint = (
            await self.scheduler_repository.get_or_create_checkpoint(
                user_id=user.id,
            )
        )

        if checkpoint.last_run_at is None:
            checkpoint.last_run_at = user.created_at
            await self.session.commit()

        last_run = checkpoint.last_run_at

        if last_run.tzinfo is None:
            last_run = last_run.replace(tzinfo=timezone.utc)

        last_run = last_run.astimezone(user_timezone)

        current_date = last_run.date()

        while current_date <= current_time.date():
            for measurement_type, config in REMINDER_SLOTS.items():
                due_at = datetime.combine(
                    current_date,
                    config["time"],
                    tzinfo=user_timezone,
                )

                if due_at <= last_run:
                    continue

                if due_at > current_time:
                    continue

                result = await self.session.execute(
                    select(WeightLog.id).where(
                        WeightLog.user_id == user.id,
                        WeightLog.logged_date == current_date,
                        WeightLog.measurement_type == measurement_type,
                    )
                )

                existing_log = result.scalar_one_or_none()

                if existing_log is not None:
                    checkpoint.last_run_at = due_at.astimezone(
                        timezone.utc
                    )
                    await self.session.commit()
                    last_run = due_at
                    continue

                return {
                    "date": current_date,
                    "measurement_type": measurement_type,
                    "name": config["name"],
                    "button": config["button"],
                    "due_at": due_at,
                }

            current_date += timedelta(days=1)

        return None

    async def get_extra_due(
        self,
        user: User,
        now: datetime | None = None,
    ) -> dict | None:
        if not getattr(user, "notifications_enabled", True):
            return None
        try:
            user_timezone = ZoneInfo(user.timezone)
        except (ZoneInfoNotFoundError, TypeError):
            user_timezone = ZoneInfo("Europe/Warsaw")
        current_time = now or datetime.now(user_timezone)
        if current_time.tzinfo is None:
            current_time = current_time.replace(tzinfo=user_timezone)
        else:
            current_time = current_time.astimezone(user_timezone)

        settings = getattr(user, "notification_settings", None) or {}
        schedule = (
            ("water", "Пора выпить воды", time(12, 0)),
            ("meal", "Пора добавить приём пищи", time(16, 0)),
            ("training", "Напоминание о тренировке", time(18, 0)),
            ("daily_summary", "Итоги дня готовы", time(21, 30)),
        )
        for code, text, slot in schedule:
            if not settings.get(code, False):
                continue
            due_at = datetime.combine(current_time.date(), slot, tzinfo=user_timezone)
            if due_at > current_time:
                continue
            checkpoint = await self.scheduler_repository.get_or_create_checkpoint(
                user_id=user.id,
                task_type=f"notify_{code}",
            )
            last_run = checkpoint.last_run_at
            if last_run is not None:
                if last_run.tzinfo is None:
                    last_run = last_run.replace(tzinfo=timezone.utc)
                if last_run.astimezone(user_timezone).date() >= current_time.date():
                    continue
            return {
                "code": code,
                "text": text,
                "due_at": due_at,
            }
        if settings.get("weekly_summary", False) and current_time.weekday() == 6:
            due_at = datetime.combine(
                current_time.date(),
                time(20, 0),
                tzinfo=user_timezone,
            )
            if due_at <= current_time:
                checkpoint = await self.scheduler_repository.get_or_create_checkpoint(
                    user_id=user.id,
                    task_type="notify_weekly_summary",
                )
                last_run = checkpoint.last_run_at
                if last_run is None or (
                    last_run.astimezone(user_timezone).date()
                    < current_time.date()
                ):
                    return {
                        "code": "weekly_summary",
                        "text": "Неделя завершена — доступны итоги",
                        "due_at": due_at,
                    }
        return None

    async def mark_processed(
        self,
        user_id: int,
        due_at: datetime,
        task_type: str = "reminder",
    ) -> None:
        checkpoint = (
            await self.scheduler_repository.get_or_create_checkpoint(
                user_id=user_id,
                task_type=task_type,
            )
        )

        checkpoint.last_run_at = due_at.astimezone(
            timezone.utc
        )

        await self.session.commit()