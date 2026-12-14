from flask import Flask

from .auth import auth_bp, error
from .cli import set_role
from .config import config_by_name
from .extensions import db, migrate
from .routes import main_bp


def create_app(config_name="development"):
    app = Flask(__name__)
    app.config.from_object(config_by_name[config_name])

    if not app.config.get("JWT_SECRET_KEY"):
        raise RuntimeError("JWT_SECRET is not set. Add it to your .env file.")

    db.init_app(app)
    migrate.init_app(app, db)
    from . import models  # noqa: F401

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.cli.add_command(set_role)

    @app.errorhandler(404)
    def handle_not_found(e):
        return error(404, "not_found", "Not found.")

    return app
