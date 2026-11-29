from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database.models.food_log import FoodLog
from database.models.product import Product
from database.models.nutrition_extra import (
    FavoriteProduct,
    MealTemplate,
    Recipe,
)
from database.models.user import User
from database.repositories.user_repository import UserRepository
from bot.services.timezone_utils import local_date, local_now


MEAL_NAMES = {
    "breakfast": "Завтрак",
    "lunch": "Обед",
    "dinner": "Ужин",
    "snack": "Перекус",
}


class NutritionService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.users = UserRepository(session)

    async def get_user(self, telegram_id: int) -> User:
        user = await self.users.get_by_telegram_id(telegram_id)
        if user is None:
            raise ValueError("Пользователь не найден.")
        return user

    async def add_manual(
        self,
        telegram_id: int,
        meal_slot: str,
        raw_text: str,
        grams: str,
        calories: str,
        protein: str,
        fat: str,
        carbs: str,
    ) -> FoodLog:
        if meal_slot not in MEAL_NAMES:
            raise ValueError("Неизвестный приём пищи.")
        try:
            values = {
                "grams": Decimal(grams.replace(",", ".")),
                "calories": Decimal(calories.replace(",", ".")),
                "protein": Decimal(protein.replace(",", ".")),
                "fat": Decimal(fat.replace(",", ".")),
                "carbs": Decimal(carbs.replace(",", ".")),
            }
        except (InvalidOperation, AttributeError):
            raise ValueError("Все числовые значения должны быть корректными.")
        if any(not value.is_finite() for value in values.values()):
            raise ValueError("Числовые значения должны быть конечными.")
        if values["grams"] <= 0 or values["grams"] > 10000:
            raise ValueError("Количество должно быть от 1 до 10000 г.")
        if any(values[key] < 0 for key in ("calories", "protein", "fat", "carbs")):
            raise ValueError("Калории и БЖУ не могут быть отрицательными.")

        user = await self.get_user(telegram_id)
        entry = FoodLog(
            user_id=user.id,
            logged_at=local_now(user.timezone),
            meal_slot=meal_slot,
            raw_text=raw_text.strip()[:500],
            grams=values["grams"],
            calories=values["calories"],
            protein_g=values["protein"],
            fat_g=values["fat"],
            carbs_g=values["carbs"],
        )
        self.session.add(entry)
        await self.session.commit()
        await self.session.refresh(entry)
        return entry

    async def delete_latest(self, telegram_id: int) -> bool:
        user = await self.get_user(telegram_id)
        result = await self.session.execute(
            select(FoodLog)
            .where(FoodLog.user_id == user.id)
            .order_by(FoodLog.id.desc())
            .limit(1)
        )
        entry = result.scalar_one_or_none()
        if entry is None:
            return False
        await self.session.delete(entry)
        await self.session.commit()
        return True

    async def get_history(self, telegram_id: int, limit: int = 50) -> list[FoodLog]:
        user = await self.get_user(telegram_id)
        result = await self.session.execute(
            select(FoodLog)
            .where(FoodLog.user_id == user.id)
            .order_by(FoodLog.logged_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def totals(self, telegram_id: int, logged_date: date | None = None) -> dict[str, Decimal]:
        user = await self.get_user(telegram_id)
        target_date = logged_date or local_date(user.timezone)
        start = datetime.combine(target_date, datetime.min.time())
        end = datetime.combine(target_date, datetime.max.time())
        result = await self.session.execute(
            select(FoodLog).where(
                FoodLog.user_id == user.id,
                FoodLog.logged_at >= start,
                FoodLog.logged_at <= end,
            )
        )
        entries = list(result.scalars().all())
        return {
            "calories": sum((entry.calories for entry in entries), Decimal("0")),
            "protein": sum((entry.protein_g for entry in entries), Decimal("0")),
            "fat": sum((entry.fat_g for entry in entries), Decimal("0")),
            "carbs": sum((entry.carbs_g for entry in entries), Decimal("0")),
        }

    async def search_products(
        self,
        telegram_id: int,
        query: str,
        limit: int = 10,
    ) -> list[Product]:
        user = await self.get_user(telegram_id)
        normalized = query.strip().lower()
        if len(normalized) < 2:
            return []
        result = await self.session.execute(
            select(Product)
            .where(
                (Product.created_by_user_id.is_(None))
                | (Product.created_by_user_id == user.id)
            )
            .where(Product.name.ilike(f"%{normalized}%"))
            .order_by(Product.name)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def add_product(
        self,
        telegram_id: int,
        name: str,
        calories: str,
        protein: str,
        fat: str,
        carbs: str,
        portion: str | None = None,
    ) -> Product:
        user = await self.get_user(telegram_id)
        if len(name.strip()) < 2 or len(name.strip()) > 200:
            raise ValueError("Название продукта должно содержать от 2 до 200 символов.")
        try:
            values = {
                "calories": Decimal(calories.replace(",", ".")),
                "protein": Decimal(protein.replace(",", ".")),
                "fat": Decimal(fat.replace(",", ".")),
                "carbs": Decimal(carbs.replace(",", ".")),
                "portion": Decimal(portion.replace(",", ".")) if portion else None,
            }
        except (InvalidOperation, AttributeError):
            raise ValueError("КБЖУ должно быть указано корректными числами.")
        if any(
            value is not None and (not value.is_finite() or value < 0)
            for value in values.values()
        ):
            raise ValueError("КБЖУ не может быть отрицательным или нечисловым.")
        if values["portion"] is not None and values["portion"] <= 0:
            raise ValueError("Размер порции должен быть больше нуля.")

        product = Product(
            name=name.strip(),
            aliases=[],
            calories_per_100g=values["calories"],
            protein_per_100g=values["protein"],
            fat_per_100g=values["fat"],
            carbs_per_100g=values["carbs"],
            default_portion_g=values["portion"],
            created_by_user_id=user.id,
            description="Пользовательский ввод",
        )
        self.session.add(product)
        await self.session.commit()
        await self.session.refresh(product)
        return product

    async def add_from_product(
        self,
        telegram_id: int,
        product_id: int,
        grams: str,
        meal_slot: str,
    ) -> FoodLog:
        if meal_slot not in MEAL_NAMES:
            raise ValueError("Неизвестный приём пищи.")
        user = await self.get_user(telegram_id)
        result = await self.session.execute(
            select(Product).where(
                Product.id == product_id,
                (Product.created_by_user_id.is_(None))
                | (Product.created_by_user_id == user.id),
            )
        )
        product = result.scalar_one_or_none()
        if product is None:
            raise ValueError("Продукт недоступен.")
        try:
            grams_decimal = Decimal(grams.replace(",", "."))
        except (InvalidOperation, AttributeError):
            raise ValueError("Укажи количество граммов числом.")
        if not grams_decimal.is_finite() or grams_decimal <= 0 or grams_decimal > 10000:
            raise ValueError("Количество должно быть от 1 до 10000 г.")
        factor = grams_decimal / Decimal("100")
        return await self.add_manual(
            telegram_id=telegram_id,
            meal_slot=meal_slot,
            raw_text=product.name,
            grams=str(grams_decimal),
            calories=str(product.calories_per_100g * factor),
            protein=str(product.protein_per_100g * factor),
            fat=str(product.fat_per_100g * factor),
            carbs=str(product.carbs_per_100g * factor),
        )

    async def copy_previous_day(
        self,
        telegram_id: int,
        target_date: date,
    ) -> int:
        user = await self.get_user(telegram_id)
        previous_date = target_date - timedelta(days=1)
        start = datetime.combine(previous_date, datetime.min.time())
        end = datetime.combine(previous_date, datetime.max.time())
        result = await self.session.execute(
            select(FoodLog).where(
                FoodLog.user_id == user.id,
                FoodLog.logged_at >= start,
                FoodLog.logged_at <= end,
            )
        )
        entries = list(result.scalars().all())
        now = local_now(user.timezone)
        copied = 0
        for entry in entries:
            copy = FoodLog(
                user_id=user.id,
                product_id=entry.product_id,
                logged_at=now,
                meal_slot=entry.meal_slot,
                raw_text=entry.raw_text,
                grams=entry.grams,
                calories=entry.calories,
                protein_g=entry.protein_g,
                fat_g=entry.fat_g,
                carbs_g=entry.carbs_g,
            )
            self.session.add(copy)
            copied += 1
        await self.session.commit()
        return copied

    async def create_recipe(
        self,
        telegram_id: int,
        name: str,
        calories: str,
        protein: str,
        fat: str,
        carbs: str,
        servings: str = "1",
    ) -> Recipe:
        user = await self.get_user(telegram_id)
        try:
            values = {
                "calories": Decimal(calories.replace(",", ".")),
                "protein": Decimal(protein.replace(",", ".")),
                "fat": Decimal(fat.replace(",", ".")),
                "carbs": Decimal(carbs.replace(",", ".")),
                "servings": Decimal(servings.replace(",", ".")),
            }
        except (InvalidOperation, AttributeError):
            raise ValueError("Параметры рецепта должны быть числами.")
        if len(name.strip()) < 2:
            raise ValueError("Название рецепта слишком короткое.")
        if values["servings"] <= 0:
            raise ValueError("Количество порций должно быть больше нуля.")
        if any(values[key] < 0 for key in ("calories", "protein", "fat", "carbs")):
            raise ValueError("КБЖУ рецепта не может быть отрицательным.")
        recipe = Recipe(
            user_id=user.id,
            name=name.strip(),
            servings=values["servings"],
            calories=values["calories"],
            protein_g=values["protein"],
            fat_g=values["fat"],
            carbs_g=values["carbs"],
        )
        self.session.add(recipe)
        await self.session.commit()
        await self.session.refresh(recipe)
        return recipe

    async def create_template(
        self,
        telegram_id: int,
        name: str,
        meal_slot: str,
        calories: str,
        protein: str,
        fat: str,
        carbs: str,
    ) -> MealTemplate:
        if meal_slot not in MEAL_NAMES:
            raise ValueError("Неизвестный приём пищи.")
        user = await self.get_user(telegram_id)
        try:
            values = {
                "calories": Decimal(calories.replace(",", ".")),
                "protein": Decimal(protein.replace(",", ".")),
                "fat": Decimal(fat.replace(",", ".")),
                "carbs": Decimal(carbs.replace(",", ".")),
            }
        except (InvalidOperation, AttributeError):
            raise ValueError("КБЖУ шаблона должно быть числовым.")
        if len(name.strip()) < 2:
            raise ValueError("Название шаблона слишком короткое.")
        if any(value < 0 or not value.is_finite() for value in values.values()):
            raise ValueError("КБЖУ шаблона не может быть отрицательным.")
        template = MealTemplate(
            user_id=user.id,
            name=name.strip(),
            meal_slot=meal_slot,
            calories=values["calories"],
            protein_g=values["protein"],
            fat_g=values["fat"],
            carbs_g=values["carbs"],
        )
        self.session.add(template)
        await self.session.commit()
        await self.session.refresh(template)
        return template

    async def list_templates(self, telegram_id: int) -> list[MealTemplate]:
        user = await self.get_user(telegram_id)
        result = await self.session.execute(
            select(MealTemplate)
            .where(MealTemplate.user_id == user.id)
            .order_by(MealTemplate.created_at.desc())
        )
        return list(result.scalars().all())

    async def delete_entry(
        self,
        telegram_id: int,
        entry_id: int,
    ) -> bool:
        user = await self.get_user(telegram_id)
        result = await self.session.execute(
            select(FoodLog).where(
                FoodLog.id == entry_id,
                FoodLog.user_id == user.id,
            )
        )
        entry = result.scalar_one_or_none()
        if entry is None:
            return False
        await self.session.delete(entry)
        await self.session.commit()
        return True

    async def update_entry(
        self,
        telegram_id: int,
        entry_id: int,
        calories: str,
        protein: str,
        fat: str,
        carbs: str,
    ) -> FoodLog:
        user = await self.get_user(telegram_id)
        result = await self.session.execute(
            select(FoodLog).where(
                FoodLog.id == entry_id,
                FoodLog.user_id == user.id,
            )
        )
        entry = result.scalar_one_or_none()
        if entry is None:
            raise ValueError("Запись не найдена.")
        try:
            values = {
                "calories": Decimal(calories.replace(",", ".")),
                "protein": Decimal(protein.replace(",", ".")),
                "fat": Decimal(fat.replace(",", ".")),
                "carbs": Decimal(carbs.replace(",", ".")),
            }
        except (InvalidOperation, AttributeError):
            raise ValueError("БЖУ и калории должны быть числами.")
        if any(value < 0 or not value.is_finite() for value in values.values()):
            raise ValueError("БЖУ и калории не могут быть отрицательными.")
        entry.calories = values["calories"]
        entry.protein_g = values["protein"]
        entry.fat_g = values["fat"]
        entry.carbs_g = values["carbs"]
        await self.session.commit()
        await self.session.refresh(entry)
        return entry

    async def toggle_favorite(
        self,
        telegram_id: int,
        product_id: int,
    ) -> bool:
        user = await self.get_user(telegram_id)
        product_result = await self.session.execute(
            select(Product).where(
                Product.id == product_id,
                (Product.created_by_user_id.is_(None))
                | (Product.created_by_user_id == user.id),
            )
        )
        if product_result.scalar_one_or_none() is None:
            raise ValueError("Продукт недоступен.")
        existing_result = await self.session.execute(
            select(FavoriteProduct).where(
                FavoriteProduct.user_id == user.id,
                FavoriteProduct.product_id == product_id,
            )
        )
        existing = existing_result.scalar_one_or_none()
        if existing is not None:
            await self.session.delete(existing)
            await self.session.commit()
            return False
        favorite = FavoriteProduct(user_id=user.id, product_id=product_id)
        self.session.add(favorite)
        await self.session.commit()
        return True
