from datetime import date

from app.extensions import db
from app.models.base import TimestampMixin, iso


class Driver(TimestampMixin, db.Model):
    __tablename__ = "drivers"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(128), nullable=False)
    phone = db.Column(db.String(32), nullable=True)
    license_number = db.Column(db.String(32), unique=True, nullable=False)
    # Категорії через кому, напр. "B,C"
    license_categories = db.Column(db.String(32), nullable=False, default="B")
    license_expiry = db.Column(db.Date, nullable=False)
    experience_years = db.Column(db.Integer, nullable=False, default=0)
    medical_check_expiry = db.Column(db.Date, nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)

    trips = db.relationship("Trip", back_populates="driver", lazy="dynamic")
    user = db.relationship("User", back_populates="driver", uselist=False)

    @property
    def categories(self) -> set[str]:
        return {c.strip().upper() for c in self.license_categories.split(",") if c.strip()}

    def license_valid(self, on: date | None = None) -> bool:
        return self.license_expiry >= (on or date.today())

    def medical_valid(self, on: date | None = None) -> bool:
        return self.medical_check_expiry >= (on or date.today())

    def to_dict(self):
        return {
            "id": self.id,
            "full_name": self.full_name,
            "phone": self.phone,
            "license_number": self.license_number,
            "license_categories": self.license_categories,
            "license_expiry": iso(self.license_expiry),
            "experience_years": self.experience_years,
            "medical_check_expiry": iso(self.medical_check_expiry),
            "is_active": self.is_active,
        }
