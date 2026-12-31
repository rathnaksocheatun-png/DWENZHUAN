"""បម្លែង PDF ទៅ PowerPoint ដោយបង្កើត Text Box ដែលអាចកែបាន។"""
from __future__ import annotations

import io
import logging
from pathlib import Path

import pymupdf
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_AUTO_SIZE, MSO_ANCHOR
from pptx.util import Inches, Pt
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement

from core.errors import ConversionError

log = logging.getLogger(__name__)
MAX_PAGES = 200
MAX_SLIDE_INCHES = 13.333
KHMER_RANGE = range(0x1780, 0x1800)


def _has_khmer(value: str) -> bool:
    """ពិនិត្យថាអត្ថបទមានអក្សរខ្មែរឬអត់។"""
    return any(ord(char) in KHMER_RANGE for char in value)


def _rgb(value: int) -> RGBColor:
    """បម្លែងពណ៌ integer របស់ PDF ទៅ RGB។"""
    return RGBColor((value >> 16) & 255, (value >> 8) & 255, value & 255)


def _add_text_span(slide, span: dict, page_width: float, page_height: float,
                   slide_width: float, slide_height: float, offset_x: float,
                   offset_y: float, scale: float) -> None:
    """បង្កើត Text Box ដាច់ដោយឡែកសម្រាប់អត្ថបទនីមួយៗ។"""
    text = span.get("text", "")
    if not text.strip():
        return
    x0, y0, x1, y1 = span["bbox"]
    left = offset_x + x0 * scale
    top = offset_y + y0 * scale
    width = max((x1 - x0) * scale, 0.04)
    height = max((y1 - y0) * scale, span.get("size", 10) * scale * 1.5, 0.08)
    # កុំឱ្យ textbox ចេញក្រៅ slide ទោះ PDF មាន coordinates មិនធម្មតាក៏ដោយ។
    left = min(max(left, 0), max(slide_width - 0.04, 0))
    top = min(max(top, 0), max(slide_height - 0.04, 0))
    width = min(width, max(slide_width - left, 0.04))
    height = min(height, max(slide_height - top, 0.04))

    shape = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    frame = shape.text_frame
    frame.clear()
    frame.word_wrap = False
    frame.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE
    frame.margin_left = frame.margin_right = 0
    frame.margin_top = frame.margin_bottom = 0
    frame.vertical_anchor = MSO_ANCHOR.TOP
    paragraph = frame.paragraphs[0]
    run = paragraph.add_run()
    run.text = text
    run.font.name = "Khmer OS Siemreap" if _has_khmer(text) else "Arial"
    run.font.size = Pt(max(1, span.get("size", 10) * scale * 72))
    flags = span.get("flags", 0)
    run.font.bold = bool(flags & 16)
    run.font.italic = bool(flags & 2)
    run.font.color.rgb = _rgb(span.get("color", 0))
    # កំណត់ font សម្រាប់ Khmer complex-script ដាច់ដោយឡែកពី Latin។
    if _has_khmer(text):
        properties = run._r.get_or_add_rPr()
        complex_script = properties.find(qn("a:cs"))
        if complex_script is None:
            complex_script = OxmlElement("a:cs")
            properties.append(complex_script)
        complex_script.set("typeface", "Khmer OS Siemreap")


def _add_image(slide, block: dict, offset_x: float, offset_y: float,
               scale: float, slide_width: float, slide_height: float) -> None:
    """បញ្ចូលរូបភាព PDF ជារូបភាព PowerPoint ដែលអាចផ្លាស់ទី/ប្ដូរទំហំបាន។"""
    x0, y0, x1, y1 = block["bbox"]
    left = max(0, offset_x + x0 * scale)
    top = max(0, offset_y + y0 * scale)
    width = min(max((x1 - x0) * scale, 0.02), max(slide_width - left, 0.02))
    height = min(max((y1 - y0) * scale, 0.02), max(slide_height - top, 0.02))
    data = block.get("image")
    if not data:
        return
    try:
        slide.shapes.add_picture(io.BytesIO(data), Inches(left), Inches(top),
                                 width=Inches(width), height=Inches(height))
    except Exception:
        # រូបភាពមិនស្គាល់ទម្រង់មួយមិនគួរធ្វើឱ្យអត្ថបទទាំងមូលបាត់បង់។
        log.warning("រំលងរូបភាព PDF មួយដែលមិនអាចបញ្ចូលបាន។", exc_info=True)


def convert(pdf_path: str, output_dir: str) -> str:
    """បម្លែង PDF ទៅ PPTX; អត្ថបទក្លាយជា Text Box ដែលអាចកែបាន។

    រូបភាពនៅក្នុង PDF ត្រូវបានរក្សាជា image shapes។ Layout និង font អាចខុសពី
    PDF ដើមបន្តិច ព្រោះ PDF និង PowerPoint ប្រើប្រព័ន្ធប្លង់ខុសគ្នា។
    """
    source = Path(pdf_path)
    if not source.is_file() or source.suffix.lower() != ".pdf":
        raise ConversionError("រកមិនឃើញឯកសារ PDF ត្រឹមត្រូវ។")
    try:
        with pymupdf.open(source) as pdf:
            if pdf.needs_pass:
                raise ConversionError("PDF ជាប់ពាក្យសម្ងាត់។")
            if not pdf.is_pdf or pdf.page_count == 0:
                raise ConversionError("ឯកសារមិនមែនជា PDF ត្រឹមត្រូវ។")
            if pdf.page_count > MAX_PAGES:
                raise ConversionError(f"PDF មានច្រើនជាង {MAX_PAGES} ទំព័រ។")

            first = pdf[0].rect
            base_scale = min(MAX_SLIDE_INCHES / first.width,
                             MAX_SLIDE_INCHES / first.height)
            slide_width = first.width * base_scale
            slide_height = first.height * base_scale
            presentation = Presentation()
            presentation.slide_width = Inches(slide_width)
            presentation.slide_height = Inches(slide_height)
            blank = presentation.slide_layouts[6]

            for page in pdf:
                slide = presentation.slides.add_slide(blank)
                rect = page.rect
                scale = min(slide_width / rect.width, slide_height / rect.height)
                offset_x = (slide_width - rect.width * scale) / 2
                offset_y = (slide_height - rect.height * scale) / 2
                blocks = page.get_text("dict", flags=pymupdf.TEXT_PRESERVE_IMAGES)["blocks"]
                for block in blocks:
                    if block.get("type") == 1:
                        _add_image(slide, block, offset_x, offset_y, scale,
                                   slide_width, slide_height)
                    elif block.get("type") == 0:
                        for line in block.get("lines", []):
                            for span in line.get("spans", []):
                                _add_text_span(slide, span, rect.width, rect.height,
                                               slide_width, slide_height, offset_x,
                                               offset_y, scale)

            target_dir = Path(output_dir)
            target_dir.mkdir(parents=True, exist_ok=True)
            target = target_dir / f"{source.stem}.pptx"
            presentation.save(target)
            return str(target)
    except ConversionError:
        raise
    except Exception as error:
        log.exception("PDF ទៅ PPTX បរាជ័យ៖ %s", source.name)
        raise ConversionError("បម្លែង PDF ទៅ PowerPoint មិនបានសម្រេច។") from error
