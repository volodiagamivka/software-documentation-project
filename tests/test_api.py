"""Тести REST API /api/v1."""
import pytest

VIN = "WVWZZZ1KZ6W000002"


def test_health(client):
    assert client.get("/api/health").get_json() == {"status": "ok"}


def test_requires_login(client):
    response = client.get("/api/v1/vehicles")
    assert response.status_code == 401 and "error" in response.get_json()


def test_bad_credentials(client):
    assert client.post("/api/v1/auth/login",
                       json={"username": "admin", "password": "nope"}).status_code == 401


def test_me(login):
    client = login("manager")
    assert client.get("/api/v1/auth/me").get_json()["role"] == "manager"


@pytest.mark.parametrize("user, method, url, expected", [
    ("manager", "get", "/api/v1/vehicles", 200),
    ("manager", "get", "/api/v1/reports", 200),
    ("manager", "get", "/api/v1/settings", 403),
    ("manager", "get", "/api/v1/users", 403),
    ("manager", "delete", "/api/v1/vehicles/1", 403),
    ("driver", "get", "/api/v1/vehicles", 200),     # читати можна (своє авто)
    ("driver", "post", "/api/v1/vehicles", 403),    # змінювати — ні
    ("driver", "get", "/api/v1/dashboard", 403),
    ("driver", "get", "/api/v1/trips", 200),
    ("driver", "get", "/api/v1/notifications", 200),
    ("admin", "get", "/api/v1/settings", 200),
    ("admin", "get", "/api/v1/users", 200),
])
def test_role_access(login, user, method, url, expected):
    assert getattr(login(user), method)(url).status_code == expected


def test_vehicle_crud(login):
    client = login("admin")
    data = {"vehicle_type": "car", "make": "Skoda", "model": "Fabia", "year": 2023,
            "vin": VIN, "plate_number": "BC9999AA", "mileage": 100}
    created = client.post("/api/v1/vehicles", json=data)
    assert created.status_code == 201
    vehicle_id = created.get_json()["id"]
    assert client.put(f"/api/v1/vehicles/{vehicle_id}", json={"mileage": 50}).status_code == 400
    assert client.put(f"/api/v1/vehicles/{vehicle_id}",
                      json={"mileage": 500}).get_json()["mileage"] == 500
    assert client.post("/api/v1/vehicles", json=data).status_code == 400  # той самий VIN
    assert client.delete(f"/api/v1/vehicles/{vehicle_id}").status_code == 204
    assert client.get(f"/api/v1/vehicles/{vehicle_id}").status_code == 404


def test_invalid_vehicle(login):
    response = login("manager").post("/api/v1/vehicles", json={
        "vehicle_type": "truck", "make": "MAN", "model": "X", "year": 2020, "vin": VIN,
        "plate_number": "BC1"})
    assert response.status_code == 400 and "вантажопідйомність" in response.get_json()["error"]


def test_driver_sees_only_own_trips(login):
    client = login("driver")
    me = client.get("/api/v1/auth/me").get_json()
    trips = client.get("/api/v1/trips").get_json()
    assert trips and {t["driver_id"] for t in trips} == {me["driver_id"]}


def test_report_export(login):
    client = login("manager")
    report = client.get("/api/v1/reports/utilization").get_json()
    assert report["code"] == "utilization" and report["rows"]
    csv = client.get("/api/v1/reports/costs?format=csv")
    assert csv.status_code == 200 and csv.mimetype == "text/csv"
    assert client.get("/api/v1/reports/costs?format=xml").status_code == 400
    assert client.get("/api/v1/reports/unknown").status_code == 404


def test_settings_update(login):
    client = login("admin")
    response = client.put("/api/v1/settings", json={"service_interval_km": "10000"})
    values = {s["key"]: s["value"] for s in response.get_json()}
    assert values["service_interval_km"] == 10000
    assert client.put("/api/v1/settings", json={"bogus": 1}).status_code == 400
