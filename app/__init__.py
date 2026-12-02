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

    from app.api import api_bp
    from app.web import errors, filters, web_bp
    app.register_blueprint(api_bp)
    app.register_blueprint(web_bp)
    from app.admin import admin_bp
    app.register_blueprint(admin_bp)
    filters.register(app)
    errors.register(app)

    from app import seed
    seed.register(app)

    @login_manager.unauthorized_handler
    def unauthorized():
        from flask import abort, redirect, request, url_for
        from app.auth import is_api_request
        if is_api_request():
            abort(401)
        return redirect(url_for("web.login", next=request.path))

    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    return app
