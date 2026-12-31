"""បម្លែងឯកសារ Office ទៅ PDF ដោយប្រើ LibreOffice headless។"""
import logging
import os
import shutil
import signal
import subprocess
import tempfile
from pathlib import Path

from core.errors import ConversionError

log = logging.getLogger(__name__)
TIMEOUT_SECONDS = 300
SUPPORTED_EXTENSIONS = {".docx", ".pptx"}


def to_pdf(source: str, output_dir: str) -> str:
    """បម្លែង DOCX/PPTX ទៅ PDF ហើយត្រឡប់ path លទ្ធផល។"""
    src = Path(source).resolve()
    if not src.is_file() or src.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ConversionError("រកមិនឃើញឯកសារ Office ត្រឹមត្រូវ។")

    binary = shutil.which("soffice") or shutil.which("libreoffice")
    if not binary:
        raise ConversionError("Server មិនទាន់ដំឡើង LibreOffice។")

    with tempfile.TemporaryDirectory(prefix="dwenzhuan-lo-") as work:
        profile = Path(work, "profile")
        command = [
            binary, f"-env:UserInstallation={profile.as_uri()}",
            "--headless", "--norestore", "--convert-to", "pdf",
            "--outdir", work, str(src),
        ]
        # មិនបញ្ជូន secrets របស់កម្មវិធីទៅ process ខាងក្រៅ។
        env = {"PATH": os.environ.get("PATH", ""), "HOME": work, "LANG": "C.UTF-8"}
        if os.name == "nt":
            env = None
        process = subprocess.Popen(
            command, env=env, stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE, start_new_session=(os.name == "posix"),
        )
        try:
            _, stderr = process.communicate(timeout=TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            if os.name == "posix":
                os.killpg(process.pid, signal.SIGKILL)
            else:
                process.kill()
            process.communicate()
            raise ConversionError("ការបំប្លែងហួសពេលកំណត់។") from None

        result = Path(work, f"{src.stem}.pdf")
        if process.returncode != 0 or not result.is_file() or result.stat().st_size == 0:
            log.error("LibreOffice conversion failed: %s", (stderr or b"").decode(errors="replace"))
            raise ConversionError("បំប្លែងជា PDF មិនបានសម្រេច។")

        destination = Path(output_dir)
        destination.mkdir(parents=True, exist_ok=True)
        target = destination / result.name
        shutil.copy2(result, target)
        return str(target)
