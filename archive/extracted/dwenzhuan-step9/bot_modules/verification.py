"""ផ្ទៀងផ្ទាត់វិក្កយបត្រ"""
import re
from dataclasses import dataclass
from decimal import Decimal

from rapidfuzz import fuzz

from core.ocr_khmer import extract_amounts, extract_reference


@dataclass
class Result:
    name: str
    name_score: float
    amount_score: float
    confidence: float
    reference: str | None
    passed: bool


def _clean(text: str) -> str:
    text = re.sub(r"^\s*(to|transfer to|receiver|ទៅ|អ្នកទទួល)\b\s*:?", "", text, flags=re.I)
    return " ".join(text.lower().split())


def verify(text: str, receiver: str, amount: Decimal) -> Result:
    """ប្រៀបធៀបឈ្មោះអ្នកទទួល និងចំនួនលុយ"""
    scores = [(fuzz.ratio(_clean(line), _clean(receiver)), line) for line in text.splitlines()] if receiver else []
    name_score, name = max(scores, default=(0, ""))
    amounts = extract_amounts(text)
    # មានចំនួនច្រើនផ្សេងគ្នា = មិនច្បាស់ ឲ្យ Admin មើល
    amount_score = 100 if amounts == {float(amount)} else 0
    confidence = round((name_score + amount_score) / 2, 1)
    reference = extract_reference(text)
    passed = name_score > 85 and amount_score == 100 and confidence > 80 and reference is not None
    return Result(name, name_score, amount_score, confidence, reference, passed)
