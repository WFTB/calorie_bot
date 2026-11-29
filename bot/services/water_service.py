from datetime import date
from decimal import Decimal, InvalidOperation

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from database.models.water_log import WaterLog
from database.repositories.user_repository import UserRepository
from bot.services.timezone_utils import local_date


class WaterService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.users = UserRepository(session)

    async def add(self, telegram_id: int, amount_ml: str, logged_date: date | None = None) -> tuple[WaterLog, int]:
        try:
            amount = Decimal(amount_ml.replace(",", "."))
        except (InvalidOperation, AttributeError):
            raise ValueError("Введите объём в миллилитрах, например 300.")
        if not amount.is_finite() or amount < 1 or amount > 5000:
            raise ValueError("Объём воды должен быть от 1 до 5000 мл.")

        user = await self.users.get_by_telegram_id(telegram_id)
        if user is None:
            raise ValueError("Пользователь не найден.")

        entry = WaterLog(
            user_id=user.id,
            logged_date=logged_date or local_date(user.timezone),
            amount_ml=amount,
        )
        self.session.add(entry)
        await self.session.flush()
        total = await self.get_total(telegram_id, entry.logged_date)
        await self.session.commit()
        return entry, total

    async def get_total(self, telegram_id: int, logged_date: date | None = None) -> int:
        user = await self.users.get_by_telegram_id(telegram_id)
        if user is None:
            raise ValueError("Пользователь не найден.")
        target_date = logged_date or local_date(user.timezone)
        result = await self.session.execute(
            select(WaterLog.amount_ml).where(
                WaterLog.user_id == user.id,
                WaterLog.logged_date == target_date,
            )
        )
        return int(sum(result.scalars().all(), Decimal("0")))

    async def delete_latest(self, telegram_id: int, logged_date: date | None = None) -> bool:
        user = await self.users.get_by_telegram_id(telegram_id)
        if user is None:
            raise ValueError("Пользователь не найден.")
        target_date = logged_date or local_date(user.timezone)
        latest = await self.session.execute(
            select(WaterLog)
            .where(WaterLog.user_id == user.id, WaterLog.logged_date == target_date)
            .order_by(WaterLog.id.desc())
            .limit(1)
        )
        entry = latest.scalar_one_or_none()
        if entry is None:
            return False
        await self.session.delete(entry)
        await self.session.commit()
        return True

    async def get_history(self, telegram_id: int, limit: int = 30) -> list[WaterLog]:
        user = await self.users.get_by_telegram_id(telegram_id)
        if user is None:
            raise ValueError("Пользователь не найден.")
        result = await self.session.execute(
            select(WaterLog)
            .where(WaterLog.user_id == user.id)
            .order_by(WaterLog.logged_date.desc(), WaterLog.id.desc())
            .limit(limit)
        )
        return list(result.scalars().all())
