"""Демонстраційні дані: `flask --app run seed` (параметр --reset очищає БД)."""
import random
from datetime import date, datetime, time, timedelta
from decimal import Decimal

import click

from app.extensions import db
from app.models import (Driver, Expense, ExpenseCategory, InsurancePolicy, MaintenanceRecord,
                        MaintenanceStatus, Trip, TripStatus, User)
from app.patterns.vehicle_factory import get_vehicle_factory

VEHICLES = [
    # тип, марка, модель, рік, VIN, номер, пальне, пробіг, extra
    ("car", "Skoda", "Octavia", 2021, "TMBJJ7NE5M0123456", "BC1001AA", "petrol", 48200, {}),
    ("car", "Toyota", "Corolla", 2020, "NMTBZ3BE40R123456", "BC1002AA", "hybrid", 61500, {}),
    ("car", "Renault", "Duster", 2019, "VF1HJD20664123456", "BC1003AA", "diesel", 97300, {}),
    ("van", "Ford", "Transit Custom", 2020, "WF0YXXTTGYLA12345", "BC2001AB", "diesel", 132400, {"payload_kg": 1100}),
    ("van", "Volkswagen", "Crafter", 2018, "WV1ZZZSYZJ9012345", "BC2002AB", "diesel", 188900, {"payload_kg": 1400}),
    ("truck", "MAN", "TGL 12.250", 2017, "WMAN08ZZ7HY123456", "BC3001AC", "diesel", 241000, {"payload_kg": 6000}),
    ("truck", "DAF", "LF 260", 2019, "XLRAE45CS0E123456", "BC3002AC", "diesel", 176500, {"payload_kg": 7500}),
    ("bus", "Mercedes-Benz", "Sprinter 516", 2018, "WDB9066571S123456", "BC4001AE", "diesel", 154200, {"seats": 19}),
]

DRIVERS = [
    # ПІБ, телефон, посвідчення, категорії, днів до кінця посвідчення, днів до медогляду, стаж, активний
    ("Петренко Іван Михайлович", "+380671112233", "ВХА123456", "B,C", 900, 200, 12, True),
    ("Коваленко Олег Петрович", "+380502223344", "ВХБ234567", "B,C,D", 1200, 9, 18, True),
    ("Мельник Андрій Васильович", "+380633334455", "ВХВ345678", "B", 25, 150, 4, True),
    ("Шевчук Тарас Ігорович", "+380974445566", "ВХГ456789", "B,C,CE", 700, 310, 9, True),
    ("Бондар Сергій Олександрович", "+380995556677", "ВХД567890", "B,D", 500, -3, 15, True),
    ("Ткачук Роман Богданович", "+380686667788", "ВХЕ678901", "B", 400, 120, 2, False),
]

ROUTES = [
    ("Львів – Київ", 540, "Доставка товару клієнту"), ("Львів – Тернопіль", 130, "Відрядження"),
    ("Львів – Рівне", 215, "Доставка запчастин"), ("Львів – Ужгород", 265, "Обслуговування об'єкта"),
    ("Львів – Луцьк", 155, "Перевезення працівників"), ("По місту", 45, "Кур'єрська доставка"),
    ("Львів – Івано-Франківськ", 135, "Переговори з постачальником"), ("Львів – Хмельницький", 245, "Доставка обладнання"),
]


def _register(app):
    @app.cli.command("seed")
    @click.option("--reset", is_flag=True, help="Видалити всі дані перед заповненням")
    def seed(reset):
        """Заповнити БД демонстраційними даними."""
        if reset:
            db.drop_all()
            db.create_all()
        elif User.query.first():
            click.echo("БД вже містить дані. Використайте --reset, щоб перезаповнити.")
            return
        create_demo_data()
        click.echo("Готово. Логіни: admin/admin123, manager/manager123, driver/driver123")


def create_demo_data(today: date | None = None):
    rnd = random.Random(42)
    today = today or date.today()

    drivers = []
    for name, phone, lic, cats, lic_days, med_days, exp, active in DRIVERS:
        drivers.append(Driver(full_name=name, phone=phone, license_number=lic,
                              license_categories=cats, license_expiry=today + timedelta(days=lic_days),
                              medical_check_expiry=today + timedelta(days=med_days),
                              experience_years=exp, is_active=active))
    db.session.add_all(drivers)

    vehicles = []
    for vtype, make, model, year, vin, plate, fuel, mileage, extra in VEHICLES:
        v = get_vehicle_factory(vtype).create(dict(make=make, model=model, year=year, vin=vin,
                                                   plate_number=plate, fuel_type=fuel,
                                                   mileage=mileage, **extra))
        vehicles.append(v)
    db.session.add_all(vehicles)
    db.session.flush()

    # Страховки: одна закінчується незабаром, у однієї авто полісу немає
    for i, v in enumerate(vehicles):
        if i == 7:
            continue
        end = today + timedelta(days=10 if i == 4 else rnd.randint(60, 330))
        start = end - timedelta(days=365)
        cost = Decimal(rnd.choice([4800, 5600, 7200, 9800, 14500]))
        db.session.add(InsurancePolicy(vehicle=v, company=rnd.choice(["Страхова компанія «Оберіг»", "СК «Надійний захист»"]),
                                       policy_number=f"АР-{100200 + i}", start_date=start,
                                       end_date=end, cost=cost))
        db.session.add(Expense(vehicle=v, category=ExpenseCategory.INSURANCE.value, amount=cost,
                               date=start, description=f"Поліс АР-{100200 + i}"))

    # Історія поїздок за 120 днів: пробіг кожного авто «відмотуємо» назад
    start_day = today - timedelta(days=120)
    capable = {v.id: [d for d in drivers if d.is_active and v.required_license in d.categories]
               for v in vehicles}
    for v in vehicles:
        planned = []
        day = start_day
        while day < today - timedelta(days=1):
            day += timedelta(days=rnd.randint(1, 5) if v.vehicle_type != "bus" else rnd.randint(2, 7))
            if day >= today or day.weekday() == 6:
                continue
            planned.append((day, rnd.choice(ROUTES)))
        total = sum(r[1] * 2 for _, r in planned)
        current = v.mileage - total
        service_done = False
        for day, (route, km, purpose) in planned:
            driver = rnd.choice(capable[v.id])
            dep = datetime.combine(day, time(rnd.randint(7, 10), rnd.choice([0, 15, 30, 45])))
            distance = km * 2 + rnd.randint(-15, 25)
            hours = max(1, round(distance / 70))
            trip = Trip(vehicle=v, driver=driver, route=route, purpose=purpose, departure_at=dep,
                        return_at=dep + timedelta(hours=hours), start_mileage=current,
                        end_mileage=current + distance, status=TripStatus.COMPLETED.value)
            current += distance
            db.session.add(trip)
            liters = round(distance * (0.07 if v.vehicle_type == "car" else 0.12 if v.vehicle_type != "truck" else 0.22), 1)
            price = 54.9 if v.fuel_type == "diesel" else 56.5
            db.session.add(Expense(vehicle=v, category=ExpenseCategory.FUEL.value,
                                   amount=Decimal(str(round(liters * price, 2))), date=day,
                                   liters=liters, description=f"Заправка, {route}"))
            # Планове ТО приблизно посередині періоду (крім одного авто — для демонстрації простроченого ТО)
            if not service_done and day > start_day + timedelta(days=50) and v.plate_number != "BC3001AC":
                cost = Decimal(rnd.choice([3200, 4500, 6800, 9200]))
                db.session.add(MaintenanceRecord(vehicle=v, service_type="Планове ТО",
                                                 description="Заміна мастила та фільтрів, діагностика",
                                                 planned_date=day, completed_date=day, mileage=current,
                                                 cost=cost, status=MaintenanceStatus.COMPLETED.value))
                db.session.add(Expense(vehicle=v, category=ExpenseCategory.REPAIR.value, amount=cost,
                                       date=day, description="Планове ТО"))
                v.last_service_date, v.last_service_mileage = day, current
                service_done = True
        v.mileage = current
        if not service_done:
            v.last_service_date = today - timedelta(days=400)
            v.last_service_mileage = current - 17500

    # Позапланові ремонти та інші витрати
    for v in rnd.sample(vehicles, 4):
        on = today - timedelta(days=rnd.randint(5, 100))
        cost = Decimal(rnd.choice([1800, 2600, 5400, 12800]))
        what = rnd.choice(["Заміна гальмівних колодок", "Ремонт підвіски", "Заміна акумулятора", "Шиномонтаж"])
        db.session.add(MaintenanceRecord(vehicle=v, service_type="Ремонт", description=what,
                                         planned_date=on, completed_date=on, mileage=v.mileage,
                                         cost=cost, status=MaintenanceStatus.COMPLETED.value))
        db.session.add(Expense(vehicle=v, category=ExpenseCategory.REPAIR.value, amount=cost,
                               date=on, description=what))
    for v in vehicles[:5]:
        db.session.add(Expense(vehicle=v, category=ExpenseCategory.OTHER.value,
                               amount=Decimal(rnd.choice([350, 600, 900])),
                               date=today - timedelta(days=rnd.randint(1, 60)), description="Мийка / паркування"))

    # Заплановане ТО для вантажівки з простроченим обслуговуванням
    db.session.add(MaintenanceRecord(vehicle=vehicles[5], service_type="Планове ТО",
                                     description="Прострочене ТО — потрібна діагностика",
                                     planned_date=today + timedelta(days=2), cost=Decimal("7800"),
                                     status=MaintenanceStatus.PLANNED.value))

    # Користувачі
    for username, password, role, driver in (("admin", "admin123", "admin", None),
                                             ("manager", "manager123", "manager", None),
                                             ("driver", "driver123", "driver", drivers[0])):
        user = User(username=username, role=role, driver=driver)
        user.set_password(password)
        db.session.add(user)
    db.session.commit()

    # Поточні поїздки — через сервіси, щоб спрацювали State та Chain of Responsibility
    from app.services.fleet_facade import FleetFacade
    facade = FleetFacade()
    now = datetime.now().replace(second=0, microsecond=0)
    t1 = facade.trips.plan(dict(vehicle_id=vehicles[0].id, driver_id=drivers[0].id,
                                route="Львів – Київ", purpose="Доставка документів", departure_at=now))
    facade.trips.start(t1.id)
    facade.trips.plan(dict(vehicle_id=vehicles[3].id, driver_id=drivers[3].id,
                           route="Львів – Рівне", purpose="Доставка запчастин",
                           departure_at=now + timedelta(days=1, hours=2)))
    facade.trips.plan(dict(vehicle_id=vehicles[6].id, driver_id=drivers[1].id,
                           route="Львів – Ужгород", purpose="Доставка обладнання",
                           departure_at=now + timedelta(days=2)))
    facade.notifications.run_checks(today)


def register(app):
    _register(app)
