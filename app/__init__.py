"""Portfólio + painel administrativo de Sérgio Mendes."""

from flask import Flask, render_template

from .config import Config
from .extensions import csrf, db


def create_app(config_class: type[Config] = Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)
    try:
        app.config["UPLOAD_DIR"].mkdir(parents=True, exist_ok=True)
    except OSError:  # hospedagens serverless (ex.: Vercel) têm disco somente leitura
        pass

    db.init_app(app)
    csrf.init_app(app)

    from . import admin, cli, public

    app.register_blueprint(public.bp)
    app.register_blueprint(admin.bp, url_prefix=app.config["ADMIN_PATH"])
    cli.register(app)

    with app.app_context():
        db.create_all()
        if not app.testing:
            cli.seed_content()  # só age com o banco vazio
            cli.bootstrap_admin_from_env()

    @app.errorhandler(404)
    def not_found(_):
        return render_template("public/404.html"), 404

    @app.after_request
    def security_headers(resp):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "DENY")
        resp.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return resp

    return app
