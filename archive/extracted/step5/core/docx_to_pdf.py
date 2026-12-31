"""Word ទៅ PDF"""
from core.libreoffice import to_pdf


def convert(docx_path: str, output_dir: str) -> str:
    """បំប្លែង Word ជា PDF ហើយត្រឡប់ទីតាំង file"""
    return to_pdf(docx_path, output_dir)
