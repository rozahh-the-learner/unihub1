"""Club discovery and management (FR2, FR3, FR9, FR10 reporting)."""
from __future__ import annotations

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import or_

from ..extensions import db
from ..forms import ClubForm, ReportForm, SearchForm
from ..models import (
    Club,
    Event,
    EVENT_PUBLISHED,
    Report,
    ROLE_ADMIN,
    ROLE_ORGANIZER,
)
from ..utils import role_required

clubs_bp = Blueprint("clubs", __name__)


@clubs_bp.route("/")
def index():
    """Browse clubs with keyword + category filter (FR2, FR9)."""
    form = SearchForm(request.args, meta={"csrf": False})
    page = max(int(request.args.get("page", 1) or 1), 1)
    q = (request.args.get("q") or "").strip()
    cat = (request.args.get("category") or "").strip()

    query = Club.query.filter_by(is_removed=False)
    if q:
        like = f"%{q}%"
        query = query.filter(or_(Club.name.ilike(like), Club.description.ilike(like)))
    if cat:
        query = query.filter(Club.category == cat)

    pagination = query.order_by(Club.name.asc()).paginate(page=page, per_page=12, error_out=False)
    return render_template(
        "clubs/index.html",
        pagination=pagination,
        clubs=pagination.items,
        form=form,
        q=q,
        cat=cat,
    )


@clubs_bp.route("/<int:club_id>")
def detail(club_id: int):
    club = Club.query.get_or_404(club_id)
    if club.is_removed and (not current_user.is_authenticated or current_user.role != ROLE_ADMIN):
        abort(404)
    upcoming = (
        club.events.filter_by(status=EVENT_PUBLISHED, is_removed=False)
        .order_by(Event.starts_at.asc())
        .all()
    )
    return render_template("clubs/detail.html", club=club, upcoming=upcoming)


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


@clubs_bp.route("/<int:club_id>/report", methods=["GET", "POST"])
@login_required
def report(club_id: int):
    club = Club.query.get_or_404(club_id)
    form = ReportForm()
    if form.validate_on_submit():
        db.session.add(
            Report(
                reporter_id=current_user.id,
                target_type="club",
                target_id=club.id,
                reason=form.reason.data.strip(),
            )
        )
        db.session.commit()
        flash("Report submitted to administrators.", "info")
        return redirect(url_for("clubs.detail", club_id=club.id))
    return render_template("report.html", form=form, target=f"club: {club.name}")
