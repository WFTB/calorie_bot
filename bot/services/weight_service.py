
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy.ext.asyncio import AsyncSession

from database.models.weight_log import WeightLog
from database.repositories.user_repository import UserRepository
from database.repositories.weight_repository import WeightRepository


MEASUREMENT_TYPES = {
    "morning": "Утро",
    "afternoon": "День",
    "evening": "Вечер",
}


class WeightService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.user_repository = UserRepository(session)
        self.weight_repository = WeightRepository(session)

    @staticmethod
    def get_local_date(user) -> date:
        try:
            user_timezone = ZoneInfo(user.timezone)
        except (AttributeError, TypeError, ZoneInfoNotFoundError):
            user_timezone = ZoneInfo("Europe/Warsaw")

        return datetime.now(user_timezone).date()

    async def save_weight(
        self,
        telegram_id: int,
        weight_kg: str,
        measurement_type: str,
        logged_date: date | None = None,
    ) -> WeightLog:
        if measurement_type not in MEASUREMENT_TYPES:
            raise ValueError("Неизвестный тип измерения веса.")

        try:
            weight = Decimal(weight_kg.replace(",", "."))
        except (InvalidOperation, ValueError):
            raise ValueError(
                "Введите корректный вес, например 75.5."
            )

        if not weight.is_finite() or weight <= 0 or weight > 500:
            raise ValueError(
                "Вес должен быть больше 0 и не превышать 500 кг."
            )

        user = await self.user_repository.get_by_telegram_id(
            telegram_id
        )

        if user is None:
            raise ValueError(
                "Пользователь не найден. Сначала пройдите регистрацию."
            )

        current_date = logged_date or self.get_local_date(user)

        weight_log = await self.weight_repository.get_by_date(
            user_id=user.id,
            logged_date=current_date,
            measurement_type=measurement_type,
        )

        if weight_log is None:
            weight_log = await self.weight_repository.create(
                user_id=user.id,
                weight_kg=weight,
                logged_date=current_date,
                measurement_type=measurement_type,
            )
        else:
            weight_log = await self.weight_repository.update(
                weight_log,
                weight,
            )

        latest = await self.weight_repository.get_latest(
            user_id=user.id
        )

        if latest is not None:
            user.current_weight_kg = latest.raw_weight_kg

        await self.session.commit()
        await self.session.refresh(weight_log)

        return weight_log

    async def get_day_measurements(
        self,
        telegram_id: int,
        logged_date: date | None = None,
    ) -> list[WeightLog]:
        user = await self.user_repository.get_by_telegram_id(
            telegram_id
        )

        if user is None:
            raise ValueError("Пользователь не найден.")

        return await self.weight_repository.get_day_measurements(
            user_id=user.id,
            logged_date=logged_date or self.get_local_date(user),
        )

    async def get_daily_average(
        self,
        telegram_id: int,
        logged_date: date | None = None,
    ) -> Decimal | None:
        measurements = await self.get_day_measurements(
            telegram_id=telegram_id,
            logged_date=logged_date,
        )

        if not measurements:
            return None

        total = sum(
            (entry.raw_weight_kg for entry in measurements),
            Decimal("0"),
        )

        return (total / len(measurements)).quantize(
            Decimal("0.01")
        )

    async def get_weight_history(
        self,
        telegram_id: int,
        limit: int = 30,
    ) -> list[WeightLog]:
        user = await self.user_repository.get_by_telegram_id(
            telegram_id
        )

        if user is None:
            raise ValueError("Пользователь не найден.")

        return await self.weight_repository.get_history(
            user_id=user.id,
            limit=limit,
        )

    async def delete_weight(
        self,
        telegram_id: int,
        logged_date: date,
        measurement_type: str,
    ) -> bool:
        user = await self.user_repository.get_by_telegram_id(telegram_id)
        if user is None:
            raise ValueError("Пользователь не найден.")
        weight_log = await self.weight_repository.get_by_date(
            user_id=user.id,
            logged_date=logged_date,
            measurement_type=measurement_type,
        )
        if weight_log is None:
            return False
        await self.weight_repository.delete(weight_log)
        latest = await self.weight_repository.get_latest(user_id=user.id)
        user.current_weight_kg = (
            latest.raw_weight_kg if latest is not None else None
        )
        await self.session.commit()
        return True
