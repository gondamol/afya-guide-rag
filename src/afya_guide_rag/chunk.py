"""Split pages into overlapping chunks that never cross a page boundary.

Keeping each chunk on one page means a citation to (doc, page) is exact.
The section is the most recent heading-like line seen in the document.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import asdict, dataclass

from .ingest import Page

_NUMBERED = re.compile(r"^(\d+(\.\d+){0,3}\.?|[A-Z]\.|Step \d+|Module \d+|Annex \d+:?)\s+[A-Z]")
_TOC_ENTRY = re.compile(r"\s\d{1,3}$")  # "Acknowledgements 5"
_MAX_HEADING_CHARS = 70


@dataclass(frozen=True)
class Chunk:
    chunk_id: str
    doc: str
    page: int
    section: str
    text: str

    def to_dict(self) -> dict:
        return asdict(self)


def looks_like_heading(line: str) -> bool:
    line = line.strip()
    if not (4 <= len(line) <= _MAX_HEADING_CHARS) or line.endswith((".", ",", ";", ":", ")")):
        return False
    if _TOC_ENTRY.search(line):
        return False
    words = line.split()
    if len(words) > 10 or sum(c.isalpha() for c in line) < 0.6 * len(line):
        return False
    if _NUMBERED.match(line):
        return True
    if line.isupper():
        return len(words) >= 2 or len(line) >= 6  # "DIABETES", "HYPERTENSION"
    # Title Case: every longer word capitalised.
    long_words = [w for w in words if len(w) > 3]
    return len(long_words) >= 2 and all(w[0].isupper() for w in long_words)


def _is_heading_continuation(line: str) -> bool:
    """A wrapped heading's second line: short, starts lowercase, no sentence end."""
    line = line.strip()
    return (
        bool(line)
        and line[0].islower()
        and len(line.split()) <= 6
        and "/" not in line
        and not line.endswith((".", ",", ";", ":"))
    )


def detect_section(text: str, previous: str) -> str:
    lines = text.splitlines()
    for i, line in enumerate(lines[:6]):
        if looks_like_heading(line):
            heading = line.strip()
            # "3 Identifying emergencies" / "and need for referral" is one heading.
            if i + 1 < len(lines) and _is_heading_continuation(lines[i + 1]):
                heading = f"{heading} {lines[i + 1].strip()}"
            return heading
    return previous


def split_words(text: str, size: int, overlap: int) -> list[str]:
    """Windows of `size` words, each starting `size - overlap` words after the last."""
    if size <= 0 or not 0 <= overlap < size:
        raise ValueError("need size > 0 and 0 <= overlap < size")
    words = text.split()
    if not words:
        return []
    step = size - overlap
    windows = []
    for start in range(0, len(words), step):
        windows.append(" ".join(words[start : start + size]))
        if start + size >= len(words):
            break
    return windows


def is_mostly_text(text: str, min_letter_share: float = 0.5) -> bool:
    """False for number tables (e.g. CVD risk charts), which only add noise."""
    visible = [c for c in text if not c.isspace()]
    return bool(visible) and sum(c.isalpha() for c in visible) >= min_letter_share * len(visible)


def chunk_pages(pages: Iterable[Page], size: int = 180, overlap: int = 40) -> list[Chunk]:
    chunks: list[Chunk] = []
    section_by_doc: dict[str, str] = {}
    for page in pages:
        section = detect_section(page.text, section_by_doc.get(page.doc, ""))
        section_by_doc[page.doc] = section
        windows = [w for w in split_words(page.text, size, overlap) if is_mostly_text(w)]
        for i, text in enumerate(windows):
            chunks.append(
                Chunk(
                    chunk_id=f"{page.doc}:p{page.page}:c{i}",
                    doc=page.doc,
                    page=page.page,
                    section=section,
                    text=text,
                )
            )
    return chunks


def group_sections(chunks: list[Chunk]) -> list[list[int]]:
    """Indices of runs of consecutive chunks with the same document and section."""
    groups: list[list[int]] = []
    for i, c in enumerate(chunks):
        prev = chunks[i - 1] if i else None
        if prev and c.section and prev.doc == c.doc and prev.section == c.section:
            groups[-1].append(i)
        else:
            groups.append([i])
    return groups
