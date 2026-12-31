"""Tests សម្រាប់ DOCX ទៅ PDF wrapper។"""
from core import docx_to_pdf


def test_docx_converter_delegates_to_libreoffice(monkeypatch, sample_docx, tmp_path):
    """Wrapper ត្រូវបញ្ជូនឯកសារទៅ LibreOffice helper។"""
    expected = tmp_path / "sample.pdf"
    calls = {}

    def fake_to_pdf(source, output):
        calls["source"] = source
        calls["output"] = output
        return str(expected)

    monkeypatch.setattr(docx_to_pdf, "to_pdf", fake_to_pdf)
    result = docx_to_pdf.convert(str(sample_docx), str(tmp_path))
    assert result == str(expected)
    assert calls == {"source": str(sample_docx), "output": str(tmp_path)}
