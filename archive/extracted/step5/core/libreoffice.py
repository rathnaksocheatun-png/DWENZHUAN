"""Wrapper សម្រាប់ LibreOffice headless"""
import logging
import os
import shutil
import signal
import subprocess
import tempfile
from pathlib import Path

from core.errors import ConversionError

log = logging.getLogger(__name__)
TIMEOUT = 300


def to_pdf(source: str, output_dir: str) -> str:
    """បំប្លែងឯកសារ Office ជា PDF"""
    binary = shutil.which("soffice") or shutil.which("libreoffice")
    if not binary:
        raise ConversionError("Server មិនទាន់ដំឡើង LibreOffice។")
    src = Path(source).resolve()
    with tempfile.TemporaryDirectory() as work:
        profile = Path(work, "profile")  # profile ដាច់ដោយឡែក កុំឲ្យ lock គ្នា
        command = [binary, f"-env:UserInstallation={profile.as_uri()}", "--headless",
                   "--norestore", "--convert-to", "pdf", "--outdir", work, str(src)]
        # មិនបញ្ជូន BOT_TOKEN, SECRET_KEY ទៅ process ខាងក្រៅ
        env = {"PATH": os.environ.get("PATH", ""), "HOME": work, "LANG": "C.UTF-8"}
        if os.name == "nt":
            env = None
        process = subprocess.Popen(command, env=env, stdout=subprocess.DEVNULL,
                                   stderr=subprocess.PIPE, start_new_session=True)
        try:
            _, error = process.communicate(timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            if os.name == "posix":
                os.killpg(process.pid, signal.SIGKILL)  # សម្លាប់ process កូនផង
            else:
                process.kill()
            process.communicate()
            raise ConversionError("ការបំប្លែងហួសពេលកំណត់។") from None
        result = Path(work, f"{src.stem}.pdf")
        # soffice អាចត្រឡប់ 0 ទោះបរាជ័យ ដូច្នេះត្រូវពិនិត្យ file
        if process.returncode != 0 or not result.is_file():
            log.error("LibreOffice: %s", error.decode(errors="replace"))
            raise ConversionError("បំប្លែងជា PDF មិនបានសម្រេច។")
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        return shutil.move(str(result), str(Path(output_dir, result.name)))
