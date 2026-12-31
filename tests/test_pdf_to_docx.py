"""Tests for the AI PDF-to-DOCX pipeline and Khmer font handling."""
import pytest
from docx import Document

from core.pdf_to_docx import (
    Item, PdfConversionError, add_text, convert, heading_level, set_font, write_item,
)


def test_heading_detection():
    assert heading_level(22) == 0
    assert heading_level(17) == 1
    assert heading_level(14) == 2
    assert heading_level(12) == 3
    assert heading_level(10) is None


def test_pdf_fixture_converts_with_mocked_ai_ocr(sample_pdf, tmp_path, monkeypatch):
    """Conversion uses the AI OCR result and does not call a live API in tests."""
    monkeypatch.setenv("VISION_API_KEY", "test-key")
    monkeypatch.setattr(
        "core.pdf_to_docx._recognize_pdf_pages",
        lambda pdf, api_key: [
            "DWENZHUAN Test Heading\n\nDWENZHUAN sample body text"
        ],
    )
    output = convert(str(sample_pdf), str(tmp_path / "out"))
    doc = Document(output)
    text = "\n".join(p.text for p in doc.paragraphs)
    assert "DWENZHUAN Test Heading" in text
    assert "DWENZHUAN sample body text" in text


def test_conversion_requires_vision_api_key(sample_pdf, tmp_path, monkeypatch):
    monkeypatch.delenv("VISION_API_KEY", raising=False)
    with pytest.raises(PdfConversionError, match="VISION_API_KEY"):
        convert(str(sample_pdf), str(tmp_path / "out"))


def test_write_table_item():
    doc = Document()
    item = Item("table", (0, 0, 100, 100), [["ក្បាល", "តម្លៃ"], ["A", "1"]])
    write_item(doc, item)
    assert len(doc.tables) == 1
    assert doc.tables[0].cell(0, 0).text == "ក្បាល"


def test_write_image_item(tiny_png):
    doc = Document()
    write_item(doc, Item("image", (0, 0, 20, 20), tiny_png))
    assert len(doc.inline_shapes) == 1


def test_khmer_font_is_applied():
    doc = Document()
    paragraph = doc.add_paragraph()
    add_text(paragraph, "សាកល្បង Khmer font")
    run = paragraph.runs[0]
    assert run.font.name == "Khmer OS Siemreap"
    fonts = run._element.rPr.rFonts
    assert fonts.get("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}cs") == "Khmer OS Siemreap"


def test_set_font_on_style():
    doc = Document()
    set_font(doc.styles["Normal"].element)
