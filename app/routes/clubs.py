"""Club discovery."""
from __future__ import annotations

from flask import Blueprint, render_template

from ..models import Club

clubs_bp = Blueprint("clubs", __name__)


@clubs_bp.route("/")
def index():
    clubs = Club.query.order_by(Club.name.asc()).all()
    return render_template("clubs/index.html", clubs=clubs)


@clubs_bp.route("/<int:club_id>")
def detail(club_id: int):
    club = Club.query.get_or_404(club_id)
    return render_template("clubs/detail.html", club=club)
