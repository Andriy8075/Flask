from flask import Blueprint, redirect, render_template, request, session, url_for

from auth import get_password_hash, verify_password
from db import get_db
from forms import LoginForm, RegisterForm

user_bp = Blueprint("user", __name__)


@user_bp.route("/register", methods=["GET", "POST"])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        email = (form.email.data or "").strip().lower()
        if not email:
            return (
                render_template("register.html", form=form, error="Email is required."),
                400,
            )

        db = get_db()
        if db.users.find_one({"email": email}):
            return (
                render_template(
                    "register.html",
                    form=form,
                    error="A user with this email already exists.",
                ),
                400,
            )

        is_first_user = db.users.count_documents({}) == 0
        role = "admin" if is_first_user else "user"
        result = db.users.insert_one(
            {
                "email": email,
                "hashed_password": get_password_hash(form.password.data),
                "role": role,
            }
        )
        session["user_id"] = str(result.inserted_id)
        return redirect(url_for("campaign.index"), code=303)

    if request.method == "POST":
        return render_template("register.html", form=form), 400
    return render_template("register.html", form=form)


@user_bp.route("/login", methods=["GET", "POST"])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        email = (form.email.data or "").strip().lower()
        user = get_db().users.find_one({"email": email})
        if not user or not verify_password(form.password.data, user["hashed_password"]):
            return (
                render_template(
                    "login.html",
                    form=form,
                    error="Incorrect email or password.",
                ),
                400,
            )
        session["user_id"] = str(user["_id"])
        return redirect(url_for("campaign.index"), code=303)

    if request.method == "POST":
        return render_template("login.html", form=form), 400
    return render_template("login.html", form=form)


@user_bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("campaign.index"), code=303)
