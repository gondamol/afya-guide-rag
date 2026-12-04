"""Build the vector index from the PDFs in data/raw.

uv run python -m afya_guide_rag.build_index
"""

from __future__ import annotations

import argparse
import time

from .chunk import chunk_pages
from .config import PROJECT_ROOT, Settings
from .embed import build_index, get_embedder
from .ingest import load_corpus


def main() -> None:
    settings = Settings.from_env()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--embedding-model", default=settings.embedding_model)
    parser.add_argument("--out", default=str(settings.index_dir))
    parser.add_argument("--chunk-words", type=int, default=180)
    parser.add_argument("--overlap-words", type=int, default=40)
    args = parser.parse_args()

    start = time.perf_counter()
    pages = load_corpus(PROJECT_ROOT / "data" / "raw")
    chunks = chunk_pages(pages, size=args.chunk_words, overlap=args.overlap_words)
    build_index(chunks, get_embedder(args.embedding_model), PROJECT_ROOT / args.out)
    print(
        f"Indexed {len(chunks)} chunks from {len(pages)} pages with "
        f"{args.embedding_model} in {time.perf_counter() - start:.1f}s -> {args.out}"
    )


if __name__ == "__main__":
    main()
