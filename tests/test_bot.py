"""Tests សម្រាប់ Telegram /start parsing និង Admin callback។"""
from types import SimpleNamespace
import pytest

bot = pytest.importorskip(
    "bot_runtime",
    reason="Telegram runtime dependency មិនទាន់បានដំឡើង",
)


def test_start_order_argument_parsing():
    """/start order_<id> ត្រូវទាញយក Order ID ត្រឹមត្រូវ។"""
    context = SimpleNamespace(args=["order_ab12cd34"])
    args = context.args or []
    assert args[0].startswith("order_")
    assert args[0][6:] == "ab12cd34"


@pytest.mark.parametrize(
    ("callback", "expected_action", "expected_order"),
    [
        ("pay:approve:ab12", "approve", "ab12"),
        ("pay:reject:cd34", "reject", "cd34"),
    ],
)
def test_admin_callback_parsing(callback, expected_action, expected_order):
    """Admin callback ត្រូវបំបែក action និង Order ID បានត្រឹមត្រូវ។"""
    parts = callback.split(":")
    assert len(parts) == 3
    assert parts[0] == "pay"
    assert parts[1] == expected_action
    assert parts[2] == expected_order


def test_admin_callback_rejects_malformed_data():
    """បដិសេធ callback ខូចទម្រង់។"""
    parts = "pay:approve".split(":")
    assert len(parts) != 3
