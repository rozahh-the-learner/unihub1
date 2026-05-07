"""Flask application factory for UniHub.

The app factory pattern keeps configuration explicit, supports testing, and
satisfies NFR6 (modular, documented, maintainable codebase).
"""
from __future__ import annotations

import os
from pathlib import Path

from flask import Flask, render_template

from .extensions import db, login_manager, csrf


def create_app(config_class: str | type | None = None) -> Flask:
    app = Flask(__name__, instance_relative_config=True)

    if config_class is None:
        from config import Config

        config_class = Config
    app.config.from_object(config_class)

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)

    db.init_app(app)
    csrf.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message_category = "warning"
    # 'basic' (the default) is the safest option for a local demo: it keeps the
    # session valid even if the User-Agent or the local IP changes between the
    # POST that signs the user in and the redirect that loads the dashboard.
    login_manager.session_protection = "basic"

    from . import models  # noqa: F401  (registers SQLAlchemy models)

    @login_manager.user_loader
    def load_user(user_id: str):
        return models.User.query.get(int(user_id))

    from .routes.main import main_bp
    from .routes.auth import auth_bp
    from .routes.clubs import clubs_bp
    from .routes.events import events_bp
    from .routes.announcements import announcements_bp
    from .routes.admin import admin_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(clubs_bp, url_prefix="/clubs")
    app.register_blueprint(events_bp, url_prefix="/events")
    app.register_blueprint(announcements_bp, url_prefix="/announcements")
    app.register_blueprint(admin_bp, url_prefix="/admin")

    @app.errorhandler(403)
    def forbidden(_):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(_):
        return render_template("errors/404.html"), 404

    @app.context_processor
    def inject_globals():
        from flask_login import current_user

        unread = 0
        if current_user.is_authenticated:
            unread = models.Notification.query.filter_by(
                user_id=current_user.id, is_read=False
            ).count()
        return {"unread_notifications": unread, "app_name": "UniHub"}

    with app.app_context():
        db.create_all()

    return app
