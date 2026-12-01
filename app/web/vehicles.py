from flask import flash, redirect, render_template, request, url_for

from app.auth import admin_required, staff_required
from app.services import ServiceError
from app.services.fleet_facade import get_facade
from app.web import web_bp


@web_bp.get("/vehicles")
@staff_required
def vehicles():
    args = request.args
    items = get_facade().vehicles.list(status=args.get("status"), vehicle_type=args.get("type"),
                                       q=args.get("q"))
    forecasts = {v.id: get_facade().maintenance.forecast(v) for v in items}
    return render_template("web/vehicles/list.html", vehicles=items, forecasts=forecasts)


@web_bp.get("/vehicles/<int:vehicle_id>")
@staff_required
def vehicle_detail(vehicle_id):
    facade = get_facade()
    vehicle = facade.vehicles.get(vehicle_id)
    return render_template(
        "web/vehicles/detail.html", vehicle=vehicle,
        forecast=facade.maintenance.forecast(vehicle),
        trips=facade.trips.list(vehicle_id=vehicle_id)[:10],
        maintenance=facade.maintenance.list(vehicle_id=vehicle_id)[:10],
        expenses=facade.expenses.list(vehicle_id=vehicle_id)[:10],
        policies=facade.expenses.policies(vehicle_id),
    )


@web_bp.route("/vehicles/new", methods=["GET", "POST"])
@staff_required
def vehicle_create():
    if request.method == "POST":
        try:
            vehicle = get_facade().vehicles.create(request.form.to_dict())
        except ServiceError as exc:
            flash(str(exc), "danger")
            return render_template("web/vehicles/form.html", vehicle=None, form=request.form)
        flash(f"Автомобіль {vehicle.title} додано", "success")
        return redirect(url_for("web.vehicle_detail", vehicle_id=vehicle.id))
    return render_template("web/vehicles/form.html", vehicle=None, form={})


@web_bp.route("/vehicles/<int:vehicle_id>/edit", methods=["GET", "POST"])
@staff_required
def vehicle_edit(vehicle_id):
    vehicle = get_facade().vehicles.get(vehicle_id)
    if request.method == "POST":
        try:
            get_facade().vehicles.update(vehicle_id, request.form.to_dict())
        except ServiceError as exc:
            flash(str(exc), "danger")
            return render_template("web/vehicles/form.html", vehicle=vehicle, form=request.form)
        flash("Зміни збережено", "success")
        return redirect(url_for("web.vehicle_detail", vehicle_id=vehicle_id))
    return render_template("web/vehicles/form.html", vehicle=vehicle, form=vehicle.to_dict())


@web_bp.post("/vehicles/<int:vehicle_id>/decommission")
@admin_required
def vehicle_decommission(vehicle_id):
    try:
        vehicle = get_facade().vehicles.decommission(vehicle_id)
        flash(f"{vehicle.title} списано", "success")
    except ServiceError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("web.vehicle_detail", vehicle_id=vehicle_id))
