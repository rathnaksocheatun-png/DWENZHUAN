"""PowerPoint ទៅ PDF។"""
from core.libreoffice import to_pdf


def convert(pptx_path: str, output_dir: str) -> str:
    """បម្លែង PPTX ទៅ PDF។"""
    return to_pdf(pptx_path, output_dir)
