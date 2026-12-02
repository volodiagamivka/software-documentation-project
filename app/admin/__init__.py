"""Адмін-частина: користувачі, ролі та налаштування системи."""
from flask import Blueprint

from app.auth import admin_required

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.before_request
@admin_required
def guard():
    """Усі сторінки блюпринта доступні лише адміністратору."""


from app.admin import views  # noqa: E402,F401
