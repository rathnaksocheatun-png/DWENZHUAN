"""Tests សម្រាប់ Office ទៅ PDF ដោយ mock LibreOffice process។"""
import subprocess

import pytest

from core import libreoffice


@pytest.mark.parametrize("extension", [".docx", ".pptx"])
def test_office_file_converts(monkeypatch, tmp_path, extension):
    """DOCX និង PPTX ត្រូវបានបម្លែង និងរក្សាទុកនៅ output directory។"""
    source = tmp_path / f"sample{extension}"
    source.write_bytes(b"test-office-file")
    output = tmp_path / "output"
    captured = {}

    class FakeProcess:
        returncode = 0

        def communicate(self, timeout):
            captured["timeout"] = timeout
            produced = captured["produced"]
            produced.write_bytes(b"%PDF-1.7 test")
            return b"", b""

    def fake_popen(command, **kwargs):
        captured["command"] = command
        captured["produced"] = __import__("pathlib").Path(command[-2]) / "sample.pdf"
        return FakeProcess()

    monkeypatch.setattr(libreoffice.shutil, "which", lambda name: "/usr/bin/soffice")
    monkeypatch.setattr(libreoffice.subprocess, "Popen", fake_popen)
    result = libreoffice.to_pdf(str(source), str(output))

    assert result.endswith("sample.pdf")
    assert (output / "sample.pdf").read_bytes().startswith(b"%PDF")
    assert "--headless" in captured["command"]
    assert captured["timeout"] == libreoffice.TIMEOUT_SECONDS


def test_missing_libreoffice_is_reported(monkeypatch, tmp_path):
    from core.errors import ConversionError

    source = tmp_path / "sample.docx"
    source.write_bytes(b"docx")
    monkeypatch.setattr(libreoffice.shutil, "which", lambda _name: None)
    with pytest.raises(ConversionError, match="LibreOffice"):
        libreoffice.to_pdf(str(source), str(tmp_path / "out"))


def test_invalid_extension_is_rejected(tmp_path):
    from core.errors import ConversionError

    source = tmp_path / "sample.pdf"
    source.write_bytes(b"%PDF")
    with pytest.raises(ConversionError):
        libreoffice.to_pdf(str(source), str(tmp_path / "out"))


def test_timeout_is_killed_and_reported(monkeypatch, tmp_path):
    from core.errors import ConversionError

    source = tmp_path / "sample.docx"
    source.write_bytes(b"docx")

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
        libreoffice.to_pdf(str(source), str(tmp_path / "out"))
