"""បម្លែង PowerPoint PPTX ទៅ PDF។"""
from core.libreoffice import to_pdf


def convert(pptx_path: str, output_dir: str) -> str:
    return to_pdf(pptx_path, output_dir)
