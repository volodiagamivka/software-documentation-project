from flask import jsonify, request

from app.api import api_bp
from app.api.helpers import dump, payload
from app.auth import admin_required, staff_required
from app.services.fleet_facade import get_facade


@api_bp.get("/drivers")
@staff_required
def list_drivers():
    drivers = get_facade().drivers.list(q=request.args.get("q"),
                                        active_only=request.args.get("active") == "1")
    return jsonify(dump(drivers))


@api_bp.get("/drivers/<int:driver_id>")
@staff_required
def get_driver(driver_id):
    return jsonify(get_facade().drivers.get(driver_id).to_dict())


@api_bp.post("/drivers")
@staff_required
def create_driver():
    return jsonify(get_facade().drivers.create(payload()).to_dict()), 201


@api_bp.put("/drivers/<int:driver_id>")
@staff_required
def update_driver(driver_id):
    return jsonify(get_facade().drivers.update(driver_id, payload()).to_dict())


@api_bp.delete("/drivers/<int:driver_id>")
@admin_required
def delete_driver(driver_id):
    get_facade().drivers.delete(driver_id)
    return "", 204
