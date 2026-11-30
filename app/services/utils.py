from datetime import date, datetime


def parse_date(value) -> date | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        raise ValueError(f"Некоректна дата: {value}") from None


def parse_datetime(value) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value
    try:
        return datetime.fromisoformat(str(value))
    except ValueError:
        raise ValueError(f"Некоректні дата/час: {value}") from None


def parse_int(value, field: str, minimum: int | None = None) -> int | None:
    if value in (None, ""):
        return None
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise ValueError(f"Поле «{field}» має бути цілим числом") from None
    if minimum is not None and number < minimum:
        raise ValueError(f"Поле «{field}» не може бути меншим за {minimum}")
    return number
