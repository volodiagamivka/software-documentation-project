"""REST API v1.

Ресурси (JSON):
  /api/v1/auth        — вхід, вихід, поточний користувач
  /api/v1/vehicles    — автомобілі (+ дії зі станом, прогноз ТО)
  /api/v1/drivers     — водії
  /api/v1/trips       — поїздки (+ start / complete / cancel)
  /api/v1/maintenance — технічне обслуговування
  /api/v1/expenses    — витрати
  /api/v1/insurance   — страхові поліси
  /api/v1/notifications, /api/v1/reports, /api/v1/settings, /api/v1/dashboard
"""
from flask import Blueprint, jsonify
from werkzeug.exceptions import HTTPException

from app.services import NotFoundError, ServiceError

api_bp = Blueprint("api", __name__, url_prefix="/api/v1")


@api_bp.errorhandler(NotFoundError)
def handle_not_found(exc):
    return jsonify(error=str(exc)), 404


@api_bp.errorhandler(ServiceError)
def handle_service_error(exc):
    return jsonify(error=str(exc)), 400


@api_bp.errorhandler(HTTPException)
def handle_http_error(exc):
    messages = {401: "Потрібна авторизація", 403: "Недостатньо прав", 404: "Не знайдено"}
    return jsonify(error=messages.get(exc.code, exc.description)), exc.code


from app.api import auth, drivers, expenses, maintenance, system, trips, users, vehicles  # noqa: E402,F401
