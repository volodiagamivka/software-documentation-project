from app.extensions import db
from app.models.base import TimestampMixin, iso


class InsurancePolicy(TimestampMixin, db.Model):
    __tablename__ = "insurance_policies"

    id = db.Column(db.Integer, primary_key=True)
    vehicle_id = db.Column(db.Integer, db.ForeignKey("vehicles.id"), nullable=False)
    company = db.Column(db.String(128), nullable=False)
    policy_number = db.Column(db.String(64), unique=True, nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    cost = db.Column(db.Numeric(12, 2), nullable=False, default=0)

    vehicle = db.relationship("Vehicle", back_populates="insurance_policies")

    def to_dict(self):
        return {
            "id": self.id,
            "vehicle_id": self.vehicle_id,
            "company": self.company,
            "policy_number": self.policy_number,
            "start_date": iso(self.start_date),
            "end_date": iso(self.end_date),
            "cost": float(self.cost or 0),
        }
