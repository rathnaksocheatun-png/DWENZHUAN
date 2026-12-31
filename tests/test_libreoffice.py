"""Tests សម្រាប់ LibreOffice subprocess wrapper ដោយមិនត្រូវការដំឡើង LibreOffice ក្នុង CI។"""
import subprocess

import pytest

from core import libreoffice
from core.errors import ConversionError


def test_missing_libreoffice_is_reported(monkeypatch, sample_docx, tmp_path):
    monkeypatch.setattr(libreoffice.shutil, "which", lambda _name: None)
    with pytest.raises(ConversionError, match="LibreOffice"):
        libreoffice.to_pdf(str(sample_docx), str(tmp_path))


def test_rejects_wrong_input_extension(tmp_path):
    source = tmp_path / "image.png"
    source.write_bytes(b"not an office file")
    with pytest.raises(ConversionError, match="ប្រភេទ"):
        libreoffice.to_pdf(str(source), str(tmp_path / "out"))


def test_headless_conversion_and_output(monkeypatch, sample_docx, tmp_path):
    output = tmp_path / "out"
    captured = {}

    class FakeProcess:
        returncode = 0

        def communicate(self, timeout):
            captured["timeout"] = timeout
            result = tmp_path / "work" / f"{sample_docx.stem}.pdf"
            result.parent.mkdir(parents=True, exist_ok=True)
            result.write_bytes(b"%PDF-1.7 test")
            return b"", b""

    monkeypatch.setattr(libreoffice.shutil, "which", lambda _name: "/usr/bin/soffice")
    def fake_popen(command, **kwargs):
        captured["command"] = command
        captured["kwargs"] = kwargs
        return FakeProcess()
    monkeypatch.setattr(libreoffice.subprocess, "Popen", fake_popen)
    monkeypatch.setattr(libreoffice.tempfile, "TemporaryDirectory",
                        lambda **_kwargs: _FixedTempDir(tmp_path / "work"))

    result = libreoffice.to_pdf(str(sample_docx), str(output))
    assert result.endswith("sample.pdf")
    assert (output / "sample.pdf").read_bytes().startswith(b"%PDF")
    assert "--headless" in captured["command"]
    assert captured["timeout"] == libreoffice.TIMEOUT


class _FixedTempDir:
    def __init__(self, path):
        self.path = path

    def __enter__(self):
        self.path.mkdir(parents=True, exist_ok=True)
        return str(self.path)

    def __exit__(self, *_args):
        return False


def test_timeout_is_converted_to_safe_error(monkeypatch, sample_docx, tmp_path):
    class SlowProcess:
        pid = 12345
        def __init__(self):
            self.calls = 0
        def communicate(self, timeout):
            self.calls += 1
            if self.calls == 1:
                raise subprocess.TimeoutExpired("soffice", timeout)
            return b"", b""
        def kill(self):
            pass

    monkeypatch.setattr(libreoffice.shutil, "which", lambda _name: "/usr/bin/soffice")
    monkeypatch.setattr(libreoffice.subprocess, "Popen", lambda *_a, **_k: SlowProcess())
    monkeypatch.setattr(libreoffice.os, "killpg", lambda *_a: None)
    with pytest.raises(ConversionError, match="ហួសពេល"):
        libreoffice.to_pdf(str(sample_docx), str(tmp_path))
