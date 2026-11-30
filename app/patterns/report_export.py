"""GoF Adapter: експорт звітів у різні формати.

Клієнтський код (веб-сторінка, REST API) працює з єдиним інтерфейсом
ReportExporter.export(report). Стандартні бібліотеки Python мають інший,
несумісний інтерфейс: csv.writer пише рядки-списки у файловий потік,
json.dumps серіалізує словники. Адаптери перетворюють об'єкт Report
на формат, який очікує кожна бібліотека, і повертають уніфікований результат.
"""
import csv
import io
import json
from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.patterns.report_builder import Report


@dataclass(frozen=True)
class ExportResult:
    content: bytes
    mimetype: str
    filename: str


class ReportExporter(ABC):
    """Target: інтерфейс, з яким працює клієнт."""
    extension: str

    @abstractmethod
    def export(self, report: Report) -> ExportResult:
        ...

    def _filename(self, report: Report) -> str:
        period = ""
        if report.date_from and report.date_to:
            period = f"_{report.date_from:%Y%m%d}-{report.date_to:%Y%m%d}"
        return f"{report.code}{period}.{self.extension}"


class CsvExportAdapter(ReportExporter):
    """Adapter над csv.writer (Adaptee)."""
    extension = "csv"

    def __init__(self, delimiter: str = ";"):
        # «;» — щоб Excel з українською локаллю коректно відкривав файл
        self.delimiter = delimiter

    def export(self, report: Report) -> ExportResult:
        buffer = io.StringIO()
        writer = csv.writer(buffer, delimiter=self.delimiter)
        writer.writerow([report.title])
        if report.date_from and report.date_to:
            writer.writerow([f"Період: {report.date_from:%d.%m.%Y} – {report.date_to:%d.%m.%Y}"])
        writer.writerow([])
        writer.writerow([c.label for c in report.columns])
        for row in report.rows:
            writer.writerow(["" if row.get(c.key) is None else row.get(c.key) for c in report.columns])
        if report.summary:
            writer.writerow([])
            for label, value in report.summary:
                writer.writerow([label, value])
        # BOM, щоб Excel розпізнав UTF-8
        return ExportResult(buffer.getvalue().encode("utf-8-sig"), "text/csv", self._filename(report))


class JsonExportAdapter(ReportExporter):
    """Adapter над json.dumps (Adaptee)."""
    extension = "json"

    def export(self, report: Report) -> ExportResult:
        payload = json.dumps(report.to_dict(), ensure_ascii=False, indent=2, default=str)
        return ExportResult(payload.encode("utf-8"), "application/json", self._filename(report))


EXPORTERS: dict[str, ReportExporter] = {
    "csv": CsvExportAdapter(),
    "json": JsonExportAdapter(),
}


def get_exporter(fmt: str) -> ReportExporter:
    try:
        return EXPORTERS[fmt]
    except KeyError:
        raise ValueError(f"Непідтримуваний формат експорту: {fmt}") from None
