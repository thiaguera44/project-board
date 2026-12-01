"""Date helpers: timestamps are stored in UTC, the calendar day is the user's local day."""
from datetime import date, datetime, timezone


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def local_date(value: datetime | str) -> str:
    """Return the local calendar day (YYYY-MM-DD) of a timestamp.

    Example: 2026-12-02T01:30:00+00:00 is 2026-12-01 in São Paulo (UTC-3),
    so work done at 22:30 counts on the day it was really done.
    """
    moment = datetime.fromisoformat(value) if isinstance(value, str) else value
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    return moment.astimezone().date().isoformat()


def local_today() -> str:
    return date.today().isoformat()
