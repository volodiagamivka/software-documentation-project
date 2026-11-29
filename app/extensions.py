"""Спільні екземпляри розширень Flask (ініціалізуються в app factory)."""
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = "web.login"
login_manager.login_message = "Увійдіть, щоб продовжити."
