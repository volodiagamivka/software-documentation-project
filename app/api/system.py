"""Сповіщення, звіти, налаштування та зведені показники."""
from flask import Response, jsonify, request

from app.api import api_bp
from app.api.helpers import date_arg, dump, payload
from app.auth import admin_required, any_user_required, notification_scope, staff_required
from app.services import ServiceError
from app.services.fleet_facade import get_facade


@api_bp.get("/dashboard")
@staff_required
def dashboard():
    return jsonify(get_facade().dashboard())


@api_bp.get("/notifications")
@any_user_required
def list_notifications():
    items = get_facade().notifications.list(unread_only=request.args.get("unread") == "1",
                                            driver_id=notification_scope())
    return jsonify(dump(items))


@api_bp.post("/notifications/check")
@staff_required
def run_notification_checks():
    return jsonify(created=get_facade().notifications.run_checks())


@api_bp.post("/notifications/read")
@any_user_required
def mark_all_read():
    get_facade().notifications.mark_read(driver_id=notification_scope())
    return jsonify(status="ok")


@api_bp.post("/notifications/<int:notification_id>/read")
@any_user_required
def mark_read(notification_id):
    get_facade().notifications.mark_read(notification_id, driver_id=notification_scope())
    return jsonify(status="ok")


@api_bp.get("/reports")
@staff_required
def list_reports():
    return jsonify(get_facade().reports.available())


@api_bp.get("/reports/<code>")
@staff_required
def get_report(code):
    fmt = request.args.get("format", "json-inline")
    facade = get_facade()
    if fmt == "json-inline":
        return jsonify(facade.reports.generate(code, date_arg("from"), date_arg("to")).to_dict())
    result = facade.reports.export(code, fmt, date_arg("from"), date_arg("to"))
    return Response(result.content, mimetype=result.mimetype,
                    headers={"Content-Disposition": f'attachment; filename="{result.filename}"'})


@api_bp.get("/settings")
@admin_required
def get_settings():
    return jsonify(get_facade().settings.all())


@api_bp.put("/settings")
@admin_required
def update_settings():
    try:
        get_facade().settings.update(payload())
    except ValueError as exc:
        raise ServiceError(str(exc)) from exc
    return jsonify(get_facade().settings.all())
