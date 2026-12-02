"""Сторінки помилок для веб-інтерфейсу (для /api/ відповіді лишаються JSON)."""
from flask import jsonify, redirect, render_template, request, url_for
from werkzeug.exceptions import HTTPException

from app.auth import is_api_request
from app.services import NotFoundError

MESSAGES = {
    403: ("Доступ заборонено", "Ваша роль не має прав на цю сторінку."),
    404: ("Сторінку не знайдено", "Можливо, запис було видалено або адреса неправильна."),
    405: ("Метод не дозволено", "Ця дія виконується лише через форму."),
}


def register(app):
    @app.errorhandler(HTTPException)
    def http_error(exc: HTTPException):
        if is_api_request():
            return jsonify(error=exc.description), exc.code
        if exc.code == 401:
            return redirect(url_for("web.login", next=request.path))
        title, text = MESSAGES.get(exc.code, (exc.name, exc.description))
        return render_template("errors.html", code=exc.code, title=title, text=text), exc.code

    @app.errorhandler(NotFoundError)
    def not_found(exc: NotFoundError):
        if is_api_request():
            return jsonify(error=str(exc)), 404
        return render_template("errors.html", code=404, title="Не знайдено", text=str(exc)), 404
