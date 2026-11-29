from enum import Enum

from app.extensions import db
from app.models.base import TimestampMixin, iso


class TripStatus(str, Enum):
    PLANNED = "planned"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class Trip(TimestampMixin, db.Model):
    __tablename__ = "trips"

    id = db.Column(db.Integer, primary_key=True)
    vehicle_id = db.Column(db.Integer, db.ForeignKey("vehicles.id"), nullable=False)
    driver_id = db.Column(db.Integer, db.ForeignKey("drivers.id"), nullable=False)
    route = db.Column(db.String(255), nullable=False)
    purpose = db.Column(db.String(255), nullable=True)
    departure_at = db.Column(db.DateTime, nullable=False)
    return_at = db.Column(db.DateTime, nullable=True)
    start_mileage = db.Column(db.Integer, nullable=True)
    end_mileage = db.Column(db.Integer, nullable=True)
    status = db.Column(db.String(16), nullable=False, default=TripStatus.PLANNED.value)

    vehicle = db.relationship("Vehicle", back_populates="trips")
    driver = db.relationship("Driver", back_populates="trips")

    @property
    def distance(self) -> int:
        if self.start_mileage is None or self.end_mileage is None:
            return 0
        return max(self.end_mileage - self.start_mileage, 0)

    @property
    def duration_hours(self) -> float:
        if not self.return_at:
            return 0.0
        return round((self.return_at - self.departure_at).total_seconds() / 3600, 2)

    def to_dict(self):
        return {
            "id": self.id,
            "vehicle_id": self.vehicle_id,
            "vehicle": self.vehicle.title if self.vehicle else None,
            "driver_id": self.driver_id,
            "driver": self.driver.full_name if self.driver else None,
            "route": self.route,
            "purpose": self.purpose,
            "departure_at": iso(self.departure_at),
            "return_at": iso(self.return_at),
            "start_mileage": self.start_mileage,
            "end_mileage": self.end_mileage,
            "distance": self.distance,
            "status": self.status,
        }
