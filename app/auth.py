"""Авторизація та перевірка ролей (спільна для REST API та веб-інтерфейсу)."""
from functools import wraps

from flask import abort, request
from flask_login import current_user

from app.models import Role


def roles_required(*roles: Role):
    """Дозволяє доступ лише користувачам із зазначеними ролями.

    Адміністратор має доступ усюди. Для API повертає JSON 401/403,
    для веб-сторінок — стандартні сторінки помилок (обробляються в app).
    """
    allowed = {r.value for r in roles} | {Role.ADMIN.value}

    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                abort(401)
            if current_user.role not in allowed:
                abort(403)
            return view(*args, **kwargs)
        return wrapper
    return decorator


staff_required = roles_required(Role.MANAGER)          # диспетчер або адмін
admin_required = roles_required()                      # лише адмін
any_user_required = roles_required(Role.MANAGER, Role.DRIVER)


def is_api_request() -> bool:
    return request.path.startswith("/api/")


def notification_scope() -> int | None:
    """Водій бачить лише сповіщення про себе (посвідчення, медогляд)."""
    if current_user.is_authenticated and current_user.role == Role.DRIVER.value:
        return current_user.driver_id or -1
    return None
