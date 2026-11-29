
import asyncio
from datetime import datetime, timezone
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import AsyncMock, Mock

from bot.services.reminder_service import ReminderService


def run(coro):
    return asyncio.run(coro)


def make_service(
    timezone_name="Europe/Warsaw",
    last_run_at=None,
    existing_logs=None,
):
    checkpoint = SimpleNamespace(
        last_run_at=last_run_at,
        next_due_at=None,
    )

    existing_logs = list(existing_logs or [])

    async def mock_execute(*args, **kwargs):
        value = existing_logs.pop(0) if existing_logs else None
        return SimpleNamespace(
            scalar_one_or_none=Mock(return_value=value)
        )

    session = SimpleNamespace(
        commit=AsyncMock(),
        execute=AsyncMock(side_effect=mock_execute),
    )

    service = ReminderService(cast(Any, session))

    service.scheduler_repository = cast(
        Any,
        SimpleNamespace(
            get_or_create_checkpoint=AsyncMock(
                return_value=checkpoint
            )
        ),
    )

    user = cast(
        Any,
        SimpleNamespace(
            id=10,
            timezone=timezone_name,
            created_at=datetime(
                2026, 11, 28, 8, 0,
                tzinfo=timezone.utc,
            ),
        ),
    )

    return service, session, user, checkpoint


def test_finds_missed_morning_reminder():
    service, _, user, _ = make_service(
        last_run_at=datetime(
            2026, 11, 29, 7, 59,
            tzinfo=timezone.utc,
        )
    )

    reminder = run(
        service.get_next_due(
            user,
            now=datetime(
                2026, 11, 29, 14, 0,
                tzinfo=timezone.utc,
            ),
        )
    )

    assert reminder is not None
    assert reminder["measurement_type"] == "morning"
    assert reminder["name"] == "Утро"


def test_skips_already_saved_measurement():
    service, _, user, _ = make_service(
        last_run_at=datetime(
            2026, 11, 29, 7, 59,
            tzinfo=timezone.utc,
        ),
        existing_logs=[123, None],
    )

    reminder = run(
        service.get_next_due(
            user,
            now=datetime(
                2026, 11, 29, 14, 0,
                tzinfo=timezone.utc,
            ),
        )
    )

    assert reminder is not None
    assert reminder["measurement_type"] == "afternoon"


def test_respects_user_timezone():
    service, _, user, _ = make_service(
        timezone_name="America/New_York",
        last_run_at=datetime(
            2026, 11, 29, 13, 59,
            tzinfo=timezone.utc,
        ),
    )

    reminder = run(
        service.get_next_due(
            user,
            now=datetime(
                2026, 11, 29, 15, 0,
                tzinfo=timezone.utc,
            ),
        )
    )

    assert reminder is not None
    assert reminder["measurement_type"] == "morning"


def test_does_not_send_future_reminder():
    service, _, user, _ = make_service(
        last_run_at=datetime(
            2026, 11, 29, 8, 0,
            tzinfo=timezone.utc,
        )
    )

    reminder = run(
        service.get_next_due(
            user,
            now=datetime(
                2026, 11, 29, 10, 0,
                tzinfo=timezone.utc,
            ),
        )
    )

    assert reminder is None


def test_extra_water_notification_is_due():
    service, _, user, _ = make_service()
    user.notification_settings = {"water": True}

    reminder = run(
        service.get_extra_due(
            user,
            now=datetime(
                2026, 11, 29, 13, 0,
                tzinfo=timezone.utc,
            ),
        )
    )

    assert reminder is not None
    assert reminder["code"] == "water"


def test_notifications_disabled_skip_reminder():
    service, _, user, _ = make_service(
        last_run_at=datetime(
            2026, 11, 29, 7, 59,
            tzinfo=timezone.utc,
        )
    )
    user.notifications_enabled = False

    reminder = run(
        service.get_next_due(
            user,
            now=datetime(
                2026, 11, 29, 10, 0,
                tzinfo=timezone.utc,
            ),
        )
    )

    assert reminder is None


def test_quiet_hours_skip_reminder():
    service, _, user, _ = make_service(
        last_run_at=datetime(
            2026, 11, 29, 7, 59,
            tzinfo=timezone.utc,
        )
    )
    user.quiet_hours_start = "22:00"
    user.quiet_hours_end = "08:00"

    reminder = run(
        service.get_next_due(
            user,
            now=datetime(
                2026, 11, 29, 23, 0,
                tzinfo=timezone.utc,
            ),
        )
    )

    assert reminder is None
