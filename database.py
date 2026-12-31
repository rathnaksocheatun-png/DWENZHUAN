"""Models និង logic សម្រាប់គណនី ការទូទាត់ និងការដោះសោ។"""
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from flask_login import UserMixin
from sqlalchemy import inspect, text

from extensions import db


def utcnow():
    """យកម៉ោង UTC ជា naive datetime ដើម្បីឱ្យ SQLite/PostgreSQL ប្រើរួមគ្នា។"""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(UserMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(32), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    telegram_id = db.Column(db.BigInteger, unique=True)
    link_code = db.Column(db.String(32), unique=True, default=lambda: secrets.token_hex(8))
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)


class Payment(db.Model):
    __tablename__ = "payments"
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.String(32), unique=True, nullable=False,
                         default=lambda: uuid.uuid4().hex)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    telegram_id = db.Column(db.BigInteger, index=True)
    package = db.Column(db.String(50), nullable=False)
    duration_minutes = db.Column(db.Integer, nullable=False)
    receipt_file_id = db.Column(db.String(255))
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    bank_account_name = db.Column(db.String(100))
    ocr_text = db.Column(db.Text)
    ocr_confidence = db.Column(db.Float)
    reference = db.Column(db.String(100), unique=True)
    status = db.Column(db.String(10), default="pending", nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    verified_at = db.Column(db.DateTime)
    expires_at = db.Column(db.DateTime)
    notes = db.Column(db.Text)


class Session(db.Model):
    """ប្រវត្តិសម័យដោះសោ; សម័យចាស់នៅរក្សាទុកសម្រាប់ audit។"""
    __tablename__ = "sessions"
    id = db.Column(db.Integer, primary_key=True)
    telegram_id = db.Column(db.BigInteger, index=True, nullable=False)
    payment_id = db.Column(db.Integer, db.ForeignKey("payments.id"), unique=True)
    is_unlocked = db.Column(db.Boolean, default=True, nullable=False)
    package = db.Column(db.String(50))
    unlocked_at = db.Column(db.DateTime, default=utcnow)
    expires_at = db.Column(db.DateTime, nullable=False)
    last_check = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)


class Conversion(db.Model):
    __tablename__ = "conversions"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), index=True, nullable=False)
    tool = db.Column(db.String(20), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    status = db.Column(db.String(10), default="done", nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

class Artifact(db.Model):
    """Editable text document owned by one account."""
    __tablename__ = "artifacts"
    id = db.Column(db.Integer, primary_key=True)
    public_id = db.Column(db.String(32), unique=True, index=True, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), index=True, nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    output_type = db.Column(db.String(8), nullable=False)
    content = db.Column(db.Text, nullable=False, default="")
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow, nullable=False)


def migrate_schema():
    """បន្ថែម column ថ្មីដោយមិនលុបទិន្នន័យចាស់។"""
    inspector = inspect(db.engine)
    timestamp_type = "TIMESTAMP" if db.engine.dialect.name == "postgresql" else "DATETIME"
    additions = {
        "payments": {
            "bank_account_name": "VARCHAR(100)",
            "ocr_text": "TEXT",
            "ocr_confidence": "FLOAT",
            "verified_at": timestamp_type,
            "expires_at": timestamp_type,
            "notes": "TEXT",
        },
        "sessions": {
            "package": "VARCHAR(50)",
            "unlocked_at": timestamp_type,
            "last_check": timestamp_type,
        },
    }
    tables = set(inspector.get_table_names())
    for table, columns in additions.items():
        if table not in tables:
            continue
        existing = {column["name"] for column in inspector.get_columns(table)}
        for name, sql_type in columns.items():
            if name not in existing:
                db.session.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {sql_type}"))
    db.session.commit()


def _expire_old_sessions(telegram_id=None):
    """បិទសម័យដែលផុតកំណត់ ដើម្បីឱ្យសោបិទជាក់ស្តែងក្នុង Database។"""
    query = Session.query.filter(
        Session.is_unlocked.is_(True),
        Session.expires_at <= utcnow(),
    )
    if telegram_id is not None:
        query = query.filter(Session.telegram_id == telegram_id)
    query.update({"is_unlocked": False}, synchronize_session=False)


def unlock_expiry(telegram_id, commit=True):
    """ថ្ងៃផុតកំណត់ចុងក្រោយដែលនៅមានសុពលភាព ឬ None។"""
    if not telegram_id:
        return None
    now = utcnow()
    _expire_old_sessions(telegram_id)
    row = (Session.query
           .filter(Session.telegram_id == telegram_id,
                   Session.is_unlocked.is_(True),
                   Session.expires_at > now)
           .order_by(Session.expires_at.desc())
           .first())
    if row:
        row.last_check = now
    if commit:
        db.session.commit()
    return row.expires_at if row else None


def is_unlocked(telegram_id):
    """ពិនិត្យសិទ្ធិប្រើប្រាស់ និង auto-lock ពេលផុតកំណត់។"""
    return unlock_expiry(telegram_id) is not None


def grant_access(telegram_id, hours, payment_id=None):
    """បន្ថែមម៉ោងប្រើប្រាស់ពីម៉ោងផុតកំណត់បច្ចុប្បន្ន។"""
    start = unlock_expiry(telegram_id) or utcnow()
    db.session.add(Session(
        telegram_id=telegram_id,
        payment_id=payment_id,
        package=None,
        unlocked_at=utcnow(),
        expires_at=start + timedelta(hours=hours),
    ))
    db.session.commit()


def create_order(user_id, package, amount, duration_minutes, bank_account_name):
    """បង្កើត Order ដោយទទួលតម្លៃដែល Server បានកំណត់រួច។"""
    order = Payment(
        user_id=user_id,
        package=package,
        amount=amount,
        duration_minutes=duration_minutes,
        bank_account_name=bank_account_name,
    )
    db.session.add(order)
    db.session.commit()
    return order


def _close(payment_id, status):
    """ប្ដូរស្ថានភាពបានតែម្តង ពេល Order នៅ pending។"""
    changed = (Payment.query.filter_by(id=payment_id, status="pending")
               .update({"status": status}, synchronize_session="fetch"))
    return db.session.get(Payment, payment_id) if changed else None


def approve_order(payment_id):
    """អនុម័តដោយ Admin និងបង្កើតសម័យដោះសោក្នុង transaction តែមួយ។"""
    order = _close(payment_id, "approved")
    if not order or not order.telegram_id:
        db.session.rollback()
        return None

    now = utcnow()
    current = unlock_expiry(order.telegram_id, commit=False)
    expires = (current or now) + timedelta(minutes=order.duration_minutes)
    order.verified_at = now
    order.expires_at = expires
    db.session.add(Session(
        telegram_id=order.telegram_id,
        payment_id=order.id,
        is_unlocked=True,
        package=order.package,
        unlocked_at=now,
        expires_at=expires,
    ))
    user = db.session.get(User, order.user_id)
    if user:
        user.telegram_id = order.telegram_id
    db.session.commit()
    return order.telegram_id, expires + timedelta(hours=7)


def reject_order(payment_id):
    """បដិសេធ Order ដែលនៅ pending ប៉ុណ្ណោះ។"""
    order = _close(payment_id, "rejected")
    if not order:
        return None
    result = (order.telegram_id, None)
    db.session.commit()
    return result
