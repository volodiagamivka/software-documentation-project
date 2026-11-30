"""GoF Observer: шина подій системи.

EventBus (Subject, реалізований як Singleton) розсилає доменні події всім
підписаним спостерігачам. Сервіси лише публікують подію — вони не знають,
хто і як на неї реагує (низька зв'язність, GRASP: Low Coupling).

Спостерігачі:
  * NotificationObserver — зберігає сповіщення в БД (показуються в UI);
  * LogObserver          — пише подію в журнал застосунку.
"""
from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

from app.patterns.singleton import SingletonMeta

logger = logging.getLogger("fleet.events")


class EventType(str, Enum):
    VEHICLE_CREATED = "vehicle_created"
    VEHICLE_STATUS_CHANGED = "vehicle_status_changed"
    TRIP_STARTED = "trip_started"
    TRIP_COMPLETED = "trip_completed"
    MAINTENANCE_DUE = "maintenance_due"
    MAINTENANCE_COMPLETED = "maintenance_completed"
    INSURANCE_EXPIRING = "insurance_expiring"
    LICENSE_EXPIRING = "license_expiring"
    MEDICAL_EXPIRING = "medical_expiring"
    EXPENSE_ADDED = "expense_added"


@dataclass
class Event:
    type: EventType
    message: str
    level: str = "info"             # info | warning | danger
    entity_type: str | None = None
    entity_id: int | None = None
    dedup_key: str | None = None    # однакові нагадування не дублюються
    payload: dict = field(default_factory=dict)
    occurred_at: datetime = field(default_factory=datetime.now)


class Observer(ABC):
    @abstractmethod
    def update(self, event: Event) -> None:
        ...


class EventBus(metaclass=SingletonMeta):
    def __init__(self):
        self._observers: dict[EventType | None, list[Observer]] = {}

    def subscribe(self, observer: Observer, *event_types: EventType) -> None:
        """Без типів подій — підписка на всі події."""
        for event_type in event_types or (None,):
            bucket = self._observers.setdefault(event_type, [])
            if observer not in bucket:
                bucket.append(observer)

    def unsubscribe(self, observer: Observer) -> None:
        for bucket in self._observers.values():
            if observer in bucket:
                bucket.remove(observer)

    def clear(self) -> None:
        self._observers.clear()

    def publish(self, event: Event) -> None:
        for observer in self._observers.get(None, []) + self._observers.get(event.type, []):
            observer.update(event)


class LogObserver(Observer):
    def update(self, event: Event) -> None:
        logger.info("[%s] %s", event.type.value, event.message)


class NotificationObserver(Observer):
    """Перетворює події на сповіщення для користувачів системи."""

    def __init__(self, repository):
        self.repository = repository

    def update(self, event: Event) -> None:
        from app.models import Notification

        if event.dedup_key and self.repository.exists_key(event.dedup_key):
            return
        self.repository.add(Notification(
            kind=event.type.value,
            level=event.level,
            message=event.message,
            entity_type=event.entity_type,
            entity_id=event.entity_id,
            dedup_key=event.dedup_key,
        ))


# Події, які варто показувати користувачу як сповіщення
NOTIFIABLE_EVENTS = (
    EventType.TRIP_STARTED,
    EventType.TRIP_COMPLETED,
    EventType.MAINTENANCE_DUE,
    EventType.MAINTENANCE_COMPLETED,
    EventType.INSURANCE_EXPIRING,
    EventType.LICENSE_EXPIRING,
    EventType.MEDICAL_EXPIRING,
    EventType.VEHICLE_STATUS_CHANGED,
)
