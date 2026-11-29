
import asyncio
from datetime import date, datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import bot.services.reminder_scheduler as scheduler_module
from bot.services.reminder_scheduler import ReminderScheduler
from typing import Any, cast


def run(coro):
    return asyncio.run(coro)


class FakeSessionContext:
    async def __aenter__(self):
        return SimpleNamespace()

    async def __aexit__(self, *args):
        return False


def make_scheduler(monkeypatch, users, reminder):
    bot = SimpleNamespace(
        send_message=AsyncMock()
    )

    service = SimpleNamespace(
        get_users=AsyncMock(return_value=users),
        get_next_due=AsyncMock(return_value=reminder),
        get_extra_due=AsyncMock(return_value=None),
        mark_processed=AsyncMock(),
    )

    monkeypatch.setattr(
        scheduler_module,
        "async_session_factory",
        lambda: FakeSessionContext(),
    )

    monkeypatch.setattr(
        scheduler_module,
        "ReminderService",
        Mock(return_value=service),
    )

    scheduler = ReminderScheduler(cast(Any, bot))

    return scheduler, bot, service


def make_reminder():
    return {
        "date": date(2026, 11, 29),
        "measurement_type": "morning",
        "name": "Утро",
        "button": "🌅 Утро",
        "due_at": datetime(
            2026, 11, 29, 8, 0,
            tzinfo=timezone.utc,
        ),
    }


def test_sends_reminder_and_marks_processed(monkeypatch):
    user = SimpleNamespace(id=10, telegram_id=123456)

    scheduler, bot, service = make_scheduler(
        monkeypatch,
        [user],
        make_reminder(),
    )

    run(scheduler.check_reminders())

    bot.send_message.assert_awaited_once()

    service.mark_processed.assert_awaited_once_with(
        user_id=10,
        due_at=make_reminder()["due_at"],
    )


def test_does_not_mark_if_telegram_send_fails(monkeypatch):
    user = SimpleNamespace(id=10, telegram_id=123456)

    scheduler, bot, service = make_scheduler(
        monkeypatch,
        [user],
        make_reminder(),
    )

    bot.send_message.side_effect = RuntimeError("Telegram error")

    run(scheduler.check_reminders())

    service.mark_processed.assert_not_awaited()


def test_retries_telegram_send(monkeypatch):
    user = SimpleNamespace(id=10, telegram_id=123456)

    scheduler, bot, service = make_scheduler(
        monkeypatch,
        [user],
        make_reminder(),
    )
    bot.send_message.side_effect = [
        RuntimeError("temporary"),
        None,
    ]

    run(scheduler.check_reminders())

    assert bot.send_message.await_count == 2
    service.mark_processed.assert_awaited_once()


def test_skips_user_without_due_reminder(monkeypatch):
    user = SimpleNamespace(id=10, telegram_id=123456)

    scheduler, bot, service = make_scheduler(
        monkeypatch,
        [user],
        None,
    )

    run(scheduler.check_reminders())

    bot.send_message.assert_not_awaited()
    service.mark_processed.assert_not_awaited()


def test_scheduler_processes_multiple_users(monkeypatch):
    users = [
        SimpleNamespace(id=10, telegram_id=111),
        SimpleNamespace(id=20, telegram_id=222),
    ]

    scheduler, bot, service = make_scheduler(
        monkeypatch,
        users,
        make_reminder(),
    )

    run(scheduler.check_reminders())

    assert bot.send_message.await_count == 2
    assert service.mark_processed.await_count == 2
