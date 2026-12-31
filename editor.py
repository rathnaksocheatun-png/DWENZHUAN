"""In-browser text editor and export endpoints for converted documents."""
import tempfile
import uuid
from pathlib import Path

import pymupdf
from docx import Document
from docx.table import Table
from docx.text.paragraph import Paragraph
from flask import Blueprint, abort, jsonify, render_template, request, send_file
from flask_login import current_user, login_required
from pptx import Presentation
from pptx.util import Inches, Pt

from core.libreoffice import to_pdf
from database import Artifact, utcnow
from extensions import db

editor = Blueprint("editor", __name__)


def extract_text(path, file_type):
    """Extract editable text, including DOCX table cells; complex layout is not retained."""
    if file_type == "docx":
        doc = Document(path)
        parts = []
        # Walk body elements in document order so paragraphs and tables stay in sequence.
        for child in doc.element.body.iterchildren():
            if child.tag.endswith("}p"):
                paragraph = Paragraph(child, doc)
                if paragraph.text.strip():
                    parts.append(paragraph.text)
            elif child.tag.endswith("}tbl"):
                table = Table(child, doc)
                for row in table.rows:
                    cells = [cell.text.replace("\\n", " / ").strip() for cell in row.cells]
                    if any(cells):
                        parts.append("  |  ".join(cells))
        return "\\n\\n".join(parts)
    if file_type == "pptx":
        deck = Presentation(path)
        parts = []
        for index, slide in enumerate(deck.slides, 1):
            parts.append(f"[Slide {index}]")
            parts.extend(
                shape.text for shape in slide.shapes
                if getattr(shape, "has_text_frame", False) and shape.text.strip()
            )
        return "\\n\\n".join(parts)
    with pymupdf.open(path) as pdf:
        return "\\n\\n".join(page.get_text("text") for page in pdf)


@editor.get("/editor/<artifact_id>")
@login_required
def edit_document(artifact_id):
    artifact = Artifact.query.filter_by(public_id=artifact_id, user_id=current_user.id).first_or_404()
    return render_template("editor.html", artifact=artifact)


@editor.post("/api/editor/<artifact_id>/save")
@login_required
def save_document(artifact_id):
    artifact = Artifact.query.filter_by(public_id=artifact_id, user_id=current_user.id).first_or_404()
    payload = request.get_json(silent=True) or {}
    content = payload.get("content")
    if not isinstance(content, str) or len(content) > 2_000_000:
        return jsonify(success=False, error="អត្ថបទមិនត្រឹមត្រូវ ឬធំពេក។"), 400
    artifact.content = content
    artifact.updated_at = utcnow()
    db.session.commit()
    return jsonify(success=True, saved_at=artifact.updated_at.isoformat())


@editor.post("/editor/<artifact_id>/export")
@login_required
def export_document(artifact_id):
    artifact = Artifact.query.filter_by(public_id=artifact_id, user_id=current_user.id).first_or_404()
    content = request.form.get("content", artifact.content)
    if len(content) > 2_000_000:
        abort(400, "អត្ថបទធំពេក។")
    artifact.content = content
    artifact.updated_at = utcnow()
    db.session.commit()
    ext = artifact.output_type if artifact.output_type in {"docx", "pptx", "pdf"} else "docx"
    with tempfile.TemporaryDirectory(prefix="dwenzhuan-export-") as folder:
        folder = Path(folder)
        name = Path(artifact.filename).stem[:100] or "document"
        if ext in {"docx", "pdf"}:
            doc = Document()
            for paragraph in content.splitlines():
                doc.add_paragraph(paragraph)
            docx_path = folder / f"{name}.docx"
            doc.save(docx_path)
            if ext == "docx":
                output = docx_path
            else:
                output = Path(to_pdf(str(docx_path), str(folder)))
        else:
            deck = Presentation()
            layout = deck.slide_layouts[6]
            lines = content.splitlines()
            chunks = [lines[i:i + 12] for i in range(0, max(1, len(lines)), 12)]
            for chunk in chunks:
                slide = deck.slides.add_slide(layout)
                box = slide.shapes.add_textbox(Inches(0.6), Inches(0.45), Inches(12.1), Inches(6.4))
                frame = box.text_frame
                frame.word_wrap = True
                for i, line in enumerate(chunk):
                    paragraph = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
                    paragraph.text = line
                    paragraph.font.size = Pt(18)
            output = folder / f"{name}.pptx"
            deck.save(output)
        mime = {
            "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
            "pdf": "application/pdf",
        }[ext]
        return send_file(output, as_attachment=True, download_name=f"{name}.{ext}", mimetype=mime)


def create_artifact(user_id, filename, output_type, content):
    artifact = Artifact(
        public_id=uuid.uuid4().hex,
        user_id=user_id,
        filename=filename[:255],
        output_type=output_type,
        content=content[:2_000_000],
    )
    db.session.add(artifact)
    db.session.commit()
    return artifact
