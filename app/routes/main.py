"""Public landing, dashboard, notifications (FR8)."""
from __future__ import annotations

from flask import Blueprint, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ..extensions import db
from ..models import (
    Announcement,
    Club,
    Event,
    EVENT_PUBLISHED,
    Notification,
    Registration,
    ROLE_ADMIN,
    ROLE_ORGANIZER,
)

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    upcoming = (
        Event.query.filter_by(status=EVENT_PUBLISHED, is_removed=False)
        .order_by(Event.starts_at.asc())
        .limit(6)
        .all()
    )
    clubs = (
        Club.query.filter_by(is_removed=False)
        .order_by(Club.created_at.desc())
        .limit(6)
        .all()
    )
    return render_template("index.html", upcoming=upcoming, clubs=clubs)


@main_bp.route("/dashboard")
@login_required
def dashboard():
    if current_user.role == ROLE_ADMIN:
        return redirect(url_for("admin.dashboard"))

    my_registrations = (
        Registration.query.filter_by(user_id=current_user.id, cancelled=False)
        .join(Event)
        .filter(Event.is_removed == False)  # noqa: E712
        .order_by(Event.starts_at.asc())
        .all()
    )

    my_clubs, my_events = [], []
    if current_user.role == ROLE_ORGANIZER:
        my_clubs = Club.query.filter_by(owner_id=current_user.id, is_removed=False).all()
        my_events = (
            Event.query.filter(
                Event.club_id.in_([c.id for c in my_clubs] or [-1]),
                Event.is_removed == False,  # noqa: E712
            )
            .order_by(Event.starts_at.asc())
            .all()
        )

    recent_announcements = (
        Announcement.query.filter_by(is_removed=False)
        .order_by(Announcement.created_at.desc())
        .limit(5)
        .all()
    )

    return render_template(
        "dashboard.html",
        my_registrations=my_registrations,
        my_clubs=my_clubs,
        my_events=my_events,
        recent_announcements=recent_announcements,
    )


@main_bp.route("/notifications")
@login_required
def notifications():
    items = (
        Notification.query.filter_by(user_id=current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(50)
        .all()
    )
    # mark all as read on view (FR8)
    Notification.query.filter_by(user_id=current_user.id, is_read=False).update(
        {"is_read": True}
    )
    db.session.commit()
    return render_template("notifications.html", items=items)


@main_bp.route("/notifications/clear", methods=["POST"])
@login_required
def notifications_clear():
    Notification.query.filter_by(user_id=current_user.id).delete()
    db.session.commit()
    return redirect(url_for("main.notifications"))
