from flask import jsonify
from flask_login import current_user, login_required, login_user, logout_user

from app.api import api_bp
from app.api.helpers import payload
from app.repositories import UserRepository


@api_bp.post("/auth/login")
def login():
    data = payload()
    user = UserRepository().by_username((data.get("username") or "").strip())
    if user is None or not user.check_password(data.get("password") or ""):
        return jsonify(error="Невірний логін або пароль"), 401
    login_user(user)
    return jsonify(user.to_dict())


@api_bp.post("/auth/logout")
@login_required
def logout():
    logout_user()
    return jsonify(status="ok")


@api_bp.get("/auth/me")
@login_required
def me():
    return jsonify(current_user.to_dict())
