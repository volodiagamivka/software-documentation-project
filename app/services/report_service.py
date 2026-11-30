from datetime import date

from app.patterns.report_builder import Report
from app.patterns.report_export import ExportResult, get_exporter
from app.patterns.reports import REPORTS
from app.services import NotFoundError, ServiceError


class ReportService:
    def available(self) -> list[dict]:
        return [{"code": r.code, "title": r.title} for r in REPORTS.values()]

    def generate(self, code: str, date_from: date | None = None,
                 date_to: date | None = None) -> Report:
        report = REPORTS.get(code)
        if report is None:
            raise NotFoundError(f"Звіт «{code}» не знайдено")
        try:
            return report.generate(date_from, date_to)
        except ValueError as exc:
            raise ServiceError(str(exc)) from exc

    def export(self, code: str, fmt: str, date_from=None, date_to=None) -> ExportResult:
        try:
            exporter = get_exporter(fmt)
        except ValueError as exc:
            raise ServiceError(str(exc)) from exc
        return exporter.export(self.generate(code, date_from, date_to))
