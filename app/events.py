"""Підключення спостерігачів до шини подій під час старту застосунку."""
from app.patterns.observer import NOTIFIABLE_EVENTS, EventBus, LogObserver, NotificationObserver
from app.repositories import NotificationRepository


def init_event_bus() -> EventBus:
    bus = EventBus()
    bus.clear()
    bus.subscribe(LogObserver())
    bus.subscribe(NotificationObserver(NotificationRepository()), *NOTIFIABLE_EVENTS)
    return bus
