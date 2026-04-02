"""Club discovery and management."""
from __future__ import annotations

from flask import Blueprint, abort, flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from ..extensions import db
from ..forms import ClubForm
from ..models import Club, ROLE_ADMIN, ROLE_ORGANIZER
from ..utils import role_required

clubs_bp = Blueprint("clubs", __name__)


@clubs_bp.route("/")
def index():
    clubs = Club.query.order_by(Club.name.asc()).all()
    return render_template("clubs/index.html", clubs=clubs)


@clubs_bp.route("/<int:club_id>")
def detail(club_id: int):
    club = Club.query.get_or_404(club_id)
    return render_template("clubs/detail.html", club=club)


@clubs_bp.route("/new", methods=["GET", "POST"])
@role_required(ROLE_ORGANIZER, ROLE_ADMIN)
def create():
    form = ClubForm()
    if form.validate_on_submit():
        if Club.query.filter_by(name=form.name.data.strip()).first():
            flash("A club with that name already exists.", "danger")
        else:
            club = Club(
                name=form.name.data.strip(),
                category=form.category.data,
                description=form.description.data.strip(),
                owner_id=current_user.id,
            )
            db.session.add(club)
            db.session.commit()
            flash("Club created.", "success")
            return redirect(url_for("clubs.detail", club_id=club.id))
    return render_template("clubs/form.html", form=form, mode="Create")


@clubs_bp.route("/<int:club_id>/edit", methods=["GET", "POST"])
@login_required
def edit(club_id: int):
    club = Club.query.get_or_404(club_id)
    if current_user.role != ROLE_ADMIN and club.owner_id != current_user.id:
        abort(403)
    form = ClubForm(obj=club)
    if form.validate_on_submit():
        club.name = form.name.data.strip()
        club.category = form.category.data
        club.description = form.description.data.strip()
        db.session.commit()
        flash("Club updated.", "success")
        return redirect(url_for("clubs.detail", club_id=club.id))
    return render_template("clubs/form.html", form=form, mode="Edit", club=club)
