# FleetManager — система управління автопарком

Курсова робота з дисципліни «Документування програмного забезпечення та шаблони проектування».
Варіант 7: «Система управління автопарком».

Веб-застосунок для обліку автомобілів, водіїв, поїздок, технічного обслуговування та витрат
підприємства. Має REST API, клієнтську частину для диспетчера й водія та адмін-панель.
Архітектура побудована на шаблонах проектування GoF.

## Можливості

- **Автомобілі.** Реєстрація (марка, модель, рік, VIN, номер, пробіг, технічний стан) з урахуванням
  типу: легковий, фургон, вантажівка, автобус. Статуси: доступний → у рейсі / на ТО → списаний.
- **Водії.** Посвідчення та категорії, стаж, строки дії посвідчення й медогляду. Прострочені дати
  підсвічуються.
- **Поїздки.** Планування з автоматичною перевіркою допуску: стан авто, страховка, ТО, посвідчення,
  категорія, медогляд, зайнятість водія. Початок і завершення поїздки з фіксацією пробігу.
- **ТО.** Прогноз наступного обслуговування за пробігом, за часом або комбіновано; журнал робіт.
  Вартість завершеного ТО автоматично потрапляє у витрати.
- **Витрати.** Пальне, ремонт, страхування, інше; підсумки за період. Облік страхових полісів.
- **Сповіщення.** Наближення та прострочення ТО, закінчення страховки, посвідчення, медогляду.
  Повторні нагадування не дублюються.
- **Звіти** з графіками (Chart.js) та експортом у CSV / JSON:
  - завантаженість автомобілів;
  - витрати на утримання автопарку;
  - аналітика використання транспорту за період.
- **Ролі:**

  | Роль | Доступ |
  |---|---|
  | Адміністратор | усе, плюс адмін-панель: користувачі, ролі, налаштування |
  | Диспетчер | автопарк, поїздки, ТО, витрати, звіти |
  | Водій | лише свої поїздки та сповіщення про себе |

## Технології

| Шар | Технології |
|---|---|
| Мова | Python 3.11+ (перевірено на 3.14) |
| Веб-фреймворк | Flask 3 (Application Factory, Blueprints) |
| БД / ORM | SQLite, Flask-SQLAlchemy (SQLAlchemy 2) |
| Авторизація | Flask-Login, хешування паролів Werkzeug |
| Інтерфейс | Jinja2, Bootstrap 5, Bootstrap Icons, Chart.js |
| Тести | pytest |

## Запуск

Потрібен Python 3.11 або новіший.

```bash
git clone https://github.com/volodiagamivka/software-documentation-project.git
cd software-documentation-project

python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

flask --app run seed               # створити БД і заповнити демо-даними
flask --app run run --port 5050    # запустити сервер
```

Відкрийте http://127.0.0.1:5050. На macOS порт 5000 зайнятий AirPlay, тому в прикладі використано 5050.

Команда `flask --app run seed --reset` очищає базу і створює демо-дані заново.
База зберігається у файлі `instance/fleet.db`.

### Демо-облікові записи

| Логін | Пароль | Роль |
|---|---|---|
| `admin` | `admin123` | адміністратор |
| `manager` | `manager123` | диспетчер |
| `driver` | `driver123` | водій (Петренко І. М.) |

### Що спробувати

Демо-дані містять 8 автомобілів, 6 водіїв і близько 245 поїздок за 4 місяці.
У них навмисно закладено проблемні випадки:

- вантажівка **MAN (BC3001AC)** має прострочене ТО, тож запланувати на неї поїздку не вийде.
  Розпочніть і завершіть заплановане ТО на сторінці «ТО», і автомобіль знову стане доступним;
- **автобус (BC4001AE)** без страхового полісу. Додайте поліс на сторінці «Витрати»;
- у **Crafter (BC2002AB)** страховка закінчується за 10 днів;
- у водія **Бондаря** прострочений медогляд, **Ткачук** неактивний.

## Тести

```bash
python -m pytest
```

104 тести покривають патерни, бізнес-логіку, REST API та веб-інтерфейс.
Кожен тест працює з окремою базою в пам'яті.

## Архітектура

```
models  →  repositories  →  services  →  FleetFacade  →  api (REST)  /  web (UI)  /  admin
              (доступ до БД)    (бізнес-логіка)             (контролери: лише HTTP)
```

- `app/models/` — сутності SQLAlchemy: User, Vehicle, Driver, Trip, MaintenanceRecord, Expense,
  InsurancePolicy, Notification, Setting.
- `app/repositories/` — узагальнений `BaseRepository[T]` і репозиторії із запитами пошуку.
- `app/patterns/` — реалізації шаблонів проектування.
- `app/services/` — сервіси предметної області та фасад `FleetFacade`.
- `app/api/` — REST API `/api/v1`, `app/web/` — клієнтська частина, `app/admin/` — адмін-панель.
- `app/seed.py` — генерація демо-даних, `tests/` — тести.

### Шаблони проектування GoF

| Шаблон | Де | Навіщо |
|---|---|---|
| **State** | [`patterns/vehicle_state.py`](app/patterns/vehicle_state.py) | Стани автомобіля (доступний, у рейсі, на ТО, списаний) і дозволені переходи між ними |
| **Factory Method** | [`patterns/vehicle_factory.py`](app/patterns/vehicle_factory.py) | Створення авто за типом: кожна фабрика задає категорію прав і перевіряє специфічні поля |
| **Strategy** | [`patterns/maintenance_strategy.py`](app/patterns/maintenance_strategy.py) | Алгоритм планування ТО: за пробігом, за часом, комбінований; обирається в налаштуваннях |
| **Chain of Responsibility** | [`patterns/trip_validation.py`](app/patterns/trip_validation.py) | Послідовна перевірка допуску до поїздки; кожна ланка відповідає за одне правило |
| **Observer** | [`patterns/observer.py`](app/patterns/observer.py) | Шина подій: сервіси публікують події, спостерігачі ведуть журнал і створюють сповіщення |
| **Singleton** | [`patterns/singleton.py`](app/patterns/singleton.py) | Єдиний екземпляр шини подій `EventBus` |
| **Builder** | [`patterns/report_builder.py`](app/patterns/report_builder.py) | Покрокове складання звіту: колонки, рядки, підсумки, графік |
| **Template Method** | [`patterns/reports.py`](app/patterns/reports.py) | Спільний алгоритм побудови звітів; підкласи визначають лише власні кроки |
| **Adapter** | [`patterns/report_export.py`](app/patterns/report_export.py) | Приведення звіту до форматів CSV і JSON через спільний інтерфейс експорту |
| **Facade** | [`services/fleet_facade.py`](app/services/fleet_facade.py) | Єдина точка входу до сервісів для REST API, веб-інтерфейсу та адмінки |

Також застосовано принципи GRASP (Information Expert, Controller, Pure Fabrication, Low Coupling, Indirection)
і SOLID: сервіси отримують залежності через конструктор, нові стратегії, перевірки та формати
експорту додаються без зміни наявного коду.

## REST API

Базова адреса `/api/v1`, формат JSON, авторизація сесійна (cookie після `POST /auth/login`).

| Ресурс | Ендпоінти |
|---|---|
| Авторизація | `POST /auth/login`, `POST /auth/logout`, `GET /auth/me` |
| Автомобілі | `GET/POST /vehicles`, `GET/PUT/DELETE /vehicles/{id}`, `POST /vehicles/{id}/decommission`, `GET /vehicles/{id}/trips` |
| Водії | `GET/POST /drivers`, `GET/PUT/DELETE /drivers/{id}` |
| Поїздки | `GET/POST /trips`, `GET /trips/{id}`, `POST /trips/{id}/start\|complete\|cancel` |
| ТО | `GET/POST /maintenance`, `GET /maintenance/forecast`, `POST /maintenance/{id}/start\|complete` |
| Витрати | `GET/POST /expenses`, `DELETE /expenses/{id}`, `GET/POST /insurance` |
| Сповіщення | `GET /notifications`, `POST /notifications/check`, `POST /notifications/read`, `POST /notifications/{id}/read` |
| Звіти | `GET /reports`, `GET /reports/{code}?from=&to=&format=json\|csv` |
| Адміністрування | `GET/PUT /settings`, `GET/POST /users`, `GET/PUT/DELETE /users/{id}` |
| Інше | `GET /dashboard`, `GET /api/health` |

Приклад:

```bash
curl -c cookies.txt -H "Content-Type: application/json" \
     -d '{"username": "manager", "password": "manager123"}' \
     http://127.0.0.1:5050/api/v1/auth/login

curl -b cookies.txt "http://127.0.0.1:5050/api/v1/maintenance/forecast"
curl -b cookies.txt -OJ "http://127.0.0.1:5050/api/v1/reports/costs?format=csv"
```

Помилки повертаються як `{"error": "опис"}` з кодами 400, 401, 403 або 404.
