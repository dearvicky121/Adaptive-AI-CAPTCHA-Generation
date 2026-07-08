"""
app.py
Application entry point for the Adaptive AI CAPTCHA Authentication System.

Run locally:
    python app.py

Run with gunicorn (production):
    gunicorn -w 4 -b 0.0.0.0:8000 "app:create_app()"
"""

import os
import logging

from flask import Flask, render_template, jsonify, request
from flask_login import LoginManager, current_user

from config import get_config
from database.db import db
from database.models import User
from security.rate_limiter import limiter
from routes.auth_routes import auth_bp
from routes.dashboard_routes import dashboard_bp
from routes.captcha_routes import captcha_bp
from routes.api_routes import api_bp
from routes.admin_routes import admin_bp

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)

login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message = "Please log in to access this page."
login_manager.login_message_category = "error"


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(user_id)


def create_app(config_object=None):
    app = Flask(__name__, static_folder="static", template_folder="templates")
    app.config.from_object(config_object or get_config())

    # --- Init extensions ---
    db.init_app(app)
    login_manager.init_app(app)
    limiter.init_app(app)

    # --- Ensure required directories exist ---
    for path in [
        app.config["CAPTCHA_UPLOAD_TEMP_DIR"],
        app.config["AI_MODEL_DIR"],
        app.config["REPORTS_DIR"],
        os.path.join(app.root_path, "database"),
    ]:
        os.makedirs(path, exist_ok=True)

    # --- Register blueprints ---
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(captcha_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(admin_bp)

    # --- Public / root routes ---
    @app.route("/")
    def landing():
        if current_user.is_authenticated:
            from flask import redirect, url_for
            return redirect(url_for("dashboard.index"))
        return render_template("landing.html")

    @app.route("/health")
    def health():
        return jsonify({"status": "ok", "service": "adaptive-ai-captcha"})

    # --- Error handlers ---
    @app.errorhandler(404)
    def not_found(e):
        if request.path.startswith("/api/"):
            return jsonify({"success": False, "message": "Resource not found."}), 404
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def server_error(e):
        if request.path.startswith("/api/"):
            return jsonify({"success": False, "message": "Internal server error."}), 500
        return render_template("errors/500.html"), 500

    @app.errorhandler(429)
    def rate_limited(e):
        if request.path.startswith("/api/"):
            return jsonify({"success": False, "message": "Too many requests. Please slow down."}), 429
        return render_template("errors/429.html"), 429

    # --- Template context ---
    @app.context_processor
    def inject_globals():
        return {"app_name": "Adaptive AI CAPTCHA"}

    # --- CLI commands ---
    _register_cli_commands(app)

    with app.app_context():
        db.create_all()
        _seed_admin_if_missing()

    return app


def _register_cli_commands(app):
    @app.cli.command("init-db")
    def init_db():
        """Creates all database tables."""
        db.create_all()
        print("Database tables created.")

    @app.cli.command("seed-admin")
    def seed_admin():
        """Creates a default admin account if one doesn't exist."""
        _seed_admin_if_missing(force_print=True)

    @app.cli.command("train-model")
    def train_model_cmd():
        """Generates the dataset (if needed) and trains the CNN."""
        from ai.train import train
        train()

    @app.cli.command("generate-dataset")
    def generate_dataset_cmd():
        """Generates the labeled image dataset used for training/captchas."""
        from ai.dataset_generator import generate_dataset
        result = generate_dataset()
        print(result)


def _seed_admin_if_missing(force_print=False):
    admin_email = os.environ.get("ADMIN_EMAIL", "admin@adaptive-captcha.local")
    existing = User.query.filter_by(email=admin_email).first()
    if existing:
        if force_print:
            print(f"Admin already exists: {admin_email}")
        return

    admin = User(
        full_name="System Administrator",
        email=admin_email,
        role="admin",
        is_email_verified=True,
    )
    admin.set_password(os.environ.get("ADMIN_PASSWORD", "Admin@12345"))
    db.session.add(admin)
    db.session.commit()
    if force_print:
        print(f"Created admin account: {admin_email} / (see ADMIN_PASSWORD env var or default)")


app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=app.config.get("DEBUG", True))
