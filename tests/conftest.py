from datetime import date

import pytest

from app import create_app
from config import TestConfig


@pytest.fixture
def app():
    """Порожня система з базою в пам'яті."""
    return create_app(TestConfig)


@pytest.fixture
def ctx(app):
    """Контекст застосунку для тестів сервісів і патернів."""
    with app.app_context():
        yield app


@pytest.fixture
def seeded(app):
    """Система з демонстраційними даними (8 авто, 6 водіїв, ~245 поїздок)."""
    from app.seed import create_demo_data
    with app.app_context():
        create_demo_data(date.today())
    return app


@pytest.fixture
def seeded_ctx(seeded):
    with seeded.app_context():
        yield seeded


@pytest.fixture
def client(seeded):
    return seeded.test_client()


@pytest.fixture
def login(client):
    """login("manager") — вхід через REST API, повертає тестовий клієнт."""
    def _login(username, password=None):
        client.post("/api/v1/auth/logout")
        response = client.post("/api/v1/auth/login",
                               json={"username": username, "password": password or username + "123"})
        assert response.status_code == 200, response.get_json()
        return client
    return _login
