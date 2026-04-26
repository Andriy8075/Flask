import os

from flask import Flask
from flask_wtf import CSRFProtect

from auth import get_current_user_optional
from forms import LogoutForm
from routes.campaign import campaign_bp
from routes.comment import comment_bp
from routes.donation import donation_bp
from routes.user import user_bp


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "CHANGE_ME_SECRET_KEY")
    app.config["WTF_CSRF_ENABLED"] = True

    CSRFProtect(app)

    @app.context_processor
    def inject_user():
        return {
            "user": get_current_user_optional(),
            "logout_form": LogoutForm(),
        }

    app.register_blueprint(campaign_bp)
    app.register_blueprint(user_bp)
    app.register_blueprint(donation_bp)
    app.register_blueprint(comment_bp)

    return app


app = create_app()
