"""Jinja-фільтри та глобальні змінні для шаблонів."""
from datetime import date, datetime, timedelta

from flask_login import current_user

from app.models import TripStatus, MaintenanceStatus
from app.patterns.vehicle_factory import VEHICLE_TYPE_LABELS
from app.patterns.vehicle_state import STATUS_LABELS
from app.services.expense_service import CATEGORY_LABELS

TRIP_STATUS_LABELS = {
    TripStatus.PLANNED.value: "Заплановано",
    TripStatus.IN_PROGRESS.value: "Триває",
    TripStatus.COMPLETED.value: "Завершено",
    TripStatus.CANCELLED.value: "Скасовано",
}
MAINTENANCE_STATUS_LABELS = {
    MaintenanceStatus.PLANNED.value: "Заплановано",
    MaintenanceStatus.IN_PROGRESS.value: "Виконується",
    MaintenanceStatus.COMPLETED.value: "Завершено",
}
STATUS_BADGES = {
    "available": "success", "in_use": "primary", "in_maintenance": "warning",
    "decommissioned": "secondary", "planned": "info", "in_progress": "primary",
    "completed": "success", "cancelled": "secondary",
}
FUEL_LABELS = {"petrol": "Бензин", "diesel": "Дизель", "gas": "Газ", "electric": "Електро",
               "hybrid": "Гібрид"}


def register(app):
    app.jinja_env.globals["has_endpoint"] = lambda name: name in app.view_functions

    @app.template_filter("d")
    def fmt_date(value):
        if not value:
            return "—"
        return value.strftime("%d.%m.%Y %H:%M" if isinstance(value, datetime) else "%d.%m.%Y")

    @app.template_filter("money")
    def fmt_money(value):
        if value is None or value == "":
            return "—"
        return f"{float(value):,.2f}".replace(",", " ") + " ₴"

    @app.template_filter("num")
    def fmt_num(value):
        if value is None:
            return "—"
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return value
        if isinstance(value, float):
            text = f"{value:,.2f}".rstrip("0").rstrip(".")
        else:
            text = f"{value:,}"
        return text.replace(",", " ")

    @app.template_filter("days_left")
    def days_left(value):
        if not value:
            return None
        return (value - date.today()).days

    @app.context_processor
    def inject_globals():
        unread = 0
        if current_user.is_authenticated:
            from app.auth import notification_scope
            from app.repositories import NotificationRepository
            unread = NotificationRepository().unread_count(notification_scope())
        return {
            "VEHICLE_TYPE_LABELS": VEHICLE_TYPE_LABELS,
            "VEHICLE_STATUS_LABELS": STATUS_LABELS,
            "TRIP_STATUS_LABELS": TRIP_STATUS_LABELS,
            "MAINTENANCE_STATUS_LABELS": MAINTENANCE_STATUS_LABELS,
            "EXPENSE_LABELS": CATEGORY_LABELS,
            "STATUS_BADGES": STATUS_BADGES,
            "FUEL_LABELS": FUEL_LABELS,
            "unread_notifications": unread,
            "today": date.today(),
            "timedelta": timedelta,
        }
