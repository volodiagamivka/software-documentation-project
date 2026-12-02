from datetime import date, timedelta

from flask import flash, redirect, render_template, request, url_for

from app.auth import admin_required, staff_required
from app.services import ServiceError
from app.services.fleet_facade import get_facade
from app.services.utils import parse_date
from app.web import web_bp


@web_bp.get("/expenses")
@staff_required
def expenses():
    facade = get_facade()
    args = request.args
    today = date.today()
    try:
        date_from = parse_date(args.get("from")) or today - timedelta(days=30)
        date_to = parse_date(args.get("to")) or today
    except ValueError:
        date_from, date_to = today - timedelta(days=30), today
    vehicle_id = args.get("vehicle_id", type=int)
    items = facade.expenses.list(vehicle_id=vehicle_id, category=args.get("category"),
                                 date_from=date_from, date_to=date_to)
    totals: dict[str, float] = {}
    for e in items:
        totals[e.category] = totals.get(e.category, 0) + float(e.amount)
    return render_template(
        "web/expenses/list.html",
        expenses=items, totals=totals, total=sum(totals.values()),
        date_from=date_from, date_to=date_to,
        vehicles=facade.vehicles.list(),
        policies=facade.expenses.policies(vehicle_id),
    )


@web_bp.post("/expenses")
@staff_required
def expense_add():
    try:
        expense = get_facade().expenses.add(request.form.to_dict())
        flash(f"Витрату {expense.amount} ₴ додано", "success")
    except (ServiceError, KeyError, ValueError) as exc:
        flash(str(exc) if isinstance(exc, ServiceError) else "Оберіть автомобіль", "danger")
    return redirect(request.referrer or url_for("web.expenses"))


@web_bp.post("/expenses/<int:expense_id>/delete")
@admin_required
def expense_delete(expense_id):
    try:
        get_facade().expenses.delete(expense_id)
        flash(f"Витрату #{expense_id} видалено", "info")
    except ServiceError as exc:
        flash(str(exc), "danger")
    return redirect(request.referrer or url_for("web.expenses"))


@web_bp.post("/insurance")
@staff_required
def insurance_add():
    try:
        policy = get_facade().expenses.add_policy(request.form.to_dict())
        flash(f"Поліс {policy.policy_number} додано, його вартість враховано у витратах", "success")
    except (ServiceError, KeyError, ValueError) as exc:
        flash(str(exc) if isinstance(exc, ServiceError) else "Оберіть автомобіль", "danger")
    return redirect(request.referrer or url_for("web.expenses"))
