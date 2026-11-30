from datetime import date

from sqlalchemy.exc import IntegrityError

from app.models import Vehicle
from app.patterns.observer import Event, EventBus, EventType
from app.patterns.vehicle_factory import get_vehicle_factory
from app.patterns.vehicle_state import STATUS_LABELS, InvalidTransition, VehicleContext
from app.repositories import VehicleRepository
from app.services import NotFoundError, ServiceError
from app.services.utils import parse_int

EDITABLE_FIELDS = ("make", "model", "plate_number", "fuel_type", "technical_condition",
                   "seats", "payload_kg")


class VehicleService:
    def __init__(self, repository: VehicleRepository | None = None, bus: EventBus | None = None):
        self.repo = repository or VehicleRepository()
        self.bus = bus or EventBus()

    def list(self, **filters) -> list[Vehicle]:
        return self.repo.search(**filters)

    def get(self, vehicle_id: int) -> Vehicle:
        vehicle = self.repo.get(vehicle_id)
        if vehicle is None:
            raise NotFoundError(f"Автомобіль #{vehicle_id} не знайдено")
        return vehicle

    def create(self, data: dict) -> Vehicle:
        """Створення через Factory Method відповідно до типу транспорту."""
        try:
            factory = get_vehicle_factory(data.get("vehicle_type") or "car")
            vehicle = factory.create(data)
        except ValueError as exc:
            raise ServiceError(str(exc)) from exc
        self.repo.add(vehicle)
        self._commit_unique()
        self.bus.publish(Event(EventType.VEHICLE_CREATED,
                               f"Додано автомобіль {vehicle.title}",
                               entity_type="vehicle", entity_id=vehicle.id))
        return vehicle

    def update(self, vehicle_id: int, data: dict) -> Vehicle:
        vehicle = self.get(vehicle_id)
        for field in EDITABLE_FIELDS:
            if field in data:
                value = data[field]
                if field in ("seats", "payload_kg"):
                    value = parse_int(value, field, minimum=0)
                elif isinstance(value, str):
                    value = value.strip()
                    if field == "plate_number":
                        value = value.upper()
                setattr(vehicle, field, value)
        if "mileage" in data:
            mileage = parse_int(data["mileage"], "Пробіг", minimum=0)
            if mileage < vehicle.mileage:
                raise ServiceError("Пробіг не може зменшуватися")
            vehicle.mileage = mileage
        self._commit_unique()
        return vehicle

    def delete(self, vehicle_id: int) -> None:
        vehicle = self.get(vehicle_id)
        if vehicle.trips.count() or vehicle.expenses.count():
            raise ServiceError("Автомобіль має історію поїздок або витрат — його можна лише списати")
        self.repo.delete(vehicle)
        self.repo.commit()

    # --- зміна стану через патерн State ---
    def _apply(self, vehicle: Vehicle, action: str) -> Vehicle:
        ctx = VehicleContext(vehicle)
        old = vehicle.status
        try:
            getattr(ctx, action)()
        except InvalidTransition as exc:
            raise ServiceError(str(exc)) from exc
        self.bus.publish(Event(
            EventType.VEHICLE_STATUS_CHANGED,
            f"{vehicle.title}: {STATUS_LABELS[old]} → {STATUS_LABELS[vehicle.status]}",
            entity_type="vehicle", entity_id=vehicle.id,
        ))
        return vehicle

    def decommission(self, vehicle_id: int) -> Vehicle:
        vehicle = self._apply(self.get(vehicle_id), "decommission")
        self.repo.commit()
        return vehicle

    def start_trip(self, vehicle: Vehicle) -> None:
        self._apply(vehicle, "start_trip")

    def finish_trip(self, vehicle: Vehicle, end_mileage: int) -> None:
        if end_mileage < vehicle.mileage:
            raise ServiceError(f"Кінцевий пробіг менший за поточний ({vehicle.mileage} км)")
        vehicle.mileage = end_mileage
        self._apply(vehicle, "finish_trip")

    def send_to_maintenance(self, vehicle: Vehicle) -> None:
        self._apply(vehicle, "send_to_maintenance")

    def finish_maintenance(self, vehicle: Vehicle, on: date, mileage: int | None) -> None:
        vehicle.last_service_date = on
        vehicle.last_service_mileage = mileage if mileage is not None else vehicle.mileage
        if mileage is not None and mileage > vehicle.mileage:
            vehicle.mileage = mileage
        self._apply(vehicle, "finish_maintenance")

    def _commit_unique(self):
        try:
            self.repo.commit()
        except IntegrityError:
            self.repo.rollback()
            raise ServiceError("Автомобіль з таким VIN або номером уже існує") from None
