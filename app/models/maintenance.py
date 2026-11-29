from enum import Enum

from app.extensions import db
from app.models.base import TimestampMixin, iso


class MaintenanceStatus(str, Enum):
    PLANNED = "planned"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class MaintenanceRecord(TimestampMixin, db.Model):
    __tablename__ = "maintenance_records"

    id = db.Column(db.Integer, primary_key=True)
    vehicle_id = db.Column(db.Integer, db.ForeignKey("vehicles.id"), nullable=False)
    service_type = db.Column(db.String(64), nullable=False, default="Планове ТО")
    description = db.Column(db.String(255), nullable=True)
    planned_date = db.Column(db.Date, nullable=False)
    completed_date = db.Column(db.Date, nullable=True)
    mileage = db.Column(db.Integer, nullable=True)
    cost = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    status = db.Column(db.String(16), nullable=False, default=MaintenanceStatus.PLANNED.value)

    vehicle = db.relationship("Vehicle", back_populates="maintenance_records")

    def to_dict(self):
        return {
            "id": self.id,
            "vehicle_id": self.vehicle_id,
            "vehicle": self.vehicle.title if self.vehicle else None,
            "service_type": self.service_type,
            "description": self.description,
            "planned_date": iso(self.planned_date),
            "completed_date": iso(self.completed_date),
            "mileage": self.mileage,
            "cost": float(self.cost or 0),
            "status": self.status,
        }
