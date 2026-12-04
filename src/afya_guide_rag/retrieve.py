"""Load the FAISS index and return the top-k chunks for a question.

Two modes (RETRIEVAL_MODE):
  - dense:  cosine similarity of embeddings only.
  - hybrid: dense ranking fused with BM25 keyword ranking by reciprocal rank
            fusion (RRF). Helps when the question and the guidance share rare
            words ("referred", "salt") that the small embedding model blurs.

In both modes Hit.score is the dense cosine, so the relevance gate
(MIN_RETRIEVAL_SCORE) means the same thing either way.
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import faiss
import numpy as np

from .chunk import Chunk
from .embed import Embedder, get_embedder

_TOKEN = re.compile(r"[a-z0-9]+")
_STOP = frozenset(
    "a an and are as at be by can do does for from has have how i in is it of on or "
    "should that the their this to was what when which who will with my".split()
)
RRF_K = 60  # standard constant from Cormack et al. (2009)


def tokenize(text: str) -> list[str]:
    return [t for t in _TOKEN.findall(text.lower()) if t not in _STOP]


@dataclass(frozen=True)
class Hit:
    chunk: Chunk
    score: float  # dense cosine similarity, higher is closer


class BM25:
    def __init__(self, docs: list[list[str]], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.tfs = [Counter(d) for d in docs]
        self.lengths = np.array([len(d) for d in docs], dtype=np.float32)
        self.avg_len = float(self.lengths.mean()) if docs else 0.0
        df = Counter(term for d in docs for term in set(d))
        n = len(docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def scores(self, query: list[str]) -> np.ndarray:
        out = np.zeros(len(self.tfs), dtype=np.float32)
        for term in set(query):
            idf = self.idf.get(term)
            if idf is None:
                continue
            for i, tf in enumerate(self.tfs):
                f = tf.get(term)
                if f:
                    norm = self.k1 * (1 - self.b + self.b * self.lengths[i] / self.avg_len)
                    out[i] += idf * f * (self.k1 + 1) / (f + norm)
        return out


class Retriever:
    def __init__(
        self, index: faiss.Index, chunks: list[Chunk], embedder: Embedder, mode: str = "dense"
    ):
        if mode not in {"dense", "hybrid"}:
            raise ValueError(f"unknown retrieval mode {mode!r}")
        self.index = index
        self.chunks = chunks
        self.embedder = embedder
        self.mode = mode
        self.bm25 = BM25([tokenize(f"{c.section} {c.text}") for c in chunks])

    @classmethod
    def load(
        cls, index_dir: Path, embedder: Embedder | None = None, mode: str = "dense"
    ) -> Retriever:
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
        return cls(index, chunks, embedder, mode)

    def _dense(self, query: str) -> np.ndarray:
        """Cosine similarity to every chunk (the corpus is small enough)."""
        vector = self.embedder.embed([query])
        scores, ids = self.index.search(vector, len(self.chunks))
        dense = np.full(len(self.chunks), -1.0, dtype=np.float32)
        valid = ids[0] >= 0
        dense[ids[0][valid]] = scores[0][valid]
        return dense

    def search(self, query: str, k: int = 5) -> list[Hit]:
        dense = self._dense(query)
        if self.mode == "dense":
            order = np.argsort(-dense)[:k]
        else:
            fused = np.zeros(len(self.chunks), dtype=np.float32)
            for scores in (dense, self.bm25.scores(tokenize(query))):
                ranks = np.empty(len(scores), dtype=np.int64)
                ranks[np.argsort(-scores, kind="stable")] = np.arange(len(scores))
                fused += 1.0 / (RRF_K + ranks + 1)
            order = np.argsort(-fused, kind="stable")[:k]
        return [Hit(self.chunks[i], float(dense[i])) for i in order]
