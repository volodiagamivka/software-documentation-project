"""ORM-моделі предметної області «Автопарк»."""
from app.models.user import User, Role
from app.models.vehicle import Vehicle, VehicleType, VehicleStatus
from app.models.driver import Driver
from app.models.trip import Trip, TripStatus
from app.models.maintenance import MaintenanceRecord, MaintenanceStatus
from app.models.expense import Expense, ExpenseCategory
from app.models.insurance import InsurancePolicy
from app.models.notification import Notification
from app.models.setting import Setting

__all__ = [
    "User", "Role",
    "Vehicle", "VehicleType", "VehicleStatus",
    "Driver",
    "Trip", "TripStatus",
    "MaintenanceRecord", "MaintenanceStatus",
    "Expense", "ExpenseCategory",
    "InsurancePolicy",
    "Notification",
    "Setting",
]
