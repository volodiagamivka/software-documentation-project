from datetime import datetime

from app.models import Trip, TripStatus
from app.patterns.observer import Event, EventBus, EventType
from app.patterns.trip_validation import (
    DriverActiveHandler, DriverNotBusyHandler, InsuranceValidHandler, LicenseCategoryHandler,
    LicenseValidHandler, MaintenanceNotOverdueHandler, MedicalCheckHandler, TripRequest,
    TripValidationError, VehicleAvailableHandler, build_trip_validation_chain,
)
from app.repositories import TripRepository
from app.services import NotFoundError, ServiceError
from app.services.driver_service import DriverService
from app.services.settings_service import SettingsService
from app.services.utils import parse_datetime, parse_int
from app.services.vehicle_service import VehicleService


class TripService:
    def __init__(self, repository: TripRepository | None = None,
                 vehicles: VehicleService | None = None,
                 drivers: DriverService | None = None,
                 settings: SettingsService | None = None,
                 bus: EventBus | None = None):
        self.repo = repository or TripRepository()
        self.vehicles = vehicles or VehicleService()
        self.drivers = drivers or DriverService()
        self.settings = settings or SettingsService()
        self.bus = bus or EventBus()

    def list(self, **filters) -> list[Trip]:
        return self.repo.search(**filters)

    def get(self, trip_id: int) -> Trip:
        trip = self.repo.get(trip_id)
        if trip is None:
            raise NotFoundError(f"Поїздку #{trip_id} не знайдено")
        return trip

    def _validation_chain(self):
        """Chain of Responsibility: порядок перевірок допуску до поїздки."""
        return build_trip_validation_chain(
            VehicleAvailableHandler(),
            DriverActiveHandler(),
            LicenseValidHandler(),
            LicenseCategoryHandler(),
            MedicalCheckHandler(),
            InsuranceValidHandler(),
            MaintenanceNotOverdueHandler(self.settings.maintenance_strategy()),
            DriverNotBusyHandler(self.repo.driver_has_active_trip),
        )

    def check_admission(self, vehicle, driver, when: datetime, trip_id=None) -> None:
        try:
            self._validation_chain().handle(
                TripRequest(vehicle=vehicle, driver=driver, trip_date=when.date(), trip_id=trip_id)
            )
        except TripValidationError as exc:
            raise ServiceError(str(exc)) from exc

    def plan(self, data: dict) -> Trip:
        if not data.get("route"):
            raise ServiceError("Вкажіть маршрут")
        try:
            departure = parse_datetime(data.get("departure_at")) or datetime.now()
        except ValueError as exc:
            raise ServiceError(str(exc)) from exc
        vehicle = self.vehicles.get(int(data["vehicle_id"]))
        driver = self.drivers.get(int(data["driver_id"]))
        self.check_admission(vehicle, driver, departure)

        trip = Trip(vehicle=vehicle, driver=driver, route=data["route"].strip(),
                    purpose=(data.get("purpose") or "").strip() or None,
                    departure_at=departure, status=TripStatus.PLANNED.value)
        self.repo.add(trip)
        self.repo.commit()
        return trip

    def start(self, trip_id: int) -> Trip:
        trip = self.get(trip_id)
        if trip.status != TripStatus.PLANNED.value:
            raise ServiceError("Розпочати можна лише заплановану поїздку")
        now = datetime.now()
        self.check_admission(trip.vehicle, trip.driver, now, trip_id=trip.id)
        self.vehicles.start_trip(trip.vehicle)
        trip.status = TripStatus.IN_PROGRESS.value
        trip.departure_at = now
        trip.start_mileage = trip.vehicle.mileage
        self.bus.publish(Event(EventType.TRIP_STARTED,
                               f"{trip.driver.full_name} виїхав на {trip.vehicle.title}: {trip.route}",
                               entity_type="trip", entity_id=trip.id))
        self.repo.commit()
        return trip

    def complete(self, trip_id: int, end_mileage) -> Trip:
        trip = self.get(trip_id)
        if trip.status != TripStatus.IN_PROGRESS.value:
            raise ServiceError("Завершити можна лише поїздку, що триває")
        try:
            end_mileage = parse_int(end_mileage, "Кінцевий пробіг", minimum=0)
        except ValueError as exc:
            raise ServiceError(str(exc)) from exc
        if end_mileage is None:
            raise ServiceError("Вкажіть кінцевий пробіг")
        self.vehicles.finish_trip(trip.vehicle, end_mileage)
        trip.end_mileage = end_mileage
        trip.return_at = datetime.now()
        trip.status = TripStatus.COMPLETED.value
        self.bus.publish(Event(EventType.TRIP_COMPLETED,
                               f"Поїздку #{trip.id} завершено, пройдено {trip.distance} км",
                               entity_type="trip", entity_id=trip.id))
        self.repo.commit()
        return trip

    def cancel(self, trip_id: int) -> Trip:
        trip = self.get(trip_id)
        if trip.status != TripStatus.PLANNED.value:
            raise ServiceError("Скасувати можна лише заплановану поїздку")
        trip.status = TripStatus.CANCELLED.value
        self.repo.commit()
        return trip
