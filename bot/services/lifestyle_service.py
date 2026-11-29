from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.models.sleep_steps import SleepLog, StepLog
from database.repositories.user_repository import UserRepository


class LifestyleService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.users = UserRepository(session)

    async def save_sleep(
        self,
        telegram_id: int,
        duration_minutes: int,
        quality: int | None,
        logged_date: date | None = None,
    ) -> SleepLog:
        user = await self.users.get_by_telegram_id(telegram_id)
        if user is None:
            raise ValueError("Пользователь не найден.")
        if duration_minutes < 0 or duration_minutes > 1440:
            raise ValueError("Длительность сна должна быть от 0 до 1440 минут.")
        if quality is not None and quality not in range(1, 6):
            raise ValueError("Оценка сна должна быть от 1 до 5.")
        target_date = logged_date or date.today()
        result = await self.session.execute(
            select(SleepLog).where(
                SleepLog.user_id == user.id,
                SleepLog.logged_date == target_date,
            )
        )
        entry = result.scalar_one_or_none()
        if entry is None:
            entry = SleepLog(user_id=user.id, logged_date=target_date)
            self.session.add(entry)
        entry.duration_minutes = duration_minutes
        entry.quality = quality
        await self.session.commit()
        await self.session.refresh(entry)
        return entry

    async def save_steps(
        self,
        telegram_id: int,
        steps: int,
        logged_date: date | None = None,
    ) -> StepLog:
        user = await self.users.get_by_telegram_id(telegram_id)
        if user is None:
            raise ValueError("Пользователь не найден.")
        if steps < 0 or steps > 300000:
            raise ValueError("Количество шагов должно быть от 0 до 300000.")
        target_date = logged_date or date.today()
        result = await self.session.execute(
            select(StepLog).where(
                StepLog.user_id == user.id,
                StepLog.logged_date == target_date,
            )
        )
        entry = result.scalar_one_or_none()
        if entry is None:
            entry = StepLog(user_id=user.id, logged_date=target_date)
            self.session.add(entry)
        entry.steps = steps
        await self.session.commit()
        await self.session.refresh(entry)
        return entry

    async def get_history(
        self,
        telegram_id: int,
        limit: int = 30,
    ) -> tuple[list[SleepLog], list[StepLog]]:
        user = await self.users.get_by_telegram_id(telegram_id)
        if user is None:
            raise ValueError("Пользователь не найден.")
        sleep_result = await self.session.execute(
            select(SleepLog)
            .where(SleepLog.user_id == user.id)
            .order_by(SleepLog.logged_date.desc())
            .limit(limit)
        )
        step_result = await self.session.execute(
            select(StepLog)
            .where(StepLog.user_id == user.id)
            .order_by(StepLog.logged_date.desc())
            .limit(limit)
        )
        return list(sleep_result.scalars().all()), list(step_result.scalars().all())
