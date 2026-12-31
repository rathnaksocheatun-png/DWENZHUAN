"""Tests សម្រាប់ DOCX-to-PDF wrapper ដែលប្រើ LibreOffice shared core។"""
import subprocess

import pytest

converter = pytest.importorskip("core.docx_to_pdf")
libreoffice = pytest.importorskip("core.libreoffice")


def test_libreoffice_wrapper_uses_headless_and_output_dir(monkeypatch, sample_docx, tmp_path):
    """DOCX converter ត្រូវប្រើ headless LibreOffice និងបង្កើត PDF។"""
    calls = {}

    class FakeProcess:
        returncode = 0
        def communicate(self, timeout=None):
            calls["timeout"] = timeout
            (calls["work"] / "sample.pdf").write_bytes(b"%PDF-1.7")
            return b"", b""

    def fake_popen(command, **kwargs):
        calls["command"] = command
        calls["work"] = __import__("pathlib").Path(command[-2])
        return FakeProcess()

    monkeypatch.setattr(libreoffice.shutil, "which", lambda _name: "/usr/bin/soffice")
    monkeypatch.setattr(libreoffice.subprocess, "Popen", fake_popen)
    result = converter.convert(str(sample_docx), str(tmp_path))
    assert result.endswith("sample.pdf")
    assert "--headless" in calls["command"]
    assert calls["timeout"] == libreoffice.TIMEOUT_SECONDS
    assert (tmp_path / "sample.pdf").read_bytes().startswith(b"%PDF")


def test_libreoffice_timeout(monkeypatch, sample_docx, tmp_path):
    """ពេល LibreOffice ហួសពេល ត្រូវបោះ ConversionError។"""
    from core.errors import ConversionError

    class SlowProcess:
        pid = 123
        calls = 0
        def communicate(self, timeout=None):
            self.calls += 1
            if self.calls == 1:
                raise subprocess.TimeoutExpired("soffice", timeout)
            return b"", b""
        def kill(self):
            pass

    monkeypatch.setattr(libreoffice.shutil, "which", lambda _name: "/usr/bin/soffice")
    monkeypatch.setattr(libreoffice.subprocess, "Popen", lambda *a, **k: SlowProcess())
    monkeypatch.setattr(libreoffice.os, "killpg", lambda *args: None)
    with pytest.raises(ConversionError, match="ហួសពេល"):
        converter.convert(str(sample_docx), str(tmp_path))
