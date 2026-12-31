"""ការកំណត់ទាំងអស់ អានពី Environment Variables"""
import os
import secrets

from dotenv import load_dotenv

load_dotenv()  # អានឯកសារ .env


class Config:
    # បើមិនបានកំណត់ នឹងបង្កើតសោបណ្ដោះអាសន្ន (លើ server ត្រូវកំណត់ជានិច្ច)
    SECRET_KEY = os.getenv("SECRET_KEY") or secrets.token_hex(32)
    BOT_TOKEN = os.getenv("BOT_TOKEN", "")  # ពី @BotFather
    ADMIN_CHAT_ID = os.getenv("ADMIN_CHAT_ID", "")  # Chat ID របស់ Admin
    DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///dwenzhuan.db")
    if DATABASE_URL.startswith("postgres://"):
        DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)
    SQLALCHEMY_DATABASE_URI = DATABASE_URL
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.getenv("COOKIE_SECURE", "0") == "1"  # ដាក់ 1 លើ HTTPS
    RECEIVER_NAME = os.getenv("RECEIVER_NAME", "")  # ឈ្មោះគណនីទទួលប្រាក់
    AUTO_APPROVE = os.getenv("AUTO_APPROVE", "0") == "1"
    DEBUG = os.getenv("FLASK_DEBUG", "0") == "1"
