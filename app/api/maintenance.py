from flask import jsonify, request

from app.api import api_bp
from app.api.helpers import dump, int_arg, payload
from app.auth import staff_required
from app.services.fleet_facade import get_facade


@api_bp.get("/maintenance")
@staff_required
def list_maintenance():
    records = get_facade().maintenance.list(vehicle_id=int_arg("vehicle_id"),
                                            status=request.args.get("status"))
    return jsonify(dump(records))


@api_bp.get("/maintenance/forecast")
@staff_required
def maintenance_forecast():
    return jsonify([
        {"vehicle": v.to_dict(), "due_date": f.due_date.isoformat() if f.due_date else None,
         "due_mileage": f.due_mileage, "km_left": f.km_left, "days_left": f.days_left,
         "is_due": f.is_due, "is_overdue": f.is_overdue, "reason": f.reason}
        for v, f in get_facade().maintenance.fleet_forecast()
    ])


@api_bp.post("/maintenance")
@staff_required
def plan_maintenance():
    return jsonify(get_facade().maintenance.plan(payload()).to_dict()), 201


@api_bp.post("/maintenance/<int:record_id>/start")
@staff_required
def start_maintenance(record_id):
    return jsonify(get_facade().maintenance.start(record_id).to_dict())


@api_bp.post("/maintenance/<int:record_id>/complete")
@staff_required
def complete_maintenance(record_id):
    return jsonify(get_facade().maintenance.complete(record_id, payload()).to_dict())
