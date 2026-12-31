"""Wrapper សម្រាប់ Chakkhu-OCR-Khmer (Ing Muyleang, Apache-2.0)"""
import os
import re
import sys
import tempfile
from functools import lru_cache
from statistics import median

from PIL import Image

KH_DIGITS = str.maketrans("០១២៣៤៥៦៧៨៩", "0123456789")
NUM = r"(\d[\d,]*(?:\.\d{1,2})?)"
AMOUNT = re.compile(rf"(?:\$\s*{NUM}|{NUM}\s*(?:USD|\$))", re.I)
REFERENCE = re.compile(r"(?:trx\.?\s*id|transaction\s*id|ref(?:erence)?\.?\s*#?|hash|apv)\s*[:#]?\s*([A-Z0-9]{6,})", re.I)


@lru_cache(maxsize=1)
def _model():
    """ផ្ទុក model ម្ដងគត់។ កូដមកពី Hugging Face ដូច្នេះត្រូវចាក់សោ version"""
    from huggingface_hub import snapshot_download
    folder = snapshot_download("muyleanging/Chakkhu-OCR-Khmer",
                               revision=os.environ["OCR_REVISION"])
    sys.path.insert(0, folder)
    from chakkhu import load, read
    return (*load(folder), read)


def split_lines(image: Image.Image) -> list[Image.Image]:
    """កាត់រូបជាបន្ទាត់ (model អានបានតែមួយបន្ទាត់ម្ដង)"""
    gray = image.convert("L")
    width, height = gray.size
    lines, top = [], None
    for y in range(height + 1):
        ink = False
        if y < height:
            row = list(gray.crop((width // 12, y, width - width // 12, y + 1)).getdata())
            middle = median(row)
            ink = sum(abs(p - middle) > 40 for p in row) > 2
        if ink and top is None:
            top = y
        elif not ink and top is not None:
            if y - top >= 8:
                lines.append(image.crop((0, max(0, top - 4), width, min(height, y + 4))))
            top = None
    return lines[:60]


def extract_text(image_path: str) -> str:
    """ទាញអត្ថបទពីរូបភាព"""
    model, tokenizer, read = _model()
    with Image.open(image_path) as img, tempfile.TemporaryDirectory() as folder:
        paths = []
        for i, line in enumerate(split_lines(img.convert("RGB"))):
            paths.append(os.path.join(folder, f"{i}.png"))
            line.save(paths[-1])
        return "\n".join(read(model, tokenizer, paths)) if paths else ""


def extract_amounts(text: str) -> set[float]:
    """ចំនួនលុយ USD ទាំងអស់ (មិនយក 0.00 ដូចជាថ្លៃសេវា)"""
    found = AMOUNT.findall(text.translate(KH_DIGITS))
    return {v for a, b in found if (v := float((a or b).replace(",", "")))}


def extract_reference(text: str) -> str | None:
    """លេខប្រតិបត្តិការ សម្រាប់ការពារប្រើវិក្កយបត្រចាស់"""
    match = REFERENCE.search(text.translate(KH_DIGITS))
    return match.group(1).upper() if match else None
