"""Text recognition for scanned PDF pages (optional).

Needs the `tesseract` program (with the language packs, e.g. deu and eng) and a way to render PDF pages:
the Python package `pypdfium2` (``pip install "spuernase[ocr]"``) or the `pdftoppm` program (poppler).
Without them, scanned PDFs come back with ``needs_ocr: true`` as before.

Settings: SPUERNASE_OCR=auto|off, SPUERNASE_OCR_LANG (default "deu+eng"), SPUERNASE_OCR_MAX_PAGES (default 30).
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Optional

DPI = 200
#: A page with fewer extracted characters than this counts as scanned
MIN_CHARS = 25


def lang() -> str:
    return os.environ.get("SPUERNASE_OCR_LANG", "deu+eng")


def max_pages() -> int:
    return int(os.environ.get("SPUERNASE_OCR_MAX_PAGES", "30"))


def _renderer() -> Optional[str]:
    try:
        import pypdfium2  # noqa: F401
        return "pypdfium2"
    except ImportError:
        return "pdftoppm" if shutil.which("pdftoppm") else None


def available() -> Optional[str]:
    """None when OCR can run, else the reason why not."""
    if os.environ.get("SPUERNASE_OCR", "auto").lower() == "off":
        return "switched off (SPUERNASE_OCR=off)"
    if not shutil.which("tesseract"):
        return "the tesseract program is missing"
    if not _renderer():
        return "pypdfium2 or pdftoppm is needed to render PDF pages"
    return None


def _render(body: bytes, pages: list, tmp: Path) -> dict:
    """Render the given 0-based page numbers to PNG files; returns {page: path}."""
    out = {}
    if _renderer() == "pypdfium2":
        import pypdfium2 as pdfium

        pdf = pdfium.PdfDocument(body)
        try:
            for i in pages:
                image = pdf[i].render(scale=DPI / 72).to_pil()
                path = tmp / f"p{i}.png"
                image.save(path)
                out[i] = path
        finally:
            pdf.close()
        return out
    src = tmp / "doc.pdf"
    src.write_bytes(body)
    for i in pages:
        prefix = tmp / f"p{i}"
        subprocess.run(["pdftoppm", "-r", str(DPI), "-f", str(i + 1), "-l", str(i + 1), "-png", "-singlefile",
                        str(src), str(prefix)], capture_output=True, timeout=60, check=True)
        out[i] = prefix.with_suffix(".png")
    return out


def recognise(body: bytes, pages: list) -> dict:
    """OCR text for the given 0-based pages (at most SPUERNASE_OCR_MAX_PAGES); returns {page: text}."""
    pages = pages[: max_pages()]
    result = {}
    with tempfile.TemporaryDirectory(prefix="spuernase-ocr-") as tmp:
        for i, png in _render(body, pages, Path(tmp)).items():
            proc = subprocess.run(["tesseract", str(png), "stdout", "-l", lang(), "--psm", "3"],
                                  capture_output=True, text=True, timeout=120)
            text = proc.stdout.strip()
            if proc.returncode == 0 and text:
                result[i] = text
    return result
