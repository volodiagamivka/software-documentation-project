from functools import wraps

from flask import flash, redirect, request

from app.services import ServiceError


def handle_errors(fallback_endpoint_factory):
    """Перехоплює помилки бізнес-логіки й показує їх як flash-повідомлення."""
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            try:
                return view(*args, **kwargs)
            except ServiceError as exc:
                flash(str(exc), "danger")
                return redirect(fallback_endpoint_factory(*args, **kwargs))
        return wrapper
    return decorator


def back(default):
    return request.referrer or default
