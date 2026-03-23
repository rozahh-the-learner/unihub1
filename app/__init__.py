"""Flask application factory for UniHub."""
from __future__ import annotations

from flask import Flask, render_template


def create_app(config_class: str | type | None = None) -> Flask:
    app = Flask(__name__, instance_relative_config=True)

    if config_class is None:
        from config import Config

        config_class = Config
    app.config.from_object(config_class)

    @app.route("/")
    def index():
        return render_template("index.html")

    return app
