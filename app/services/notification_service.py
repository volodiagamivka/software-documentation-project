"""Перевірка термінів і генерація нагадувань.

Сервіс лише публікує події в EventBus; збереженням сповіщень займається
NotificationObserver. Ключ dedup_key гарантує, що одне й те саме
нагадування не буде створено повторно при кожній перевірці.
"""
from datetime import date

from app.models import Notification
from app.patterns.observer import Event, EventBus, EventType
from app.repositories import DriverRepository, NotificationRepository, VehicleRepository
from app.services.maintenance_service import MaintenanceService
from app.services.settings_service import SettingsService


class NotificationService:
    def __init__(self, repository: NotificationRepository | None = None,
                 settings: SettingsService | None = None,
                 maintenance: MaintenanceService | None = None,
                 bus: EventBus | None = None):
        self.repo = repository or NotificationRepository()
        self.settings = settings or SettingsService()
        self.maintenance = maintenance or MaintenanceService(settings=self.settings)
        self.bus = bus or EventBus()

    # --- читання ---
    def list(self, unread_only=False, limit=50, driver_id=None) -> list[Notification]:
        return self.repo.recent(unread_only=unread_only, limit=limit, driver_id=driver_id)

    def unread_count(self, driver_id=None) -> int:
        return self.repo.unread_count(driver_id)

    def mark_read(self, notification_id: int | None = None, driver_id=None) -> None:
        query = self.repo._scoped(Notification.query, driver_id).filter(
            Notification.is_read.is_(False))
        if notification_id:
            query = query.filter(Notification.id == notification_id)
        query.update({"is_read": True})
        self.repo.commit()

    # --- перевірка термінів ---
    def _expiry_event(self, event_type, what, title, expiry, today, entity_type, entity_id):
        days = (expiry - today).days
        if days < 0:
            message, level = f"{what} {title} прострочено ({expiry:%d.%m.%Y})", "danger"
        else:
            message, level = f"{what} {title} закінчується через {days} дн. ({expiry:%d.%m.%Y})", "warning"
        return Event(event_type, message, level=level, entity_type=entity_type, entity_id=entity_id,
                     dedup_key=f"{event_type.value}:{entity_type}:{entity_id}:{expiry}:{level}")

    def run_checks(self, today: date | None = None) -> int:
        """Повертає кількість нових сповіщень."""
        today = today or date.today()
        horizon = self.settings.get("notify_days_before")
        before = self.repo.model.query.count()
        events: list[Event] = []

        for vehicle in VehicleRepository().active():
            forecast = self.maintenance.forecast(vehicle, today)
            if forecast.is_due:
                level = "danger" if forecast.is_overdue else "warning"
                marker = forecast.due_date or forecast.due_mileage
                events.append(Event(
                    EventType.MAINTENANCE_DUE,
                    f"{vehicle.title}: потрібне ТО — {forecast.reason}",
                    level=level, entity_type="vehicle", entity_id=vehicle.id,
                    dedup_key=f"maintenance_due:{vehicle.id}:{vehicle.last_service_mileage}:{marker}:{level}",
                ))
            expiry = vehicle.insurance_expiry
            if expiry is None:
                events.append(Event(EventType.INSURANCE_EXPIRING,
                                    f"{vehicle.title}: немає страхового полісу", level="danger",
                                    entity_type="vehicle", entity_id=vehicle.id,
                                    dedup_key=f"insurance_missing:{vehicle.id}"))
            elif (expiry - today).days <= horizon:
                events.append(self._expiry_event(EventType.INSURANCE_EXPIRING, "Страховка",
                                                 vehicle.title, expiry, today, "vehicle", vehicle.id))

        for driver in DriverRepository().search(active_only=True):
            if (driver.license_expiry - today).days <= horizon:
                events.append(self._expiry_event(EventType.LICENSE_EXPIRING, "Посвідчення водія",
                                                 driver.full_name, driver.license_expiry, today,
                                                 "driver", driver.id))
            if (driver.medical_check_expiry - today).days <= horizon:
                events.append(self._expiry_event(EventType.MEDICAL_EXPIRING, "Медогляд водія",
                                                 driver.full_name, driver.medical_check_expiry, today,
                                                 "driver", driver.id))

        for event in events:
            self.bus.publish(event)
        self.repo.commit()
        return self.repo.model.query.count() - before
