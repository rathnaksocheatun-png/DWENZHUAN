"""Tests សម្រាប់ LibreOffice DOCX-to-PDF wrapper។"""
import pytest

converter = pytest.importorskip(
    "core.docx_to_pdf",
    reason="មិនទាន់មាន core.docx_to_pdf.py ក្នុងកំណែបច្ចុប្បន្ន",
)


def test_libreoffice_wrapper_uses_headless_and_output_dir(monkeypatch, sample_docx, tmp_path):
    """LibreOffice ត្រូវដំណើរការ headless និងកំណត់ output directory។"""
    calls = {}

    def fake_run(command, **kwargs):
        calls["command"] = command
        calls["kwargs"] = kwargs
        (tmp_path / "sample.pdf").write_bytes(b"%PDF-1.7")
        class Result:
            returncode = 0
            stdout = ""
            stderr = ""
        return Result()

    monkeypatch.setattr(converter.subprocess, "run", fake_run)
    result = converter.convert(str(sample_docx), str(tmp_path))
    assert result.endswith("sample.pdf")
    assert "--headless" in calls["command"]
    assert calls["kwargs"]["check"] is False


def test_libreoffice_timeout(monkeypatch, sample_docx, tmp_path):
    """ពេល LibreOffice យឺតហួសកំណត់ ត្រូវបោះ ConversionError។"""
    import subprocess
    monkeypatch.setattr(
        converter.subprocess, "run",
        lambda *a, **k: (_ for _ in ()).throw(subprocess.TimeoutExpired("soffice", 1)),
    )
    with pytest.raises((converter.ConversionError, TimeoutError)):
        converter.convert(str(sample_docx), str(tmp_path), timeout=1)
