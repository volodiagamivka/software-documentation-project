from flask import abort, flash, redirect, render_template, request, url_for
from flask_login import current_user

from app.auth import any_user_required, staff_required
from app.models import Role
from app.services import ServiceError
from app.services.fleet_facade import get_facade
from app.services.utils import parse_date
from app.web import web_bp


def _is_driver() -> bool:
    return current_user.role == Role.DRIVER.value


def _own_trip_or_403(trip_id):
    trip = get_facade().trips.get(trip_id)
    if _is_driver() and trip.driver_id != current_user.driver_id:
        abort(403)
    return trip


@web_bp.get("/trips")
@any_user_required
def trips():
    args = request.args
    facade = get_facade()
    driver_id = (current_user.driver_id or -1) if _is_driver() else args.get("driver_id", type=int)
    try:
        date_from, date_to = parse_date(args.get("from")), parse_date(args.get("to"))
    except ValueError:
        date_from = date_to = None
    items = facade.trips.list(vehicle_id=args.get("vehicle_id", type=int), driver_id=driver_id,
                              status=args.get("status"), date_from=date_from, date_to=date_to)
    context = {"trips": items}
    if not _is_driver():
        context.update(
            vehicles=facade.vehicles.list(),
            available_vehicles=facade.vehicles.list(status="available"),
            drivers=facade.drivers.list(),
            active_drivers=facade.drivers.list(active_only=True),
        )
    return render_template("web/trips/list.html", **context)


@web_bp.post("/trips")
@staff_required
def trip_plan():
    try:
        trip = get_facade().trips.plan(request.form.to_dict())
        flash(f"Поїздку #{trip.id} заплановано: допуск пройдено", "success")
    except (ServiceError, KeyError, ValueError) as exc:
        flash(str(exc) if isinstance(exc, ServiceError) else "Оберіть автомобіль і водія", "danger")
    return redirect(url_for("web.trips"))


@web_bp.post("/trips/<int:trip_id>/start")
@any_user_required
def trip_start(trip_id):
    _own_trip_or_403(trip_id)
    try:
        get_facade().trips.start(trip_id)
        flash(f"Поїздку #{trip_id} розпочато", "success")
    except ServiceError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("web.trips"))


@web_bp.post("/trips/<int:trip_id>/complete")
@any_user_required
def trip_complete(trip_id):
    _own_trip_or_403(trip_id)
    try:
        trip = get_facade().trips.complete(trip_id, request.form.get("end_mileage"))
        flash(f"Поїздку #{trip_id} завершено, пройдено {trip.distance} км", "success")
    except ServiceError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("web.trips"))


@web_bp.post("/trips/<int:trip_id>/cancel")
@staff_required
def trip_cancel(trip_id):
    try:
        get_facade().trips.cancel(trip_id)
        flash(f"Поїздку #{trip_id} скасовано", "info")
    except ServiceError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("web.trips"))
