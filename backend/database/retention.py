"""Fixed lifetime from initial consent. All database timestamps use one sortable format."""
from datetime import datetime, timedelta, timezone


def now():
    return datetime.now(timezone.utc)


def stamp(value):
    return value.astimezone(timezone.utc).isoformat(timespec="microseconds")


def deadline(created, days):
    return stamp(created + timedelta(days=days))
