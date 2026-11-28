import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

BASE = Path(__file__).resolve().parent
load_dotenv(BASE.parent / ".env")


def _db_url() -> str:
    default = "sqlite:////tmp/portfolio.db" if os.environ.get("VERCEL") else f"sqlite:///{BASE.parent / 'portfolio.db'}"
    url = os.environ.get("DATABASE_URL") or os.environ.get("POSTGRES_URL") or default
    # Render/Heroku entregam "postgres://", que o SQLAlchemy 2 não aceita
    return url.replace("postgres://", "postgresql://", 1)


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    SQLALCHEMY_DATABASE_URI = _db_url()
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "false").lower() == "true"
    PERMANENT_SESSION_LIFETIME = 60 * 60 * 8  # 8 horas

    UPLOAD_DIR = BASE / "static" / "uploads"
    MAX_CONTENT_LENGTH = 4 * 1024 * 1024  # 4 MB por upload
    ALLOWED_IMAGES = {"png", "jpg", "jpeg", "webp", "gif"}

    # Proteção do login do painel
    # Endereço do painel definido por variável de ambiente: não fica exposto no código público
    ADMIN_PATH = "/" + os.environ.get("ADMIN_PATH", "painel").strip("/")
    LOGIN_MAX_ATTEMPTS = 5
    LOGIN_LOCK_MINUTES = 15


class TestConfig(Config):
    TESTING = True
    SECRET_KEY = "test"
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False
