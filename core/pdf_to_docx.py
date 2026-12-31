"""AI OCR conversion from PDF to editable DOCX using Google Cloud Vision."""
from __future__ import annotations

import base64
import io
from dataclasses import dataclass
import json
import logging
import os
import re
import time
import urllib.error
import urllib.request
from pathlib import Path

import pymupdf
from docx import Document
from docx.oxml.ns import qn
from docx.shared import Inches, Pt

logger = logging.getLogger(__name__)
FONT = "Khmer OS Siemreap"
KHMER = re.compile(r"[\u1780-\u17FF\u19E0-\u19FF]")
VISION_ENDPOINT = "https://vision.googleapis.com/v1/images:annotate"
BATCH_SIZE = 4
DEFAULT_MAX_PAGES = 200


class PdfConversionError(Exception):
    """កំហុសដែលអាចបង្ហាញដល់អ្នកប្រើ។"""



@dataclass
class Item:
    """Compatibility helper for the existing document-formatting tests."""
    kind: str
    bbox: tuple[float, float, float, float]
    data: object
    level: int | None = None
    size: float = 11


def heading_level(size: float) -> int | None:
    """Map a font size to a basic Word heading level."""
    for minimum, level in ((20, 0), (16, 1), (14, 2), (12, 3)):
        if size >= minimum:
            return level
    return None


def set_font(element) -> None:
    """Apply the configured Khmer font to a Word run or style."""
    fonts = element.get_or_add_rPr().get_or_add_rFonts()
    for attribute in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        fonts.set(qn(attribute), FONT)


def add_text(paragraph, text: str, size: float | None = None) -> None:
    """Add text with Khmer font settings."""
    run = paragraph.add_run(text)
    run.font.name = FONT
    set_font(run._element)
    if size:
        run.font.size = Pt(size)
    if KHMER.search(text):
        run.font.complex_script = True


def write_item(document: Document, item: Item) -> None:
    """Compatibility helper retained for existing table/image unit tests."""
    if item.kind == "table":
        rows = item.data
        columns = max((len(row) for row in rows), default=0)
        if not columns:
            return
        table = document.add_table(rows=len(rows), cols=columns)
        table.style = "Table Grid"
        for row_index, row in enumerate(rows):
            for column_index, value in enumerate(row):
                add_text(table.cell(row_index, column_index).paragraphs[0], value)
    elif item.kind == "image":
        document.add_paragraph().add_run().add_picture(
            io.BytesIO(item.data), width=Pt(max(1, item.bbox[2] - item.bbox[0]))
        )
    else:
        paragraph = document.add_paragraph()
        add_text(paragraph, str(item.data), item.size)


def _vision_annotate(images: list[bytes], api_key: str) -> list[str]:
    """Send rendered PDF pages to Google Cloud Vision DOCUMENT_TEXT_DETECTION."""
    payload = {
        "requests": [
            {
                "image": {"content": base64.b64encode(image).decode("ascii")},
                "features": [{"type": "DOCUMENT_TEXT_DETECTION"}],
                "imageContext": {"languageHints": ["km", "en"]},
            }
            for image in images
        ]
    }
    request = urllib.request.Request(
        f"{VISION_ENDPOINT}?key={api_key}",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=120) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        try:
            detail = error.read().decode("utf-8", errors="replace")[:500]
        except Exception:
            detail = ""
        logger.warning("Google Vision API returned HTTP %s: %s", error.code, detail)
        if error.code in (401, 403):
            raise PdfConversionError(
                "Google Vision API មិនអនុញ្ញាតទេ។ សូមពិនិត្យ VISION_API_KEY និងការបើក Cloud Vision API។"
            ) from error
        if error.code == 429:
            raise PdfConversionError(
                "Google Vision API លើសកូតាបណ្ដោះអាសន្ន។ សូមព្យាយាមម្ដងទៀតពេលក្រោយ។"
            ) from error
        raise PdfConversionError(
            "Google Vision API មានបញ្ហាបណ្ដោះអាសន្ន។ សូមព្យាយាមម្ដងទៀត។"
        ) from error
    except (urllib.error.URLError, TimeoutError) as error:
        logger.warning("Google Vision API connection failed: %s", error)
        raise PdfConversionError(
            "មិនអាចភ្ជាប់ទៅ AI OCR បានទេ។ សូមពិនិត្យការតភ្ជាប់ហើយព្យាយាមម្ដងទៀត។"
        ) from error
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise PdfConversionError("AI OCR បានផ្ញើលទ្ធផលមិនត្រឹមត្រូវ។") from error

    responses = result.get("responses", [])
    if len(responses) != len(images):
        raise PdfConversionError("AI OCR មិនបានបញ្ជូនលទ្ធផលគ្រប់ទំព័រទេ។")

    texts = []
    for page_number, item in enumerate(responses, 1):
        if item.get("error"):
            message = item["error"].get("message", "Unknown OCR error")
            logger.warning("OCR page %s failed: %s", page_number, message)
            raise PdfConversionError(
                f"AI OCR មិនអាចអានទំព័រទី {page_number} បានទេ។ សូមសាកល្បង PDF ផ្សេង។"
            )
        annotation = item.get("fullTextAnnotation") or {}
        text = annotation.get("text") or ""
        if not text:
            annotations = item.get("textAnnotations") or []
            text = annotations[0].get("description", "") if annotations else ""
        texts.append(text.strip())
    return texts


def _recognize_pdf_pages(pdf: pymupdf.Document, api_key: str) -> list[str]:
    """Render every page and OCR it in small batches to bound request size."""
    max_pages = int(os.getenv("PDF_OCR_MAX_PAGES", DEFAULT_MAX_PAGES))
    if pdf.page_count > max_pages:
        raise PdfConversionError(
            f"PDF មាន {pdf.page_count} ទំព័រ។ កំណត់អតិបរមាបច្ចុប្បន្នគឺ {max_pages} ទំព័រ ដើម្បីគ្រប់គ្រងថ្លៃ API។"
        )

    results: list[str] = []
    for start in range(0, pdf.page_count, BATCH_SIZE):
        images = []
        for page_index in range(start, min(start + BATCH_SIZE, pdf.page_count)):
            page = pdf.load_page(page_index)
            pixmap = page.get_pixmap(
                matrix=pymupdf.Matrix(2, 2),
                colorspace=pymupdf.csRGB,
                alpha=False,
            )
            images.append(pixmap.tobytes("jpeg", jpg_quality=85))
        results.extend(_vision_annotate(images, api_key))
    return results


def _apply_khmer_font(document: Document) -> None:
    """Set a Khmer-capable font on document styles."""
    for style_name in ("Normal", "Title", "Heading 1", "Heading 2", "Heading 3"):
        style = document.styles[style_name]
        style.font.name = FONT
        fonts = style.element.get_or_add_rPr().get_or_add_rFonts()
        for attribute in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
            fonts.set(qn(attribute), FONT)


def _add_page_text(document: Document, page_text: str) -> None:
    """Write OCR text without asking a generative model to invent or rewrite content."""
    cleaned = page_text.replace("\r\n", "\n").replace("\r", "\n")
    blocks = re.split(r"\n\s*\n", cleaned)
    for block in blocks:
        lines = [line.strip() for line in block.split("\n") if line.strip()]
        if not lines:
            continue
        paragraph = document.add_paragraph()
        paragraph.paragraph_format.space_after = Pt(4)
        for index, line in enumerate(lines):
            run = paragraph.add_run(line)
            run.font.name = FONT
            fonts = run._element.get_or_add_rPr().get_or_add_rFonts()
            for attribute in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
                fonts.set(qn(attribute), FONT)
            run.font.size = Pt(10)
            if KHMER.search(line):
                run.font.complex_script = True
            if index < len(lines) - 1:
                run.add_break()


def convert(pdf_path: str, output_dir: str) -> str:
    """Convert every PDF page with AI OCR and create an editable Word document.

    Google Cloud Vision supports Khmer and English OCR. The API key is read only
    from VISION_API_KEY; it is never stored in source files or document metadata.
    """
    source = Path(pdf_path)
    if not source.is_file() or source.suffix.lower() != ".pdf":
        raise PdfConversionError("រកមិនឃើញឯកសារ PDF។")

    api_key = os.getenv("VISION_API_KEY", "").strip()
    if not api_key:
        raise PdfConversionError(
            "មុខងារ AI PDF → Word មិនទាន់កំណត់ API Key ទេ។ សូមឱ្យ Admin កំណត់ VISION_API_KEY នៅ Railway Variables។"
        )

    try:
        with pymupdf.open(source) as pdf:
            if pdf.needs_pass:
                raise PdfConversionError("PDF ជាប់ពាក្យសម្ងាត់។")
            if not pdf.is_pdf or pdf.page_count == 0:
                raise PdfConversionError("ឯកសារមិនមែនជា PDF ត្រឹមត្រូវ។")

            page_texts = _recognize_pdf_pages(pdf, api_key)
            if not any(text.strip() for text in page_texts):
                raise PdfConversionError(
                    "AI OCR មិនអាចស្គាល់អត្ថបទក្នុង PDF នេះបានទេ។ សូមសាកល្បងឯកសារដែលច្បាស់ជាងនេះ។"
                )

            document = Document()
            _apply_khmer_font(document)
            section = document.sections[0]
            first_page = pdf.load_page(0)
            width, height = first_page.rect.width, first_page.rect.height
            section.page_width = Pt(width)
            section.page_height = Pt(height)
            section.left_margin = Inches(0.55)
            section.right_margin = Inches(0.55)
            section.top_margin = Inches(0.5)
            section.bottom_margin = Inches(0.5)

            for index, page_text in enumerate(page_texts):
                if index:
                    document.add_page_break()
                _add_page_text(document, page_text)

            target_dir = Path(output_dir)
            target_dir.mkdir(parents=True, exist_ok=True)
            target = target_dir / f"{source.stem}.docx"
            document.save(target)
            return str(target)
    except PdfConversionError:
        raise
    except Exception as error:
        logger.exception("AI PDF to DOCX conversion failed: %s", source.name)
        raise PdfConversionError(
            "AI មិនអាចបម្លែង PDF ទៅ Word បានទេ។ សូមពិនិត្យឯកសារ ឬព្យាយាមម្ដងទៀត។"
        ) from error
