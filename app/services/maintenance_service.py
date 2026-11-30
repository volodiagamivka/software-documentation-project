from datetime import date
from decimal import Decimal, InvalidOperation

from app.models import Expense, ExpenseCategory, MaintenanceRecord, MaintenanceStatus, Vehicle
from app.patterns.maintenance_strategy import ServiceForecast
from app.patterns.observer import Event, EventBus, EventType
from app.repositories import ExpenseRepository, MaintenanceRepository
from app.services import NotFoundError, ServiceError
from app.services.settings_service import SettingsService
from app.services.utils import parse_date, parse_int
from app.services.vehicle_service import VehicleService


def to_money(value, field="Сума") -> Decimal:
    try:
        amount = Decimal(str(value or 0)).quantize(Decimal("0.01"))
    except InvalidOperation:
        raise ServiceError(f"Поле «{field}» має бути числом") from None
    if amount < 0:
        raise ServiceError(f"Поле «{field}» не може бути від'ємним")
    return amount


class MaintenanceService:
    def __init__(self, repository: MaintenanceRepository | None = None,
                 expenses: ExpenseRepository | None = None,
                 vehicles: VehicleService | None = None,
                 settings: SettingsService | None = None,
                 bus: EventBus | None = None):
        self.repo = repository or MaintenanceRepository()
        self.expenses = expenses or ExpenseRepository()
        self.vehicles = vehicles or VehicleService()
        self.settings = settings or SettingsService()
        self.bus = bus or EventBus()

    def list(self, **filters) -> list[MaintenanceRecord]:
        return self.repo.search(**filters)

    def get(self, record_id: int) -> MaintenanceRecord:
        record = self.repo.get(record_id)
        if record is None:
            raise NotFoundError(f"Запис ТО #{record_id} не знайдено")
        return record

    # --- прогноз (Strategy) ---
    def forecast(self, vehicle: Vehicle, today: date | None = None) -> ServiceForecast:
        return self.settings.maintenance_strategy().forecast(vehicle, today)

    def fleet_forecast(self, today: date | None = None) -> list[tuple[Vehicle, ServiceForecast]]:
        result = [(v, self.forecast(v, today)) for v in self.vehicles.repo.active()]
        return sorted(result, key=lambda item: (not item[1].is_overdue, not item[1].is_due,
                                                item[0].title))

    # --- життєвий цикл ТО ---
    def plan(self, data: dict) -> MaintenanceRecord:
        vehicle = self.vehicles.get(int(data["vehicle_id"]))
        try:
            planned = parse_date(data.get("planned_date")) or date.today()
        except ValueError as exc:
            raise ServiceError(str(exc)) from exc
        record = MaintenanceRecord(
            vehicle=vehicle,
            service_type=(data.get("service_type") or "Планове ТО").strip(),
            description=(data.get("description") or "").strip() or None,
            planned_date=planned,
            cost=to_money(data.get("cost"), "Вартість"),
            status=MaintenanceStatus.PLANNED.value,
        )
        self.repo.add(record)
        self.repo.commit()
        return record

    def start(self, record_id: int) -> MaintenanceRecord:
        record = self.get(record_id)
        if record.status != MaintenanceStatus.PLANNED.value:
            raise ServiceError("Розпочати можна лише заплановане ТО")
        self.vehicles.send_to_maintenance(record.vehicle)
        record.status = MaintenanceStatus.IN_PROGRESS.value
        self.repo.commit()
        return record

    def complete(self, record_id: int, data: dict) -> MaintenanceRecord:
        record = self.get(record_id)
        if record.status != MaintenanceStatus.IN_PROGRESS.value:
            raise ServiceError("Завершити можна лише ТО, що триває")
        try:
            done = parse_date(data.get("completed_date")) or date.today()
            mileage = parse_int(data.get("mileage"), "Пробіг", minimum=0)
        except ValueError as exc:
            raise ServiceError(str(exc)) from exc
        if "cost" in data:
            record.cost = to_money(data["cost"], "Вартість")

        vehicle = record.vehicle
        self.vehicles.finish_maintenance(vehicle, done, mileage)
        record.completed_date = done
        record.mileage = vehicle.last_service_mileage
        record.status = MaintenanceStatus.COMPLETED.value

        if record.cost and record.cost > 0:
            self.expenses.add(Expense(vehicle=vehicle, category=ExpenseCategory.REPAIR.value,
                                      amount=record.cost, date=done,
                                      description=f"{record.service_type} (ТО #{record.id})"))
        self.bus.publish(Event(EventType.MAINTENANCE_COMPLETED,
                               f"ТО для {vehicle.title} завершено",
                               entity_type="vehicle", entity_id=vehicle.id))
        self.repo.commit()
        return record
