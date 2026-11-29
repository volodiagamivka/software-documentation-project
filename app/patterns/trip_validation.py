"""GoF Chain of Responsibility: перевірка допуску до поїздки.

Перед видачею автомобіля водію потрібно пройти низку перевірок. Кожна
перевірка — окремий обробник; він або відхиляє запит (TripValidationError),
або передає його далі по ланцюжку. Ланцюжок збирається в сервісі, тож
перевірки легко додавати, прибирати чи міняти місцями (SOLID: SRP, OCP).
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date

from app.models import Driver, Vehicle
from app.patterns.maintenance_strategy import MaintenanceStrategy
from app.patterns.vehicle_state import VehicleContext


class TripValidationError(Exception):
    pass


@dataclass
class TripRequest:
    vehicle: Vehicle
    driver: Driver
    trip_date: date
    trip_id: int | None = None


class TripHandler(ABC):
    def __init__(self):
        self._next: TripHandler | None = None

    def set_next(self, handler: "TripHandler") -> "TripHandler":
        self._next = handler
        return handler

    def handle(self, request: TripRequest) -> None:
        self.check(request)
        if self._next:
            self._next.handle(request)

    @abstractmethod
    def check(self, request: TripRequest) -> None:
        ...


class VehicleAvailableHandler(TripHandler):
    def check(self, request):
        state = VehicleContext(request.vehicle).state
        if not state.can_be_assigned:
            raise TripValidationError(
                f"Автомобіль {request.vehicle.title} недоступний (стан: {state.label})."
            )


class DriverActiveHandler(TripHandler):
    def check(self, request):
        if not request.driver.is_active:
            raise TripValidationError(f"Водій {request.driver.full_name} неактивний.")


class LicenseValidHandler(TripHandler):
    def check(self, request):
        if not request.driver.license_valid(request.trip_date):
            raise TripValidationError(
                f"Посвідчення водія {request.driver.full_name} прострочене."
            )


class LicenseCategoryHandler(TripHandler):
    def check(self, request):
        needed = request.vehicle.required_license
        if needed not in request.driver.categories:
            raise TripValidationError(
                f"Для {request.vehicle.title} потрібна категорія {needed}, "
                f"у водія: {request.driver.license_categories}."
            )


class MedicalCheckHandler(TripHandler):
    def check(self, request):
        if not request.driver.medical_valid(request.trip_date):
            raise TripValidationError(
                f"Медогляд водія {request.driver.full_name} прострочений."
            )


class InsuranceValidHandler(TripHandler):
    def check(self, request):
        expiry = request.vehicle.insurance_expiry
        if expiry is None or expiry < request.trip_date:
            raise TripValidationError(
                f"Немає чинного страхового полісу для {request.vehicle.title}."
            )


class MaintenanceNotOverdueHandler(TripHandler):
    def __init__(self, strategy: MaintenanceStrategy):
        super().__init__()
        self.strategy = strategy

    def check(self, request):
        forecast = self.strategy.forecast(request.vehicle, request.trip_date)
        if forecast.is_overdue:
            raise TripValidationError(
                f"ТО для {request.vehicle.title} прострочене ({forecast.reason})."
            )


class DriverNotBusyHandler(TripHandler):
    def __init__(self, is_busy):
        super().__init__()
        self._is_busy = is_busy  # callable(driver_id, exclude_trip_id) -> bool

    def check(self, request):
        if self._is_busy(request.driver.id, request.trip_id):
            raise TripValidationError(
                f"Водій {request.driver.full_name} вже перебуває в рейсі."
            )


def build_trip_validation_chain(*handlers: TripHandler) -> TripHandler:
    """Зв'язує обробники в ланцюжок і повертає його голову."""
    head = handlers[0]
    current = head
    for handler in handlers[1:]:
        current = current.set_next(handler)
    return head
