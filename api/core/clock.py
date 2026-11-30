from __future__ import annotations

from datetime import datetime, timezone


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def to_text(value: datetime) -> str:
    """Same fixed-width format as the SQL defaults, so stored timestamps compare correctly as text."""
    value = value.astimezone(timezone.utc)
    return value.strftime("%Y-%m-%dT%H:%M:%S.") + f"{value.microsecond // 1000:03d}Z"


def from_text(value: str) -> datetime:
    return datetime.fromisoformat(value)


def now_text() -> str:
    return to_text(utcnow())
