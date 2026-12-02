"""Тести бізнес-логіки на демонстраційних даних."""
from datetime import date, timedelta

import pytest

from app.models import Driver, Expense, Notification, User, Vehicle
from app.services import ServiceError
from app.services.fleet_facade import FleetFacade

TODAY = date.today()


@pytest.fixture
def fleet(seeded_ctx):
    return FleetFacade()


def vehicle(plate):
    return Vehicle.query.filter_by(plate_number=plate).one()


def driver(surname):
    return Driver.query.filter(Driver.full_name.startswith(surname)).one()


def plan(fleet, plate, surname, route="Львів – Тернопіль"):
    return fleet.trips.plan({"vehicle_id": vehicle(plate).id, "driver_id": driver(surname).id,
                             "route": route})


class TestTripAdmission:
    """Chain of Responsibility на реальних даних: кожен «поганий» випадок із seed."""

    @pytest.mark.parametrize("plate, surname, reason", [
        ("BC3001AC", "Шевчук", "ТО"),                     # MAN з простроченим ТО
        ("BC4001AE", "Коваленко", "страхового полісу"),   # автобус без страховки
        ("BC1002AA", "Бондар", "Медогляд"),               # прострочений медогляд
        ("BC1002AA", "Ткачук", "неактивний"),             # звільнений водій
        ("BC3002AC", "Мельник", "категорія C"),           # немає категорії C
        ("BC1001AA", "Мельник", "недоступний"),           # авто вже в рейсі
        ("BC1002AA", "Петренко", "в рейсі"),              # водій уже в рейсі
    ])
    def test_rejected(self, fleet, plate, surname, reason):
        with pytest.raises(ServiceError, match=reason):
            plan(fleet, plate, surname)

    def test_full_trip_cycle_updates_vehicle(self, fleet):
        trip = plan(fleet, "BC1002AA", "Мельник")
        car = trip.vehicle
        start = car.mileage
        fleet.trips.start(trip.id)
        assert car.status == "in_use" and trip.start_mileage == start
        with pytest.raises(ServiceError):
            fleet.trips.complete(trip.id, start - 1)
        fleet.trips.complete(trip.id, start + 130)
        assert (car.status, car.mileage, trip.distance) == ("available", start + 130, 130)

    def test_cancel_only_planned(self, fleet):
        trip = plan(fleet, "BC1002AA", "Мельник")
        fleet.trips.cancel(trip.id)
        with pytest.raises(ServiceError):
            fleet.trips.start(trip.id)


class TestMaintenance:
    def test_completing_service_clears_overdue_and_adds_expense(self, fleet):
        truck = vehicle("BC3001AC")
        assert fleet.maintenance.forecast(truck).is_overdue
        record = next(r for r in fleet.maintenance.list(vehicle_id=truck.id) if r.status == "planned")
        fleet.maintenance.start(record.id)
        assert truck.status == "in_maintenance"
        fleet.maintenance.complete(record.id, {"mileage": truck.mileage})
        assert truck.status == "available"
        assert truck.last_service_date == TODAY
        assert not fleet.maintenance.forecast(truck).is_due
        assert Expense.query.filter_by(vehicle_id=truck.id, category="repair",
                                       description=f"Планове ТО (ТО #{record.id})").count() == 1

    def test_strategy_setting_changes_forecast(self, fleet):
        car = vehicle("BC1002AA")
        car.last_service_date = TODAY - timedelta(days=400)
        car.last_service_mileage = car.mileage
        fleet.settings.update({"maintenance_strategy": "mileage"})
        assert not fleet.maintenance.forecast(car).is_due
        fleet.settings.update({"maintenance_strategy": "time"})
        assert fleet.maintenance.forecast(car).is_overdue

    def test_invalid_setting_rejected(self, fleet):
        with pytest.raises(ValueError):
            fleet.settings.update({"maintenance_strategy": "random"})


class TestExpenses:
    def test_policy_creates_insurance_expense_and_allows_trips(self, fleet):
        bus = vehicle("BC4001AE")
        fleet.expenses.add_policy({"vehicle_id": bus.id, "company": "ARX", "policy_number": "T-1",
                                   "start_date": TODAY.isoformat(),
                                   "end_date": (TODAY + timedelta(days=365)).isoformat(),
                                   "cost": "12000"})
        assert Expense.query.filter_by(vehicle_id=bus.id, category="insurance").count() == 1
        assert plan(fleet, "BC4001AE", "Коваленко").status == "planned"

    def test_duplicate_policy_number(self, fleet):
        number = vehicle("BC1002AA").current_insurance.policy_number
        with pytest.raises(ServiceError, match="уже існує"):
            fleet.expenses.add_policy({"vehicle_id": vehicle("BC4001AE").id, "company": "X",
                                       "policy_number": number, "start_date": "2026-01-01",
                                       "end_date": "2027-01-01"})

    @pytest.mark.parametrize("data, error", [
        ({"category": "fuel", "amount": "0"}, "більшою за нуль"),
        ({"category": "food", "amount": "10"}, "категорію"),
        ({"category": "fuel", "amount": "abc"}, "числом"),
    ])
    def test_expense_validation(self, fleet, data, error):
        with pytest.raises(ServiceError, match=error):
            fleet.expenses.add({"vehicle_id": vehicle("BC1002AA").id, **data})


class TestNotifications:
    def test_checks_are_idempotent(self, fleet):
        assert fleet.notifications.run_checks() == 0  # seed уже виконав перевірку
        kinds = {n.kind for n in Notification.query}
        assert {"maintenance_due", "insurance_expiring", "medical_expiring"} <= kinds

    def test_driver_scope(self, fleet):
        bondar = driver("Бондар")
        own = fleet.notifications.list(driver_id=bondar.id)
        assert own and all(n.entity_type == "driver" and n.entity_id == bondar.id for n in own)
        fleet.notifications.mark_read(driver_id=bondar.id)
        assert fleet.notifications.unread_count(driver_id=bondar.id) == 0
        assert fleet.notifications.unread_count() > 0


class TestReports:
    @pytest.mark.parametrize("code", ["utilization", "costs", "usage"])
    def test_reports_have_rows_and_chart(self, fleet, code):
        report = fleet.reports.generate(code)
        assert report.rows and report.chart and report.summary

    def test_invalid_period(self, fleet):
        with pytest.raises(ServiceError):
            fleet.reports.generate("costs", TODAY, TODAY - timedelta(days=1))


class TestUsers:
    def test_last_admin_cannot_be_removed(self, fleet):
        admin = User.query.filter_by(username="admin").one()
        with pytest.raises(ServiceError, match="адміністратор"):
            fleet.users.delete(admin.id)
        with pytest.raises(ServiceError, match="адміністратор"):
            fleet.users.update(admin.id, {"role": "manager"})

    def test_driver_account_needs_free_driver_card(self, fleet):
        taken = User.query.filter_by(username="driver").one().driver_id
        with pytest.raises(ServiceError, match="уже має"):
            fleet.users.create({"username": "d2", "password": "secret1", "role": "driver",
                                "driver_id": taken})
        user = fleet.users.create({"username": "d2", "password": "secret1", "role": "driver",
                                   "driver_id": driver("Мельник").id})
        assert user.check_password("secret1")
