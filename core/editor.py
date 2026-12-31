"""Simple browser text editor and exporters for converted documents."""
from pathlib import Path
import subprocess
import tempfile

import pymupdf
from docx import Document
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from pptx import Presentation
from pptx.oxml.xmlchemy import OxmlElement as PptxOxmlElement


def extract_text(path: str, kind: str) -> str:
    path = Path(path)
    if kind == "docx":
        doc = Document(path)
        chunks = [p.text for p in doc.paragraphs]
        for table in doc.tables:
            for row in table.rows:
                chunks.append(" | ".join(cell.text for cell in row.cells))
        return "\n".join(chunks)
    if kind == "pptx":
        prs = Presentation(path)
        chunks = []
        for slide in prs.slides:
            for shape in slide.shapes:
                if getattr(shape, "has_text_frame", False) and shape.text.strip():
                    chunks.append(shape.text)
            chunks.append("")
        return "\n".join(chunks).strip()
    if kind == "pdf":
        with pymupdf.open(path) as pdf:
            return "\n\n".join(page.get_text("text") for page in pdf).strip()
    raise ValueError("Unsupported document type")


def export_text(content: str, kind: str, destination: str) -> str:
    target = Path(destination)
    target.parent.mkdir(parents=True, exist_ok=True)
    if kind == "docx":
        doc = Document()
        for line in content.splitlines():
            paragraph = doc.add_paragraph()
            run = paragraph.add_run(line)
            run.font.name = "Khmer OS Siemreap"
            rpr = run._element.get_or_add_rPr()
            fonts = rpr.rFonts
            if fonts is None:
                fonts = OxmlElement("w:rFonts")
                rpr.insert(0, fonts)
            for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
                fonts.set(qn(attr), "Khmer OS Siemreap")
            run.font.complex_script = True
        doc.save(target)
    elif kind == "pptx":
        prs = Presentation()
        layout = prs.slide_layouts[6]
        lines = content.splitlines() or [""]
        for offset in range(0, len(lines), 12):
            slide = prs.slides.add_slide(layout)
            box = slide.shapes.add_textbox(457200, 457200, prs.slide_width-914400, prs.slide_height-914400)
            frame = box.text_frame
            frame.word_wrap = True
            for i, line in enumerate(lines[offset:offset+12]):
                p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
                run = p.add_run()
                run.text = line
                run.font.name = "Khmer OS Siemreap"
                rpr = run._r.get_or_add_rPr()
                cs = rpr.find(qn("a:cs"))
                if cs is None:
                    cs = PptxOxmlElement("a:cs")
                    rpr.append(cs)
                cs.set("typeface", "Khmer OS Siemreap")
        prs.save(target)
    elif kind == "pdf":
        with tempfile.TemporaryDirectory(prefix="dwenzhuan-export-") as tmp:
            docx = Path(tmp) / "edited.docx"
            doc = Document()
            for line in content.splitlines():
                paragraph = doc.add_paragraph()
                run = paragraph.add_run(line)
                run.font.name = "Khmer OS Siemreap"
                rpr = run._element.get_or_add_rPr()
                fonts = rpr.rFonts
                if fonts is None:
                    fonts = OxmlElement("w:rFonts")
                    rpr.insert(0, fonts)
                for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
                    fonts.set(qn(attr), "Khmer OS Siemreap")
                run.font.complex_script = True
            doc.save(docx)
            result = subprocess.run(
                ["libreoffice", "-env:UserInstallation=file://" + tmp + "/lo-profile",
                 "--headless", "--convert-to", "pdf", "--outdir", tmp, str(docx)],
                capture_output=True, text=True, timeout=180, check=False,
            )
            generated = Path(tmp) / "edited.pdf"
            if result.returncode != 0 or not generated.exists():
                raise RuntimeError("PDF export failed")
            generated.replace(target)
    else:
        raise ValueError("Unsupported export type")
    return str(target)
