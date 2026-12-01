from flask import abort, jsonify, request
from flask_login import current_user

from app.api import api_bp
from app.api.helpers import date_arg, dump, int_arg, payload
from app.auth import any_user_required, staff_required
from app.models import Role
from app.services.fleet_facade import get_facade


def _check_driver_access(trip):
    """Водій бачить і змінює лише власні поїздки."""
    if current_user.role == Role.DRIVER.value and trip.driver_id != current_user.driver_id:
        abort(403)


@api_bp.get("/trips")
@any_user_required
def list_trips():
    driver_id = int_arg("driver_id")
    if current_user.role == Role.DRIVER.value:
        driver_id = current_user.driver_id or -1
    trips = get_facade().trips.list(vehicle_id=int_arg("vehicle_id"), driver_id=driver_id,
                                    status=request.args.get("status"),
                                    date_from=date_arg("from"), date_to=date_arg("to"))
    return jsonify(dump(trips))


@api_bp.get("/trips/<int:trip_id>")
@any_user_required
def get_trip(trip_id):
    trip = get_facade().trips.get(trip_id)
    _check_driver_access(trip)
    return jsonify(trip.to_dict())


@api_bp.post("/trips")
@staff_required
def plan_trip():
    return jsonify(get_facade().trips.plan(payload()).to_dict()), 201


@api_bp.post("/trips/<int:trip_id>/start")
@any_user_required
def start_trip(trip_id):
    _check_driver_access(get_facade().trips.get(trip_id))
    return jsonify(get_facade().trips.start(trip_id).to_dict())


@api_bp.post("/trips/<int:trip_id>/complete")
@any_user_required
def complete_trip(trip_id):
    _check_driver_access(get_facade().trips.get(trip_id))
    trip = get_facade().trips.complete(trip_id, payload().get("end_mileage"))
    return jsonify(trip.to_dict())


@api_bp.post("/trips/<int:trip_id>/cancel")
@staff_required
def cancel_trip(trip_id):
    return jsonify(get_facade().trips.cancel(trip_id).to_dict())
