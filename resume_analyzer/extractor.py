"""Resume file validation and text extraction for PDF and DOCX files."""

from __future__ import annotations

import io
from dataclasses import dataclass, field
from pathlib import Path

import pymupdf
from docx import Document

from .text_utils import normalize_text

MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_PDF_PAGES = 20
SUPPORTED_EXTENSIONS = {".pdf", ".docx"}


class ResumeExtractionError(ValueError):
    """User-facing extraction problem."""


@dataclass
class ExtractionResult:
    text: str
    source_type: str
    page_count: int | None = None
    warnings: list[str] = field(default_factory=list)


def extract_resume(filename: str, data: bytes) -> ExtractionResult:
    """Validate a resume file and return clean, machine-readable text."""

    suffix = Path(filename or "").suffix.lower()
    if suffix not in SUPPORTED_EXTENSIONS:
        raise ResumeExtractionError("Unsupported file type. Please upload a PDF or DOCX resume.")
    if not data:
        raise ResumeExtractionError("The uploaded file is empty.")
    if len(data) > MAX_FILE_BYTES:
        raise ResumeExtractionError("File is larger than 10 MB. Please upload a smaller resume.")

    try:
        if suffix == ".pdf":
            result = _extract_pdf(data)
        else:
            result = _extract_docx(data)
    except ResumeExtractionError:
        raise
    except Exception as exc:  # pragma: no cover - library-specific failures
        raise ResumeExtractionError(
            "We could not read this file. It may be corrupted or password protected."
        ) from exc

    text = normalize_text(result.text)
    if len(text) < 40 or not any(char.isalpha() for char in text):
        raise ResumeExtractionError(
            "No readable text was found. If this is a scanned PDF, export a text-based PDF "
            "or upload the original DOCX file."
        )
    result.text = text
    return result


def _extract_pdf(data: bytes) -> ExtractionResult:
    document = pymupdf.open(stream=data, filetype="pdf")
    try:
        if document.needs_pass:
            raise ResumeExtractionError("This PDF is password protected. Please upload an unlocked copy.")
        if document.page_count > MAX_PDF_PAGES:
            raise ResumeExtractionError(
                f"This PDF has {document.page_count} pages. Please upload a resume of 20 pages or fewer."
            )

        pages = [page.get_text("text") or "" for page in document]
        text = "\n".join(pages)
        warnings: list[str] = []
        if document.page_count > 1 and len(text.strip()) < 120 * document.page_count:
            warnings.append("Some pages contained very little text. The PDF may be partially image-based.")
        return ExtractionResult(text=text, source_type="PDF", page_count=document.page_count, warnings=warnings)
    finally:
        document.close()


def _extract_docx(data: bytes) -> ExtractionResult:
    document = Document(io.BytesIO(data))
    parts: list[str] = []

    for paragraph in document.paragraphs:
        value = paragraph.text.strip()
        if value:
            parts.append(value)

    for table in document.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                parts.append(" | ".join(dict.fromkeys(cells)))

    for section in document.sections:
        for container in (section.header, section.footer):
            for paragraph in container.paragraphs:
                value = paragraph.text.strip()
                if value:
                    parts.append(value)

    warnings: list[str] = []
    if not parts:
        warnings.append("The DOCX file did not contain any text paragraphs.")
    return ExtractionResult(text="\n".join(parts), source_type="DOCX", warnings=warnings)
