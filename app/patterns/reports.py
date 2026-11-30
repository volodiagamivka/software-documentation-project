"""GoF Template Method: спільний алгоритм побудови звітів.

Метод generate() фіксує послідовність кроків:
    1) нормалізувати період        (_resolve_period, спільний)
    2) зібрати дані з БД            (collect,        абстрактний)
    3) описати колонки              (define_columns, абстрактний)
    4) сформувати рядки             (build_rows,     абстрактний)
    5) порахувати підсумки          (build_summary,  hook)
    6) підготувати дані графіка     (build_chart,    hook)
Підкласи перевизначають лише свої кроки, а порядок лишається незмінним.
Звіт складається за допомогою ReportBuilder.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from collections import defaultdict
from datetime import date, datetime, timedelta

from sqlalchemy import func

from app.extensions import db
from app.models import Expense, ExpenseCategory, Trip, TripStatus, Vehicle
from app.patterns.report_builder import Report, ReportBuilder
from app.patterns.vehicle_factory import VEHICLE_TYPE_LABELS
from app.patterns.vehicle_state import STATUS_LABELS


class FleetReport(ABC):
    code: str
    title: str
    default_days = 30

    def generate(self, date_from: date | None = None, date_to: date | None = None) -> Report:
        date_from, date_to = self._resolve_period(date_from, date_to)
        builder = ReportBuilder().code(self.code).title(self.title).period(date_from, date_to)
        data = self.collect(date_from, date_to)
        self.define_columns(builder)
        rows = self.build_rows(data, date_from, date_to)
        builder.rows(rows)
        self.build_summary(builder, data, rows)
        self.build_chart(builder, data, rows)
        return builder.build()

    def _resolve_period(self, date_from, date_to):
        date_to = date_to or date.today()
        date_from = date_from or date_to - timedelta(days=self.default_days - 1)
        if date_from > date_to:
            raise ValueError("Початок періоду не може бути пізніше його кінця")
        return date_from, date_to

    @staticmethod
    def _bounds(date_from, date_to):
        return (datetime.combine(date_from, datetime.min.time()),
                datetime.combine(date_to, datetime.max.time()))

    @abstractmethod
    def collect(self, date_from: date, date_to: date):
        ...

    @abstractmethod
    def define_columns(self, builder: ReportBuilder) -> None:
        ...

    @abstractmethod
    def build_rows(self, data, date_from: date, date_to: date) -> list[dict]:
        ...

    def build_summary(self, builder: ReportBuilder, data, rows: list[dict]) -> None:
        """Hook: підкласи можуть додати підсумки."""

    def build_chart(self, builder: ReportBuilder, data, rows: list[dict]) -> None:
        """Hook: підкласи можуть додати графік."""


class UtilizationReport(FleetReport):
    """Завантаженість автомобілів за період."""
    code = "utilization"
    title = "Завантаженість автомобілів"

    def collect(self, date_from, date_to):
        start, end = self._bounds(date_from, date_to)
        trips = Trip.query.filter(Trip.departure_at.between(start, end),
                                  Trip.status.in_([TripStatus.COMPLETED.value,
                                                   TripStatus.IN_PROGRESS.value])).all()
        by_vehicle = defaultdict(list)
        for trip in trips:
            by_vehicle[trip.vehicle_id].append(trip)
        return Vehicle.query.order_by(Vehicle.make, Vehicle.model).all(), by_vehicle

    def define_columns(self, builder):
        (builder.column("vehicle", "Автомобіль").column("type", "Тип")
         .column("status", "Стан").column("trips", "Поїздок", "int")
         .column("distance", "Пробіг за період, км", "int")
         .column("hours", "Годин у рейсах", "int")
         .column("active_days", "Днів у роботі", "int")
         .column("utilization", "Завантаженість", "percent"))

    def build_rows(self, data, date_from, date_to):
        vehicles, by_vehicle = data
        period_days = (date_to - date_from).days + 1
        rows = []
        for v in vehicles:
            trips = by_vehicle.get(v.id, [])
            days = {t.departure_at.date() for t in trips}
            rows.append({
                "vehicle": v.title,
                "type": VEHICLE_TYPE_LABELS.get(v.vehicle_type, v.vehicle_type),
                "status": STATUS_LABELS.get(v.status, v.status),
                "trips": len(trips),
                "distance": sum(t.distance for t in trips),
                "hours": round(sum(t.duration_hours for t in trips), 1),
                "active_days": len(days),
                "utilization": round(len(days) / period_days * 100, 1),
            })
        return sorted(rows, key=lambda r: r["utilization"], reverse=True)

    def build_summary(self, builder, data, rows):
        in_service = [r for r in rows if r["status"] != STATUS_LABELS["decommissioned"]]
        avg = round(sum(r["utilization"] for r in in_service) / len(in_service), 1) if in_service else 0
        (builder.summary("Автомобілів в експлуатації", len(in_service))
         .summary("Усього поїздок", sum(r["trips"] for r in rows))
         .summary("Сумарний пробіг, км", sum(r["distance"] for r in rows))
         .summary("Середня завантаженість, %", avg)
         .summary("Без жодної поїздки", sum(1 for r in in_service if r["trips"] == 0)))

    def build_chart(self, builder, data, rows):
        builder.chart("bar", [r["vehicle"] for r in rows],
                      [{"label": "Завантаженість, %", "data": [r["utilization"] for r in rows]}])


class CostReport(FleetReport):
    """Витрати на утримання автопарку за період."""
    code = "costs"
    title = "Витрати на утримання автопарку"

    CATEGORIES = [
        (ExpenseCategory.FUEL.value, "Пальне"),
        (ExpenseCategory.REPAIR.value, "Ремонт / ТО"),
        (ExpenseCategory.INSURANCE.value, "Страхування"),
        (ExpenseCategory.OTHER.value, "Інше"),
    ]

    def collect(self, date_from, date_to):
        sums = (db.session.query(Expense.vehicle_id, Expense.category, func.sum(Expense.amount))
                .filter(Expense.date.between(date_from, date_to))
                .group_by(Expense.vehicle_id, Expense.category).all())
        costs = defaultdict(dict)
        for vehicle_id, category, total in sums:
            costs[vehicle_id][category] = float(total or 0)
        start, end = self._bounds(date_from, date_to)
        distance = defaultdict(int)
        for trip in Trip.query.filter(Trip.departure_at.between(start, end),
                                      Trip.status == TripStatus.COMPLETED.value):
            distance[trip.vehicle_id] += trip.distance
        return Vehicle.query.order_by(Vehicle.make, Vehicle.model).all(), costs, distance

    def define_columns(self, builder):
        builder.column("vehicle", "Автомобіль")
        for key, label in self.CATEGORIES:
            builder.column(key, label, "money")
        (builder.column("total", "Разом", "money")
         .column("distance", "Пробіг, км", "int")
         .column("per_km", "Вартість 1 км", "money"))

    def build_rows(self, data, date_from, date_to):
        vehicles, costs, distance = data
        rows = []
        for v in vehicles:
            row = {"vehicle": v.title}
            for key, _ in self.CATEGORIES:
                row[key] = round(costs[v.id].get(key, 0.0), 2)
            row["total"] = round(sum(row[k] for k, _ in self.CATEGORIES), 2)
            row["distance"] = distance[v.id]
            row["per_km"] = round(row["total"] / distance[v.id], 2) if distance[v.id] else None
            rows.append(row)
        return sorted(rows, key=lambda r: r["total"], reverse=True)

    def build_summary(self, builder, data, rows):
        _, costs, distance = data
        for key, label in self.CATEGORIES:
            builder.summary(f"{label}, грн", round(sum(c.get(key, 0) for c in costs.values()), 2))
        total = round(sum(sum(c.values()) for c in costs.values()), 2)
        km = sum(distance.values())
        builder.summary("Усього витрат, грн", total)
        builder.summary("Середня вартість 1 км, грн", round(total / km, 2) if km else "—")

    def build_chart(self, builder, data, rows):
        _, costs, _ = data
        builder.chart("doughnut", [label for _, label in self.CATEGORIES], [{
            "label": "Витрати, грн",
            "data": [round(sum(c.get(key, 0) for c in costs.values()), 2)
                     for key, _ in self.CATEGORIES],
        }])


class UsageAnalyticsReport(FleetReport):
    """Аналітика використання транспорту за період (по днях або місяцях)."""
    code = "usage"
    title = "Аналітика використання транспорту"
    default_days = 90

    def collect(self, date_from, date_to):
        start, end = self._bounds(date_from, date_to)
        return Trip.query.filter(Trip.departure_at.between(start, end),
                                 Trip.status != TripStatus.CANCELLED.value).all()

    def _monthly(self, date_from, date_to) -> bool:
        return (date_to - date_from).days > 62

    def _bucket(self, moment: datetime, monthly: bool) -> str:
        return moment.strftime("%Y-%m") if monthly else moment.strftime("%Y-%m-%d")

    def define_columns(self, builder):
        (builder.column("period", "Період").column("trips", "Поїздок", "int")
         .column("completed", "Завершено", "int").column("distance", "Пробіг, км", "int")
         .column("vehicles", "Різних авто", "int").column("drivers", "Різних водіїв", "int"))

    def build_rows(self, data, date_from, date_to):
        monthly = self._monthly(date_from, date_to)
        buckets = defaultdict(list)
        for trip in data:
            buckets[self._bucket(trip.departure_at, monthly)].append(trip)
        rows = []
        for key in sorted(buckets):
            trips = buckets[key]
            rows.append({
                "period": key,
                "trips": len(trips),
                "completed": sum(1 for t in trips if t.status == TripStatus.COMPLETED.value),
                "distance": sum(t.distance for t in trips),
                "vehicles": len({t.vehicle_id for t in trips}),
                "drivers": len({t.driver_id for t in trips}),
            })
        return rows

    def build_summary(self, builder, data, rows):
        total_km = sum(t.distance for t in data)
        builder.summary("Усього поїздок", len(data))
        builder.summary("Сумарний пробіг, км", total_km)
        completed = [t for t in data if t.status == TripStatus.COMPLETED.value]
        builder.summary("Середня довжина поїздки, км",
                        round(total_km / len(completed), 1) if completed else 0)
        drivers = defaultdict(int)
        for t in data:
            drivers[t.driver.full_name] += 1
        if drivers:
            top = max(drivers.items(), key=lambda item: item[1])
            builder.summary("Найактивніший водій", f"{top[0]} ({top[1]} поїздок)")
        vehicles = defaultdict(int)
        for t in data:
            vehicles[t.vehicle.title] += t.distance
        if vehicles:
            top = max(vehicles.items(), key=lambda item: item[1])
            builder.summary("Найбільший пробіг", f"{top[0]} ({top[1]} км)")

    def build_chart(self, builder, data, rows):
        builder.chart("line", [r["period"] for r in rows], [
            {"label": "Поїздок", "data": [r["trips"] for r in rows]},
            {"label": "Пробіг, км", "data": [r["distance"] for r in rows], "yAxisID": "y1"},
        ])


REPORTS: dict[str, FleetReport] = {
    r.code: r for r in (UtilizationReport(), CostReport(), UsageAnalyticsReport())
}
