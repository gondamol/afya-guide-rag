"""Embedding backends and the FAISS index builder.

EMBEDDING_MODEL picks the backend:
  - "hashing": a deterministic hashed bag of words and bigrams. No download and
    no network, so tests and CI run offline. Weaker than a neural model.
  - anything else: a fastembed (ONNX) model name, e.g. BAAI/bge-small-en-v1.5.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Protocol

import faiss
import numpy as np

from .chunk import Chunk

_TOKEN = re.compile(r"[a-z0-9]+")
_STOP = frozenset(
    [
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "for",
        "from",
        "has",
        "have",
        "how",
        "i",
        "in",
        "is",
        "it",
        "of",
        "on",
        "or",
        "should",
        "that",
        "the",
        "their",
        "this",
        "to",
        "was",
        "what",
        "when",
        "which",
        "who",
        "will",
        "with",
        "do",
        "does",
        "can",
        "my",
    ]
)


class Embedder(Protocol):
    name: str

    def embed(self, texts: list[str]) -> np.ndarray: ...


class HashingEmbedder:
    def __init__(self, dim: int = 1024):
        self.name = "hashing"
        self.dim = dim

    def _bucket(self, token: str) -> tuple[int, float]:
        h = int.from_bytes(hashlib.blake2b(token.encode(), digest_size=8).digest(), "little")
        return h % self.dim, 1.0 if (h >> 63) & 1 else -1.0

    def embed(self, texts: list[str]) -> np.ndarray:
        out = np.zeros((len(texts), self.dim), dtype=np.float32)
        for row, text in enumerate(texts):
            tokens = [t for t in _TOKEN.findall(text.lower()) if t not in _STOP]
            features = tokens + [f"{a}_{b}" for a, b in zip(tokens, tokens[1:], strict=False)]
            for feat in features:
                col, sign = self._bucket(feat)
                out[row, col] += sign
        return _normalise(out)


class FastEmbedEmbedder:
    def __init__(self, model_name: str):
        from fastembed import TextEmbedding  # optional dependency

        self.name = model_name
        self._model = TextEmbedding(model_name=model_name)

    def embed(self, texts: list[str]) -> np.ndarray:
        vectors = np.array(list(self._model.embed(texts)), dtype=np.float32)
        return _normalise(vectors)


def _normalise(vectors: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return vectors / norms


def get_embedder(name: str) -> Embedder:
    return HashingEmbedder() if name == "hashing" else FastEmbedEmbedder(name)


def build_index(chunks: list[Chunk], embedder: Embedder, out_dir: Path) -> None:
    """Embed chunks and write index.faiss, chunks.jsonl and meta.json."""
    out_dir.mkdir(parents=True, exist_ok=True)
    vectors = embedder.embed([f"{c.section}\n{c.text}" for c in chunks])
    index = faiss.IndexFlatIP(vectors.shape[1])  # inner product on unit vectors = cosine
    index.add(vectors)
    faiss.write_index(index, str(out_dir / "index.faiss"))
    with open(out_dir / "chunks.jsonl", "w") as f:
        for c in chunks:
            f.write(json.dumps(c.to_dict()) + "\n")
    meta = {"embedding_model": embedder.name, "n_chunks": len(chunks), "dim": vectors.shape[1]}
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2))
