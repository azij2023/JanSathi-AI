"""Page-level PDF text extraction foundation; extraction is never approval."""

from __future__ import annotations

from os import PathLike
from pathlib import Path

import pymupdf as fitz

from backend.knowledge.schemas import ExtractedPDF, ExtractedPDFPage


class PDFExtractionError(ValueError):
    """Safe PDF extraction failure that never includes source text or file paths."""


def extract_pdf_pages(
    source: bytes | bytearray | str | PathLike[str],
    *,
    document_title: str | None = None,
    document_version: str | None = None,
) -> ExtractedPDF:
    """Extract original page text and mark image-only pages as OCR candidates.

    ``source`` may be bytes (kept in memory) or an explicitly provided local
    path. Extracted content is always marked fictional=False and unapproved;
    this helper does not infer policy or upgrade evidence status.
    """

    try:
        if isinstance(source, (bytes, bytearray)):
            document = fitz.open(stream=bytes(source), filetype="pdf")
            fallback_title = "Untitled PDF"
        else:
            document = fitz.open(source)
            fallback_title = Path(source).name
        with document:
            raw_metadata = document.metadata or {}
            metadata = {
                str(key): str(value)
                for key, value in raw_metadata.items()
                if value is not None and str(value).strip()
            }
            title = document_title or metadata.get("title") or fallback_title
            version = document_version or metadata.get("version")
            pages: list[ExtractedPDFPage] = []
            for page_index in range(document.page_count):
                page = document.load_page(page_index)
                original_text = page.get_text("text")
                has_images = bool(page.get_images(full=True))
                empty = not original_text.strip()
                pages.append(
                    ExtractedPDFPage(
                        page_number=page_index + 1,
                        original_text=original_text,
                        empty=empty,
                        has_images=has_images,
                        requires_ocr=empty and has_images,
                    )
                )
            if not pages:
                raise PDFExtractionError("PDF contains no pages.")
    except PDFExtractionError:
        raise
    except (fitz.FileDataError, RuntimeError, ValueError, OSError, TypeError):
        raise PDFExtractionError("PDF could not be opened or extracted.") from None

    return ExtractedPDF(
        document_title=title,
        document_version=version,
        metadata=metadata,
        pages=pages,
        fictional=False,
        approval_status="unapproved",
    )
