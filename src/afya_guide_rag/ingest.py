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


_SHIFT = 29  # some PEN 2020 pages use a font whose codes are shifted: "GLDVWROLF" = "diastolic"
_DECODABLE = set(range(0x03, 0x60))


def repair_shifted_font(line: str) -> str:
    """Decode text from the shifted-font pages, where \\x03 stands for a space.

    Only lines containing that marker are touched; characters that would not
    decode to printable ASCII are kept as they are.
    """
    if "\x03" not in line:
        return line
    out = []
    for ch in line:
        code = ord(ch)
        decoded = code + _SHIFT if code in _DECODABLE else None
        out.append(chr(decoded) if decoded is not None and 32 <= decoded < 127 else ch)
    return "".join(out)


def clean_text(text: str) -> str:
    """Repair shifted fonts, normalise whitespace and rejoin hyphenated words."""
    text = "\n".join(repair_shifted_font(line) for line in text.splitlines())
    text = re.sub(r"[\x00-\x08\x0b-\x1f]", " ", text)  # leftover control characters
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
