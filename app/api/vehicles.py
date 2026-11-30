from flask import jsonify, request

from app.api import api_bp
from app.api.helpers import dump, payload
from app.auth import admin_required, any_user_required, staff_required
from app.services.fleet_facade import get_facade


def _vehicle_with_forecast(vehicle):
    data = vehicle.to_dict()
    f = get_facade().maintenance.forecast(vehicle)
    data["maintenance"] = {
        "due_date": f.due_date.isoformat() if f.due_date else None,
        "due_mileage": f.due_mileage, "is_due": f.is_due, "is_overdue": f.is_overdue,
        "reason": f.reason,
    }
    return data


@api_bp.get("/vehicles")
@any_user_required
def list_vehicles():
    vehicles = get_facade().vehicles.list(status=request.args.get("status"),
                                          vehicle_type=request.args.get("type"),
                                          q=request.args.get("q"))
    return jsonify(dump(vehicles))


@api_bp.get("/vehicles/<int:vehicle_id>")
@any_user_required
def get_vehicle(vehicle_id):
    return jsonify(_vehicle_with_forecast(get_facade().vehicles.get(vehicle_id)))


@api_bp.post("/vehicles")
@staff_required
def create_vehicle():
    vehicle = get_facade().vehicles.create(payload())
    return jsonify(vehicle.to_dict()), 201


@api_bp.put("/vehicles/<int:vehicle_id>")
@staff_required
def update_vehicle(vehicle_id):
    return jsonify(get_facade().vehicles.update(vehicle_id, payload()).to_dict())


@api_bp.delete("/vehicles/<int:vehicle_id>")
@admin_required
def delete_vehicle(vehicle_id):
    get_facade().vehicles.delete(vehicle_id)
    return "", 204


@api_bp.post("/vehicles/<int:vehicle_id>/decommission")
@admin_required
def decommission_vehicle(vehicle_id):
    return jsonify(get_facade().vehicles.decommission(vehicle_id).to_dict())


@api_bp.get("/vehicles/<int:vehicle_id>/trips")
@any_user_required
def vehicle_trips(vehicle_id):
    get_facade().vehicles.get(vehicle_id)
    return jsonify(dump(get_facade().trips.list(vehicle_id=vehicle_id)))
