from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.models.daily_summary import DailySummary
from database.models.training import Training
from database.repositories.user_repository import UserRepository
from bot.services.nutrition_service import NutritionService
from bot.services.timezone_utils import local_date
from database.models.water_log import WaterLog


class DailySummaryService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.users = UserRepository(session)

    async def upsert(
        self,
        telegram_id: int,
        target_date: date | None = None,
    ) -> DailySummary:
        user = await self.users.get_by_telegram_id(telegram_id)
        if user is None:
            raise ValueError("Пользователь не найден.")
        local_date_value = target_date or local_date(user.timezone)

        nutrition = await NutritionService(self.session).totals(
            telegram_id,
            local_date_value,
        )

        water_result = await self.session.execute(
            select(WaterLog.amount_ml).where(
                WaterLog.user_id == user.id,
                WaterLog.logged_date == local_date_value,
            )
        )
        water_ml = int(
            sum(water_result.scalars().all(), Decimal("0"))
        )

        training_result = await self.session.execute(
            select(Training).where(
                Training.user_id == user.id,
                Training.trained_date == local_date_value,
            )
        )
        trainings = list(training_result.scalars().all())

        result = await self.session.execute(
            select(DailySummary).where(
                DailySummary.user_id == user.id,
                DailySummary.local_date == local_date_value,
            )
        )
        summary = result.scalar_one_or_none()
        if summary is None:
            summary = DailySummary(
                user_id=user.id,
                local_date=local_date_value,
            )
            self.session.add(summary)

        summary.calories_consumed = nutrition["calories"]
        summary.protein_consumed_g = nutrition["protein"]
        summary.fat_consumed_g = nutrition["fat"]
        summary.carbs_consumed_g = nutrition["carbs"]
        summary.target_calories = user.target_calories
        summary.target_protein_g = user.target_protein_g
        summary.target_fat_g = user.target_fat_g
        summary.target_carbs_g = user.target_carbs_g
        await self.session.commit()
        await self.session.refresh(summary)
        return summary
