from enum import Enum

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db, login_manager
from app.models.base import TimestampMixin


class Role(str, Enum):
    ADMIN = "admin"        # повний доступ + адмін-панель
    MANAGER = "manager"    # диспетчер: поїздки, витрати, ТО
    DRIVER = "driver"      # водій: свої поїздки


class User(UserMixin, TimestampMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(16), nullable=False, default=Role.MANAGER.value)
    driver_id = db.Column(db.Integer, db.ForeignKey("drivers.id"), nullable=True)

    driver = db.relationship("Driver", back_populates="user")

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    @property
    def is_admin(self) -> bool:
        return self.role == Role.ADMIN.value

    def has_role(self, *roles) -> bool:
        return self.role in {r.value if isinstance(r, Role) else r for r in roles}

    def to_dict(self):
        return {"id": self.id, "username": self.username, "role": self.role,
                "driver_id": self.driver_id}


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))
