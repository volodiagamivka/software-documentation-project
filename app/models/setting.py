from app.extensions import db


class Setting(db.Model):
    """Налаштування системи, які адміністратор змінює через адмін-панель."""
    __tablename__ = "settings"

    key = db.Column(db.String(64), primary_key=True)
    value = db.Column(db.String(255), nullable=False)
    description = db.Column(db.String(255), nullable=True)

    def to_dict(self):
        return {"key": self.key, "value": self.value, "description": self.description}
