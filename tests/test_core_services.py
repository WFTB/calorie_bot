import asyncio
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from bot.services.body_service import BodyService
from bot.services.goal_service import GoalService
from bot.services.nutrition_service import NutritionService
from bot.services.training_service import TrainingService
from bot.services.water_service import WaterService
from bot.services.analytics_service import AnalyticsService
from bot.services.lifestyle_service import LifestyleService


def run(coro):
    return asyncio.run(coro)


def make_async_session():
    return SimpleNamespace(
        add=lambda *args: None,
        commit=AsyncMock(),
        refresh=AsyncMock(),
        execute=AsyncMock(),
        delete=AsyncMock(),
        flush=AsyncMock(),
    )


def test_water_rejects_invalid_amount():
    session = make_async_session()
    service = WaterService(session)
    service.users = SimpleNamespace(
        get_by_telegram_id=AsyncMock(
            return_value=SimpleNamespace(id=10, timezone="Europe/Warsaw")
        )
    )

    with pytest.raises(ValueError):
        run(service.add(123, "-100"))


def test_body_rejects_invalid_measurement():
    session = make_async_session()
    service = BodyService(session)
    service.users = SimpleNamespace(
        get_by_telegram_id=AsyncMock(
            return_value=SimpleNamespace(id=10, timezone="Europe/Warsaw")
        )
    )

    with pytest.raises(ValueError):
        run(service.save_one(123, "талия", "abc"))


def test_nutrition_rejects_negative_macros():
    session = make_async_session()
    service = NutritionService(session)
    service.users = SimpleNamespace(
        get_by_telegram_id=AsyncMock(
            return_value=SimpleNamespace(id=10, timezone="Europe/Warsaw")
        )
    )

    with pytest.raises(ValueError):
        run(
            service.add_manual(
                123,
                "breakfast",
                "Каша",
                "150",
                "220",
                "-1",
                "6",
                "35",
            )
        )


def test_training_rejects_invalid_duration():
    session = make_async_session()
    service = TrainingService(session)
    service.users = SimpleNamespace(
        get_by_telegram_id=AsyncMock(
            return_value=SimpleNamespace(id=10, timezone="Europe/Warsaw")
        )
    )

    with pytest.raises(ValueError):
        run(service.create(123, "бег", 0))


def test_goal_rejects_invalid_target():
    session = make_async_session()
    service = GoalService(session)
    service.users = SimpleNamespace(
        get_by_telegram_id=AsyncMock(
            return_value=SimpleNamespace(id=10, current_weight_kg=Decimal("80"))
        )
    )

    with pytest.raises(ValueError):
        run(service.add(123, "weight", "-5"))


def test_product_search_rejects_short_query():
    session = make_async_session()
    service = NutritionService(session)
    service.users = SimpleNamespace(
        get_by_telegram_id=AsyncMock(
            return_value=SimpleNamespace(id=10, timezone="Europe/Warsaw")
        )
    )

    assert run(service.search_products(123, "а")) == []


def test_recipe_rejects_invalid_servings():
    session = make_async_session()
    service = NutritionService(session)
    service.users = SimpleNamespace(
        get_by_telegram_id=AsyncMock(
            return_value=SimpleNamespace(id=10, timezone="Europe/Warsaw")
        )
    )

    with pytest.raises(ValueError):
        run(
            service.create_recipe(
                123,
                "Рецепт",
                "300",
                "20",
                "10",
                "40",
                "0",
            )
        )


def test_training_exercise_rejects_invalid_owner():
    session = make_async_session()
    session.execute = AsyncMock(
        return_value=SimpleNamespace(scalar_one_or_none=lambda: None)
    )
    service = TrainingService(session)
    service.users = SimpleNamespace(
        get_by_telegram_id=AsyncMock(
            return_value=SimpleNamespace(id=10)
        )
    )


def test_water_history_is_scoped_to_user():
    session = make_async_session()
    session.execute = AsyncMock(
    return_value=SimpleNamespace(
        scalars=lambda: SimpleNamespace(all=lambda: [])
    )
    )
    service = WaterService(session)
    service.users = SimpleNamespace(
    get_by_telegram_id=AsyncMock(
        return_value=SimpleNamespace(id=10, timezone="Europe/Warsaw")
    )
    )

    assert run(service.get_history(123)) == []


def test_body_history_is_scoped_to_user():
    session = make_async_session()
    session.execute = AsyncMock(
    return_value=SimpleNamespace(
        scalars=lambda: SimpleNamespace(all=lambda: [])
    )
    )
    service = BodyService(session)
    service.users = SimpleNamespace(
    get_by_telegram_id=AsyncMock(
        return_value=SimpleNamespace(id=10)
    )
    )

    assert run(service.get_history(123)) == []


def test_training_delete_requires_owner():
    session = make_async_session()
    session.execute = AsyncMock(
    return_value=SimpleNamespace(scalar_one_or_none=lambda: None)
    )
    service = TrainingService(session)
    service.users = SimpleNamespace(
    get_by_telegram_id=AsyncMock(
        return_value=SimpleNamespace(id=10)
    )
    )

    assert run(service.delete_training(123, 999)) is False


def test_sleep_rejects_invalid_duration():
    session = make_async_session()
    service = LifestyleService(session)
    service.users = SimpleNamespace(
        get_by_telegram_id=AsyncMock(
            return_value=SimpleNamespace(id=10)
        )
    )

    with pytest.raises(ValueError, match="Длительность сна"):
        run(service.save_sleep(123, 1500, None))


def test_steps_rejects_invalid_count():
    session = make_async_session()
    service = LifestyleService(session)
    service.users = SimpleNamespace(
        get_by_telegram_id=AsyncMock(
            return_value=SimpleNamespace(id=10)
        )
    )

    with pytest.raises(ValueError, match="Количество шагов"):
        run(service.save_steps(123, -1))


def test_delete_nutrition_entry_requires_owner():
    session = make_async_session()
    session.execute = AsyncMock(
        return_value=SimpleNamespace(scalar_one_or_none=lambda: None)
    )
    service = NutritionService(session)
    service.users = SimpleNamespace(
        get_by_telegram_id=AsyncMock(
            return_value=SimpleNamespace(id=10)
        )
    )

    assert run(service.delete_entry(123, 999)) is False


def test_delete_body_entry_requires_owner():
    session = make_async_session()
    session.execute = AsyncMock(
        return_value=SimpleNamespace(scalar_one_or_none=lambda: None)
    )
    service = BodyService(session)
    service.users = SimpleNamespace(
        get_by_telegram_id=AsyncMock(
            return_value=SimpleNamespace(id=10)
        )
    )

    assert run(service.delete_entry(123, 999)) is False
