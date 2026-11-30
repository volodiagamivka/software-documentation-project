from flask import request

from app.services import ServiceError
from app.services.utils import parse_date


def payload() -> dict:
    data = request.get_json(silent=True)
    if data is None:
        data = request.form.to_dict()
    if not isinstance(data, dict):
        raise ServiceError("Очікується JSON-об'єкт")
    return data


def date_arg(name):
    try:
        return parse_date(request.args.get(name))
    except ValueError as exc:
        raise ServiceError(str(exc)) from exc


def int_arg(name):
    value = request.args.get(name)
    if value in (None, ""):
        return None
    try:
        return int(value)
    except ValueError:
        raise ServiceError(f"Параметр {name} має бути числом") from None


def dump(items):
    return [item.to_dict() for item in items]
