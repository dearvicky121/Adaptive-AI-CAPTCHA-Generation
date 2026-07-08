"""
config.py
Central configuration for the Adaptive AI CAPTCHA Authentication System.
Loads environment variables and exposes environment-specific config classes.
"""

import os
from datetime import timedelta

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class BaseConfig:
    """Shared configuration across all environments."""

    # --- Core Flask ---
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production-3f9a7c1e")
    JSON_SORT_KEYS = False

    # --- Database ---
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", f"sqlite:///{os.path.join(BASE_DIR, 'database', 'captcha_system.db')}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}

    # --- Session / Auth ---
    PERMANENT_SESSION_LIFETIME = timedelta(hours=6)
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_DURATION = timedelta(days=14)

    # --- Password Policy ---
    MIN_PASSWORD_LENGTH = 8
    PASSWORD_RESET_TOKEN_EXPIRY_MINUTES = 30
    EMAIL_VERIFICATION_TOKEN_EXPIRY_HOURS = 24

    # --- CAPTCHA Engine ---
    CAPTCHA_IMAGE_SIZE = (64, 64)
    CAPTCHA_DATASET_DIR = os.path.join(BASE_DIR, "dataset")
    CAPTCHA_UPLOAD_TEMP_DIR = os.path.join(BASE_DIR, "static", "captcha_tmp")
    CAPTCHA_CATEGORIES = [
        "airplane", "automobile", "bird", "cat", "deer",
        "dog", "frog", "horse", "ship", "truck",
    ]
    CAPTCHA_DEFAULT_CHALLENGE_COUNT = 9   # 3x3 grid, e.g. "select all X"
    CAPTCHA_MIN_DIFFICULTY = 1
    CAPTCHA_MAX_DIFFICULTY = 5

    # --- AI Model ---
    AI_MODEL_DIR = os.path.join(BASE_DIR, "models")
    AI_MODEL_PATH = os.path.join(AI_MODEL_DIR, "captcha_cnn_model.h5")
    AI_MODEL_METADATA_PATH = os.path.join(AI_MODEL_DIR, "model_metadata.json")
    AI_IMAGE_INPUT_SHAPE = (64, 64, 3)
    AI_CONFIDENCE_THRESHOLD = 0.65
    AI_TRAINING_EPOCHS = 15
    AI_TRAINING_BATCH_SIZE = 32

    # --- Security ---
    RATE_LIMIT_DEFAULT = "200 per hour"
    RATE_LIMIT_LOGIN = "10 per minute"
    RATE_LIMIT_CAPTCHA = "30 per minute"
    MAX_LOGIN_ATTEMPTS = 5
    LOGIN_LOCKOUT_MINUTES = 15
    BRUTE_FORCE_WINDOW_MINUTES = 10
    BRUTE_FORCE_ATTEMPT_THRESHOLD = 8
    SECURITY_SCORE_MIN = 0
    SECURITY_SCORE_MAX = 100

    # --- Analytics / Reports ---
    REPORTS_DIR = os.path.join(BASE_DIR, "reports", "generated")
    ANALYTICS_RETENTION_DAYS = 90


class DevelopmentConfig(BaseConfig):
    DEBUG = True
    ENV = "development"


class ProductionConfig(BaseConfig):
    DEBUG = False
    ENV = "production"
    SESSION_COOKIE_SECURE = True


class TestingConfig(BaseConfig):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False


CONFIG_MAP = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
    "default": DevelopmentConfig,
}


def get_config():
    env = os.environ.get("FLASK_ENV", "development")
    return CONFIG_MAP.get(env, DevelopmentConfig)
