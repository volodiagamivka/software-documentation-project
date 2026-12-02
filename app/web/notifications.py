from flask import flash, redirect, render_template, request, url_for

from app.auth import any_user_required, notification_scope, staff_required
from app.services.fleet_facade import get_facade
from app.web import web_bp

KIND_ICONS = {
    "maintenance_due": "wrench-adjustable", "maintenance_completed": "check2-circle",
    "insurance_expiring": "shield-exclamation", "license_expiring": "person-vcard",
    "medical_expiring": "heart-pulse", "trip_started": "sign-turn-right",
    "trip_completed": "flag", "vehicle_status_changed": "arrow-repeat",
}


@web_bp.get("/notifications")
@any_user_required
def notifications():
    unread_only = request.args.get("unread") == "1"
    return render_template("web/notifications/list.html",
                           items=get_facade().notifications.list(unread_only=unread_only, limit=200,
                                                                        driver_id=notification_scope()),
                           unread_only=unread_only, icons=KIND_ICONS)


@web_bp.post("/notifications/check")
@staff_required
def notifications_check():
    created = get_facade().notifications.run_checks()
    flash(f"Перевірку термінів виконано: нових сповіщень — {created}",
          "warning" if created else "success")
    return redirect(url_for("web.notifications"))


@web_bp.post("/notifications/read")
@any_user_required
def notifications_read_all():
    get_facade().notifications.mark_read(driver_id=notification_scope())
    return redirect(url_for("web.notifications"))


@web_bp.post("/notifications/<int:notification_id>/read")
@any_user_required
def notification_read(notification_id):
    get_facade().notifications.mark_read(notification_id, driver_id=notification_scope())
    return redirect(request.referrer or url_for("web.notifications"))
