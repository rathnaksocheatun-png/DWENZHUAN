"""ជ្រើស engine តាម (input, output)"""
import importlib
import shutil
import tempfile
from pathlib import Path

from core.detector import detect
from core.errors import ConversionError

ROUTES = {
    ("pdf", "docx"): "core.pdf_to_docx",
    ("docx", "pdf"): "core.docx_to_pdf",
    ("pptx", "pdf"): "core.pptx_to_pdf",
    ("pdf", "pptx"): "core.pdf_to_pptx",
}


def convert(path: str, output_format: str, output_dir: str) -> str:
    """ពិនិត្យឯកសារ រួចបំប្លែង"""
    source_type = detect(path)
    module_name = ROUTES.get((source_type, output_format.lower().lstrip(".")))
    if not module_name:
        raise ConversionError("មិនគាំទ្រការបំប្លែងគូនេះទេ។")
    engine = importlib.import_module(module_name)  # ផ្ទុកតែពេលត្រូវការ
    with tempfile.TemporaryDirectory() as work:
        # ដាក់ extension ត្រឹមត្រូវតាមខ្លឹមសារពិត
        safe = Path(work, f"{Path(path).stem}.{source_type}")
        shutil.copyfile(path, safe)
        try:
            return engine.convert(str(safe), output_dir)
        except ConversionError:
            raise
        except Exception as error:  # រួមទាំង PdfConversionError
            raise ConversionError(str(error) or "បំប្លែងមិនបានសម្រេច។") from error
