"""PDF ទៅ PowerPoint៖ ១ ទំព័រ = ១ slide (ជារូបភាព រក្សារូបរាង និងអក្សរខ្មែរ)"""
import io
import logging
from pathlib import Path

import pymupdf
from pptx import Presentation
from pptx.util import Emu

from core.errors import ConversionError

log = logging.getLogger(__name__)
MAX_PAGES, MAX_PIXELS, EMU_PER_PT = 100, 2500, 12700


def convert(pdf_path: str, output_dir: str) -> str:
    """បំប្លែង PDF ជា PPTX"""
    try:
        with pymupdf.open(pdf_path) as pdf:
            if pdf.needs_pass:
                raise ConversionError("PDF ជាប់ពាក្យសម្ងាត់។")
            if not 0 < pdf.page_count <= MAX_PAGES:
                raise ConversionError(f"PDF ត្រូវមាន 1 ដល់ {MAX_PAGES} ទំព័រ។")
            prs = Presentation()
            # ទំហំ slide តាមទំព័រទី១ (PowerPoint កំណត់ 1-56 inch)
            limit = lambda v: int(min(max(v * EMU_PER_PT, 914400), 51206400))
            prs.slide_width = Emu(limit(pdf[0].rect.width))
            prs.slide_height = Emu(limit(pdf[0].rect.height))
            for page in pdf:
                width, height = page.rect.width, page.rect.height
                zoom = min(150 / 72, MAX_PIXELS / max(width, height))
                image = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False)
                scale = min(prs.slide_width / width, prs.slide_height / height)
                w, h = int(width * scale), int(height * scale)
                slide = prs.slides.add_slide(prs.slide_layouts[6])  # slide ទទេ
                slide.shapes.add_picture(io.BytesIO(image.tobytes("png")),
                                         (prs.slide_width - w) // 2,
                                         (prs.slide_height - h) // 2, w, h)
            Path(output_dir).mkdir(parents=True, exist_ok=True)
            target = Path(output_dir, f"{Path(pdf_path).stem}.pptx")
            prs.save(target)
            return str(target)
    except ConversionError:
        raise
    except Exception as error:
        log.exception("pdf_to_pptx បរាជ័យ")
        raise ConversionError("បំប្លែងជា PowerPoint មិនបានសម្រេច។") from error
