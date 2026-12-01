from flask import flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from app.models import Role
from app.repositories import UserRepository
from app.services.fleet_facade import get_facade
from app.web import web_bp


@web_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("web.index"))
    if request.method == "POST":
        user = UserRepository().by_username(request.form.get("username", "").strip())
        if user and user.check_password(request.form.get("password", "")):
            login_user(user, remember=bool(request.form.get("remember")))
            next_url = request.args.get("next")
            return redirect(next_url if next_url and next_url.startswith("/") else url_for("web.index"))
        flash("Невірний логін або пароль", "danger")
    return render_template("web/login.html")


@web_bp.post("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("web.login"))


@web_bp.get("/")
@login_required
def index():
    if current_user.role == Role.DRIVER.value:
        return redirect(url_for("web.trips"))
    return render_template("web/dashboard.html", stats=get_facade().dashboard())
