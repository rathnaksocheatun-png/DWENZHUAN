"""Tests សម្រាប់ពិនិត្យប្រភេទឯកសារ និងកំណត់ទំហំ។"""
import pytest

detector = pytest.importorskip(
    "core.detector",
    reason="មិនទាន់មាន core.detector.py ក្នុងកំណែបច្ចុប្បន្ន",
)


@pytest.mark.parametrize(
    ("payload", "expected"),
    [
        (b"%PDF-1.7\n", "pdf"),
        (b"PK\x03\x04[Content_Types].xml word/document.xml", "docx"),
        (b"PK\x03\x04[Content_Types].xml ppt/presentation.xml", "pptx"),
    ],
)
def test_magic_bytes(payload, expected):
    """ត្រូវសម្គាល់ប្រភេទឯកសារតាម signature មិនមែនតាមឈ្មោះ។"""
    assert detector.detect_format(payload) == expected


def test_rejects_unknown_magic_bytes():
    """បដិសេធឯកសារដែលគ្មាន magic bytes ត្រឹមត្រូវ។"""
    with pytest.raises(ValueError):
        detector.detect_format(b"not-a-document")


def test_size_limit():
    """បដិសេធឯកសារដែលធំជាងកម្រិតកំណត់។"""
    with pytest.raises(ValueError, match="size|ទំហំ"):
        detector.validate_size(26 * 1024 * 1024, max_bytes=25 * 1024 * 1024)


def test_accepts_limit_boundary():
    """ទទួលឯកសារដែលមានទំហំស្មើកម្រិតអនុញ្ញាត។"""
    assert detector.validate_size(25, max_bytes=25) is True
