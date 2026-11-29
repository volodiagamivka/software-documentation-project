"""GoF State: життєвий цикл автомобіля.

Кожен стан сам визначає, які переходи з нього дозволені. Сервіси не містять
розгалужень `if vehicle.status == ...` — вони просто викликають дію
(start_trip, send_to_maintenance...), а поточний стан або виконує перехід,
або кидає InvalidTransition.

    AVAILABLE ──start_trip──▶ IN_USE ──finish_trip──▶ AVAILABLE
        │  ▲                                         
        │  └──────finish_maintenance───────┐         
        └──send_to_maintenance──▶ IN_MAINTENANCE     
    AVAILABLE / IN_MAINTENANCE ──decommission──▶ DECOMMISSIONED
"""
from __future__ import annotations

from abc import ABC

from app.models.vehicle import Vehicle, VehicleStatus


class InvalidTransition(Exception):
    """Дія недоступна в поточному стані автомобіля."""


class VehicleState(ABC):
    status: VehicleStatus
    label: str

    def _deny(self, action: str):
        raise InvalidTransition(
            f"Неможливо виконати «{action}»: автомобіль у стані «{self.label}»."
        )

    def start_trip(self, ctx: "VehicleContext"):
        self._deny("почати поїздку")

    def finish_trip(self, ctx: "VehicleContext"):
        self._deny("завершити поїздку")

    def send_to_maintenance(self, ctx: "VehicleContext"):
        self._deny("відправити на ТО")

    def finish_maintenance(self, ctx: "VehicleContext"):
        self._deny("завершити ТО")

    def decommission(self, ctx: "VehicleContext"):
        self._deny("списати")

    @property
    def can_be_assigned(self) -> bool:
        return False


class AvailableState(VehicleState):
    status = VehicleStatus.AVAILABLE
    label = "Доступний"

    def start_trip(self, ctx):
        ctx.transition_to(InUseState())

    def send_to_maintenance(self, ctx):
        ctx.transition_to(InMaintenanceState())

    def decommission(self, ctx):
        ctx.transition_to(DecommissionedState())

    @property
    def can_be_assigned(self) -> bool:
        return True


class InUseState(VehicleState):
    status = VehicleStatus.IN_USE
    label = "У рейсі"

    def finish_trip(self, ctx):
        ctx.transition_to(AvailableState())


class InMaintenanceState(VehicleState):
    status = VehicleStatus.IN_MAINTENANCE
    label = "На ТО"

    def finish_maintenance(self, ctx):
        ctx.transition_to(AvailableState())

    def decommission(self, ctx):
        ctx.transition_to(DecommissionedState())


class DecommissionedState(VehicleState):
    status = VehicleStatus.DECOMMISSIONED
    label = "Списаний"


_STATES: dict[str, type[VehicleState]] = {
    cls.status.value: cls
    for cls in (AvailableState, InUseState, InMaintenanceState, DecommissionedState)
}

STATUS_LABELS = {status: cls.label for status, cls in _STATES.items()}


class VehicleContext:
    """Контекст патерну State: обгортка над моделлю Vehicle."""

    def __init__(self, vehicle: Vehicle):
        self.vehicle = vehicle
        self._state = _STATES[vehicle.status]()

    @property
    def state(self) -> VehicleState:
        return self._state

    def transition_to(self, state: VehicleState) -> None:
        self._state = state
        self.vehicle.status = state.status.value

    # Делегування дій поточному стану
    def start_trip(self):
        self._state.start_trip(self)

    def finish_trip(self):
        self._state.finish_trip(self)

    def send_to_maintenance(self):
        self._state.send_to_maintenance(self)

    def finish_maintenance(self):
        self._state.finish_maintenance(self)

    def decommission(self):
        self._state.decommission(self)
