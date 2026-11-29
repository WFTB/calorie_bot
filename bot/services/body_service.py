from datetime import date
from decimal import Decimal, InvalidOperation

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.models.body_measurement import BodyMeasurement
from database.repositories.user_repository import UserRepository
from bot.services.timezone_utils import local_date


BODY_FIELDS = {
    "плечи": "shoulders_cm",
    "грудь": "chest_cm",
    "живот": "abdomen_cm",
    "талия": "waist_cm",
    "бёдра": "hips_cm",
    "шея": "neck_cm",
    "руки": "arms_cm",
    "ноги": "legs_cm",
}


class BodyService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.users = UserRepository(session)

    async def get_latest(self, telegram_id: int) -> BodyMeasurement | None:
        user = await self.users.get_by_telegram_id(telegram_id)
        if user is None:
            raise ValueError("Пользователь не найден.")
        result = await self.session.execute(
            select(BodyMeasurement)
            .where(BodyMeasurement.user_id == user.id)
            .order_by(BodyMeasurement.measured_date.desc(), BodyMeasurement.id.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def get_history(
        self,
        telegram_id: int,
        limit: int = 100,
    ) -> list[BodyMeasurement]:
        user = await self.users.get_by_telegram_id(telegram_id)
        if user is None:
            raise ValueError("Пользователь не найден.")
        result = await self.session.execute(
            select(BodyMeasurement)
            .where(BodyMeasurement.user_id == user.id)
            .order_by(BodyMeasurement.measured_date.desc(), BodyMeasurement.id.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def delete_entry(
        self,
        telegram_id: int,
        entry_id: int,
    ) -> bool:
        user = await self.users.get_by_telegram_id(telegram_id)
        if user is None:
            raise ValueError("Пользователь не найден.")
        result = await self.session.execute(
            select(BodyMeasurement).where(
                BodyMeasurement.id == entry_id,
                BodyMeasurement.user_id == user.id,
            )
        )
        entry = result.scalar_one_or_none()
        if entry is None:
            return False
        await self.session.delete(entry)
        await self.session.commit()
        return True

    async def save_one(
        self,
        telegram_id: int,
        field_name: str,
        value: str,
        measured_date: date | None = None,
    ) -> BodyMeasurement:
        if field_name not in BODY_FIELDS:
            raise ValueError("Неизвестная область тела.")
        try:
            value_decimal = Decimal(value.replace(",", "."))
        except (InvalidOperation, AttributeError):
            raise ValueError("Введите окружность числом, например 75.5.")
        if not value_decimal.is_finite() or not Decimal("10") <= value_decimal <= Decimal("300"):
            raise ValueError("Окружность должна быть от 10 до 300 см.")

        user = await self.users.get_by_telegram_id(telegram_id)
        if user is None:
            raise ValueError("Пользователь не найден.")
        target_date = measured_date or local_date(user.timezone)
        result = await self.session.execute(
            select(BodyMeasurement).where(
                BodyMeasurement.user_id == user.id,
                BodyMeasurement.measured_date == target_date,
            )
        )
        entry = result.scalar_one_or_none()
        if entry is None:
            entry = BodyMeasurement(user_id=user.id, measured_date=target_date)
            self.session.add(entry)
        setattr(entry, BODY_FIELDS[field_name], value_decimal)
        await self.session.commit()
        await self.session.refresh(entry)
        return entry

    @staticmethod
    def render_svg(entry: BodyMeasurement, sex: str | None, height_cm: Decimal | None) -> str:
        waist = float(entry.waist_cm or 70)
        hips = float(entry.hips_cm or 90)
        chest = float(entry.chest_cm or 95)
        height_factor = max(0.85, min(1.15, float(height_cm or 170) / 170))
        body_height = int(460 * height_factor)
        shoulder_width = max(90, int(chest * 1.25))
        waist_width = max(65, int(waist * 1.05))
        hips_width = max(80, int(hips * 1.15))
        neck_width = 38 if sex == "male" else 32

        return f"""<svg xmlns="http://www.w3.org/2000/svg" width="360" height="{body_height + 60}" viewBox="0 0 360 {body_height + 60}">
<rect width="100%" height="100%" fill="#ffffff"/>
<text x="180" y="24" text-anchor="middle" font-family="sans-serif" font-size="16">Схематичная модель тела</text>
<circle cx="180" cy="66" r="{neck_width}" fill="#e5e7eb" stroke="#4b5563" stroke-width="3"/>
<path d="M 180 98 C {180 - shoulder_width // 2} 98 {180 - shoulder_width // 2} 130 {180 - shoulder_width // 2} 170
L {180 - waist_width // 2} 260 L {180 - hips_width // 2} 330
L 155 420 L 205 420 L {180 + hips_width // 2} 330
L {180 + waist_width // 2} 260 L {180 + shoulder_width // 2} 170
C {180 + shoulder_width // 2} 130 {180 + shoulder_width // 2} 98 180 98 Z"
fill="#dbeafe" stroke="#374151" stroke-width="3"/>
<line x1="180" y1="98" x2="180" y2="420" stroke="#9ca3af" stroke-dasharray="5 5"/>
<text x="180" y="{body_height + 48}" text-anchor="middle" font-family="sans-serif" font-size="12">Приблизительная модель; неизвестные параметры не используются</text>
</svg>"""
