"""បំប្លែង PDF ទៅ Word (.docx) ដោយផ្អែកលើច្បាប់ (rule-based)"""
from __future__ import annotations

import io
import logging
import re
from dataclasses import dataclass
from pathlib import Path

import pdfplumber
import pymupdf
from docx import Document
from docx.document import Document as Docx
from docx.enum.section import WD_ORIENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt

logger = logging.getLogger(__name__)
FONT = "Khmer OS Siemreap"
KHMER = re.compile(r"[\u1780-\u17FF\u19E0-\u19FF]")
BAD_XML = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")


class PdfConversionError(Exception):
    """កំហុសដែលអាចបង្ហាញដល់អ្នកប្រើ"""


@dataclass
class Item:
    """ធាតុមួយលើទំព័រ៖ text, table ឬ image"""
    kind: str
    bbox: tuple[float, float, float, float]
    data: object
    level: int | None = None  # 0=Title, 1-3=Heading, None=body
    size: float = 11


def heading_level(size: float) -> int | None:
    """កំណត់កម្រិតចំណងជើងតាមទំហំអក្សរ"""
    size = round(size * 2) / 2  # បង្គត់ 11.98 ទៅ 12
    for minimum, level in ((20, 0), (16, 1), (14, 2), (12, 3)):
        if size >= minimum:
            return level
    return None


def inside(bbox: tuple, area: tuple) -> bool:
    """ចំណុចកណ្ដាលស្ថិតក្នុងតំបន់ឬទេ"""
    x, y = (bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2
    return area[0] <= x <= area[2] and area[1] <= y <= area[3]


def extract_items(page: pymupdf.Page, plumber: pdfplumber.page.Page) -> list[Item]:
    """ប្រមូល text, tables និង images តាមលំដាប់ពីលើចុះក្រោម"""
    items: list[Item] = []
    for table in plumber.find_tables():
        rows = [[page.get_text("text", clip=c).strip() if c else "" for c in row.cells]
                for row in table.rows]
        items.append(Item("table", table.bbox, rows))
    areas = [i.bbox for i in items]

    flags = pymupdf.TEXTFLAGS_DICT | pymupdf.TEXT_PRESERVE_IMAGES
    for block in page.get_text("dict", flags=flags)["blocks"]:
        if block["type"] == 1:  # រូបភាព
            items.append(Item("image", tuple(block["bbox"]), block["image"]))
            continue
        last: Item | None = None
        for line in block["lines"]:
            box = tuple(line["bbox"])
            text = "".join(s["text"] for s in line["spans"]).strip()
            if not text or any(inside(box, a) for a in areas):
                last = None
                continue
            size = max(s["size"] for s in line["spans"])
            level = heading_level(size)
            # បញ្ចូលបន្ទាត់ជាប់គ្នាដែលមានទំហំដូចគ្នា ជាកថាខណ្ឌតែមួយ
            if last and abs(last.size - size) < 0.5:
                joint = "" if KHMER.search(text[0]) else " "
                last.data = f"{last.data}{joint}{text}"
                last.bbox = (min(last.bbox[0], box[0]), last.bbox[1],
                             max(last.bbox[2], box[2]), box[3])
            else:
                last = Item("text", box, text, level, size)
                items.append(last)
    return sorted(items, key=lambda i: (round(i.bbox[1]), i.bbox[0]))


def set_font(element) -> None:
    """កំណត់ font ទាំង Latin និង Khmer (w:cs) លើ run ឬ style"""
    fonts = element.get_or_add_rPr().get_or_add_rFonts()
    for key in list(fonts.attrib):  # លុប theme font ដែលគ្របលើ
        if key.endswith("Theme"):
            del fonts.attrib[key]
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        fonts.set(qn(attr), FONT)


def add_text(paragraph, text: str, size: float | None = None) -> None:
    """បន្ថែមអក្សរចូលកថាខណ្ឌ"""
    run = paragraph.add_run(BAD_XML.sub("", text))
    run.font.name = FONT
    set_font(run._element)
    if size:
        run.font.size = Pt(size)
        run._element.rPr.get_or_add_sz()
        sz_cs = run._element.rPr.makeelement(qn("w:szCs"), {qn("w:val"): str(round(size * 2))})
        run._element.rPr.sz.addnext(sz_cs)
    if KHMER.search(text):
        run.font.complex_script = True


def set_page(section, width: float, height: float, items: list[Item]) -> None:
    """ទំហំទំព័រពី PDF ហើយប៉ាន់ស្មាន margins ពីទីតាំងខ្លឹមសារ"""
    section.orientation = WD_ORIENT.LANDSCAPE if width > height else WD_ORIENT.PORTRAIT
    section.page_width, section.page_height = Pt(width), Pt(height)
    boxes = [i.bbox for i in items] or [(72, 72, width - 72, height - 72)]
    clamp = lambda v: Pt(max(18, min(v, 90)))
    section.left_margin = clamp(min(b[0] for b in boxes))
    section.top_margin = clamp(min(b[1] for b in boxes))
    section.right_margin = clamp(width - max(b[2] for b in boxes))
    section.bottom_margin = clamp(height - max(b[3] for b in boxes))


def write_item(doc: Docx, item: Item) -> None:
    """សរសេរធាតុមួយចូល Word"""
    section = doc.sections[-1]
    usable = section.page_width - section.left_margin - section.right_margin
    if item.kind == "table":
        rows = item.data
        cols = max((len(r) for r in rows), default=0)
        if not cols:
            return
        table = doc.add_table(rows=len(rows), cols=cols)
        table.style = "Table Grid"
        for r, row in enumerate(rows):
            for c, value in enumerate(row):
                add_text(table.cell(r, c).paragraphs[0], value)
        return

    if item.kind == "image":
        paragraph = doc.add_paragraph()
        width = min(Pt(item.bbox[2] - item.bbox[0]), usable)
        try:
            data = item.data
            if not data.startswith((b"\x89PNG", b"\xff\xd8")):  # ប្ដូរទម្រង់ជា PNG
                pix = pymupdf.Pixmap(data)
                if pix.colorspace and pix.colorspace.n > 3:
                    pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
                data = pix.tobytes("png")
            paragraph.add_run().add_picture(io.BytesIO(data), width=width)
        except Exception:
            logger.warning("មិនអាចបញ្ចូលរូបភាពមួយ", exc_info=True)
    elif item.level is None:
        paragraph = doc.add_paragraph()
        add_text(paragraph, item.data, item.size)
    else:
        paragraph = doc.add_heading(level=item.level)
        add_text(paragraph, item.data, item.size)

    # តម្រឹមកណ្ដាល បើគម្លាតសងខាងស្មើគ្នា
    left = Pt(item.bbox[0]) - section.left_margin
    right = section.page_width - section.right_margin - Pt(item.bbox[2])
    if left > Pt(30) and abs(left - right) < Pt(15):
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER


def convert(pdf_path: str, output_dir: str) -> str:
    """បំប្លែង PDF ជា DOCX។

    Args:
        pdf_path: ទីតាំងឯកសារ PDF
        output_dir: ថតសម្រាប់រក្សាទុកលទ្ធផល
    Returns:
        ទីតាំងឯកសារ .docx
    Raises:
        PdfConversionError: ឯកសារមិនត្រឹមត្រូវ ជាប់ password ឬបំប្លែងបរាជ័យ
    """
    source = Path(pdf_path)
    if not source.is_file() or source.suffix.lower() != ".pdf":
        raise PdfConversionError("រកមិនឃើញឯកសារ PDF។")
    try:
        with pymupdf.open(source) as pdf:
            if pdf.needs_pass:
                raise PdfConversionError("PDF ជាប់ពាក្យសម្ងាត់។")
            if not pdf.is_pdf or pdf.page_count == 0:
                raise PdfConversionError("ឯកសារមិនមែនជា PDF ត្រឹមត្រូវ។")
            doc = Document()
            for name in ("Normal", "Title", "Heading 1", "Heading 2", "Heading 3"):
                set_font(doc.styles[name].element)
            with pdfplumber.open(source) as plumber:
                size = None
                for number, page in enumerate(pdf):
                    page.remove_rotation()  # ឲ្យ coordinates ត្រូវគ្នា
                    items = extract_items(page, plumber.pages[number])
                    new_size = (round(page.rect.width), round(page.rect.height))
                    if number and new_size != size:
                        doc.add_section()
                    elif number:
                        doc.add_page_break()
                    if new_size != size:
                        set_page(doc.sections[-1], *new_size, items)
                        size = new_size
                    for item in items:
                        write_item(doc, item)
            target_dir = Path(output_dir)
            target_dir.mkdir(parents=True, exist_ok=True)
            target = target_dir / f"{source.stem}.docx"
            doc.save(target)
            return str(target)
    except PdfConversionError:
        raise
    except Exception as error:
        logger.exception("បំប្លែងបរាជ័យ៖ %s", source.name)
        raise PdfConversionError("បំប្លែង PDF មិនបានសម្រេច។") from error
