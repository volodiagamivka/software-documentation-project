"""GoF Strategy: алгоритми планування технічного обслуговування.

Підприємство може планувати ТО за пробігом, за часом або за тим критерієм,
що настане раніше. Алгоритм обирається адміністратором у налаштуваннях і
підставляється в MaintenanceService без зміни його коду.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date, timedelta

from app.models.vehicle import Vehicle


@dataclass(frozen=True)
class ServiceForecast:
    """Результат розрахунку: коли наступне ТО і чи воно вже потрібне."""
    due_date: date | None
    due_mileage: int | None
    km_left: int | None
    days_left: int | None
    is_due: bool          # потрібно вже (прострочено або в межах порогу)
    is_overdue: bool      # уже прострочено
    reason: str


class MaintenanceStrategy(ABC):
    code: str
    label: str

    def __init__(self, interval_km: int = 15000, interval_days: int = 365,
                 warn_km: int = 1000, warn_days: int = 14):
        self.interval_km = interval_km
        self.interval_days = interval_days
        self.warn_km = warn_km
        self.warn_days = warn_days

    def _base_date(self, vehicle: Vehicle) -> date:
        if vehicle.last_service_date:
            return vehicle.last_service_date
        created = vehicle.created_at.date() if vehicle.created_at else date.today()
        return created

    def _by_mileage(self, vehicle: Vehicle):
        due_mileage = (vehicle.last_service_mileage or 0) + self.interval_km
        km_left = due_mileage - (vehicle.mileage or 0)
        return due_mileage, km_left

    def _by_time(self, vehicle: Vehicle, today: date):
        due_date = self._base_date(vehicle) + timedelta(days=self.interval_days)
        return due_date, (due_date - today).days

    @abstractmethod
    def forecast(self, vehicle: Vehicle, today: date | None = None) -> ServiceForecast:
        ...


class MileageStrategy(MaintenanceStrategy):
    code = "mileage"
    label = "За пробігом"

    def forecast(self, vehicle, today=None):
        due_mileage, km_left = self._by_mileage(vehicle)
        return ServiceForecast(
            due_date=None, due_mileage=due_mileage, km_left=km_left, days_left=None,
            is_due=km_left <= self.warn_km, is_overdue=km_left < 0,
            reason=f"залишилось {km_left} км" if km_left >= 0 else f"перепробіг {-km_left} км",
        )


class TimeStrategy(MaintenanceStrategy):
    code = "time"
    label = "За часом"

    def forecast(self, vehicle, today=None):
        today = today or date.today()
        due_date, days_left = self._by_time(vehicle, today)
        return ServiceForecast(
            due_date=due_date, due_mileage=None, km_left=None, days_left=days_left,
            is_due=days_left <= self.warn_days, is_overdue=days_left < 0,
            reason=f"залишилось {days_left} дн." if days_left >= 0 else f"прострочено на {-days_left} дн.",
        )


class CombinedStrategy(MaintenanceStrategy):
    """ТО потрібне, як тільки спрацює будь-який з критеріїв."""
    code = "combined"
    label = "Пробіг або час (що раніше)"

    def forecast(self, vehicle, today=None):
        by_km = MileageStrategy(self.interval_km, self.interval_days,
                                self.warn_km, self.warn_days).forecast(vehicle, today)
        by_time = TimeStrategy(self.interval_km, self.interval_days,
                               self.warn_km, self.warn_days).forecast(vehicle, today)
        reasons = [f.reason for f in (by_km, by_time) if f.is_due] or [by_km.reason, by_time.reason]
        return ServiceForecast(
            due_date=by_time.due_date, due_mileage=by_km.due_mileage,
            km_left=by_km.km_left, days_left=by_time.days_left,
            is_due=by_km.is_due or by_time.is_due,
            is_overdue=by_km.is_overdue or by_time.is_overdue,
            reason="; ".join(reasons),
        )


STRATEGIES: dict[str, type[MaintenanceStrategy]] = {
    cls.code: cls for cls in (MileageStrategy, TimeStrategy, CombinedStrategy)
}


def make_strategy(code: str, **params) -> MaintenanceStrategy:
    return STRATEGIES.get(code, CombinedStrategy)(**params)
