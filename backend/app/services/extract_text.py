"""Extract plain text from uploaded course materials (PDF, DOCX, PPTX, XLSX, TXT)."""

from __future__ import annotations

import logging
from pathlib import Path

logger = logging.getLogger("upvex.extract")

ALLOWED_EXTENSIONS = frozenset({".pdf", ".docx", ".pptx", ".xlsx", ".xls", ".txt", ".md", ".csv"})
MAX_CHARS_PER_FILE = 80_000


def extract_text(path: str | Path, *, filename: str | None = None) -> str:
    path = Path(path)
    suffix = (Path(filename).suffix if filename else path.suffix).lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise ValueError(f"Unsupported file type: {suffix or '(none)'}")

    if suffix in (".txt", ".md", ".csv"):
        text = path.read_text(encoding="utf-8", errors="ignore")
    elif suffix == ".pdf":
        text = _pdf(path)
    elif suffix == ".docx":
        text = _docx(path)
    elif suffix == ".pptx":
        text = _pptx(path)
    elif suffix in (".xlsx", ".xls"):
        text = _xlsx(path)
    else:
        raise ValueError(f"Unsupported file type: {suffix}")

    text = " ".join(text.split())
    if len(text) > MAX_CHARS_PER_FILE:
        text = text[:MAX_CHARS_PER_FILE] + "\n…[truncated]"
    return text.strip()


def _pdf(path: Path) -> str:
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    parts = []
    for page in reader.pages[:80]:
        parts.append(page.extract_text() or "")
    return "\n".join(parts)


def _docx(path: Path) -> str:
    from docx import Document

    doc = Document(str(path))
    return "\n".join(p.text for p in doc.paragraphs if p.text)


def _pptx(path: Path) -> str:
    from pptx import Presentation

    prs = Presentation(str(path))
    parts = []
    for slide in prs.slides:
        for shape in slide.shapes:
            if hasattr(shape, "text") and shape.text:
                parts.append(shape.text)
    return "\n".join(parts)


def _xlsx(path: Path) -> str:
    from openpyxl import load_workbook

    wb = load_workbook(str(path), read_only=True, data_only=True)
    parts = []
    for sheet in wb.worksheets[:10]:
        parts.append(f"# Sheet: {sheet.title}")
        for i, row in enumerate(sheet.iter_rows(values_only=True)):
            if i > 200:
                break
            cells = [str(c) for c in row if c is not None]
            if cells:
                parts.append(" | ".join(cells))
    return "\n".join(parts)
