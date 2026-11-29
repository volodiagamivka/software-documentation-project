from enum import Enum

from app.extensions import db
from app.models.base import TimestampMixin, iso


class ExpenseCategory(str, Enum):
    FUEL = "fuel"
    REPAIR = "repair"
    INSURANCE = "insurance"
    OTHER = "other"


class Expense(TimestampMixin, db.Model):
    __tablename__ = "expenses"

    id = db.Column(db.Integer, primary_key=True)
    vehicle_id = db.Column(db.Integer, db.ForeignKey("vehicles.id"), nullable=False)
    category = db.Column(db.String(16), nullable=False)
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    date = db.Column(db.Date, nullable=False)
    description = db.Column(db.String(255), nullable=True)
    liters = db.Column(db.Float, nullable=True)  # лише для пального

    vehicle = db.relationship("Vehicle", back_populates="expenses")

    def to_dict(self):
        return {
            "id": self.id,
            "vehicle_id": self.vehicle_id,
            "vehicle": self.vehicle.title if self.vehicle else None,
            "category": self.category,
            "amount": float(self.amount),
            "date": iso(self.date),
            "description": self.description,
            "liters": self.liters,
        }
