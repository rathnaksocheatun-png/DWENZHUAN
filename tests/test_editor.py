import tempfile
import unittest
from pathlib import Path

import pymupdf
from docx import Document
from pptx import Presentation

from core.editor import extract_text, export_text


class EditorExportTests(unittest.TestCase):
    def test_docx_extract_and_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source.docx"
            doc = Document()
            doc.add_paragraph("DWENZHUAN editor test")
            doc.save(source)
            self.assertIn("DWENZHUAN", extract_text(str(source), "docx"))
            target = Path(tmp) / "edited.docx"
            export_text("Edited document", "docx", str(target))
            self.assertTrue(target.is_file())
            self.assertIn("Edited document", extract_text(str(target), "docx"))

    def test_pptx_extract_and_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source.pptx"
            prs = Presentation()
            slide = prs.slides.add_slide(prs.slide_layouts[6])
            box = slide.shapes.add_textbox(100000, 100000, 5000000, 1000000)
            box.text = "DWENZHUAN slide test"
            prs.save(source)
            self.assertIn("DWENZHUAN", extract_text(str(source), "pptx"))
            target = Path(tmp) / "edited.pptx"
            export_text("Edited slide", "pptx", str(target))
            self.assertTrue(target.is_file())
            self.assertIn("Edited slide", extract_text(str(target), "pptx"))

    def test_pdf_text_extraction(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source.pdf"
            pdf = pymupdf.open()
            page = pdf.new_page()
            page.insert_text((72, 72), "DWENZHUAN PDF test")
            pdf.save(source)
            pdf.close()
            self.assertIn("DWENZHUAN", extract_text(str(source), "pdf"))


if __name__ == "__main__":
    unittest.main()
