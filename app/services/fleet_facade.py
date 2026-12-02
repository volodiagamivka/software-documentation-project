"""GoF Facade: єдина точка входу до підсистем автопарку.

REST API, веб-інтерфейс і адмін-панель звертаються лише до FleetFacade.
Фасад створює і зв'язує між собою сервіси (з однаковими залежностями —
репозиторіями, налаштуваннями, шиною подій) та надає високорівневі
операції, наприклад зведену інформацію для головної сторінки.
Контролери не знають, як влаштовані сервіси всередині (GRASP: Low Coupling,
Indirection).
"""
from datetime import date

from app.models import Driver, Trip, TripStatus, Vehicle, VehicleStatus
from app.patterns.observer import EventBus
from app.services.driver_service import DriverService
from app.services.expense_service import ExpenseService
from app.services.maintenance_service import MaintenanceService
from app.services.notification_service import NotificationService
from app.services.report_service import ReportService
from app.services.settings_service import SettingsService
from app.services.trip_service import TripService
from app.services.user_service import UserService
from app.services.vehicle_service import VehicleService


class FleetFacade:
    def __init__(self):
        bus = EventBus()
        self.settings = SettingsService()
        self.vehicles = VehicleService(bus=bus)
        self.drivers = DriverService()
        self.trips = TripService(vehicles=self.vehicles, drivers=self.drivers,
                                 settings=self.settings, bus=bus)
        self.maintenance = MaintenanceService(vehicles=self.vehicles,
                                              settings=self.settings, bus=bus)
        self.expenses = ExpenseService(vehicles=self.vehicles, bus=bus)
        self.notifications = NotificationService(settings=self.settings,
                                                 maintenance=self.maintenance, bus=bus)
        self.reports = ReportService()
        self.users = UserService()

    def dashboard(self, today: date | None = None) -> dict:
        """Зведені показники для головної сторінки."""
        today = today or date.today()
        status_counts = {s.value: Vehicle.query.filter_by(status=s.value).count()
                         for s in VehicleStatus}
        forecast = self.maintenance.fleet_forecast(today)
        month_start = today.replace(day=1)
        month_costs = self.expenses.repo.totals_by_category(month_start, today)
        return {
            "vehicles_total": sum(status_counts.values()),
            "vehicles_by_status": status_counts,
            "drivers_active": Driver.query.filter_by(is_active=True).count(),
            "trips_in_progress": Trip.query.filter_by(status=TripStatus.IN_PROGRESS.value).count(),
            "trips_planned": Trip.query.filter_by(status=TripStatus.PLANNED.value).count(),
            "maintenance_due": [
                {"vehicle_id": v.id, "vehicle": v.title, "reason": f.reason,
                 "overdue": f.is_overdue}
                for v, f in forecast if f.is_due
            ],
            "month_costs": month_costs,
            "month_costs_total": round(sum(month_costs.values()), 2),
            "unread_notifications": self.notifications.unread_count(),
        }


def get_facade() -> FleetFacade:
    """Фасад на час запиту (сервіси легкі, стан зберігається в БД)."""
    from flask import g
    if "fleet" not in g:
        g.fleet = FleetFacade()
    return g.fleet
