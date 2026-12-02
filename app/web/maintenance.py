from flask import flash, redirect, render_template, request, url_for

from app.auth import staff_required
from app.services import ServiceError
from app.services.fleet_facade import get_facade
from app.web import web_bp

STRATEGY_LABELS = {"mileage": "за пробігом", "time": "за часом", "combined": "комбінована"}


@web_bp.get("/maintenance")
@staff_required
def maintenance():
    facade = get_facade()
    args = request.args
    return render_template(
        "web/maintenance/list.html",
        forecast=facade.maintenance.fleet_forecast(),
        records=facade.maintenance.list(vehicle_id=args.get("vehicle_id", type=int),
                                        status=args.get("status")),
        vehicles=facade.vehicles.repo.active(),
        strategy=facade.settings.get("maintenance_strategy"),
        strategy_labels=STRATEGY_LABELS,
    )


def _action(action, record_id, message, *args):
    try:
        action(record_id, *args)
        flash(message.format(id=record_id), "success")
    except ServiceError as exc:
        flash(str(exc), "danger")
    return redirect(url_for("web.maintenance"))


@web_bp.post("/maintenance")
@staff_required
def maintenance_plan():
    try:
        record = get_facade().maintenance.plan(request.form.to_dict())
        flash(f"ТО #{record.id} для {record.vehicle.title} заплановано", "success")
    except (ServiceError, KeyError, ValueError) as exc:
        flash(str(exc) if isinstance(exc, ServiceError) else "Оберіть автомобіль", "danger")
    return redirect(url_for("web.maintenance"))


@web_bp.post("/maintenance/<int:record_id>/start")
@staff_required
def maintenance_start(record_id):
    return _action(get_facade().maintenance.start, record_id,
                   "ТО #{id} розпочато, автомобіль переведено в статус «На ТО»")


@web_bp.post("/maintenance/<int:record_id>/complete")
@staff_required
def maintenance_complete(record_id):
    return _action(get_facade().maintenance.complete, record_id,
                   "ТО #{id} завершено, вартість додано до витрат", request.form.to_dict())
