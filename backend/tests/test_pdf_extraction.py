"""In-memory PyMuPDF extraction tests; no source PDF is written to disk."""

from __future__ import annotations

from io import BytesIO

import pymupdf as fitz
import pytest

from backend.knowledge.pdf_extractor import PDFExtractionError, extract_pdf_pages


def make_synthetic_pdf() -> bytes:
    document = fitz.open()
    first = document.new_page()
    first.insert_text((72, 72), "Synthetic page text - not approved evidence.")
    document.new_page()  # intentionally blank page
    image_page = document.new_page()
    pixmap = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 4, 4), False)
    pixmap.clear_with(255)
    image_page.insert_image(fitz.Rect(72, 72, 144, 144), stream=pixmap.tobytes("png"))
    document.set_metadata({"title": "Synthetic PDF Test", "author": "JanSathi unit test", "subject": "Synthetic version 0.2"})
    output = BytesIO()
    output.write(document.tobytes())
    document.close()
    return output.getvalue()


def test_synthetic_pdf_extracts_page_text_metadata_and_traceability() -> None:
    extracted = extract_pdf_pages(make_synthetic_pdf())
    assert extracted.document_title == "Synthetic PDF Test"
    assert extracted.document_version is None
    assert len(extracted.pages) == 3
    assert extracted.pages[0].page_number == 1
    assert extracted.pages[0].original_text.strip() == "Synthetic page text - not approved evidence."
    assert extracted.approval_status == "unapproved"


def test_empty_pdf_page_is_marked_empty_without_claiming_ocr_needed() -> None:
    extracted = extract_pdf_pages(make_synthetic_pdf())
    page = extracted.pages[1]
    assert page.page_number == 2
    assert page.empty is True
    assert page.has_images is False
    assert page.requires_ocr is False


def test_image_only_page_is_identified_as_ocr_candidate_without_running_ocr() -> None:
    extracted = extract_pdf_pages(make_synthetic_pdf())
    page = extracted.pages[2]
    assert page.empty is True
    assert page.has_images is True
    assert page.requires_ocr is True


def test_explicit_document_metadata_overrides_pdf_metadata() -> None:
    extracted = extract_pdf_pages(make_synthetic_pdf(), document_title="Reviewed Input", document_version="draft-3")
    assert extracted.document_title == "Reviewed Input"
    assert extracted.document_version == "draft-3"


def test_invalid_pdf_fails_with_safe_error() -> None:
    with pytest.raises(PDFExtractionError, match="could not be opened"):
        extract_pdf_pages(b"not a PDF")
