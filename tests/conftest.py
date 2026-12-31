"""Fixtures តូចៗសម្រាប់សាកល្បង DWENZHUAN។"""
from io import BytesIO

import fitz
import pytest
from docx import Document
from flask import Flask
from pptx import Presentation

from extensions import db


@pytest.fixture
def test_app():
    """បង្កើត Flask app និង SQLite បណ្ដោះអាសន្នសម្រាប់ tests។"""
    app = Flask("dwenzhuan-tests")
    app.config.update(
        TESTING=True,
        SECRET_KEY="test-only-secret",
        SQLALCHEMY_DATABASE_URI="sqlite://",
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
    )
    db.init_app(app)
    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def sample_pdf(tmp_path):
    """បង្កើត PDF មួយទំព័រដែលមានអក្សរខ្មែរ និងចំណងជើង។"""
    path = tmp_path / "sample.pdf"
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "DWENZHUAN Test Heading", fontsize=22)
    page.insert_text((72, 110), "DWENZHUAN sample body text", fontsize=12)
    doc.save(path)
    doc.close()
    return path


@pytest.fixture
def sample_docx(tmp_path):
    """បង្កើត DOCX តូចមួយមាន heading និង table។"""
    path = tmp_path / "sample.docx"
    doc = Document()
    doc.add_heading("DWENZHUAN Test Heading", level=1)
    doc.add_paragraph("អត្ថបទសាកល្បង")
    table = doc.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "ឈ្មោះ"
    table.cell(0, 1).text = "តម្លៃ"
    doc.save(path)
    return path


@pytest.fixture
def sample_pptx(tmp_path):
    """បង្កើត PPTX តូចមួយមានចំណងជើង។"""
    path = tmp_path / "sample.pptx"
    prs = Presentation()
    slide = prs.slides.add_slide(prs.slide_layouts[0])
    slide.shapes.title.text = "DWENZHUAN Test"
    prs.save(path)
    return path


@pytest.fixture
def tiny_png():
    """បង្កើត PNG តូចមួយក្នុង memory សម្រាប់សាកល្បងរូបភាព។"""
    from PIL import Image
    stream = BytesIO()
    Image.new("RGB", (2, 2), "white").save(stream, format="PNG")
    return stream.getvalue()
