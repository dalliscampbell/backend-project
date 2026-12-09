from flask import Flask

from .config import config_by_name
from .extensions import db, migrate
from .routes import main_bp


def create_app(config_name="development"):
    app = Flask(__name__)
    app.config.from_object(config_by_name[config_name])

    db.init_app(app)
    migrate.init_app(app, db)
    from . import models  # noqa: F401

    app.register_blueprint(main_bp)

    return app
