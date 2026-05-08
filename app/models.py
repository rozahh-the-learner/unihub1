"""SQLAlchemy models for UniHub.

Schema is normalised so that growth from a pilot to hundreds of events does
not require redesigning core relationships (NFR5 scalability).
"""
from __future__ import annotations

from datetime import datetime

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db


# --- Roles ------------------------------------------------------------------
ROLE_STUDENT = "student"
ROLE_ORGANIZER = "organizer"
ROLE_ADMIN = "admin"
ROLES = (ROLE_STUDENT, ROLE_ORGANIZER, ROLE_ADMIN)


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default=ROLE_STUDENT)
    bio = db.Column(db.String(500), default="")
    is_active_account = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Reverse relations
    clubs_owned = db.relationship("Club", backref="owner", lazy="dynamic")
    registrations = db.relationship("Registration", backref="user", lazy="dynamic")
    notifications = db.relationship("Notification", backref="user", lazy="dynamic")

    def set_password(self, raw: str) -> None:
        # pbkdf2:sha256 via Werkzeug satisfies NFR3 password hashing.
        self.password_hash = generate_password_hash(raw, method="pbkdf2:sha256:260000")

    def check_password(self, raw: str) -> bool:
        return check_password_hash(self.password_hash, raw)

    @property
    def is_active(self) -> bool:  # Flask-Login override
        return self.is_active_account

    def has_role(self, *allowed: str) -> bool:
        return self.role in allowed

    def __repr__(self) -> str:  # pragma: no cover
        return f"<User {self.email} role={self.role}>"


class Club(db.Model):
    __tablename__ = "clubs"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), unique=True, nullable=False, index=True)
    category = db.Column(db.String(60), nullable=False, index=True)
    description = db.Column(db.Text, nullable=False, default="")
    owner_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    is_removed = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    events = db.relationship(
        "Event", backref="club", lazy="dynamic", cascade="all, delete-orphan"
    )
    announcements = db.relationship(
        "Announcement", backref="club", lazy="dynamic", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Club {self.name}>"


# --- Event status -----------------------------------------------------------
EVENT_DRAFT = "draft"
EVENT_PUBLISHED = "published"
EVENT_CANCELLED = "cancelled"
EVENT_STATUSES = (EVENT_DRAFT, EVENT_PUBLISHED, EVENT_CANCELLED)


class Event(db.Model):
    __tablename__ = "events"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(160), nullable=False, index=True)
    description = db.Column(db.Text, nullable=False, default="")
    location = db.Column(db.String(160), nullable=False, default="")
    starts_at = db.Column(db.DateTime, nullable=False, index=True)
    capacity = db.Column(db.Integer, nullable=False, default=50)
    status = db.Column(db.String(20), default=EVENT_DRAFT, nullable=False, index=True)
    is_removed = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    club_id = db.Column(db.Integer, db.ForeignKey("clubs.id"), nullable=False, index=True)

    registrations = db.relationship(
        "Registration", backref="event", lazy="dynamic", cascade="all, delete-orphan"
    )

    @property
    def participant_count(self) -> int:
        return self.registrations.filter_by(cancelled=False).count()

    @property
    def seats_left(self) -> int:
        return max(self.capacity - self.participant_count, 0)

    @property
    def is_open(self) -> bool:
        return (
            self.status == EVENT_PUBLISHED
            and not self.is_removed
            and self.seats_left > 0
            and self.starts_at > datetime.utcnow()
        )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Event {self.title} status={self.status}>"


class Registration(db.Model):
    __tablename__ = "registrations"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    event_id = db.Column(db.Integer, db.ForeignKey("events.id"), nullable=False, index=True)
    cancelled = db.Column(db.Boolean, default=False, nullable=False)
    registered_at = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (
        db.UniqueConstraint("user_id", "event_id", name="uq_user_event"),
    )


class Announcement(db.Model):
    __tablename__ = "announcements"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(160), nullable=False)
    body = db.Column(db.Text, nullable=False)
    club_id = db.Column(db.Integer, db.ForeignKey("clubs.id"), nullable=False, index=True)
    event_id = db.Column(db.Integer, db.ForeignKey("events.id"), nullable=True, index=True)
    is_removed = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)


class Notification(db.Model):
    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False, index=True)
    message = db.Column(db.String(280), nullable=False)
    link = db.Column(db.String(255), nullable=True)
    is_read = db.Column(db.Boolean, default=False, nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)


# --- Moderation -------------------------------------------------------------
REPORT_OPEN = "open"
REPORT_RESOLVED = "resolved"
REPORT_DISMISSED = "dismissed"


class Report(db.Model):
    """User-submitted moderation report (FR10)."""

    __tablename__ = "reports"

    id = db.Column(db.Integer, primary_key=True)
    reporter_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    target_type = db.Column(db.String(20), nullable=False)  # 'club' | 'event' | 'announcement'
    target_id = db.Column(db.Integer, nullable=False)
    reason = db.Column(db.String(500), nullable=False)
    status = db.Column(db.String(20), default=REPORT_OPEN, nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    reporter = db.relationship("User", foreign_keys=[reporter_id])
