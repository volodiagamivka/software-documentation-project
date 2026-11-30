"""Налаштування системи, що зберігаються в БД і редагуються в адмін-панелі."""
from dataclasses import dataclass

from flask import current_app

from app.patterns.maintenance_strategy import STRATEGIES, MaintenanceStrategy, make_strategy
from app.repositories import SettingRepository


@dataclass(frozen=True)
class SettingDef:
    key: str
    description: str
    cast: type
    config_key: str | None = None
    default: object = None


SETTINGS = {
    s.key: s for s in (
        SettingDef("notify_days_before", "За скільки днів попереджати про закінчення терміну",
                   int, "NOTIFY_DAYS_BEFORE", 14),
        SettingDef("service_interval_km", "Інтервал ТО за пробігом, км",
                   int, "SERVICE_INTERVAL_KM", 15000),
        SettingDef("service_interval_days", "Інтервал ТО за часом, днів",
                   int, "SERVICE_INTERVAL_DAYS", 365),
        SettingDef("service_warn_km", "Попереджати про ТО за, км", int, None, 1000),
        SettingDef("maintenance_strategy",
                   "Стратегія планування ТО (" + ", ".join(STRATEGIES) + ")",
                   str, None, "combined"),
        SettingDef("company_name", "Назва підприємства", str, None, "ТОВ «Автопарк»"),
    )
}


class SettingsService:
    def __init__(self, repository: SettingRepository | None = None):
        self.repo = repository or SettingRepository()

    def _default(self, definition: SettingDef):
        if definition.config_key and definition.config_key in current_app.config:
            return current_app.config[definition.config_key]
        return definition.default

    def get(self, key: str):
        definition = SETTINGS[key]
        raw = self.repo.get_value(key)
        if raw is None:
            return self._default(definition)
        try:
            return definition.cast(raw)
        except (TypeError, ValueError):
            return self._default(definition)

    def all(self) -> list[dict]:
        return [{"key": d.key, "value": self.get(d.key), "description": d.description}
                for d in SETTINGS.values()]

    def update(self, values: dict) -> None:
        for key, value in values.items():
            if key not in SETTINGS:
                raise ValueError(f"Невідоме налаштування: {key}")
            definition = SETTINGS[key]
            try:
                definition.cast(value)
            except (TypeError, ValueError):
                raise ValueError(f"Некоректне значення для «{definition.description}»") from None
            if key == "maintenance_strategy" and value not in STRATEGIES:
                raise ValueError(f"Невідома стратегія ТО: {value}")
            self.repo.set_value(key, value, definition.description)
        self.repo.commit()

    def maintenance_strategy(self) -> MaintenanceStrategy:
        return make_strategy(
            self.get("maintenance_strategy"),
            interval_km=self.get("service_interval_km"),
            interval_days=self.get("service_interval_days"),
            warn_km=self.get("service_warn_km"),
            warn_days=self.get("notify_days_before"),
        )
