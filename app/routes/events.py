"""Event listing, detail, create, edit, publish, cancel."""
from __future__ import annotations

from datetime import datetime

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ..extensions import db
from ..forms import EventForm
from ..models import (
    Club,
    Event,
    EVENT_CANCELLED,
    EVENT_PUBLISHED,
    Registration,
    ROLE_ADMIN,
    ROLE_ORGANIZER,
)
from ..utils import role_required

events_bp = Blueprint("events", __name__)


@events_bp.route("/")
def index():
    events = (
        Event.query.filter(Event.status == EVENT_PUBLISHED, Event.starts_at >= datetime.utcnow())
        .order_by(Event.starts_at.asc())
        .all()
    )
    return render_template("events/index.html", events=events)


@events_bp.route("/<int:event_id>")
def detail(event_id: int):
    event = Event.query.get_or_404(event_id)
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
    clubs = Club.query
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
        event.title = form.title.data.strip()
        event.description = form.description.data.strip()
        event.location = form.location.data.strip()
        event.starts_at = form.starts_at.data
        event.capacity = form.capacity.data
        event.status = form.status.data
        db.session.commit()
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
    flash("Event cancelled.", "warning")
    return redirect(url_for("events.detail", event_id=event.id))


@events_bp.route("/<int:event_id>/register", methods=["POST"])
@login_required
def register(event_id: int):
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
    event = Event.query.get_or_404(event_id)
    if current_user.role != ROLE_ADMIN and event.club.owner_id != current_user.id:
        abort(403)
    regs = (
        event.registrations.filter_by(cancelled=False)
        .order_by(Registration.registered_at.asc())
        .all()
    )
    return render_template("events/participants.html", event=event, regs=regs)
