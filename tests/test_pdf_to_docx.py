"""Tests សម្រាប់បម្លែង PDF ទៅ DOCX និងរក្សាទម្រង់មូលដ្ឋាន។"""
import pytest
from docx import Document

from core.pdf_to_docx import Item, add_text, convert, heading_level, set_font, write_item


def test_heading_detection():
    """ពិនិត្យការសម្គាល់ Title និង Heading តាមទំហំអក្សរ។"""
    assert heading_level(22) == 0
    assert heading_level(17) == 1
    assert heading_level(14) == 2
    assert heading_level(12) == 3
    assert heading_level(10) is None


def test_pdf_fixture_converts(sample_pdf, tmp_path):
    """PDF fixture ត្រូវបម្លែងបាន និងមានអត្ថបទនៅក្នុង DOCX។"""
    output = convert(str(sample_pdf), str(tmp_path / "out"))
    doc = Document(output)
    text = "\n".join(p.text for p in doc.paragraphs)
    assert "DWENZHUAN Test Heading" in text
    assert "DWENZHUAN sample body text" in text


def test_write_table_item():
    """ធានាថា table item ត្រូវបានសរសេរជា Word table។"""
    doc = Document()
    item = Item("table", (0, 0, 100, 100), [["ក្បាល", "តម្លៃ"], ["A", "1"]])
    write_item(doc, item)
    assert len(doc.tables) == 1
    assert doc.tables[0].cell(0, 0).text == "ក្បាល"


def test_write_image_item(tiny_png):
    """ធានាថា image item អាចបញ្ចូលទៅក្នុង DOCX។"""
    doc = Document()
    write_item(doc, Item("image", (0, 0, 20, 20), tiny_png))
    assert len(doc.inline_shapes) == 1


def test_khmer_font_is_applied():
    """ពិនិត្យ Khmer font property នៅលើ run។"""
    doc = Document()
    paragraph = doc.add_paragraph()
    add_text(paragraph, "សាកល្បង Khmer font")
    run = paragraph.runs[0]
    assert run.font.name == "Khmer OS Siemreap"
    fonts = run._element.rPr.rFonts
    assert fonts.get("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}cs") == "Khmer OS Siemreap"


def test_set_font_on_style():
    """កំណត់ font សម្រាប់ style ដោយមិនបង្កកំហុស។"""
    doc = Document()
    set_font(doc.styles["Normal"].element)
