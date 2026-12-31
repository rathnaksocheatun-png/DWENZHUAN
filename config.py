"""ការកំណត់កម្មវិធី DWENZHUAN ពី Environment Variables។"""
import os
import secrets

from dotenv import load_dotenv

load_dotenv()

IS_RAILWAY = bool(os.getenv("RAILWAY_ENVIRONMENT"))
SECRET = os.getenv("SECRET_KEY", "").strip()
if IS_RAILWAY and not SECRET:
    raise RuntimeError("ត្រូវកំណត់ SECRET_KEY ក្នុង Railway Variables មុនចាប់ផ្ដើមកម្មវិធី។")


class Config:
    SECRET_KEY = SECRET or secrets.token_hex(32)
    BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
    ADMIN_CHAT_ID = os.getenv("ADMIN_CHAT_ID", "").strip()
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///dwenzhuan.db").strip()
    if DATABASE_URL.startswith("postgres://"):
        DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)
    SQLALCHEMY_DATABASE_URI = DATABASE_URL
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True} if DATABASE_URL.startswith("postgresql") else {}
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SECURE = os.getenv("COOKIE_SECURE", "1" if IS_RAILWAY else "0") == "1"
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SECURE = SESSION_COOKIE_SECURE
    WTF_CSRF_TIME_LIMIT = 3600
    DEBUG = os.getenv("FLASK_DEBUG", "0") == "1"
