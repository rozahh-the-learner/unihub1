"""Shared helpers: role decorator and notification fan-out."""
from __future__ import annotations

from functools import wraps
from typing import Iterable

from flask import abort
from flask_login import current_user

from .extensions import db
from .models import Notification


def role_required(*roles: str):
    """Restrict a route to one or more roles."""

    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated:
                abort(401)
            if not current_user.has_role(*roles):
                abort(403)
            return view(*args, **kwargs)

        return wrapped

    return decorator


def notify_users(user_ids: Iterable[int], message: str, link: str | None = None) -> None:
    """Fan out an in-app notification. Idempotent and cheap (one row each)."""
    rows = [
        Notification(user_id=uid, message=message[:280], link=link) for uid in set(user_ids)
    ]
    if not rows:
        return
    db.session.bulk_save_objects(rows)
    db.session.commit()
