from datetime import date
from decimal import Decimal, InvalidOperation

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.models.achievement import Achievement
from database.models.goal import Goal
from database.repositories.user_repository import UserRepository


GOAL_NAMES = {
    "weight": "Целевой вес",
    "waist": "Окружность талии",
    "training_count": "Тренировки в неделю",
    "water": "Суточная норма воды",
    "calories": "Цель по калориям",
}


class GoalService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.users = UserRepository(session)

    async def add(self, telegram_id: int, goal_type: str, target: str, deadline: date | None = None) -> Goal:
        if goal_type not in GOAL_NAMES:
            raise ValueError("Неизвестный тип цели.")
        try:
            target_value = Decimal(target.replace(",", "."))
        except (InvalidOperation, AttributeError):
            raise ValueError("Целевое значение должно быть числом.")
        if not target_value.is_finite() or target_value <= 0 or target_value > 100000:
            raise ValueError("Целевое значение вне допустимого диапазона.")

        user = await self.users.get_by_telegram_id(telegram_id)
        if user is None:
            raise ValueError("Пользователь не найден.")
        goal = Goal(
            user_id=user.id,
            goal_type=goal_type,
            target_value=target_value,
            start_value=user.current_weight_kg if goal_type == "weight" else None,
            deadline=deadline,
        )
        self.session.add(goal)
        await self.session.commit()
        await self.session.refresh(goal)
        return goal

    async def list(self, telegram_id: int) -> list[Goal]:
        user = await self.users.get_by_telegram_id(telegram_id)
        if user is None:
            raise ValueError("Пользователь не найден.")
        result = await self.session.execute(
            select(Goal)
            .where(Goal.user_id == user.id)
            .order_by(Goal.created_at.desc())
        )
        return list(result.scalars().all())

    async def award(self, telegram_id: int, code: str, title: str) -> Achievement | None:
        user = await self.users.get_by_telegram_id(telegram_id)
        if user is None:
            return None
        existing = await self.session.execute(
            select(Achievement).where(
                Achievement.user_id == user.id,
                Achievement.code == code,
            )
        )
        if existing.scalar_one_or_none() is not None:
            return None
        achievement = Achievement(user_id=user.id, code=code, title=title)
        self.session.add(achievement)
        await self.session.commit()
        await self.session.refresh(achievement)
        return achievement

