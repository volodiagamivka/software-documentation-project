from datetime import datetime

from app.extensions import db


class TimestampMixin:
    created_at = db.Column(db.DateTime, default=datetime.now, nullable=False)


def iso(value):
    """Серіалізація дат у ISO-рядок (None-safe)."""
    return value.isoformat() if value else None
