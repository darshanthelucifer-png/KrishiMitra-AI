"""
File handling utilities for processing PDF agricultural books and image inputs.

Learning Focus (Python Concepts):
- Context Managers (with statement): Safe resource handling when opening file streams
  so descriptors are closed immediately even if exceptions occur.
- Error Handling (try...except): Graceful fallbacks when reading complex or scanned PDFs.
"""

import io
import json
from pathlib import Path
from typing import Any

from app.core.logging import get_logger
from app.utils.text_utils import clean_text

logger = get_logger(__name__)


def is_garbled_or_empty(text: str) -> bool:
    """
    Checks if extracted text appears corrupted, legacy-encoded (filled with '?'),
    or essentially empty.
    """
    cleaned = text.strip()
    if len(cleaned) < 30:
        return True
    # If more than 15% of characters are '?', it's a corrupted font encoding
    question_count = cleaned.count("?")
    if question_count / max(len(cleaned), 1) > 0.15:
        return True
    return False


def ocr_page_fallback(page: Any) -> str:
    """
    Renders PyMuPDF page pixmap and runs OCR (Tesseract with 'kan' + 'eng')
    for scanned or legacy-encoded Kannada documents.
    """
    try:
        import pytesseract
        from PIL import Image

        pix = page.get_pixmap(dpi=200)
        img = Image.open(io.BytesIO(pix.tobytes("png")))

        try:
            ocr_text = pytesseract.image_to_string(img, lang="kan+eng")
        except Exception:
            try:
                ocr_text = pytesseract.image_to_string(img, lang="kan")
            except Exception:
                ocr_text = pytesseract.image_to_string(img)

        return clean_text(ocr_text)
    except ImportError:
        logger.debug("pytesseract or Pillow not available for OCR fallback.")
        return ""
    except Exception as exc:
        logger.warning(f"OCR fallback extraction failed: {exc}")
        return ""


def extract_pdf_pages(pdf_path: str | Path) -> list[dict[str, Any]]:
    """
    Extracts text page-by-page from a PDF or its companion clean UTF-8 JSON file.
    Includes OCR fallback for scanned or legacy-encoded Kannada PDFs.
    Returns list of dicts: [{"page": 1, "text": "...", "book": "filename.pdf"}, ...]
    """
    path_obj = Path(pdf_path)
    if not path_obj.exists():
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")

    book_name = path_obj.stem.replace("_", " ").title()
    pages_data: list[dict[str, Any]] = []

    # Priority 1: Check for pristine companion JSON with verified UTF-8 Kannada text
    companion_json = path_obj.with_suffix(".json")
    if companion_json.exists():
        try:
            with open(companion_json, encoding="utf-8") as jf:
                data = json.load(jf)
                for item in data.get("pages", []):
                    cleaned = clean_text(item.get("text", ""))
                    if cleaned and not is_garbled_or_empty(cleaned):
                        pages_data.append(
                            {
                                "page": item.get("page", 1),
                                "text": cleaned,
                                "book": book_name,
                                "file_name": path_obj.name,
                            }
                        )
            if pages_data:
                logger.info(f"Loaded {len(pages_data)} pages from companion JSON: {companion_json.name}")
                return pages_data
        except Exception as err:
            logger.warning(f"Could not read companion JSON {companion_json}: {err}")

    # Priority 2: Extract text using PyMuPDF (fitz) with OCR fallback on garbled text
    try:
        import fitz  # PyMuPDF

        with fitz.open(str(path_obj)) as doc:
            for page_index in range(len(doc)):
                page = doc[page_index]
                raw_text = page.get_text("text")
                cleaned = clean_text(raw_text)

                # Check if extracted text is garbled or empty (e.g. Helvetica font bug)
                if is_garbled_or_empty(cleaned):
                    logger.info(
                        f"Page {page_index + 1} of {path_obj.name} has garbled/empty text. Attempting OCR fallback..."
                    )
                    ocr_text = ocr_page_fallback(page)
                    if ocr_text and not is_garbled_or_empty(ocr_text):
                        cleaned = ocr_text
                        logger.info(f"Page {page_index + 1} recovered via OCR ({len(cleaned)} chars).")

                if cleaned:
                    pages_data.append(
                        {
                            "page": page_index + 1,
                            "text": cleaned,
                            "book": book_name,
                            "file_name": path_obj.name,
                        }
                    )
    except Exception as exc:
        logger.error(f"Error extracting PDF text from {pdf_path}: {exc}")
        raise

    return pages_data
