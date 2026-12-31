"""Word ទៅ PDF។"""
from core.libreoffice import to_pdf


def convert(docx_path: str, output_dir: str) -> str:
    """បម្លែង DOCX ទៅ PDF។"""
    return to_pdf(docx_path, output_dir)
