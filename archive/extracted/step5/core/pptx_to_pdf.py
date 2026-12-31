"""PowerPoint ទៅ PDF"""
from core.libreoffice import to_pdf


def convert(pptx_path: str, output_dir: str) -> str:
    """បំប្លែង PowerPoint ជា PDF ហើយត្រឡប់ទីតាំង file"""
    return to_pdf(pptx_path, output_dir)
