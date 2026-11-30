"""Application Factory: створює та налаштовує екземпляр Flask."""
import os

from flask import Flask

from config import Config
from app.extensions import db, login_manager


def create_app(config_class=Config):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)
    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)

    from app import models  # noqa: F401  реєстрація моделей у metadata

    with app.app_context():
        db.create_all()

    from app.events import init_event_bus
    init_event_bus()

    @app.get("/health")
    def health():
        return {"status": "ok"}

    return app
