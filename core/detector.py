"""ពិនិត្យប្រភេទឯកសារតាម signature និងការពារឯកសារបង្ហាប់គ្រោះថ្នាក់។"""
from pathlib import Path
from zipfile import BadZipFile, ZipFile, is_zipfile

import magic
from werkzeug.utils import secure_filename

MAX_FILE_SIZE = 50 * 1024 * 1024
MAX_ARCHIVE_SIZE = 250 * 1024 * 1024
MAX_ARCHIVE_FILES = 10000


class FileValidationError(ValueError):
    """ឯកសារមិនត្រឹមត្រូវ ឬមិនសុវត្ថិភាព។"""


def detect_file_type(path):
    """រកប្រភេទឯកសារតាម magic bytes និងរចនាសម្ព័ន្ធ OOXML។"""
    source = Path(path)
    if not source.is_file():
        raise FileValidationError("រកមិនឃើញឯកសារដែលបានផ្ញើ។")
    size = source.stat().st_size
    if size <= 0:
        raise FileValidationError("ឯកសារទទេ មិនអាចបម្លែងបានទេ។")
    if size > MAX_FILE_SIZE:
        raise FileValidationError("ឯកសារធំពេក។ អនុញ្ញាតអតិបរមា 50MB។")

    with source.open("rb") as stream:
        signature = stream.read(8)
    mime_type = magic.from_file(str(source), mime=True)
    if signature.startswith(b"%PDF-") and mime_type == "application/pdf":
        return "pdf"

    if mime_type not in {
        "application/zip",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    } or not is_zipfile(source):
        raise FileValidationError("ប្រភេទឯកសារមិនត្រឹមត្រូវ។")

    try:
        with ZipFile(source) as archive:
            entries = archive.infolist()
            if len(entries) > MAX_ARCHIVE_FILES:
                raise FileValidationError("ឯកសារមានធាតុច្រើនមិនធម្មតា។")
            if sum(item.file_size for item in entries) > MAX_ARCHIVE_SIZE:
                raise FileValidationError("មាតិកាខាងក្នុងឯកសារធំពេក។")
            names = set(archive.namelist())
            if "[Content_Types].xml" not in names:
                raise FileValidationError("ឯកសារ Office មិនមានទម្រង់ត្រឹមត្រូវ។")
            if "word/document.xml" in names:
                return "docx"
            if "ppt/presentation.xml" in names:
                return "pptx"
    except BadZipFile as error:
        raise FileValidationError("ឯកសារបង្ហាប់ខូច។") from error

    raise FileValidationError("មិនគាំទ្រប្រភេទឯកសារនេះទេ។")


def save_validated_upload(upload, directory, expected_type):
    """រក្សាទុកឯកសារទៅថតបណ្ដោះអាសន្ន និងផ្ទៀងផ្ទាត់ signature។"""
    original = upload.filename or ""
    filename = secure_filename(original)
    if not filename:
        raise FileValidationError("ឈ្មោះឯកសារមិនត្រឹមត្រូវ។")
    if Path(filename).suffix.lower() != f".{expected_type}":
        raise FileValidationError(f"សូមជ្រើសរើសឯកសារ .{expected_type}។")

    destination = Path(directory) / filename
    upload.save(destination)
    detected = detect_file_type(destination)
    if detected != expected_type:
        destination.unlink(missing_ok=True)
        raise FileValidationError("ប្រភេទឯកសារមិនត្រូវនឹងឯកសារពិតទេ។")
    return destination, filename
