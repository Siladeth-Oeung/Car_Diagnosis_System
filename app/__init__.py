"""Application factory."""
import base64
import logging

from flask import Flask, g

from .config import Config


def create_app(config_class=Config) -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)

    if not app.config.get("SECRET_KEY"):
        if app.config.get("DEBUG"):
            app.config["SECRET_KEY"] = "dev-only-insecure-secret"
        else:
            raise RuntimeError("SECRET_KEY is not set (add it to .env)")

    from .extensions import init_mongo
    from .db.mongo import ensure_indexes, get_db

    init_mongo(app)
    with app.app_context():
        try:
            ensure_indexes(get_db())
        except Exception as exc:  # keep booting so the error page is readable
            app.logger.warning("MongoDB not reachable / indexes not created: %s", exc)

    from .auth import load_current_user
    app.before_request(load_current_user)

    @app.context_processor
    def inject_globals():
        from .auth.user import AnonymousUser

        def b64encode(data):
            return base64.b64encode(data).decode("utf-8") if data else ""

        return {
            "current_user": getattr(g, "current_user", AnonymousUser()),
            "clerk_publishable_key": app.config["CLERK_PUBLISHABLE_KEY"],
            "clerk_frontend_api": app.config["CLERK_FRONTEND_API"],
            "b64encode": b64encode,
        }

    from .routes import admin, api, auth, facts, history, inference, main,maintenance, rules, taxonomy

    for module in (main, auth, facts, rules, taxonomy, inference, history, admin, api,maintenance):
        app.register_blueprint(module.bp)

    logging.basicConfig(level=logging.INFO)
    return app
