from flask import flash, redirect, render_template, request, url_for

from app.auth import staff_required
from app.services import ServiceError
from app.services.fleet_facade import get_facade
from app.web import web_bp


@web_bp.get("/drivers")
@staff_required
def drivers():
    items = get_facade().drivers.list(q=request.args.get("q"),
                                      active_only=request.args.get("active") == "1")
    return render_template("web/drivers/list.html", drivers=items)


@web_bp.get("/drivers/<int:driver_id>")
@staff_required
def driver_detail(driver_id):
    facade = get_facade()
    driver = facade.drivers.get(driver_id)
    trips = facade.trips.list(driver_id=driver_id)
    total_km = sum(t.distance for t in trips)
    return render_template("web/drivers/detail.html", driver=driver, trips=trips[:15],
                           trips_count=len(trips), total_km=total_km)


def _form_data():
    data = request.form.to_dict()
    data["is_active"] = "is_active" in request.form
    data["license_categories"] = ",".join(request.form.getlist("license_categories"))
    return data


@web_bp.route("/drivers/new", methods=["GET", "POST"])
@staff_required
def driver_create():
    if request.method == "POST":
        try:
            driver = get_facade().drivers.create(_form_data())
        except ServiceError as exc:
            flash(str(exc), "danger")
            return render_template("web/drivers/form.html", driver=None, form=_form_data())
        flash(f"Водія {driver.full_name} додано", "success")
        return redirect(url_for("web.driver_detail", driver_id=driver.id))
    return render_template("web/drivers/form.html", driver=None,
                           form={"is_active": True, "license_categories": "B"})


@web_bp.route("/drivers/<int:driver_id>/edit", methods=["GET", "POST"])
@staff_required
def driver_edit(driver_id):
    driver = get_facade().drivers.get(driver_id)
    if request.method == "POST":
        try:
            get_facade().drivers.update(driver_id, _form_data())
        except ServiceError as exc:
            flash(str(exc), "danger")
            return render_template("web/drivers/form.html", driver=driver, form=_form_data())
        flash("Зміни збережено", "success")
        return redirect(url_for("web.driver_detail", driver_id=driver_id))
    return render_template("web/drivers/form.html", driver=driver, form=driver.to_dict())
