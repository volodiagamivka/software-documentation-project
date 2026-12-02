from flask import Blueprint

web_bp = Blueprint("web", __name__)

from app.web import drivers, expenses, maintenance, notifications, trips, vehicles, views  # noqa: E402,F401
