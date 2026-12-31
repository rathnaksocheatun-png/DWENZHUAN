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
    order_id = db.Column(db.String(32), unique=True, nullable=False,
                         default=lambda: secrets.token_hex(6))
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    telegram_id = db.Column(db.BigInteger, index=True)  # កំណត់ពេល /start
    package = db.Column(db.String(50), nullable=False)
    duration_minutes = db.Column(db.Integer, nullable=False)
    receipt_file_id = db.Column(db.String(255))
    ocr_text = db.Column(db.Text)
    ocr_confidence = db.Column(db.Float)  # 0-100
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
    is_unlocked = db.Column(db.Boolean, default=True, nullable=False)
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
           .filter(Session.telegram_id == telegram_id, Session.is_unlocked,
                   Session.expires_at > utcnow())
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


def create_order(user_id, package, amount, duration_minutes):
    """Website ហៅពេលកម្មង់ (តម្លៃត្រូវកំណត់នៅ server)"""
    order = Payment(user_id=user_id, package=package, amount=amount,
                    duration_minutes=duration_minutes)
    db.session.add(order)
    db.session.commit()
    return order


def _close(payment_id, status):
    """ប្ដូរស្ថានភាពតែពេល pending (ការពារចុចពីរដង)"""
    changed = (Payment.query.filter_by(id=payment_id, status="pending")
               .update({"status": status}))
    return db.session.get(Payment, payment_id) if changed else None


def approve_order(payment_id):
    """អនុម័ត + ដោះសោ ក្នុង transaction តែមួយ"""
    order = _close(payment_id, "approved")
    if not order:
        return None
    expires = utcnow() + timedelta(minutes=order.duration_minutes)
    # បើនៅមានម៉ោងសល់ កុំឲ្យបាត់
    current = unlock_expiry(order.telegram_id)
    if current:
        expires = current + timedelta(minutes=order.duration_minutes)
    db.session.add(Session(telegram_id=order.telegram_id, payment_id=order.id,
                           is_unlocked=True, expires_at=expires))
    db.session.get(User, order.user_id).telegram_id = order.telegram_id
    result = (order.telegram_id, expires + timedelta(hours=7))
    db.session.commit()
    return result


def reject_order(payment_id):
    order = _close(payment_id, "rejected")
    if not order:
        return None
    result = (order.telegram_id, None)
    db.session.commit()
    return result
