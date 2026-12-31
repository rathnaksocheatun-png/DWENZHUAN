"""ពិនិត្យប្រភេទឯកសារពីខ្លឹមសារ មិនជឿឈ្មោះ file"""
import zipfile
from pathlib import Path

from core.errors import ConversionError

MAX_SIZE = 50 * 1024 * 1024
MAX_UNZIPPED = 300 * 1024 * 1024  # ការពារ zip bomb
MARKERS = {"word/document.xml": "docx", "ppt/presentation.xml": "pptx"}


def detect(path: str) -> str:
    """ត្រឡប់ 'pdf', 'docx' ឬ 'pptx'"""
    file = Path(path)
    if not file.is_file():
        raise ConversionError("រកឯកសារមិនឃើញ។")
    if not 0 < file.stat().st_size <= MAX_SIZE:
        raise ConversionError("ឯកសារទទេ ឬធំជាង 50MB។")
    with file.open("rb") as stream:
        head = stream.read(8)
    if head.startswith(b"%PDF-"):
        return "pdf"
    if head.startswith(b"PK\x03\x04"):
        try:
            with zipfile.ZipFile(file) as archive:
                infos = archive.infolist()
        except zipfile.BadZipFile:
            raise ConversionError("ឯកសារខូច។") from None
        if len(infos) > 5000 or sum(i.file_size for i in infos) > MAX_UNZIPPED:
            raise ConversionError("ឯកសារធំខុសធម្មតា។")
        names = {i.filename for i in infos}
        if any(n.endswith("vbaProject.bin") for n in names):
            raise ConversionError("មិនទទួលឯកសារដែលមាន macro ទេ។")
        for marker, kind in MARKERS.items():
            if marker in names:
                return kind
    raise ConversionError("គាំទ្រតែ PDF, DOCX និង PPTX។")
