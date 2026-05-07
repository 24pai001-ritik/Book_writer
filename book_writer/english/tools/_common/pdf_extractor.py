"""
NCERT PDF text extraction with OCR fallback.

Strategy:
1. pdfplumber for text extraction (works for most NCERT PDFs)
2. If text extraction yields fewer than MIN_CHARS_PER_PAGE chars on average,
   fall back to OCR via pytesseract
3. NFC normalisation applied to all output (mandatory for Hindi)

Returns structured chapter representation:
    {
        "page_count": int,
        "title": str (best-effort from first page),
        "approx_wordcount": int,
        "pages": [{"page": int, "text": str}, ...],
        "figures": [{"page": int, "approx_box": [...], "caption": str?}, ...],
        "extraction_method": "text" | "ocr" | "hybrid",
        "language_detected": "english" | "hindi" | "mixed",
    }
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

# Soft imports — pipeline can run with placeholder for testing
try:
    import pdfplumber
    _HAS_PDFPLUMBER = True
except ImportError:
    _HAS_PDFPLUMBER = False

try:
    import pytesseract
    from PIL import Image
    _HAS_OCR = True
except ImportError:
    _HAS_OCR = False


MIN_CHARS_PER_PAGE = 200  # below this average, fall back to OCR


@dataclass
class ExtractedPage:
    page: int
    text: str
    char_count: int
    has_figures: bool = False
    figure_boxes: list = field(default_factory=list)


@dataclass
class ExtractedDocument:
    page_count: int = 0
    title: str = ""
    approx_wordcount: int = 0
    pages: list[ExtractedPage] = field(default_factory=list)
    figures: list[dict] = field(default_factory=list)
    extraction_method: str = ""
    language_detected: str = "unknown"
    nfc_normalized: bool = False
    notes: list[str] = field(default_factory=list)

    @property
    def full_text(self) -> str:
        return "\n\n".join(p.text for p in self.pages)

    def to_dict(self) -> dict:
        return {
            "page_count": self.page_count,
            "title": self.title,
            "approx_wordcount": self.approx_wordcount,
            "pages": [
                {"page": p.page, "text": p.text, "char_count": p.char_count,
                 "has_figures": p.has_figures, "figure_boxes": p.figure_boxes}
                for p in self.pages
            ],
            "figures": self.figures,
            "extraction_method": self.extraction_method,
            "language_detected": self.language_detected,
            "nfc_normalized": self.nfc_normalized,
            "notes": self.notes,
        }


# ---- Language detection ----------------------------------------------------

def detect_language(text: str) -> str:
    """Simple Devanagari-codepoint count vs ASCII letter count."""
    if not text:
        return "unknown"
    devanagari = sum(1 for ch in text if 0x0900 <= ord(ch) <= 0x097F)
    latin = sum(1 for ch in text if 0x41 <= ord(ch) <= 0x7A)
    total_alpha = devanagari + latin
    if total_alpha == 0:
        return "unknown"
    deva_ratio = devanagari / total_alpha
    if deva_ratio > 0.7:
        return "hindi"
    if deva_ratio < 0.05:
        return "english"
    return "mixed"


# ---- Title extraction heuristic --------------------------------------------

def extract_title(first_page_text: str) -> str:
    """Best-effort title extraction from first page."""
    lines = [ln.strip() for ln in first_page_text.split("\n") if ln.strip()]
    # Heuristic: first line that's 2-15 words and not "Chapter N" alone
    for ln in lines[:8]:
        words = ln.split()
        if 2 <= len(words) <= 15:
            if not re.match(r"^(Chapter|Lesson|Unit|पाठ)\s+\d+\s*$", ln):
                return ln
    return lines[0] if lines else ""


# ---- Text extraction (primary) ---------------------------------------------

def _extract_with_pdfplumber(pdf_path: Path) -> ExtractedDocument:
    if not _HAS_PDFPLUMBER:
        raise ImportError("pdfplumber not installed. pip install pdfplumber")

    doc = ExtractedDocument()
    with pdfplumber.open(pdf_path) as pdf:
        doc.page_count = len(pdf.pages)
        for i, page in enumerate(pdf.pages):
            text = page.extract_text() or ""
            text = unicodedata.normalize("NFC", text)
            char_count = len(text)

            # Detect figure regions (images)
            figure_boxes = []
            try:
                images = page.images or []
                for img in images:
                    figure_boxes.append({
                        "x0": img.get("x0"), "y0": img.get("y0"),
                        "x1": img.get("x1"), "y1": img.get("y1"),
                    })
            except Exception:
                pass

            doc.pages.append(ExtractedPage(
                page=i + 1,
                text=text,
                char_count=char_count,
                has_figures=len(figure_boxes) > 0,
                figure_boxes=figure_boxes,
            ))
            if figure_boxes:
                doc.figures.extend({
                    "page": i + 1, "box": fb,
                } for fb in figure_boxes)

    doc.extraction_method = "text"
    doc.nfc_normalized = True

    # Aggregate stats
    total_chars = sum(p.char_count for p in doc.pages)
    avg_chars = total_chars / max(doc.page_count, 1)
    if avg_chars < MIN_CHARS_PER_PAGE:
        doc.notes.append(f"Low text density ({avg_chars:.0f} chars/page); OCR may help")

    doc.approx_wordcount = sum(len(p.text.split()) for p in doc.pages)
    if doc.pages:
        doc.title = extract_title(doc.pages[0].text)
    doc.language_detected = detect_language(doc.full_text)
    return doc


# ---- OCR fallback ----------------------------------------------------------

def _extract_with_ocr(pdf_path: Path, language_hint: str = "eng") -> ExtractedDocument:
    """
    OCR fallback for scanned NCERT PDFs.

    language_hint = "eng" (English) | "hin" (Hindi) | "eng+hin" (mixed).
    Requires tesseract binaries with hi traineddata installed:
        apt-get install tesseract-ocr tesseract-ocr-hin
    """
    if not _HAS_OCR:
        raise ImportError("pytesseract or Pillow not installed.")
    if not _HAS_PDFPLUMBER:
        raise ImportError("pdfplumber needed to rasterise pages.")

    doc = ExtractedDocument()
    with pdfplumber.open(pdf_path) as pdf:
        doc.page_count = len(pdf.pages)
        for i, page in enumerate(pdf.pages):
            try:
                pil_image = page.to_image(resolution=300).original
                text = pytesseract.image_to_string(pil_image, lang=language_hint)
                text = unicodedata.normalize("NFC", text)
            except Exception as e:
                text = ""
                doc.notes.append(f"OCR failed on page {i + 1}: {e}")

            doc.pages.append(ExtractedPage(
                page=i + 1, text=text, char_count=len(text),
            ))

    doc.extraction_method = "ocr"
    doc.nfc_normalized = True
    doc.approx_wordcount = sum(len(p.text.split()) for p in doc.pages)
    if doc.pages:
        doc.title = extract_title(doc.pages[0].text)
    doc.language_detected = detect_language(doc.full_text)
    return doc


# ---- Public API ------------------------------------------------------------

def extract_pdf(
    pdf_path: Path,
    *,
    force_ocr: bool = False,
    language_hint: str = "eng",
) -> ExtractedDocument:
    """
    Extract text from an NCERT PDF.

    Args:
        pdf_path: Path to the PDF file
        force_ocr: skip text extraction, go straight to OCR
        language_hint: "eng" | "hin" | "eng+hin" — for OCR fallback

    Returns:
        ExtractedDocument with pages, figures, language detection.
    """
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    if force_ocr:
        return _extract_with_ocr(pdf_path, language_hint=language_hint)

    # Try text extraction first
    try:
        doc = _extract_with_pdfplumber(pdf_path)
    except ImportError as e:
        raise RuntimeError(f"PDF extraction unavailable: {e}")

    # If too sparse, retry with OCR
    avg_chars = sum(p.char_count for p in doc.pages) / max(doc.page_count, 1)
    if avg_chars < MIN_CHARS_PER_PAGE and _HAS_OCR:
        try:
            ocr_doc = _extract_with_ocr(pdf_path, language_hint=language_hint)
            ocr_avg = sum(p.char_count for p in ocr_doc.pages) / max(ocr_doc.page_count, 1)
            if ocr_avg > avg_chars * 2:
                ocr_doc.notes.append(f"Used OCR fallback (text avg={avg_chars:.0f}, ocr avg={ocr_avg:.0f})")
                return ocr_doc
        except ImportError:
            doc.notes.append("OCR fallback unavailable; install pytesseract")

    return doc


# ---- CLI -------------------------------------------------------------------

if __name__ == "__main__":
    import argparse, sys
    p = argparse.ArgumentParser(description="Extract NCERT PDF to structured JSON.")
    p.add_argument("--pdf", required=True)
    p.add_argument("--output", required=True, help="Where to write the extracted JSON")
    p.add_argument("--force-ocr", action="store_true")
    p.add_argument("--language", default="eng", help="OCR language hint: eng | hin | eng+hin")
    args = p.parse_args()

    doc = extract_pdf(Path(args.pdf), force_ocr=args.force_ocr, language_hint=args.language)
    out = Path(args.output)
    out.write_text(json.dumps(doc.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Pages:           {doc.page_count}")
    print(f"Method:          {doc.extraction_method}")
    print(f"Language:        {doc.language_detected}")
    print(f"Title (guess):   {doc.title}")
    print(f"Word count:      {doc.approx_wordcount}")
    print(f"Figure regions:  {len(doc.figures)}")
    print(f"Output:          {out}")
    if doc.notes:
        print(f"Notes:           {doc.notes}")
