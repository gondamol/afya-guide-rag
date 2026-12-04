"""Download the public WHO guidance PDFs listed in data/raw/SOURCES.md.

The PDFs are not committed to git (CC BY-NC-SA licence; keep the repo small).
This script fetches them from WHO IRIS and verifies each SHA-256 so the index,
and the eval gold pages, always refer to the same bytes.

    uv run python scripts/fetch_sources.py
"""

from __future__ import annotations

import hashlib
import sys
import urllib.request
from pathlib import Path

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"

# doc_id -> (download URL, sha256 of the file as accessed 2026-12-04)
SOURCES: dict[str, tuple[str, str]] = {
    "who-pen-2020": (
        "https://iris.who.int/bitstreams/b9f09202-a320-4c07-ba2c-afe0d1186339/download",
        "a09cc0ea4b39fd6ebfceb4d73f20bee7c4a7baeb3ae60150160cad646d6ec7e6",
    ),
    "hearts-d-2020": (
        "https://iris.who.int/bitstreams/2a0b4f68-7155-4ad1-b543-945791e31830/download",
        "71b216b19a227e73e0e624274974571a3530e30a0db37a3d10b6d179eefac008",
    ),
    "hearts-protocols-2018": (
        "https://iris.who.int/bitstreams/21769583-367d-47f8-b1a3-4e1abc4a9639/download",
        "c3f4d4f6d6309a0ad629621225b4f7152929fcdb4a9a302676bc6d5b97e4104b",
    ),
    "hearts-lifestyle-2018": (
        "https://iris.who.int/bitstreams/0c21ba41-60db-4592-a97c-60a8b62033eb/download",
        "bf0a3285b664683830e0645357d08614b75e3ead120706c47ca7c7f2a88f9dc5",
    ),
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fetch(doc_id: str, url: str, expected: str) -> bool:
    dest = RAW_DIR / f"{doc_id}.pdf"
    if dest.exists() and sha256(dest) == expected:
        print(f"ok      {doc_id} (cached)")
        return True
    req = urllib.request.Request(url, headers={"User-Agent": "afya-guide-rag/0.1"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        dest.write_bytes(resp.read())
    got = sha256(dest)
    if got != expected:
        print(
            f"WARNING {doc_id}: sha256 {got} != expected {expected}. WHO may have "
            "republished the file; check page numbers in evals/questions.jsonl."
        )
        return False
    print(f"fetched {doc_id}")
    return True


def main() -> int:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    results = [fetch(doc_id, url, digest) for doc_id, (url, digest) in SOURCES.items()]
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
