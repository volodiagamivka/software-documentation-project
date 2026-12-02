from flask import Response, flash, redirect, render_template, request, url_for

from app.auth import staff_required
from app.services import NotFoundError, ServiceError
from app.services.fleet_facade import get_facade
from app.services.utils import parse_date
from app.web import web_bp


def _period():
    try:
        return parse_date(request.args.get("from")), parse_date(request.args.get("to"))
    except ValueError:
        flash("Некоректна дата, показано період за замовчуванням", "warning")
        return None, None


@web_bp.get("/reports")
@staff_required
def reports():
    return redirect(url_for("web.report", code="utilization"))


@web_bp.get("/reports/<code>")
@staff_required
def report(code):
    facade = get_facade()
    date_from, date_to = _period()
    try:
        result = facade.reports.generate(code, date_from, date_to)
    except NotFoundError:
        raise
    except ServiceError as exc:
        flash(str(exc), "danger")
        result = facade.reports.generate(code)
    return render_template("web/reports/report.html", report=result,
                           reports=facade.reports.available())


@web_bp.get("/reports/<code>/export")
@staff_required
def report_export(code):
    date_from, date_to = _period()
    try:
        result = get_facade().reports.export(code, request.args.get("format", "csv"),
                                             date_from, date_to)
    except ServiceError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("web.report", code=code))
    return Response(result.content, mimetype=result.mimetype,
                    headers={"Content-Disposition": f'attachment; filename="{result.filename}"'})
