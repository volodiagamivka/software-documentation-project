from app.extensions import db
from app.models.base import TimestampMixin, iso


class Notification(TimestampMixin, db.Model):
    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    kind = db.Column(db.String(32), nullable=False)        # maintenance_due, insurance_expiring...
    level = db.Column(db.String(16), nullable=False, default="info")  # info|warning|danger
    message = db.Column(db.String(255), nullable=False)
    entity_type = db.Column(db.String(32), nullable=True)
    entity_id = db.Column(db.Integer, nullable=True)
    # Ключ для уникнення дублікатів одного й того самого нагадування
    dedup_key = db.Column(db.String(128), unique=True, nullable=True)
    is_read = db.Column(db.Boolean, nullable=False, default=False)

    def to_dict(self):
        return {
            "id": self.id,
            "kind": self.kind,
            "level": self.level,
            "message": self.message,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "is_read": self.is_read,
            "created_at": iso(self.created_at),
        }
