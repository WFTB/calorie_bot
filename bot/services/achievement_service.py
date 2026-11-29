from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from database.models.achievement import Achievement
from database.models.training import Training
from database.models.user import User
from database.models.water_log import WaterLog
from database.models.weight_log import WeightLog
from bot.services.timezone_utils import local_date
from database.repositories.user_repository import UserRepository


ACHIEVEMENTS = {
    "first_weight": "Первая запись веса",
    "first_week": "Первая неделя наблюдений",
    "thirty_days": "30 дней использования",
    "first_training": "Первая тренировка",
    "ten_trainings": "10 тренировок",
    "water_goal": "Выполнение цели по воде",
    "target_weight": "Достижение целевого веса",
    "personal_record": "Новый личный рекорд",
}


class AchievementService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.users = UserRepository(session)

    async def evaluate(self, telegram_id: int) -> list[Achievement]:
        user = await self.users.get_by_telegram_id(telegram_id)
        if user is None:
            raise ValueError("Пользователь не найден.")

        codes: set[str] = set()

        weight_count = await self.session.scalar(
            select(WeightLog.id)
            .where(WeightLog.user_id == user.id)
            .limit(1)
        )
        if weight_count is not None:
            codes.add("first_weight")

        account_age = (
            local_date(user.timezone) - user.created_at.date()
        ).days
        if account_age >= 7:
            codes.add("first_week")
        if account_age >= 30:
            codes.add("thirty_days")

        training_count = await self.session.scalar(
            select(Training.id)
            .where(Training.user_id == user.id)
            .limit(10)
        )
        training_rows = await self.session.execute(
            select(Training.id).where(Training.user_id == user.id)
        )
        total_trainings = len(training_rows.scalars().all())
        if total_trainings >= 1:
            codes.add("first_training")
        if total_trainings >= 10:
            codes.add("ten_trainings")

        if (
            user.current_weight_kg is not None
            and user.target_weight_kg is not None
        ):
            if abs(float(user.current_weight_kg) - float(user.target_weight_kg)) <= 0.5:
                codes.add("target_weight")

        water_total = await self.session.scalar(
            select(func.coalesce(func.sum(WaterLog.amount_ml), 0)).where(
                WaterLog.user_id == user.id,
                WaterLog.logged_date == local_date(user.timezone),
            )
        )
        if water_total is not None and int(water_total) >= user.water_target_ml:
            codes.add("water_goal")

        awarded: list[Achievement] = []
        for code in codes:
            existing = await self.session.scalar(
                select(Achievement.id).where(
                    Achievement.user_id == user.id,
                    Achievement.code == code,
                )
            )
            if existing is None:
                achievement = Achievement(
                    user_id=user.id,
                    code=code,
                    title=ACHIEVEMENTS[code],
                )
                self.session.add(achievement)
                await self.session.flush()
                awarded.append(achievement)
        await self.session.commit()
        return awarded

    async def list(self, telegram_id: int) -> list[Achievement]:
        user = await self.users.get_by_telegram_id(telegram_id)
        if user is None:
            raise ValueError("Пользователь не найден.")
        result = await self.session.execute(
            select(Achievement)
            .where(Achievement.user_id == user.id)
            .order_by(Achievement.awarded_at.desc())
        )
        return list(result.scalars().all())
