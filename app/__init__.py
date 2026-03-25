"""Flask application factory for UniHub."""
from __future__ import annotations

from pathlib import Path

from flask import Flask, render_template

from .extensions import db


def create_app(config_class: str | type | None = None) -> Flask:
    app = Flask(__name__, instance_relative_config=True)

    if config_class is None:
        from config import Config

        config_class = Config
    app.config.from_object(config_class)

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)

    db.init_app(app)

    from . import models  # noqa: F401  (registers SQLAlchemy models)

    @app.route("/")
    def index():
        return render_template("index.html")

    with app.app_context():
        db.create_all()

    return app
