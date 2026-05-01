from datetime import date, datetime, time, timezone

from flask import request


def parse_limit(default: int = 50, maximum: int = 500) -> int:
    try:
        return min(max(int(request.args.get("limit", default)), 1), maximum)
    except ValueError:
        return default


def parse_date_arg(name: str) -> date | None:
    value = request.args.get(name)
    if not value:
        return None
    return date.fromisoformat(value)


def parse_datetime_range() -> tuple[datetime, datetime]:
    date_from = parse_date_arg("from")
    date_to = parse_date_arg("to")
    if not date_from or not date_to:
        raise ValueError("from and to are required in YYYY-MM-DD format")
    start = datetime.combine(date_from, time.min, tzinfo=timezone.utc)
    end = datetime.combine(date_to, time.max, tzinfo=timezone.utc)
    return start, end
