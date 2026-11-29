from datetime import date, datetime, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.models.body_measurement import BodyMeasurement
from database.models.food_log import FoodLog
from database.models.training import Training
from database.models.weight_log import WeightLog
from database.repositories.user_repository import UserRepository


class AnalyticsService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.users = UserRepository(session)

    async def weight_summary(
        self,
        telegram_id: int,
        days: int,
    ) -> dict:
        user = await self.users.get_by_telegram_id(telegram_id)
        if user is None:
            raise ValueError("Пользователь не найден.")
        if days not in (7, 30, 90, 365):
            raise ValueError("Допустимые периоды: 7, 30, 90 и 365 дней.")
        start = date.today() - timedelta(days=days - 1)
        result = await self.session.execute(
            select(WeightLog)
            .where(
                WeightLog.user_id == user.id,
                WeightLog.logged_date >= start,
            )
            .order_by(WeightLog.logged_date, WeightLog.measurement_type)
        )
        entries = list(result.scalars().all())
        if not entries:
            return {"days": days, "count": 0, "average": None, "change": None, "trend": None}
        values = [entry.raw_weight_kg for entry in entries]
        average = sum(values, Decimal("0")) / len(values)
        change = values[-1] - values[0]
        first_by_day = values[0]
        trend = "устойчивое" if abs(change) < Decimal("0.2") else ("снижение" if change < 0 else "рост")
        return {
            "days": days,
            "count": len(entries),
            "average": average.quantize(Decimal("0.01")),
            "change": change.quantize(Decimal("0.01")),
            "trend": trend,
            "first": first_by_day,
            "last": values[-1],
        }

    async def nutrition_summary(
        self,
        telegram_id: int,
        days: int,
    ) -> dict:
        user = await self.users.get_by_telegram_id(telegram_id)
        if user is None:
            raise ValueError("Пользователь не найден.")
        start = datetime.combine(
            date.today() - timedelta(days=days - 1),
            datetime.min.time(),
        )
        result = await self.session.execute(
            select(FoodLog).where(
                FoodLog.user_id == user.id,
                FoodLog.logged_at >= start,
            )
        )
        entries = list(result.scalars().all())
        if not entries:
            return {"days": days, "count": 0, "average_calories": None}
        average_calories = (
            sum((entry.calories for entry in entries), Decimal("0"))
            / Decimal(days)
        )
        average_protein = (
            sum((entry.protein_g for entry in entries), Decimal("0"))
            / Decimal(days)
        )
        return {
            "days": days,
            "count": len(entries),
            "average_calories": average_calories.quantize(Decimal("0.01")),
            "average_protein": average_protein.quantize(Decimal("0.01")),
        }

    async def activity_summary(
        self,
        telegram_id: int,
        days: int,
    ) -> dict:
        user = await self.users.get_by_telegram_id(telegram_id)
        if user is None:
            raise ValueError("Пользователь не найден.")
        start = date.today() - timedelta(days=days - 1)
        result = await self.session.execute(
            select(Training).where(
                Training.user_id == user.id,
                Training.trained_date >= start,
            )
        )
        entries = list(result.scalars().all())
        return {
            "days": days,
            "count": len(entries),
            "duration": sum(entry.duration_minutes for entry in entries),
        }

    async def weekly_nutrition_analysis(
        self,
        telegram_id: int,
        days: int = 7,
    ) -> dict:
        user = await self.users.get_by_telegram_id(telegram_id)
        if user is None:
            raise ValueError("Пользователь не найден.")
        summary = await self.nutrition_summary(telegram_id, days)
        if summary["average_calories"] is None:
            return {
                "days": days,
                "days_with_data": 0,
                "average_calories": None,
                "average_protein": None,
                "target_delta": None,
            }
        target_delta = None
        if user.target_calories is not None:
            target_delta = (
                summary["average_calories"] - Decimal(user.target_calories)
            ).quantize(Decimal("0.01"))
        return {
            "days": days,
            "days_with_data": summary["count"],
            "average_calories": summary["average_calories"],
            "average_protein": summary["average_protein"],
            "target_delta": target_delta,
        }

    async def body_comparison(
        self,
        telegram_id: int,
        days: int,
    ) -> dict:
        user = await self.users.get_by_telegram_id(telegram_id)
        if user is None:
            raise ValueError("Пользователь не найден.")
        if days not in (30, 90):
            raise ValueError("Допустимые периоды сравнения: 30 и 90 дней.")
        start = date.today() - timedelta(days=days)
        result = await self.session.execute(
            select(BodyMeasurement)
            .where(
                BodyMeasurement.user_id == user.id,
                BodyMeasurement.measured_date >= start,
            )
            .order_by(BodyMeasurement.measured_date)
        )
        entries = list(result.scalars().all())
        if len(entries) < 2:
            return {
                "days": days,
                "count": len(entries),
                "changes": {},
            }
        first = entries[0]
        last = entries[-1]
        changes: dict[str, Decimal | None] = {}
        for label, field in (
            ("waist", "waist_cm"),
            ("hips", "hips_cm"),
            ("chest", "chest_cm"),
            ("arms", "arms_cm"),
            ("legs", "legs_cm"),
        ):
            first_value = getattr(first, field)
            last_value = getattr(last, field)
            changes[label] = (
                (last_value - first_value).quantize(Decimal("0.1"))
                if first_value is not None and last_value is not None
                else None
            )
        return {
            "days": days,
            "count": len(entries),
            "changes": changes,
        }

    async def recommendations(
        self,
        telegram_id: int,
    ) -> list[str]:
        weight = await self.weight_summary(telegram_id, 14)
        nutrition = await self.nutrition_summary(telegram_id, 14)
        activity = await self.activity_summary(telegram_id, 14)
        recommendations: list[str] = []
        if weight["count"] == 0:
            recommendations.append("Недостаточно данных для анализа динамики веса.")
        elif weight["change"] is not None:
            recommendations.append(
                f"За 14 дней доступно {weight['count']} измерений; "
                f"наблюдается {weight['trend']} на {abs(weight['change'])} кг."
            )
        if nutrition["count"] == 0:
            recommendations.append("Нет данных о питании за последние 14 дней.")
        if activity["count"] == 0:
            recommendations.append("Нет записанных тренировок за последние 14 дней.")
        if not recommendations:
            recommendations.append(
                "Данных достаточно для наблюдения за привычками. "
                "Продолжай фиксировать показатели."
            )
        return recommendations
