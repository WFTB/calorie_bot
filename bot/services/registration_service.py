
from sqlalchemy.ext.asyncio import AsyncSession

from database.models import User
from database.repositories.user_repository import UserRepository
from bot.services.calorie_calculator import CalorieCalculator


class RegistrationService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repository = UserRepository(session)

    async def get_user(self, telegram_id: int) -> User | None:
        return await self.repository.get_by_telegram_id(telegram_id)

    async def create_user(
        self,
        telegram_id: int,
        username: str | None,
    ) -> User:
        return await self.repository.create(
            telegram_id=telegram_id,
            username=username,
        )

    async def calculate_and_save_targets(
        self,
        telegram_id: int,
    ) -> User:
        user = await self.get_user(telegram_id)

        if user is None:
            raise ValueError("Пользователь не найден.")

        required_fields = {
            "sex": user.sex,
            "age": user.age,
            "height_cm": user.height_cm,
            "current_weight_kg": user.current_weight_kg,
            "activity_level": user.activity_level,
            "training_duration": user.training_duration,
            "daily_activity": user.daily_activity,
            "goal_type": user.goal_type,
        }

        missing_fields = [
            field
            for field, value in required_fields.items()
            if value is None
        ]

        if missing_fields:
            raise ValueError(
                f"Не заполнены поля: {', '.join(missing_fields)}"
            )

        targets = CalorieCalculator.calculate(
            sex=str(user.sex),
            age=int(user.age or 0),
            height_cm=float(user.height_cm or 0),
            weight_kg=float(user.current_weight_kg or 0),
            activity_level=str(user.activity_level),
            training_duration=str(user.training_duration),
            daily_activity=str(user.daily_activity),
            goal_type=str(user.goal_type),
        )

        user.bmr = targets.bmr
        user.tdee = targets.tdee
        user.target_calories = targets.target_calories
        user.target_protein_g = targets.target_protein_g
        user.target_fat_g = targets.target_fat_g
        user.target_carbs_g = targets.target_carbs_g
        user.bmi = targets.bmi
        user.recommended_weekly_change_kg = targets.recommended_weekly_change_kg

        await self.session.commit()
        await self.session.refresh(user)

        return user
