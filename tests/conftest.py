"""Shared fixtures. Everything here is synthetic and offline."""

from __future__ import annotations

import pytest

from afya_guide_rag.chunk import chunk_pages
from afya_guide_rag.embed import HashingEmbedder, build_index
from afya_guide_rag.ingest import Page
from afya_guide_rag.retrieve import Retriever

# Short synthetic passages written for tests; they paraphrase no real document.
SYNTHETIC_PAGES = [
    Page(
        "synthetic-bp",
        2,
        "Measuring Blood Pressure\nThe person should sit quietly for five minutes "
        "with the back supported and the arm resting at heart level before the "
        "blood pressure reading is taken with a validated automated device.",
    ),
    Page(
        "synthetic-bp",
        5,
        "Lifestyle advice\nAdvise people with high blood pressure to reduce salt in "
        "food, stop tobacco use, be physically active and eat fruit and vegetables.",
    ),
    Page(
        "synthetic-dm",
        7,
        "Foot care in diabetes\nPeople with diabetes should check their feet every "
        "day for cuts, blisters or sores and refer any foot ulcer to a clinician.",
    ),
]


@pytest.fixture(autouse=True)
def offline_env(monkeypatch, tmp_path):
    monkeypatch.setenv("MOCK_LLM", "1")
    monkeypatch.setenv("EMBEDDING_MODEL", "hashing")
    monkeypatch.setenv("RESPONSE_CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)


@pytest.fixture
def index_dir(tmp_path):
    out = tmp_path / "index"
    build_index(chunk_pages(SYNTHETIC_PAGES), HashingEmbedder(), out)
    return out


@pytest.fixture
def retriever(index_dir):
    return Retriever.load(index_dir)
