from flask import flash, redirect, render_template, request, url_for
from flask_login import current_user

from app.admin import admin_bp
from app.models import (Driver, Expense, InsurancePolicy, MaintenanceRecord, Notification, Trip,
                        User, Vehicle)
from app.services import ServiceError
from app.services.fleet_facade import get_facade
from app.services.settings_service import SETTINGS
from app.services.user_service import ROLE_LABELS
from app.web.maintenance import STRATEGY_LABELS


@admin_bp.get("/")
def index():
    stats = [(label, model.query.count()) for label, model in (
        ("Користувачі", User), ("Автомобілі", Vehicle), ("Водії", Driver), ("Поїздки", Trip),
        ("Записи ТО", MaintenanceRecord), ("Витрати", Expense), ("Страхові поліси", InsurancePolicy),
        ("Сповіщення", Notification),
    )]
    return render_template("admin/index.html", stats=stats, users=get_facade().users.list(),
                           role_labels=ROLE_LABELS)


def _user_form(user=None):
    linked = {u.driver_id for u in get_facade().users.list() if u.driver_id}
    drivers = [d for d in get_facade().drivers.list()
               if d.id not in linked or (user and d.id == user.driver_id)]
    return render_template("admin/user_form.html", user=user, drivers=drivers,
                           role_labels=ROLE_LABELS, form=request.form)


@admin_bp.route("/users/new", methods=["GET", "POST"])
def user_new():
    if request.method == "POST":
        try:
            user = get_facade().users.create(request.form.to_dict())
            flash(f"Користувача «{user.username}» створено", "success")
            return redirect(url_for("admin.index"))
        except ServiceError as exc:
            flash(str(exc), "danger")
    return _user_form()


@admin_bp.route("/users/<int:user_id>/edit", methods=["GET", "POST"])
def user_edit(user_id):
    users = get_facade().users
    user = users.get(user_id)
    if request.method == "POST":
        try:
            users.update(user_id, request.form.to_dict(), acting_user=current_user)
            flash(f"Користувача «{user.username}» збережено", "success")
            return redirect(url_for("admin.index"))
        except ServiceError as exc:
            users.repo.rollback()
            flash(str(exc), "danger")
    return _user_form(user)


@admin_bp.post("/users/<int:user_id>/delete")
def user_delete(user_id):
    try:
        get_facade().users.delete(user_id, acting_user=current_user)
        flash("Користувача видалено", "info")
    except ServiceError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("admin.index"))


@admin_bp.route("/settings", methods=["GET", "POST"])
def settings():
    service = get_facade().settings
    if request.method == "POST":
        values = {k: v.strip() for k, v in request.form.items() if k in SETTINGS}
        try:
            service.update(values)
            flash("Налаштування збережено", "success")
            return redirect(url_for("admin.settings"))
        except ValueError as exc:
            service.repo.rollback()
            flash(str(exc), "danger")
    return render_template("admin/settings.html", settings=service.all(),
                           strategy_labels=STRATEGY_LABELS)


@admin_bp.post("/notifications/check")
def run_checks():
    created = get_facade().notifications.run_checks()
    flash(f"Перевірку термінів виконано: нових сповіщень — {created}", "success")
    return redirect(url_for("admin.index"))
