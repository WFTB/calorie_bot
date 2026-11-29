import io
from datetime import date, timedelta

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.models.body_measurement import BodyMeasurement
from database.models.weight_log import WeightLog
from database.models.food_log import FoodLog
from database.repositories.user_repository import UserRepository


class ChartService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.users = UserRepository(session)

    async def weight_chart(self, telegram_id: int, days: int) -> bytes:
        if days not in (7, 30, 90, 365):
            raise ValueError("Допустимые периоды: 7, 30, 90 и 365 дней.")
        user = await self.users.get_by_telegram_id(telegram_id)
        if user is None:
            raise ValueError("Пользователь не найден.")
        start = date.today() - timedelta(days=days - 1)
        result = await self.session.execute(
            select(WeightLog)
            .where(WeightLog.user_id == user.id, WeightLog.logged_date >= start)
            .order_by(WeightLog.logged_date)
        )
        entries = list(result.scalars().all())
        if not entries:
            raise ValueError("Недостаточно данных для графика.")

        fig, ax = plt.subplots(figsize=(8, 4))
        ax.plot(
            [entry.logged_date for entry in entries],
            [float(entry.raw_weight_kg) for entry in entries],
            marker="o",
            linewidth=2,
        )
        ax.set_title(f"Вес за {days} дней")
        ax.set_ylabel("Вес, кг")
        ax.grid(alpha=0.25)
        fig.tight_layout()
        target = io.BytesIO()
        fig.savefig(target, format="png")
        plt.close(fig)
        return target.getvalue()

    async def body_chart(
        self,
        telegram_id: int,
        days: int = 90,
    ) -> bytes:
        user = await self.users.get_by_telegram_id(telegram_id)
        if user is None:
            raise ValueError("Пользователь не найден.")
        start = date.today() - timedelta(days=days - 1)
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
            raise ValueError("Недостаточно измерений тела для графика.")

        fig, ax = plt.subplots(figsize=(8, 4))
        fields = (
            ("waist_cm", "Талия"),
            ("hips_cm", "Бёдра"),
            ("chest_cm", "Грудь"),
        )
        for field, label in fields:
            points = [
                (entry.measured_date, getattr(entry, field))
                for entry in entries
                if getattr(entry, field) is not None
            ]
            if points:
                ax.plot(
                    [point[0] for point in points],
                    [float(point[1]) for point in points],
                    marker="o",
                    label=label,
                )
        ax.set_title(f"Измерения тела за {days} дней")
        ax.set_ylabel("см")
        ax.legend()
        ax.grid(alpha=0.25)
        fig.tight_layout()
        target = io.BytesIO()
        fig.savefig(target, format="png")
        plt.close(fig)
        return target.getvalue()

    async def nutrition_chart(self, telegram_id: int, days: int = 30) -> bytes:
        user = await self.users.get_by_telegram_id(telegram_id)
        if user is None:
            raise ValueError("Пользователь не найден.")
        start = date.today() - timedelta(days=days - 1)
        result = await self.session.execute(
            select(FoodLog)
            .where(FoodLog.user_id == user.id)
        )
        entries = [
            entry
            for entry in result.scalars().all()
            if entry.logged_at.date() >= start
        ]
        if not entries:
            raise ValueError("Недостаточно данных для графика питания.")

        totals: dict[date, float] = {}
        for entry in entries:
            entry_date = entry.logged_at.date()
            totals[entry_date] = totals.get(entry_date, 0.0) + float(entry.calories)

        fig, ax = plt.subplots(figsize=(8, 4))
        ax.bar(list(totals.keys()), list(totals.values()), width=0.8)
        ax.set_title(f"Калорийность за {days} дней")
        ax.set_ylabel("Ккал")
        ax.grid(axis="y", alpha=0.25)
        fig.tight_layout()
        target = io.BytesIO()
        fig.savefig(target, format="png")
        plt.close(fig)
        return target.getvalue()
