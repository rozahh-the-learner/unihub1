"""Event listing and detail."""
from __future__ import annotations

from datetime import datetime

from flask import Blueprint, render_template

from ..models import Event, EVENT_PUBLISHED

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
    return render_template("events/detail.html", event=event)
