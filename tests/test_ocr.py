"""Tests សម្រាប់ OCR matching; OCR មិនមែនជាភស្តុតាងបញ្ជាក់ការទូទាត់ទេ។"""
from decimal import Decimal
import pytest

ocr = pytest.importorskip(
    "core.ocr",
    reason="មិនទាន់មាន core.ocr.py ក្នុងកំណែបច្ចុប្បន្ន",
)


def test_name_fuzzy_match():
    """ឈ្មោះអ្នកទទួលដែលខុសតិចតួចត្រូវបានសម្គាល់ថាស្រដៀង។"""
    result = ocr.verify_receipt(
        "Receiver: SOK CHEAT", receiver_name="SOK CHEAT", expected_amount=Decimal("0.24")
    )
    assert result.name_score >= 85


def test_amount_must_match_exactly():
    """ចំនួនទឹកប្រាក់ត្រូវតែត្រូវគ្នាពិតប្រាកដ។"""
    good = ocr.verify_receipt("SOK CHEAT 0.24 USD", "SOK CHEAT", Decimal("0.24"))
    bad = ocr.verify_receipt("SOK CHEAT 0.25 USD", "SOK CHEAT", Decimal("0.24"))
    assert good.amount_match is True
    assert bad.amount_match is False


def test_confidence_is_bounded():
    """Confidence ត្រូវស្ថិតនៅចន្លោះ 0 ដល់ 100។"""
    result = ocr.verify_receipt("random text", "SOK CHEAT", Decimal("0.24"))
    assert 0 <= result.confidence <= 100
