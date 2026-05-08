"""Admin moderation panel (FR10): reports, user management, takedowns."""
from __future__ import annotations

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import login_required

from ..extensions import db
from ..models import (
    Announcement,
    Club,
    Event,
    REPORT_DISMISSED,
    REPORT_OPEN,
    REPORT_RESOLVED,
    Report,
    ROLE_ADMIN,
    User,
)
from ..utils import role_required

admin_bp = Blueprint("admin", __name__)


def _resolve_target(target_type: str, target_id: int):
    if target_type == "club":
        return Club.query.get(target_id)
    if target_type == "event":
        return Event.query.get(target_id)
    if target_type == "announcement":
        return Announcement.query.get(target_id)
    return None


@admin_bp.route("/")
@role_required(ROLE_ADMIN)
def dashboard():
    open_reports = Report.query.filter_by(status=REPORT_OPEN).count()
    user_count = User.query.count()
    club_count = Club.query.filter_by(is_removed=False).count()
    event_count = Event.query.filter_by(is_removed=False).count()
    return render_template(
        "admin/dashboard.html",
        open_reports=open_reports,
        user_count=user_count,
        club_count=club_count,
        event_count=event_count,
    )


@admin_bp.route("/reports")
@role_required(ROLE_ADMIN)
def reports():
    status = request.args.get("status", REPORT_OPEN)
    if status not in (REPORT_OPEN, REPORT_RESOLVED, REPORT_DISMISSED):
        status = REPORT_OPEN
    items = (
        Report.query.filter_by(status=status).order_by(Report.created_at.desc()).all()
    )
    enriched = []
    for r in items:
        enriched.append({"r": r, "target": _resolve_target(r.target_type, r.target_id)})
    return render_template("admin/reports.html", items=enriched, status=status)


@admin_bp.route("/reports/<int:report_id>/<string:action>", methods=["POST"])
@role_required(ROLE_ADMIN)
def reports_action(report_id: int, action: str):
    rep = Report.query.get_or_404(report_id)
    target = _resolve_target(rep.target_type, rep.target_id)

    if action == "remove" and target is not None:
        target.is_removed = True
        rep.status = REPORT_RESOLVED
        flash(f"Removed {rep.target_type}.", "success")
    elif action == "dismiss":
        rep.status = REPORT_DISMISSED
        flash("Report dismissed.", "info")
    elif action == "resolve":
        rep.status = REPORT_RESOLVED
        flash("Report resolved.", "success")
    else:
        abort(400)
    db.session.commit()
    return redirect(url_for("admin.reports"))


@admin_bp.route("/users")
@role_required(ROLE_ADMIN)
def users():
    items = User.query.order_by(User.created_at.desc()).all()
    return render_template("admin/users.html", users=items)


@admin_bp.route("/users/<int:user_id>/toggle", methods=["POST"])
@role_required(ROLE_ADMIN)
def users_toggle(user_id: int):
    u = User.query.get_or_404(user_id)
    if u.role == ROLE_ADMIN:
        flash("Cannot disable an administrator from the UI.", "warning")
        return redirect(url_for("admin.users"))
    u.is_active_account = not u.is_active_account
    db.session.commit()
    flash(
        f"User {u.email} is now {'active' if u.is_active_account else 'disabled'}.",
        "info",
    )
    return redirect(url_for("admin.users"))


@admin_bp.route("/content/<string:kind>/<int:item_id>/remove", methods=["POST"])
@role_required(ROLE_ADMIN)
def content_remove(kind: str, item_id: int):
    target = _resolve_target(kind, item_id)
    if target is None:
        abort(404)
    target.is_removed = True
    db.session.commit()
    flash(f"{kind.capitalize()} removed.", "success")
    return redirect(request.referrer or url_for("admin.dashboard"))
