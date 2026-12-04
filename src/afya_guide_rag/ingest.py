"""Read PDFs into per-page text, keeping the document id and PDF page number."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader

# pypdf logs font warnings for these WHO files; the text is still extracted.
logging.getLogger("pypdf").setLevel(logging.ERROR)


@dataclass(frozen=True)
class Page:
    doc: str  # document id, the PDF file stem (see data/raw/SOURCES.md)
    page: int  # 1-based PDF page number
    text: str


def clean_text(text: str) -> str:
    """Normalise whitespace and rejoin words hyphenated across line breaks."""
    text = text.replace("­", "")  # soft hyphen
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)
    text = re.sub(r"[ \t ]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def load_pdf(path: Path) -> list[Page]:
    reader = PdfReader(str(path))
    pages = []
    for i, page in enumerate(reader.pages, start=1):
        text = clean_text(page.extract_text() or "")
        if text:
            pages.append(Page(doc=path.stem, page=i, text=text))
    return pages


def load_corpus(raw_dir: Path) -> list[Page]:
    pdfs = sorted(raw_dir.glob("*.pdf"))
    if not pdfs:
        raise FileNotFoundError(
            f"No PDFs in {raw_dir}. Run: uv run python scripts/fetch_sources.py"
        )
    return [page for pdf in pdfs for page in load_pdf(pdf)]
