"""Тести веб-інтерфейсу та адмін-панелі."""
import pytest


def web_login(client, username):
    client.post("/logout")
    return client.post("/login", data={"username": username, "password": username + "123"})


def test_login_page_and_redirect(client):
    assert client.get("/login").status_code == 200
    response = client.get("/vehicles")
    assert response.status_code == 302 and "/login?next=/vehicles" in response.location


def test_wrong_password(client):
    response = client.post("/login", data={"username": "admin", "password": "x"})
    assert response.status_code == 200 and "Невірний" in response.get_data(as_text=True)


STAFF_PAGES = ["/", "/vehicles", "/vehicles/1", "/vehicles/new", "/drivers", "/drivers/1",
               "/trips", "/maintenance", "/expenses", "/notifications", "/reports/utilization",
               "/reports/costs", "/reports/usage"]


@pytest.mark.parametrize("page", STAFF_PAGES)
def test_manager_pages(client, page):
    web_login(client, "manager")
    assert client.get(page).status_code == 200


@pytest.mark.parametrize("page, expected", [
    ("/trips", 200), ("/notifications", 200), ("/vehicles", 403), ("/drivers", 403),
    ("/maintenance", 403), ("/expenses", 403), ("/reports/costs", 403), ("/admin/", 403),
])
def test_driver_access(client, page, expected):
    web_login(client, "driver")
    assert client.get(page).status_code == expected


def test_driver_home_redirects_to_trips(client):
    web_login(client, "driver")
    assert client.get("/").location.endswith("/trips")


@pytest.mark.parametrize("page", ["/admin/", "/admin/settings", "/admin/users/new"])
def test_admin_pages(client, page):
    web_login(client, "manager")
    assert client.get(page).status_code == 403
    web_login(client, "admin")
    assert client.get(page).status_code == 200


def test_missing_record_gives_404_page(client):
    web_login(client, "manager")
    response = client.get("/vehicles/9999")
    assert response.status_code == 404 and "не знайдено" in response.get_data(as_text=True)


def test_plan_trip_shows_admission_error(client):
    web_login(client, "manager")
    from app.models import Driver, Vehicle
    with client.application.app_context():
        truck = Vehicle.query.filter_by(plate_number="BC3001AC").one().id
        driver = Driver.query.filter(Driver.full_name.startswith("Шевчук")).one().id
    response = client.post("/trips", data={"vehicle_id": truck, "driver_id": driver,
                                           "route": "Львів – Київ"}, follow_redirects=True)
    assert "ТО для MAN" in response.get_data(as_text=True)


def test_report_csv_download(client):
    web_login(client, "manager")
    response = client.get("/reports/usage/export?format=csv")
    assert response.status_code == 200
    assert "attachment" in response.headers["Content-Disposition"]


def test_admin_creates_user(client):
    web_login(client, "admin")
    response = client.post("/admin/users/new", data={"username": "new_manager", "role": "manager",
                                                     "password": "secret1"}, follow_redirects=True)
    assert "створено" in response.get_data(as_text=True)
    client.post("/logout")
    assert client.post("/login", data={"username": "new_manager",
                                       "password": "secret1"}).status_code == 302
