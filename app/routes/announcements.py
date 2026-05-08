"""Announcements (FR7) with notification fan-out (FR8) and reports (FR10)."""
from __future__ import annotations

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ..extensions import db
from ..forms import AnnouncementForm, ReportForm
from ..models import (
    Announcement,
    Club,
    Event,
    Registration,
    Report,
    ROLE_ADMIN,
    ROLE_ORGANIZER,
)
from ..utils import notify_users, role_required

announcements_bp = Blueprint("announcements", __name__)


@announcements_bp.route("/")
def index():
    page = max(int(request.args.get("page", 1) or 1), 1)
    pagination = (
        Announcement.query.filter_by(is_removed=False)
        .order_by(Announcement.created_at.desc())
        .paginate(page=page, per_page=15, error_out=False)
    )
    return render_template(
        "announcements/index.html",
        pagination=pagination,
        items=pagination.items,
    )


@announcements_bp.route("/new/<int:club_id>", methods=["GET", "POST"])
@role_required(ROLE_ORGANIZER, ROLE_ADMIN)
def create(club_id: int):
    club = Club.query.get_or_404(club_id)
    if current_user.role != ROLE_ADMIN and club.owner_id != current_user.id:
        abort(403)

    form = AnnouncementForm()
    form.event_id.choices = [(0, "— No related event —")] + [
        (e.id, e.title)
        for e in club.events.filter_by(is_removed=False).order_by(Event.starts_at.desc()).all()
    ]
    if form.validate_on_submit():
        eid = form.event_id.data or 0
        ann = Announcement(
            title=form.title.data.strip(),
            body=form.body.data.strip(),
            club_id=club.id,
            event_id=eid if eid > 0 else None,
        )
        db.session.add(ann)
        db.session.commit()

        # FR8: notify everyone registered to any of the club's events.
        recipients = {
            r.user_id
            for e in club.events.filter_by(is_removed=False)
            for r in e.registrations.filter_by(cancelled=False)
        }
        if recipients:
            notify_users(
                recipients,
                f"New announcement from {club.name}: {ann.title}",
                link=url_for("announcements.detail", ann_id=ann.id),
            )
        flash("Announcement published.", "success")
        return redirect(url_for("announcements.detail", ann_id=ann.id))

    return render_template("announcements/form.html", form=form, club=club)


@announcements_bp.route("/<int:ann_id>")
def detail(ann_id: int):
    ann = Announcement.query.get_or_404(ann_id)
    if ann.is_removed and (not current_user.is_authenticated or current_user.role != ROLE_ADMIN):
        abort(404)
    return render_template("announcements/detail.html", a=ann)


@announcements_bp.route("/<int:ann_id>/report", methods=["GET", "POST"])
@login_required
def report(ann_id: int):
    ann = Announcement.query.get_or_404(ann_id)
    form = ReportForm()
    if form.validate_on_submit():
        db.session.add(
            Report(
                reporter_id=current_user.id,
                target_type="announcement",
                target_id=ann.id,
                reason=form.reason.data.strip(),
            )
        )
        db.session.commit()
        flash("Report submitted.", "info")
        return redirect(url_for("announcements.detail", ann_id=ann.id))
    return render_template("report.html", form=form, target=f"announcement: {ann.title}")
