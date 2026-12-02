"""Модульні тести GoF-патернів."""
import csv
import io
import json
from datetime import date, timedelta

import pytest

from app.models import Driver, Vehicle
from app.patterns.maintenance_strategy import (CombinedStrategy, MileageStrategy, TimeStrategy,
                                               make_strategy)
from app.patterns.observer import Event, EventBus, EventType, NotificationObserver, Observer
from app.patterns.report_builder import ReportBuilder
from app.patterns.report_export import CsvExportAdapter, JsonExportAdapter, get_exporter
from app.patterns.trip_validation import (LicenseCategoryHandler, MedicalCheckHandler, TripHandler,
                                          TripRequest, TripValidationError,
                                          build_trip_validation_chain)
from app.patterns.vehicle_factory import get_vehicle_factory
from app.patterns.vehicle_state import InvalidTransition, VehicleContext
from app.repositories import NotificationRepository

TODAY = date(2026, 12, 2)
VIN = "WVWZZZ1KZ6W000001"


def make_vehicle(**kw):
    defaults = dict(vehicle_type="car", make="VW", model="Golf", year=2020, vin=VIN,
                    plate_number="BC0000AA", status="available", mileage=10_000,
                    last_service_mileage=0, last_service_date=TODAY - timedelta(days=30),
                    required_license="B")
    return Vehicle(**{**defaults, **kw})


def make_driver(**kw):
    defaults = dict(full_name="Тест Тестович", license_number="AAA000", license_categories="B",
                    license_expiry=TODAY + timedelta(days=365),
                    medical_check_expiry=TODAY + timedelta(days=365), is_active=True)
    return Driver(**{**defaults, **kw})


# --- State ---
class TestVehicleState:
    def test_trip_cycle(self, ctx):
        vehicle = make_vehicle()
        context = VehicleContext(vehicle)
        context.start_trip()
        assert vehicle.status == "in_use"
        context.finish_trip()
        assert vehicle.status == "available"

    def test_maintenance_cycle_and_decommission(self, ctx):
        vehicle = make_vehicle()
        context = VehicleContext(vehicle)
        context.send_to_maintenance()
        assert vehicle.status == "in_maintenance"
        assert not context.state.can_be_assigned
        context.decommission()
        assert vehicle.status == "decommissioned"

    @pytest.mark.parametrize("status, action", [
        ("in_use", "send_to_maintenance"),
        ("in_use", "decommission"),
        ("available", "finish_trip"),
        ("decommissioned", "start_trip"),
        ("in_maintenance", "start_trip"),
    ])
    def test_forbidden_transitions(self, ctx, status, action):
        vehicle = make_vehicle(status=status)
        with pytest.raises(InvalidTransition):
            getattr(VehicleContext(vehicle), action)()
        assert vehicle.status == status


# --- Factory Method ---
class TestVehicleFactory:
    def test_car_gets_category_b(self, ctx):
        car = get_vehicle_factory("car").create(
            {"make": "Skoda", "model": "Fabia", "year": 2022, "vin": VIN.lower(), "plate_number": "bc1"})
        assert (car.vehicle_type, car.required_license, car.seats) == ("car", "B", 5)
        assert car.vin == VIN and car.plate_number == "BC1"

    def test_truck_requires_payload(self, ctx):
        data = {"make": "MAN", "model": "TGL", "year": 2020, "vin": VIN, "plate_number": "X"}
        with pytest.raises(ValueError, match="вантажопідйомність"):
            get_vehicle_factory("truck").create(data)
        truck = get_vehicle_factory("truck").create({**data, "payload_kg": 5000})
        assert truck.required_license == "C"

    def test_bus_needs_nine_seats(self, ctx):
        data = {"make": "MB", "model": "Sprinter", "year": 2020, "vin": VIN, "plate_number": "X"}
        with pytest.raises(ValueError):
            get_vehicle_factory("bus").create({**data, "seats": 8})
        assert get_vehicle_factory("bus").create({**data, "seats": 19}).required_license == "D"

    def test_vin_length_validated(self, ctx):
        with pytest.raises(ValueError, match="VIN"):
            get_vehicle_factory("car").create(
                {"make": "a", "model": "b", "year": 2020, "vin": "123", "plate_number": "X"})

    def test_unknown_type(self):
        with pytest.raises(ValueError):
            get_vehicle_factory("rocket")


# --- Strategy ---
class TestMaintenanceStrategy:
    def test_mileage_overdue(self, ctx):
        vehicle = make_vehicle(mileage=16_000, last_service_mileage=0)
        forecast = MileageStrategy(interval_km=15_000).forecast(vehicle, TODAY)
        assert forecast.is_overdue and forecast.km_left == -1000

    def test_time_due_soon(self, ctx):
        vehicle = make_vehicle(last_service_date=TODAY - timedelta(days=360))
        forecast = TimeStrategy(interval_days=365, warn_days=14).forecast(vehicle, TODAY)
        assert forecast.is_due and not forecast.is_overdue and forecast.days_left == 5

    def test_combined_triggers_on_any_criterion(self, ctx):
        vehicle = make_vehicle(mileage=1_000, last_service_date=TODAY - timedelta(days=400))
        assert not MileageStrategy().forecast(vehicle, TODAY).is_due
        assert CombinedStrategy().forecast(vehicle, TODAY).is_overdue

    def test_strategies_are_interchangeable(self, ctx):
        vehicle = make_vehicle(mileage=20_000, last_service_mileage=0,
                               last_service_date=TODAY - timedelta(days=10))
        assert make_strategy("mileage").forecast(vehicle, TODAY).is_overdue
        assert not make_strategy("time").forecast(vehicle, TODAY).is_due
        assert isinstance(make_strategy("unknown"), CombinedStrategy)


# --- Chain of Responsibility ---
class Recorder(TripHandler):
    def __init__(self, name, log, fail=False):
        super().__init__()
        self.name, self.log, self.fail = name, log, fail

    def check(self, request):
        self.log.append(self.name)
        if self.fail:
            raise TripValidationError(self.name)


class TestTripValidationChain:
    def test_handlers_run_in_order_and_stop_on_failure(self, ctx):
        log = []
        chain = build_trip_validation_chain(Recorder("a", log), Recorder("b", log, fail=True),
                                            Recorder("c", log))
        with pytest.raises(TripValidationError, match="b"):
            chain.handle(TripRequest(make_vehicle(), make_driver(), TODAY))
        assert log == ["a", "b"]

    def test_license_category(self, ctx):
        request = TripRequest(make_vehicle(required_license="C"), make_driver(), TODAY)
        with pytest.raises(TripValidationError, match="категорія C"):
            LicenseCategoryHandler().handle(request)
        LicenseCategoryHandler().handle(
            TripRequest(make_vehicle(required_license="C"), make_driver(license_categories="B,C"), TODAY))

    def test_medical_check(self, ctx):
        driver = make_driver(medical_check_expiry=TODAY - timedelta(days=1))
        with pytest.raises(TripValidationError, match="Медогляд"):
            MedicalCheckHandler().handle(TripRequest(make_vehicle(), driver, TODAY))


# --- Observer + Singleton ---
class Spy(Observer):
    def __init__(self):
        self.events = []

    def update(self, event):
        self.events.append(event)


class TestObserver:
    def test_event_bus_is_singleton(self, ctx):
        assert EventBus() is EventBus()

    def test_subscriber_gets_only_its_event_types(self, ctx):
        bus, spy = EventBus(), Spy()
        bus.subscribe(spy, EventType.TRIP_STARTED)
        bus.publish(Event(EventType.TRIP_STARTED, "start"))
        bus.publish(Event(EventType.EXPENSE_ADDED, "expense"))
        bus.unsubscribe(spy)
        bus.publish(Event(EventType.TRIP_STARTED, "again"))
        assert [e.message for e in spy.events] == ["start"]

    def test_notification_observer_deduplicates(self, ctx):
        repo = NotificationRepository()
        observer = NotificationObserver(repo)
        event = Event(EventType.INSURANCE_EXPIRING, "Страховка", dedup_key="k1")
        observer.update(event)
        repo.commit()
        observer.update(event)
        repo.commit()
        assert repo.model.query.count() == 1


# --- Builder + Adapter ---
def sample_report():
    return (ReportBuilder().code("demo").title("Демо").period(TODAY, TODAY)
            .column("name", "Назва").column("sum", "Сума", "money")
            .row(name="Авто 1", sum=100.5).row(name="Авто 2", sum=20)
            .summary("Разом", 120.5).build())


class TestReportBuilderAndExport:
    def test_builder_requires_title_and_columns(self):
        with pytest.raises(ValueError):
            ReportBuilder().code("x").build()

    def test_built_report(self):
        report = sample_report()
        assert len(report.rows) == 2 and report.to_dict()["summary"] == [{"label": "Разом", "value": 120.5}]

    def test_csv_adapter(self):
        result = CsvExportAdapter().export(sample_report())
        text = result.content.decode("utf-8-sig")
        rows = list(csv.reader(io.StringIO(text), delimiter=";"))
        assert ["Назва", "Сума"] in rows and ["Авто 1", "100.5"] in rows
        assert result.filename.endswith(".csv")

    def test_json_adapter(self):
        result = JsonExportAdapter().export(sample_report())
        assert json.loads(result.content)["rows"][1]["name"] == "Авто 2"

    def test_unknown_format(self):
        with pytest.raises(ValueError):
            get_exporter("xml")
