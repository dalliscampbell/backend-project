from flask import Flask
from werkzeug.exceptions import HTTPException

from .auth import auth_bp
from .cli import set_role
from .config import config_by_name
from .errors import error
from .extensions import db, migrate
from .habits import habits_bp
from .routes import main_bp


def create_app(config_name="development"):
    app = Flask(__name__)
    app.config.from_object(config_by_name[config_name])

    if not app.config.get("JWT_SECRET_KEY"):
        raise RuntimeError("JWT_SECRET is not set. Add it to your .env file.")
    if app.config["JWT_SECRET_KEY"] == "change-me-in-real-.env":
        raise RuntimeError("JWT_SECRET is still the placeholder. Set a real secret in .env.")

    db.init_app(app)
    migrate.init_app(app, db)
    from . import models  # noqa: F401

    app.register_blueprint(main_bp)
    app.register_blueprint(habits_bp)
    app.register_blueprint(auth_bp)
    app.cli.add_command(set_role)

    @app.errorhandler(404)
    def handle_not_found(e):
        return error(404, "not_found", "Not found.")

    @app.errorhandler(405)
    def handle_method_not_allowed(e):
        response, status = error(405, "method_not_allowed", "Method not allowed.")
        response.headers["Allow"] = ", ".join(e.valid_methods or [])
        return response, status

    @app.errorhandler(Exception)
    def handle_unexpected(e):
        if isinstance(e, HTTPException):
            return error(e.code, "http_error", e.description)
        app.logger.exception("Unhandled error")
        return error(500, "internal_error", "Internal server error.")

    return app
