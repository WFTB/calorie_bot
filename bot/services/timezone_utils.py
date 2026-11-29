from datetime import date, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def local_date(timezone_name: str | None) -> date:
    try:
        timezone = ZoneInfo(timezone_name or "Europe/Warsaw")
    except (ZoneInfoNotFoundError, TypeError, ValueError):
        timezone = ZoneInfo("Europe/Warsaw")
    return datetime.now(timezone).date()


def local_now(timezone_name: str | None) -> datetime:
    try:
        timezone = ZoneInfo(timezone_name or "Europe/Warsaw")
    except (ZoneInfoNotFoundError, TypeError, ValueError):
        timezone = ZoneInfo("Europe/Warsaw")
    return datetime.now(timezone).replace(tzinfo=None)
