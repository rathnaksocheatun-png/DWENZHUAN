"""Models និងការពិនិត្យសោ (ពេលវេលាទាំងអស់ជា UTC)"""
import secrets
from datetime import datetime, timedelta, timezone

from flask_login import UserMixin

from extensions import db


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(UserMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(32), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    # ភ្ជាប់ដោយ Bot ប៉ុណ្ណោះ ដើម្បីកុំឲ្យគេយក ID អ្នកដទៃ
    telegram_id = db.Column(db.BigInteger, unique=True)
    link_code = db.Column(db.String(32), unique=True, default=lambda: secrets.token_hex(8))
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)


class Payment(db.Model):
    __tablename__ = "payments"
    id = db.Column(db.Integer, primary_key=True)
    telegram_id = db.Column(db.BigInteger, index=True, nullable=False)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    reference = db.Column(db.String(100), unique=True)  # លេខប្រតិបត្តិការ
    status = db.Column(db.String(10), default="pending", nullable=False)  # pending/approved/rejected
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)


class Session(db.Model):
    """រយៈពេលដែលបានដោះសោ"""
    __tablename__ = "sessions"
    id = db.Column(db.Integer, primary_key=True)
    telegram_id = db.Column(db.BigInteger, index=True, nullable=False)
    payment_id = db.Column(db.Integer, db.ForeignKey("payments.id"), unique=True)
    expires_at = db.Column(db.DateTime, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)


class Conversion(db.Model):
    __tablename__ = "conversions"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), index=True, nullable=False)
    tool = db.Column(db.String(10), nullable=False)  # word/excel/ppt
    filename = db.Column(db.String(255), nullable=False)
    status = db.Column(db.String(10), default="done", nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)


def unlock_expiry(telegram_id):
    """ថ្ងៃផុតកំណត់ដែលនៅមានសុពលភាព ឬ None"""
    if not telegram_id:
        return None
    row = (Session.query
           .filter(Session.telegram_id == telegram_id, Session.expires_at > utcnow())
           .order_by(Session.expires_at.desc())
           .first())
    return row.expires_at if row else None


def is_unlocked(telegram_id):
    return unlock_expiry(telegram_id) is not None


def grant_access(telegram_id, hours, payment_id=None):
    """បន្ថែមម៉ោងប្រើប្រាស់ (បូកបន្តពីម៉ោងនៅសល់)"""
    start = unlock_expiry(telegram_id) or utcnow()
    db.session.add(Session(telegram_id=telegram_id, payment_id=payment_id,
                           expires_at=start + timedelta(hours=hours)))
    db.session.commit()
