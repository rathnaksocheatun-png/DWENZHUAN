"""Tests សម្រាប់ Order និងរយៈពេលដោះសោ។"""
from datetime import timedelta
from decimal import Decimal

from database import Payment, Session, User, approve_order, create_order, unlock_expiry, utcnow


def test_order_creation(test_app):
    """Order ត្រូវរក្សាទុកតម្លៃ និងរយៈពេលដែល server ផ្ដល់។"""
    with test_app.app_context():
        user = User(username="tester", password_hash="hash")
        from extensions import db
        db.session.add(user)
        db.session.commit()
        order = create_order(user.id, "starter", Decimal("0.24"), 30, "Test Bank")
        saved = Payment.query.filter_by(order_id=order.order_id).one()
        assert saved.status == "pending"
        assert saved.amount == Decimal("0.24")
        assert saved.duration_minutes == 30
        assert saved.bank_account_name == "Test Bank"


def test_approval_creates_expected_expiry(test_app, monkeypatch):
    """ការអនុម័តបង្កើត Session មានរយៈពេលត្រឹមត្រូវ។"""
    from extensions import db
    with test_app.app_context():
        user = User(username="payer", password_hash="hash")
        db.session.add(user)
        db.session.commit()
        order = create_order(user.id, "starter", Decimal("0.24"), 30, "Payer Bank")
        order.telegram_id = 123456
        db.session.commit()
        before = utcnow()
        result = approve_order(order.id)
        expiry = unlock_expiry(123456)
        assert result[0] == 123456
        assert before + timedelta(minutes=30) <= expiry <= utcnow() + timedelta(minutes=30)
        assert order.status == "approved"


def test_expired_session_is_not_unlocked(test_app):
    """Session ដែលផុតកំណត់មិនត្រូវចាត់ទុកថាដោះសោ។"""
    from extensions import db
    with test_app.app_context():
        db.session.add(Session(telegram_id=99, expires_at=utcnow() - timedelta(seconds=1)))
        db.session.commit()
        assert unlock_expiry(99) is None
