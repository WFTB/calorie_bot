
from datetime import date
from decimal import Decimal

from sqlalchemy import case, select
from sqlalchemy.ext.asyncio import AsyncSession

from database.models.weight_log import WeightLog


class WeightRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_date(
        self,
        user_id: int,
        logged_date: date,
        measurement_type: str,
    ) -> WeightLog | None:
        result = await self.session.execute(
            select(WeightLog).where(
                WeightLog.user_id == user_id,
                WeightLog.logged_date == logged_date,
                WeightLog.measurement_type == measurement_type,
            )
        )
        return result.scalar_one_or_none()

    async def create(
        self,
        user_id: int,
        weight_kg: Decimal,
        logged_date: date,
        measurement_type: str,
    ) -> WeightLog:
        weight_log = WeightLog(
            user_id=user_id,
            raw_weight_kg=weight_kg,
            logged_date=logged_date,
            measurement_type=measurement_type,
        )

        self.session.add(weight_log)
        await self.session.flush()

        return weight_log

    async def get_day_measurements(
        self,
        user_id: int,
        logged_date: date,
    ) -> list[WeightLog]:
        result = await self.session.execute(
            select(WeightLog)
            .where(
                WeightLog.user_id == user_id,
                WeightLog.logged_date == logged_date,
            )
            .order_by(WeightLog.measurement_type)
        )
        return list(result.scalars().all())

    async def get_history(
        self,
        user_id: int,
        limit: int = 30,
    ) -> list[WeightLog]:
        result = await self.session.execute(
            select(WeightLog)
            .where(WeightLog.user_id == user_id)
            .order_by(
                WeightLog.logged_date.desc(),
                WeightLog.measurement_type,
            )
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_latest(
        self,
        user_id: int,
    ) -> WeightLog | None:
        result = await self.session.execute(
            select(WeightLog)
            .where(WeightLog.user_id == user_id)
            .order_by(
                WeightLog.logged_date.desc(),
                case(
                    (WeightLog.measurement_type == "evening", 3),
                    (WeightLog.measurement_type == "afternoon", 2),
                    else_=1,
                ).desc(),
            )
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def update(
        self,
        weight_log: WeightLog,
        weight_kg: Decimal,
    ) -> WeightLog:
        weight_log.raw_weight_kg = weight_kg
        await self.session.flush()

        return weight_log

    async def delete(
        self,
        weight_log: WeightLog,
    ) -> None:
        await self.session.delete(weight_log)
        await self.session.flush()
