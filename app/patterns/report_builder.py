"""GoF Builder: покрокове складання об'єкта звіту.

Звіт складається з багатьох частин (заголовок, період, колонки, рядки,
підсумки, дані для графіка). Builder дозволяє формувати їх по черзі й
отримати готовий незмінний об'єкт Report методом build().
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date


@dataclass(frozen=True)
class Column:
    key: str
    label: str
    kind: str = "text"   # text | int | money | percent


@dataclass(frozen=True)
class Report:
    code: str
    title: str
    date_from: date | None
    date_to: date | None
    columns: tuple[Column, ...]
    rows: tuple[dict, ...]
    summary: tuple[tuple[str, object], ...] = ()
    chart: dict | None = None
    notes: str | None = None

    def to_dict(self) -> dict:
        return {
            "code": self.code,
            "title": self.title,
            "date_from": self.date_from.isoformat() if self.date_from else None,
            "date_to": self.date_to.isoformat() if self.date_to else None,
            "columns": [{"key": c.key, "label": c.label, "kind": c.kind} for c in self.columns],
            "rows": list(self.rows),
            "summary": [{"label": label, "value": value} for label, value in self.summary],
            "chart": self.chart,
            "notes": self.notes,
        }


@dataclass
class ReportBuilder:
    _code: str = ""
    _title: str = ""
    _from: date | None = None
    _to: date | None = None
    _columns: list[Column] = field(default_factory=list)
    _rows: list[dict] = field(default_factory=list)
    _summary: list[tuple[str, object]] = field(default_factory=list)
    _chart: dict | None = None
    _notes: str | None = None

    def code(self, code: str) -> "ReportBuilder":
        self._code = code
        return self

    def title(self, title: str) -> "ReportBuilder":
        self._title = title
        return self

    def period(self, date_from: date | None, date_to: date | None) -> "ReportBuilder":
        self._from, self._to = date_from, date_to
        return self

    def column(self, key: str, label: str, kind: str = "text") -> "ReportBuilder":
        self._columns.append(Column(key, label, kind))
        return self

    def row(self, **values) -> "ReportBuilder":
        self._rows.append(values)
        return self

    def rows(self, rows) -> "ReportBuilder":
        self._rows.extend(rows)
        return self

    def summary(self, label: str, value) -> "ReportBuilder":
        self._summary.append((label, value))
        return self

    def chart(self, chart_type: str, labels: list, datasets: list[dict]) -> "ReportBuilder":
        self._chart = {"type": chart_type, "labels": labels, "datasets": datasets}
        return self

    def notes(self, text: str) -> "ReportBuilder":
        self._notes = text
        return self

    def build(self) -> Report:
        if not self._title or not self._columns:
            raise ValueError("Звіт повинен мати заголовок і хоча б одну колонку")
        return Report(self._code, self._title, self._from, self._to, tuple(self._columns),
                      tuple(self._rows), tuple(self._summary), self._chart, self._notes)
