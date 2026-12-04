"""Load the FAISS index and return the top-k chunks for a question."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import faiss

from .chunk import Chunk
from .embed import Embedder, get_embedder


@dataclass(frozen=True)
class Hit:
    chunk: Chunk
    score: float  # cosine similarity, higher is closer


class Retriever:
    def __init__(self, index: faiss.Index, chunks: list[Chunk], embedder: Embedder):
        self.index = index
        self.chunks = chunks
        self.embedder = embedder

    @classmethod
    def load(cls, index_dir: Path, embedder: Embedder | None = None) -> Retriever:
        meta_path = index_dir / "meta.json"
        if not meta_path.exists():
            raise FileNotFoundError(
                f"No index in {index_dir}. Run: uv run python -m afya_guide_rag.build_index"
            )
        meta = json.loads(meta_path.read_text())
        if embedder is None:
            embedder = get_embedder(meta["embedding_model"])
        elif embedder.name != meta["embedding_model"]:
            raise ValueError(
                f"Index built with {meta['embedding_model']!r}, embedder is {embedder.name!r}"
            )
        index = faiss.read_index(str(index_dir / "index.faiss"))
        with open(index_dir / "chunks.jsonl") as f:
            chunks = [Chunk(**json.loads(line)) for line in f]
        return cls(index, chunks, embedder)

    def search(self, query: str, k: int = 5) -> list[Hit]:
        vector = self.embedder.embed([query])
        scores, ids = self.index.search(vector, k)
        return [
            Hit(self.chunks[i], float(s)) for s, i in zip(scores[0], ids[0], strict=True) if i >= 0
        ]
