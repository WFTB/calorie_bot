import asyncio
from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from bot.services.weight_service import WeightService


def run(coro):
    return asyncio.run(coro)


def make_service():
    session = SimpleNamespace(
        commit=AsyncMock(),
        refresh=AsyncMock(),
    )
    service = WeightService(session)
    service.user_repository = SimpleNamespace(
        get_by_telegram_id=AsyncMock(
            return_value=SimpleNamespace(id=10, current_weight_kg=None)
        )
    )
    service.weight_repository = SimpleNamespace(
        get_by_date=AsyncMock(return_value=None),
        create=AsyncMock(
            return_value=SimpleNamespace(
                raw_weight_kg=Decimal("75.50"),
                logged_date=date(2026, 11, 29),
            )
        ),
        update=AsyncMock(),
        get_day_measurements=AsyncMock(return_value=[]),
        get_history=AsyncMock(return_value=[]),
        get_latest=AsyncMock(
            return_value=SimpleNamespace(
                raw_weight_kg=Decimal("75.50")
            )
        ),
    )
    return service, session


def test_save_weight_accepts_comma_separator():
    service, session = make_service()

    weight_log = run(
        service.save_weight(
            telegram_id=123,
            weight_kg="75,50",
            measurement_type="morning",
            logged_date=date(2026, 11, 29),
        )
    )

    assert weight_log.raw_weight_kg == Decimal("75.50")
    service.weight_repository.create.assert_awaited_once()
    session.commit.assert_awaited_once()


@pytest.mark.parametrize("value", ["0", "-1", "501", "abc", "NaN"])
def test_save_weight_rejects_invalid_values(value):
    service, _ = make_service()

    with pytest.raises(ValueError):
        run(
            service.save_weight(
                telegram_id=123,
                weight_kg=value,
                measurement_type="morning",
            )
        )


def test_save_weight_rejects_unknown_measurement_type():
    service, _ = make_service()

    with pytest.raises(ValueError, match="Неизвестный тип"):
        run(
            service.save_weight(
                telegram_id=123,
                weight_kg="75",
                measurement_type="night",
            )
        )


def test_daily_average():
    service, _ = make_service()
    service.get_day_measurements = AsyncMock(
        return_value=[
            SimpleNamespace(raw_weight_kg=Decimal("70")),
            SimpleNamespace(raw_weight_kg=Decimal("72")),
        ]
    )

    average = run(service.get_daily_average(telegram_id=123))

    assert average == Decimal("71.00")


def test_profile_weight_is_updated_from_latest_measurement():
    service, _ = make_service()
    service.weight_repository.get_latest = AsyncMock(
        return_value=SimpleNamespace(
            raw_weight_kg=Decimal("76.20")
        )
    )
    user = service.user_repository.get_by_telegram_id.return_value

    run(
        service.save_weight(
            telegram_id=123,
            weight_kg="70",
            measurement_type="morning",
            logged_date=date(2020, 1, 1),
        )
    )

    assert user.current_weight_kg == Decimal("76.20")
