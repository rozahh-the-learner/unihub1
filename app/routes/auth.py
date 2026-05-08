"""Authentication, registration, profile management (FR1, NFR3)."""
from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from ..extensions import db
from ..forms import LoginForm, ProfileForm, RegisterForm
from ..models import User

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    form = RegisterForm()
    if form.validate_on_submit():
        if User.query.filter_by(email=form.email.data.lower()).first():
            flash("An account with that email already exists.", "danger")
        else:
            user = User(
                full_name=form.full_name.data.strip(),
                email=form.email.data.lower().strip(),
                role=form.role.data,
            )
            user.set_password(form.password.data)
            db.session.add(user)
            db.session.commit()
            login_user(user)
            flash("Welcome to UniHub!", "success")
            return redirect(url_for("main.dashboard"))
    return render_template("auth/register.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("main.dashboard"))

    form = LoginForm()
    if form.validate_on_submit():
        email = (form.email.data or "").strip().lower()
        password = (form.password.data or "").strip()
        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            if not user.is_active_account:
                flash("This account has been disabled. Contact an administrator.", "danger")
            else:
                login_user(user, remember=form.remember.data)
                flash(f"Signed in as {user.full_name}.", "success")
                next_url = request.args.get("next") or url_for("main.dashboard")
                return redirect(next_url)
        else:
            flash("Invalid email or password.", "danger")
    elif request.method == "POST":
        # Form did not validate. Surface a single, plain-English message so the
        # page never silently refreshes (the most common cause is an expired
        # CSRF token after the tab was left open for a long time).
        flash(
            "Could not sign you in. Please try again — if the page was open "
            "for a while, refresh and re-enter your credentials.",
            "warning",
        )
    return render_template("auth/login.html", form=form)


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Signed out.", "info")
    return redirect(url_for("main.index"))


@auth_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    form = ProfileForm(obj=current_user)
    if form.validate_on_submit():
        current_user.full_name = form.full_name.data.strip()
        current_user.bio = (form.bio.data or "").strip()
        if form.new_password.data:
            current_user.set_password(form.new_password.data)
        db.session.commit()
        flash("Profile updated.", "success")
        return redirect(url_for("auth.profile"))
    return render_template("auth/profile.html", form=form)
