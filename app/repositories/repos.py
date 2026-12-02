from datetime import date, datetime

from sqlalchemy import func

from app.extensions import db
from app.models import (
    Driver, Expense, InsurancePolicy, MaintenanceRecord, MaintenanceStatus,
    Notification, Setting, Trip, TripStatus, User, Vehicle, VehicleStatus,
)
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    model = User

    def by_username(self, username: str) -> User | None:
        return User.query.filter_by(username=username).first()


class VehicleRepository(BaseRepository[Vehicle]):
    model = Vehicle

    def search(self, status=None, vehicle_type=None, q=None) -> list[Vehicle]:
        query = Vehicle.query
        if status:
            query = query.filter(Vehicle.status == status)
        if vehicle_type:
            query = query.filter(Vehicle.vehicle_type == vehicle_type)
        if q:
            like = f"%{q}%"
            query = query.filter(
                Vehicle.make.ilike(like) | Vehicle.model.ilike(like)
                | Vehicle.plate_number.ilike(like) | Vehicle.vin.ilike(like)
            )
        return query.order_by(Vehicle.make, Vehicle.model).all()

    def active(self) -> list[Vehicle]:
        return Vehicle.query.filter(Vehicle.status != VehicleStatus.DECOMMISSIONED.value).all()


class DriverRepository(BaseRepository[Driver]):
    model = Driver

    def search(self, q=None, active_only=False) -> list[Driver]:
        query = Driver.query
        if active_only:
            query = query.filter(Driver.is_active.is_(True))
        if q:
            query = query.filter(Driver.full_name.ilike(f"%{q}%"))
        return query.order_by(Driver.full_name).all()


class TripRepository(BaseRepository[Trip]):
    model = Trip

    def search(self, vehicle_id=None, driver_id=None, status=None,
               date_from: date | None = None, date_to: date | None = None) -> list[Trip]:
        query = Trip.query
        if vehicle_id:
            query = query.filter(Trip.vehicle_id == vehicle_id)
        if driver_id:
            query = query.filter(Trip.driver_id == driver_id)
        if status:
            query = query.filter(Trip.status == status)
        if date_from:
            query = query.filter(Trip.departure_at >= datetime.combine(date_from, datetime.min.time()))
        if date_to:
            query = query.filter(Trip.departure_at <= datetime.combine(date_to, datetime.max.time()))
        return query.order_by(Trip.departure_at.desc()).all()

    def driver_has_active_trip(self, driver_id: int, exclude_id: int | None = None) -> bool:
        query = Trip.query.filter(Trip.driver_id == driver_id,
                                  Trip.status == TripStatus.IN_PROGRESS.value)
        if exclude_id:
            query = query.filter(Trip.id != exclude_id)
        return db.session.query(query.exists()).scalar()


class MaintenanceRepository(BaseRepository[MaintenanceRecord]):
    model = MaintenanceRecord

    def search(self, vehicle_id=None, status=None) -> list[MaintenanceRecord]:
        query = MaintenanceRecord.query
        if vehicle_id:
            query = query.filter(MaintenanceRecord.vehicle_id == vehicle_id)
        if status:
            query = query.filter(MaintenanceRecord.status == status)
        return query.order_by(MaintenanceRecord.planned_date.desc()).all()

    def planned_for(self, vehicle_id: int) -> MaintenanceRecord | None:
        return MaintenanceRecord.query.filter(
            MaintenanceRecord.vehicle_id == vehicle_id,
            MaintenanceRecord.status != MaintenanceStatus.COMPLETED.value,
        ).first()


class ExpenseRepository(BaseRepository[Expense]):
    model = Expense

    def search(self, vehicle_id=None, category=None,
               date_from: date | None = None, date_to: date | None = None) -> list[Expense]:
        query = Expense.query
        if vehicle_id:
            query = query.filter(Expense.vehicle_id == vehicle_id)
        if category:
            query = query.filter(Expense.category == category)
        if date_from:
            query = query.filter(Expense.date >= date_from)
        if date_to:
            query = query.filter(Expense.date <= date_to)
        return query.order_by(Expense.date.desc()).all()

    def totals_by_category(self, date_from=None, date_to=None) -> dict[str, float]:
        query = db.session.query(Expense.category, func.sum(Expense.amount))
        if date_from:
            query = query.filter(Expense.date >= date_from)
        if date_to:
            query = query.filter(Expense.date <= date_to)
        return {cat: float(total or 0) for cat, total in query.group_by(Expense.category)}


class InsuranceRepository(BaseRepository[InsurancePolicy]):
    model = InsurancePolicy


class NotificationRepository(BaseRepository[Notification]):
    model = Notification

    @staticmethod
    def _scoped(query, driver_id=None):
        """driver_id обмежує вибірку сповіщеннями про конкретного водія."""
        if driver_id is not None:
            query = query.filter(Notification.entity_type == "driver",
                                 Notification.entity_id == driver_id)
        return query

    def recent(self, unread_only=False, limit=50, driver_id=None) -> list[Notification]:
        query = self._scoped(Notification.query, driver_id)
        if unread_only:
            query = query.filter(Notification.is_read.is_(False))
        return query.order_by(Notification.created_at.desc()).limit(limit).all()

    def unread_count(self, driver_id=None) -> int:
        return self._scoped(Notification.query, driver_id).filter(
            Notification.is_read.is_(False)).count()

    def exists_key(self, key: str) -> bool:
        return Notification.query.filter_by(dedup_key=key).first() is not None


class SettingRepository(BaseRepository[Setting]):
    model = Setting

    def get_value(self, key: str, default=None):
        setting = db.session.get(Setting, key)
        return setting.value if setting else default

    def set_value(self, key: str, value, description: str | None = None) -> Setting:
        setting = db.session.get(Setting, key)
        if setting is None:
            setting = Setting(key=key, value=str(value), description=description)
            db.session.add(setting)
        else:
            setting.value = str(value)
            if description:
                setting.description = description
        return setting
