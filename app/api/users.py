"""Керування користувачами (лише адміністратор)."""
from flask import jsonify
from flask_login import current_user

from app.api import api_bp
from app.api.helpers import dump, payload
from app.auth import admin_required
from app.services.fleet_facade import get_facade


@api_bp.get("/users")
@admin_required
def list_users():
    return jsonify(dump(get_facade().users.list()))


@api_bp.post("/users")
@admin_required
def create_user():
    return jsonify(get_facade().users.create(payload()).to_dict()), 201


@api_bp.get("/users/<int:user_id>")
@admin_required
def get_user(user_id):
    return jsonify(get_facade().users.get(user_id).to_dict())


@api_bp.put("/users/<int:user_id>")
@admin_required
def update_user(user_id):
    return jsonify(get_facade().users.update(user_id, payload(), acting_user=current_user).to_dict())


@api_bp.delete("/users/<int:user_id>")
@admin_required
def delete_user(user_id):
    get_facade().users.delete(user_id, acting_user=current_user)
    return "", 204
