"""Tests សម្រាប់ PPTX ទៅ PDF wrapper។"""
from core import pptx_to_pdf


def test_pptx_converter_delegates_to_libreoffice(monkeypatch, sample_pptx, tmp_path):
    """Wrapper ត្រូវបញ្ជូនឯកសារ PowerPoint ទៅ LibreOffice helper។"""
    expected = tmp_path / "sample.pdf"
    calls = {}

    def fake_to_pdf(source, output):
        calls["source"] = source
        calls["output"] = output
        return str(expected)

    monkeypatch.setattr(pptx_to_pdf, "to_pdf", fake_to_pdf)
    result = pptx_to_pdf.convert(str(sample_pptx), str(tmp_path))
    assert result == str(expected)
    assert calls == {"source": str(sample_pptx), "output": str(tmp_path)}
