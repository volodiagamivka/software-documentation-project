from datetime import date

from sqlalchemy.exc import IntegrityError

from app.models import Expense, ExpenseCategory, InsurancePolicy
from app.patterns.observer import Event, EventBus, EventType
from app.repositories import ExpenseRepository, InsuranceRepository
from app.services import NotFoundError, ServiceError
from app.services.maintenance_service import to_money
from app.services.utils import parse_date
from app.services.vehicle_service import VehicleService

CATEGORY_LABELS = {
    ExpenseCategory.FUEL.value: "Пальне",
    ExpenseCategory.REPAIR.value: "Ремонт / ТО",
    ExpenseCategory.INSURANCE.value: "Страхування",
    ExpenseCategory.OTHER.value: "Інше",
}


class ExpenseService:
    def __init__(self, repository: ExpenseRepository | None = None,
                 insurance: InsuranceRepository | None = None,
                 vehicles: VehicleService | None = None,
                 bus: EventBus | None = None):
        self.repo = repository or ExpenseRepository()
        self.insurance = insurance or InsuranceRepository()
        self.vehicles = vehicles or VehicleService()
        self.bus = bus or EventBus()

    def list(self, **filters) -> list[Expense]:
        return self.repo.search(**filters)

    def add(self, data: dict) -> Expense:
        vehicle = self.vehicles.get(int(data["vehicle_id"]))
        category = data.get("category")
        if category not in CATEGORY_LABELS:
            raise ServiceError("Оберіть категорію витрати")
        amount = to_money(data.get("amount"))
        if amount <= 0:
            raise ServiceError("Сума має бути більшою за нуль")
        try:
            on = parse_date(data.get("date")) or date.today()
        except ValueError as exc:
            raise ServiceError(str(exc)) from exc
        liters = None
        if category == ExpenseCategory.FUEL.value and data.get("liters"):
            try:
                liters = float(data["liters"])
            except ValueError:
                raise ServiceError("Кількість літрів має бути числом") from None
        expense = Expense(vehicle=vehicle, category=category, amount=amount, date=on,
                          description=(data.get("description") or "").strip() or None,
                          liters=liters)
        self.repo.add(expense)
        self.bus.publish(Event(EventType.EXPENSE_ADDED,
                               f"Витрата {CATEGORY_LABELS[category]} {amount} грн — {vehicle.title}",
                               entity_type="vehicle", entity_id=vehicle.id))
        self.repo.commit()
        return expense

    def delete(self, expense_id: int) -> None:
        expense = self.repo.get(expense_id)
        if expense is None:
            raise NotFoundError(f"Витрату #{expense_id} не знайдено")
        self.repo.delete(expense)
        self.repo.commit()

    # --- страхування ---
    def add_policy(self, data: dict) -> InsurancePolicy:
        vehicle = self.vehicles.get(int(data["vehicle_id"]))
        try:
            start, end = parse_date(data.get("start_date")), parse_date(data.get("end_date"))
        except ValueError as exc:
            raise ServiceError(str(exc)) from exc
        if not (data.get("company") and data.get("policy_number") and start and end):
            raise ServiceError("Заповніть компанію, номер полісу та строк дії")
        if end <= start:
            raise ServiceError("Дата закінчення має бути пізніше дати початку")
        cost = to_money(data.get("cost"), "Вартість")
        policy = InsurancePolicy(vehicle=vehicle, company=data["company"].strip(),
                                 policy_number=data["policy_number"].strip(),
                                 start_date=start, end_date=end, cost=cost)
        self.insurance.add(policy)
        if cost > 0:
            self.repo.add(Expense(vehicle=vehicle, category=ExpenseCategory.INSURANCE.value,
                                  amount=cost, date=start,
                                  description=f"Поліс {policy.policy_number} ({policy.company})"))
        try:
            self.repo.commit()
        except IntegrityError:
            self.repo.rollback()
            raise ServiceError("Поліс з таким номером уже існує") from None
        return policy

    def policies(self, vehicle_id: int | None = None) -> list[InsurancePolicy]:
        query = InsurancePolicy.query
        if vehicle_id:
            query = query.filter_by(vehicle_id=vehicle_id)
        return query.order_by(InsurancePolicy.end_date.desc()).all()
