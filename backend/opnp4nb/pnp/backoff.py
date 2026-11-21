from datetime import datetime, timezone

from ..config import config


def _aware(value: datetime) -> datetime:
    """SQLite and MySQL return naive datetimes even for DateTime(timezone=True): treat them as UTC."""
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def backoff_seconds(
    idle_since: datetime | None, first_seen: datetime, now: datetime
) -> int | None:
    """
    BACKOFF delay in seconds for an idle device, None while the device is still in
    its fast phase (answer BYE, the device calls back every few seconds).

    The fast phase lasts BACKOFF_FAST_HOURS from idle_since (first_seen if unset).
    """
    idle = _aware(now) - _aware(idle_since or first_seen)
    if idle.total_seconds() < config.BACKOFF_FAST_HOURS * 3600:
        return None
    return config.BACKOFF_SECONDS
