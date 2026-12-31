"""Tests សម្រាប់ពិនិត្យ magic bytes និងឯកសារ Office។"""
from io import BytesIO
from zipfile import ZipFile

import fitz
import pytest
from werkzeug.datastructures import FileStorage

from core.detector import (
    FileValidationError, detect_file_type, save_validated_upload,
)


def _make_ooxml(path, document_path):
    """បង្កើត ZIP តូចដែលមានរចនាសម្ព័ន្ធ OOXML សម្រាប់សាកល្បង។"""
    with ZipFile(path, "w") as archive:
        archive.writestr("[Content_Types].xml", "<Types/>")
        archive.writestr(document_path, "<document/>")


def test_detect_pdf_magic_bytes(tmp_path):
    """PDF ត្រូវបានស្គាល់តាម signature។"""
    path = tmp_path / "file.bin"
    doc = fitz.open()
    doc.new_page()
    doc.save(path)
    doc.close()
    assert detect_file_type(path) == "pdf"


def test_detect_docx_ooxml_structure(tmp_path):
    """DOCX ត្រូវមាន word/document.xml មិនមែន ZIP ធម្មតា។"""
    path = tmp_path / "file.docx"
    _make_ooxml(path, "word/document.xml")
    assert detect_file_type(path) == "docx"


def test_detect_pptx_ooxml_structure(tmp_path):
    """PPTX ត្រូវមាន ppt/presentation.xml។"""
    path = tmp_path / "file.pptx"
    _make_ooxml(path, "ppt/presentation.xml")
    assert detect_file_type(path) == "pptx"


def test_rejects_unknown_magic_bytes(tmp_path):
    """ឯកសារដែលមិនមែន PDF ឬ Office ត្រូវបានបដិសេធ។"""
    path = tmp_path / "bad.pdf"
    path.write_bytes(b"not a document")
    with pytest.raises(FileValidationError):
        detect_file_type(path)


def test_size_limit_is_50mb(tmp_path):
    """ឯកសារធំជាង 50MB ត្រូវបានបដិសេធ។"""
    path = tmp_path / "large.pdf"
    with path.open("wb") as stream:
        stream.truncate(50 * 1024 * 1024 + 1)
    with pytest.raises(FileValidationError, match="50MB"):
        detect_file_type(path)


def test_upload_extension_must_match_content(tmp_path):
    """ឯកសារ PDF ដែលដាក់ឈ្មោះជា DOCX ត្រូវបានបដិសេធ។"""
    doc = fitz.open()
    doc.new_page()
    data = doc.tobytes()
    doc.close()
    upload = FileStorage(stream=BytesIO(data), filename="misnamed.docx")
    with pytest.raises(FileValidationError):
        save_validated_upload(upload, tmp_path, "docx")
