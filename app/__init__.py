"""Application factory."""
from flask import Flask, render_template

from .config import Config
from .db import close_db, init_db
from .routes import api_bp


def create_app(overrides=None):
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config.from_object(Config)
    if overrides:
        app.config.update(overrides)

    init_db(app)
    app.teardown_appcontext(close_db)
    app.register_blueprint(api_bp, url_prefix="/api")

    @app.get("/")
    def index():
        return render_template("index.html")

    return app
