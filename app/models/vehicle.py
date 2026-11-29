from enum import Enum

from app.extensions import db
from app.models.base import TimestampMixin, iso


class VehicleType(str, Enum):
    CAR = "car"
    VAN = "van"
    TRUCK = "truck"
    BUS = "bus"


class VehicleStatus(str, Enum):
    AVAILABLE = "available"
    IN_USE = "in_use"
    IN_MAINTENANCE = "in_maintenance"
    DECOMMISSIONED = "decommissioned"


class Vehicle(TimestampMixin, db.Model):
    __tablename__ = "vehicles"

    id = db.Column(db.Integer, primary_key=True)
    vehicle_type = db.Column(db.String(16), nullable=False, default=VehicleType.CAR.value)
    make = db.Column(db.String(64), nullable=False)
    model = db.Column(db.String(64), nullable=False)
    year = db.Column(db.Integer, nullable=False)
    vin = db.Column(db.String(17), unique=True, nullable=False)
    plate_number = db.Column(db.String(16), unique=True, nullable=False)
    fuel_type = db.Column(db.String(16), nullable=False, default="petrol")
    mileage = db.Column(db.Integer, nullable=False, default=0)
    # Специфічні для типу характеристики (заповнюються фабрикою)
    seats = db.Column(db.Integer, nullable=True)
    payload_kg = db.Column(db.Integer, nullable=True)
    required_license = db.Column(db.String(4), nullable=False, default="B")

    status = db.Column(db.String(16), nullable=False, default=VehicleStatus.AVAILABLE.value)
    technical_condition = db.Column(db.String(255), nullable=True, default="Справний")
    last_service_date = db.Column(db.Date, nullable=True)
    last_service_mileage = db.Column(db.Integer, nullable=False, default=0)

    trips = db.relationship("Trip", back_populates="vehicle", lazy="dynamic")
    maintenance_records = db.relationship("MaintenanceRecord", back_populates="vehicle",
                                          lazy="dynamic")
    expenses = db.relationship("Expense", back_populates="vehicle", lazy="dynamic")
    insurance_policies = db.relationship("InsurancePolicy", back_populates="vehicle",
                                         lazy="dynamic", order_by="InsurancePolicy.end_date.desc()")

    @property
    def title(self) -> str:
        return f"{self.make} {self.model} ({self.plate_number})"

    @property
    def current_insurance(self):
        return self.insurance_policies.first()

    @property
    def insurance_expiry(self):
        policy = self.current_insurance
        return policy.end_date if policy else None

    def to_dict(self):
        return {
            "id": self.id,
            "vehicle_type": self.vehicle_type,
            "make": self.make,
            "model": self.model,
            "year": self.year,
            "vin": self.vin,
            "plate_number": self.plate_number,
            "fuel_type": self.fuel_type,
            "mileage": self.mileage,
            "seats": self.seats,
            "payload_kg": self.payload_kg,
            "required_license": self.required_license,
            "status": self.status,
            "technical_condition": self.technical_condition,
            "last_service_date": iso(self.last_service_date),
            "last_service_mileage": self.last_service_mileage,
            "insurance_expiry": iso(self.insurance_expiry),
        }
