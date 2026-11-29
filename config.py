"""Конфігурація застосунку для різних середовищ."""
import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-me")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", "sqlite:///" + os.path.join(BASE_DIR, "instance", "fleet.db")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    # За скільки днів до події (ТО, страховка, медогляд) надсилати сповіщення
    NOTIFY_DAYS_BEFORE = int(os.environ.get("NOTIFY_DAYS_BEFORE", 14))
    # Інтервал ТО за пробігом (км)
    SERVICE_INTERVAL_KM = int(os.environ.get("SERVICE_INTERVAL_KM", 15000))
    # Інтервал ТО за часом (днів)
    SERVICE_INTERVAL_DAYS = int(os.environ.get("SERVICE_INTERVAL_DAYS", 365))


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False
