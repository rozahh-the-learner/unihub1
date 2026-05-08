"""Event CRUD, registration, participant lists, search (FR4-FR6, FR9, FR10)."""
from __future__ import annotations

from datetime import datetime

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import or_

from ..extensions import db
from ..forms import EventForm, ReportForm, SearchForm
from ..models import (
    Club,
    Event,
    EVENT_CANCELLED,
    EVENT_PUBLISHED,
    Registration,
    Report,
    ROLE_ADMIN,
    ROLE_ORGANIZER,
    ROLE_STUDENT,
)
from ..utils import notify_users, role_required

events_bp = Blueprint("events", __name__)


@events_bp.route("/")
def index():
    form = SearchForm(request.args, meta={"csrf": False})
    page = max(int(request.args.get("page", 1) or 1), 1)
    q = (request.args.get("q") or "").strip()
    cat = (request.args.get("category") or "").strip()
    when = (request.args.get("when") or "").strip()  # 'upcoming' | 'past' | ''

    query = Event.query.filter(Event.is_removed == False, Event.status == EVENT_PUBLISHED).join(Club)  # noqa: E712
    if q:
        like = f"%{q}%"
        query = query.filter(
            or_(Event.title.ilike(like), Event.description.ilike(like), Club.name.ilike(like))
        )
    if cat:
        query = query.filter(Club.category == cat)
    if when == "upcoming" or when == "":
        query = query.filter(Event.starts_at >= datetime.utcnow())
    elif when == "past":
        query = query.filter(Event.starts_at < datetime.utcnow())

    pagination = query.order_by(Event.starts_at.asc()).paginate(
        page=page, per_page=12, error_out=False
    )
    return render_template(
        "events/index.html",
        pagination=pagination,
        events=pagination.items,
        form=form,
        q=q,
        cat=cat,
        when=when or "upcoming",
    )


@events_bp.route("/<int:event_id>")
def detail(event_id: int):
    event = Event.query.get_or_404(event_id)
    if event.is_removed and (not current_user.is_authenticated or current_user.role != ROLE_ADMIN):
        abort(404)
    is_registered = False
    if current_user.is_authenticated:
        is_registered = (
            Registration.query.filter_by(
                user_id=current_user.id, event_id=event.id, cancelled=False
            ).first()
            is not None
        )
    return render_template("events/detail.html", event=event, is_registered=is_registered)


@events_bp.route("/new", methods=["GET", "POST"])
@role_required(ROLE_ORGANIZER, ROLE_ADMIN)
def create():
    clubs = Club.query.filter_by(is_removed=False)
    if current_user.role != ROLE_ADMIN:
        clubs = clubs.filter_by(owner_id=current_user.id)
    clubs = clubs.order_by(Club.name.asc()).all()
    if not clubs:
        flash("Create a club before adding events.", "warning")
        return redirect(url_for("clubs.create"))

    form = EventForm()
    if form.validate_on_submit():
        club_id = int(request.form.get("club_id", 0))
        club = Club.query.get(club_id)
        if not club or (current_user.role != ROLE_ADMIN and club.owner_id != current_user.id):
            abort(403)
        event = Event(
            title=form.title.data.strip(),
            description=form.description.data.strip(),
            location=form.location.data.strip(),
            starts_at=form.starts_at.data,
            capacity=form.capacity.data,
            status=form.status.data,
            club_id=club.id,
        )
        db.session.add(event)
        db.session.commit()
        flash("Event created.", "success")
        return redirect(url_for("events.detail", event_id=event.id))

    return render_template("events/form.html", form=form, clubs=clubs, mode="Create")


@events_bp.route("/<int:event_id>/edit", methods=["GET", "POST"])
@login_required
def edit(event_id: int):
    event = Event.query.get_or_404(event_id)
    if current_user.role != ROLE_ADMIN and event.club.owner_id != current_user.id:
        abort(403)

    form = EventForm(obj=event)
    if form.validate_on_submit():
        prev_status = event.status
        event.title = form.title.data.strip()
        event.description = form.description.data.strip()
        event.location = form.location.data.strip()
        event.starts_at = form.starts_at.data
        event.capacity = form.capacity.data
        event.status = form.status.data
        db.session.commit()

        # FR8: notify registered students of event changes (status flips, edits).
        attendees = [r.user_id for r in event.registrations.filter_by(cancelled=False)]
        if attendees:
            if prev_status != event.status and event.status == EVENT_CANCELLED:
                msg = f"Event '{event.title}' was cancelled by the organizer."
            else:
                msg = f"Event '{event.title}' was updated. Check the new details."
            notify_users(attendees, msg, link=url_for("events.detail", event_id=event.id))

        flash("Event updated.", "success")
        return redirect(url_for("events.detail", event_id=event.id))

    return render_template("events/form.html", form=form, mode="Edit", event=event)


@events_bp.route("/<int:event_id>/publish", methods=["POST"])
@login_required
def publish(event_id: int):
    event = Event.query.get_or_404(event_id)
    if current_user.role != ROLE_ADMIN and event.club.owner_id != current_user.id:
        abort(403)
    event.status = EVENT_PUBLISHED
    db.session.commit()
    flash("Event published.", "success")
    return redirect(url_for("events.detail", event_id=event.id))


@events_bp.route("/<int:event_id>/cancel", methods=["POST"])
@login_required
def cancel(event_id: int):
    event = Event.query.get_or_404(event_id)
    if current_user.role != ROLE_ADMIN and event.club.owner_id != current_user.id:
        abort(403)
    event.status = EVENT_CANCELLED
    db.session.commit()
    attendees = [r.user_id for r in event.registrations.filter_by(cancelled=False)]
    if attendees:
        notify_users(
            attendees,
            f"Event '{event.title}' was cancelled.",
            link=url_for("events.detail", event_id=event.id),
        )
    flash("Event cancelled.", "warning")
    return redirect(url_for("events.detail", event_id=event.id))


@events_bp.route("/<int:event_id>/register", methods=["POST"])
@login_required
def register(event_id: int):
    """Student RSVP (FR5)."""
    event = Event.query.get_or_404(event_id)
    if not event.is_open:
        flash("This event is not open for registration.", "warning")
        return redirect(url_for("events.detail", event_id=event.id))

    existing = Registration.query.filter_by(
        user_id=current_user.id, event_id=event.id
    ).first()
    if existing:
        if existing.cancelled:
            existing.cancelled = False
        else:
            flash("You are already registered.", "info")
            return redirect(url_for("events.detail", event_id=event.id))
    else:
        db.session.add(Registration(user_id=current_user.id, event_id=event.id))
    db.session.commit()
    flash(f"You are registered for '{event.title}'.", "success")
    return redirect(url_for("events.detail", event_id=event.id))


@events_bp.route("/<int:event_id>/unregister", methods=["POST"])
@login_required
def unregister(event_id: int):
    reg = Registration.query.filter_by(
        user_id=current_user.id, event_id=event_id, cancelled=False
    ).first()
    if reg:
        reg.cancelled = True
        db.session.commit()
        flash("Registration cancelled.", "info")
    return redirect(url_for("events.detail", event_id=event_id))


@events_bp.route("/<int:event_id>/participants")
@login_required
def participants(event_id: int):
    """Organizer view of participant list (FR6)."""
    event = Event.query.get_or_404(event_id)
    if current_user.role != ROLE_ADMIN and event.club.owner_id != current_user.id:
        abort(403)
    regs = (
        event.registrations.filter_by(cancelled=False)
        .order_by(Registration.registered_at.asc())
        .all()
    )
    return render_template("events/participants.html", event=event, regs=regs)


@events_bp.route("/<int:event_id>/report", methods=["GET", "POST"])
@login_required
def report(event_id: int):
    event = Event.query.get_or_404(event_id)
    form = ReportForm()
    if form.validate_on_submit():
        db.session.add(
            Report(
                reporter_id=current_user.id,
                target_type="event",
                target_id=event.id,
                reason=form.reason.data.strip(),
            )
        )
        db.session.commit()
        flash("Report submitted to administrators.", "info")
        return redirect(url_for("events.detail", event_id=event.id))
    return render_template("report.html", form=form, target=f"event: {event.title}")
