from flask import jsonify, request

from app.api import api_bp
from app.api.helpers import date_arg, dump, int_arg, payload
from app.auth import staff_required
from app.services.fleet_facade import get_facade


@api_bp.get("/expenses")
@staff_required
def list_expenses():
    expenses = get_facade().expenses.list(vehicle_id=int_arg("vehicle_id"),
                                          category=request.args.get("category"),
                                          date_from=date_arg("from"), date_to=date_arg("to"))
    return jsonify(dump(expenses))


@api_bp.post("/expenses")
@staff_required
def add_expense():
    return jsonify(get_facade().expenses.add(payload()).to_dict()), 201


@api_bp.delete("/expenses/<int:expense_id>")
@staff_required
def delete_expense(expense_id):
    get_facade().expenses.delete(expense_id)
    return "", 204


@api_bp.get("/insurance")
@staff_required
def list_policies():
    return jsonify(dump(get_facade().expenses.policies(int_arg("vehicle_id"))))


@api_bp.post("/insurance")
@staff_required
def add_policy():
    return jsonify(get_facade().expenses.add_policy(payload()).to_dict()), 201
