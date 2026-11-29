from datetime import date
from decimal import Decimal, InvalidOperation

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.models.training import Training, TrainingExercise
from database.models.achievement import Achievement
from database.repositories.user_repository import UserRepository
from bot.services.timezone_utils import local_date


class TrainingService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.users = UserRepository(session)

    async def create(
        self,
        telegram_id: int,
        training_type: str,
        duration_minutes: int,
        comment: str | None = None,
    ) -> Training:
        user = await self.users.get_by_telegram_id(telegram_id)
        if user is None:
            raise ValueError("Пользователь не найден.")
        if training_type not in valid_training_types():
            raise ValueError("Неизвестный тип тренировки.")
        if duration_minutes < 1 or duration_minutes > 1440:
            raise ValueError("Продолжительность должна быть от 1 до 1440 минут.")
        training = Training(
            user_id=user.id,
            trained_date=local_date(user.timezone),
            training_type=training_type,
            duration_minutes=duration_minutes,
            comment=comment,
        )
        self.session.add(training)
        await self.session.flush()
        await self.session.commit()
        await self.session.refresh(training)
        return training

    async def history(self, telegram_id: int, limit: int = 30) -> list[Training]:
        user = await self.users.get_by_telegram_id(telegram_id)
        if user is None:
            raise ValueError("Пользователь не найден.")
        result = await self.session.execute(
            select(Training)
            .where(Training.user_id == user.id)
            .order_by(Training.trained_date.desc(), Training.id.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def add_exercise(
        self,
        training_id: int,
        telegram_id: int,
        name: str,
        sets: str,
        reps: str,
        weight: str | None = None,
    ) -> TrainingExercise:
        user = await self.users.get_by_telegram_id(telegram_id)
        if user is None:
            raise ValueError("Пользователь не найден.")
        training_result = await self.session.execute(
            select(Training).where(
                Training.id == training_id,
                Training.user_id == user.id,
            )
        )
        if training_result.scalar_one_or_none() is None:
            raise ValueError("Тренировка не найдена.")
        try:
            sets_int = int(sets)
            reps_int = int(reps)
            weight_decimal = (
                Decimal(weight.replace(",", "."))
                if weight is not None
                else None
            )
        except (InvalidOperation, ValueError):
            raise ValueError("Подходы, повторы и вес должны быть числами.")
        if len(name.strip()) < 2 or len(name.strip()) > 200:
            raise ValueError("Название упражнения должно содержать от 2 до 200 символов.")
        if sets_int < 1 or sets_int > 100 or reps_int < 1 or reps_int > 1000:
            raise ValueError("Подходы и повторы вне допустимого диапазона.")
        if weight_decimal is not None and (
            not weight_decimal.is_finite()
            or weight_decimal < 0
            or weight_decimal > 1000
        ):
            raise ValueError("Рабочий вес должен быть от 0 до 1000 кг.")
        exercise = TrainingExercise(
            training_id=training_id,
            name=name.strip(),
            sets_count=sets_int,
            reps_count=reps_int,
            weight_kg=weight_decimal,
        )
        self.session.add(exercise)
        if weight_decimal is not None:
            previous = await self.session.execute(
                select(TrainingExercise.weight_kg)
                .join(Training, TrainingExercise.training_id == Training.id)
                .where(
                    Training.user_id == user.id,
                    TrainingExercise.name.ilike(name.strip()),
                    TrainingExercise.weight_kg.is_not(None),
                )
                .order_by(TrainingExercise.weight_kg.desc())
                .limit(1)
            )
            previous_weight = previous.scalar_one_or_none()
            if previous_weight is None or weight_decimal > previous_weight:
                existing_record = await self.session.scalar(
                    select(Achievement.id).where(
                        Achievement.user_id == user.id,
                        Achievement.code == "personal_record",
                    )
                )
                if existing_record is None:
                    self.session.add(
                        Achievement(
                            user_id=user.id,
                            code="personal_record",
                            title="Новый личный рекорд",
                        )
                    )
        await self.session.commit()
        await self.session.refresh(exercise)
        return exercise

    async def get_exercises(
        self,
        training_id: int,
        telegram_id: int,
    ) -> list[TrainingExercise]:
        user = await self.users.get_by_telegram_id(telegram_id)
        if user is None:
            raise ValueError("Пользователь не найден.")
        training_result = await self.session.execute(
            select(Training).where(
                Training.id == training_id,
                Training.user_id == user.id,
            )
        )
        if training_result.scalar_one_or_none() is None:
            raise ValueError("Тренировка не найдена.")
        result = await self.session.execute(
            select(TrainingExercise)
            .where(TrainingExercise.training_id == training_id)
            .order_by(TrainingExercise.id)
        )
        return list(result.scalars().all())

    async def delete_training(
        self,
        telegram_id: int,
        training_id: int,
    ) -> bool:
        user = await self.users.get_by_telegram_id(telegram_id)
        if user is None:
            raise ValueError("Пользователь не найден.")
        result = await self.session.execute(
            select(Training).where(
                Training.id == training_id,
                Training.user_id == user.id,
            )
        )
        training = result.scalar_one_or_none()
        if training is None:
            return False
        await self.session.delete(training)
        await self.session.commit()
        return True


def valid_training_types() -> set[str]:
    return {
        "силовая",
        "кардио",
        "ходьба",
        "бег",
        "велосипед",
        "плавание",
        "домашняя",
        "другая",
    }
