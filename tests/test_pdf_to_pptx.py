"""Tests សម្រាប់ PDF ទៅ PPTX ដែលអត្ថបទអាចកែបាន។"""
import fitz
import pytest
from pptx import Presentation

from core.pdf_to_pptx import convert
from core.errors import ConversionError


def test_pdf_text_becomes_editable_textbox(sample_pdf, tmp_path):
    """អត្ថបទ PDF ត្រូវក្លាយជា Text Box មិនមែនរូបភាពពេញទំព័រ។"""
    result = convert(str(sample_pdf), str(tmp_path / "out"))
    deck = Presentation(result)
    assert len(deck.slides) == 1
    slide = deck.slides[0]
    texts = [shape.text for shape in slide.shapes if shape.has_text_frame]
    joined = "\n".join(texts)
    assert "DWENZHUAN Test Heading" in joined
    assert "DWENZHUAN sample body text" in joined
    assert any(shape.has_text_frame for shape in slide.shapes)


def test_pdf_pages_become_slides(tmp_path):
    """PDF ពីរទំព័រត្រូវបានបង្កើតជាស្លាយពីរ។"""
    source = tmp_path / "two-pages.pdf"
    doc = fitz.open()
    for text in ("First page", "Second page"):
        page = doc.new_page()
        page.insert_text((72, 72), text)
    doc.save(source)
    doc.close()

    result = convert(str(source), str(tmp_path / "out"))
    deck = Presentation(result)
    assert len(deck.slides) == 2
    assert "Second page" in "\n".join(
        shape.text for shape in deck.slides[1].shapes if shape.has_text_frame
    )


def test_invalid_pdf_is_rejected(tmp_path):
    """ឯកសារមិនមែន PDF ត្រូវបានបដិសេធ។"""
    source = tmp_path / "bad.pdf"
    source.write_text("not a pdf")
    with pytest.raises(ConversionError):
        convert(str(source), str(tmp_path / "out"))


def test_wrong_extension_is_rejected(tmp_path):
    """Extension ខុសត្រូវបានបដិសេធ។"""
    source = tmp_path / "wrong.docx"
    source.write_bytes(b"not a pdf")
    with pytest.raises(ConversionError):
        convert(str(source), str(tmp_path / "out"))

def test_pdf_image_becomes_picture_shape(tmp_path, tiny_png):
    """រូបភាព PDF ត្រូវរក្សាជា Picture Shape នៅក្នុង PowerPoint។"""
    source = tmp_path / "image.pdf"
    doc = fitz.open()
    page = doc.new_page()
    page.insert_image(fitz.Rect(72, 72, 180, 180), stream=tiny_png)
    doc.save(source)
    doc.close()

    result = convert(str(source), str(tmp_path / "out"))
    deck = Presentation(result)
    assert any(shape.shape_type == 13 for shape in deck.slides[0].shapes)

def test_khmer_text_sets_complex_script_font():
    """អត្ថបទខ្មែរត្រូវកំណត់ font complex-script ក្នុង PowerPoint XML។"""
    from core.pdf_to_pptx import _add_text_span

    deck = Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    _add_text_span(
        slide,
        {"text": "សាកល្បងអក្សរខ្មែរ", "bbox": [10, 10, 90, 30],
         "size": 12, "flags": 0, "color": 0},
        100, 100, 13.333, 7.5, 0, 0, 0.1,
    )
    xml = slide.shapes[0]._element.xml
    assert 'typeface="Khmer OS Siemreap"' in xml
