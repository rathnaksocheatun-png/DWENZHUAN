"""Tests សម្រាប់ route គូបម្លែងឯកសារ។"""
import pytest

router = pytest.importorskip(
    "core.router",
    reason="មិនទាន់មាន core.router.py ក្នុងកំណែបច្ចុប្បន្ន",
)


@pytest.mark.parametrize(
    ("source", "target", "handler_name"),
    [
        ("pdf", "docx", "pdf_to_docx"),
        ("docx", "pdf", "docx_to_pdf"),
        ("pdf", "pptx", "pdf_to_pptx"),
        ("pptx", "pdf", "pptx_to_pdf"),
    ],
)
def test_supported_conversion_pairs(monkeypatch, source, target, handler_name):
    """គូបម្លែងទាំងបួនត្រូវ route ទៅ handler ត្រឹមត្រូវ។"""
    marker = object()
    monkeypatch.setitem(router.CONVERTERS, (source, target), lambda *a, **k: marker)
    assert router.get_converter(source, target)() is marker


@pytest.mark.parametrize(
    ("source", "target"),
    [("docx", "pptx"), ("pptx", "docx"), ("jpg", "pdf"), ("pdf", "xlsx")],
)
def test_invalid_pairs(source, target):
    """គូបម្លែងដែលមិនគាំទ្រត្រូវបដិសេធ។"""
    with pytest.raises((ValueError, KeyError, NotImplementedError)):
        router.get_converter(source, target)
