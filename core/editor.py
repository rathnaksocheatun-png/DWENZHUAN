"""Simple browser text editor and exporters for converted documents."""
from pathlib import Path
import subprocess
import tempfile

import pymupdf
from docx import Document
from pptx import Presentation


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
            doc.add_paragraph(line)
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
                p.text = line
        prs.save(target)
    elif kind == "pdf":
        with tempfile.TemporaryDirectory(prefix="dwenzhuan-export-") as tmp:
            docx = Path(tmp) / "edited.docx"
            doc = Document()
            for line in content.splitlines():
                doc.add_paragraph(line)
            doc.save(docx)
            result = subprocess.run(
                ["libreoffice", "-env:UserInstallation=file://" + tmp + "/lo-profile",
                 "--headless", "--convert-to", "pdf", "--outdir", str(target.parent), str(docx)],
                capture_output=True, text=True, timeout=180, check=False,
            )
            generated = target.parent / "edited.pdf"
            if result.returncode != 0 or not generated.exists():
                raise RuntimeError("PDF export failed")
            generated.replace(target)
    else:
        raise ValueError("Unsupported export type")
    return str(target)
