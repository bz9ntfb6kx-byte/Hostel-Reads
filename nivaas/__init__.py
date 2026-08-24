from flask import Flask
from flask_wtf.csrf import CSRFProtect

from nivaas.config import Config, instance_dir
from nivaas.models import db
from nivaas.routes import desk_bp, public_bp

csrf = CSRFProtect()


def create_app() -> Flask:
    folder = instance_dir()
    folder.mkdir(parents=True, exist_ok=True)
    app = Flask(__name__, instance_path=str(folder), instance_relative_config=True)
    Config.apply(app)
    db.init_app(app)
    csrf.init_app(app)
    app.register_blueprint(public_bp)
    app.register_blueprint(desk_bp)

    @app.template_filter("pretty_date")
    def pretty_date(value):
        if not value:
            return "—"
        return value.strftime("%-d %b %Y")

    return app
