"""Settings read from the environment (and a local .env, if present)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _flag(name: str, default: str) -> bool:
    return os.getenv(name, default).strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    model: str
    judge_model: str
    effort: str
    max_tokens: int
    fallbacks: bool
    mock_llm: bool
    embedding_model: str
    index_dir: Path
    top_k: int
    retrieval_mode: str
    min_retrieval_score: float
    price_input_per_mtok: float
    price_output_per_mtok: float
    session_budget_usd: float
    run_budget_usd: float
    response_cache_dir: Path

    @classmethod
    def from_env(cls) -> Settings:
        load_dotenv(PROJECT_ROOT / ".env", override=False)
        model = os.getenv("ANTHROPIC_MODEL", "claude-opus-5-5")

        def path(name: str, default: str) -> Path:
            p = Path(os.getenv(name, default))
            return p if p.is_absolute() else PROJECT_ROOT / p

        return cls(
            model=model,
            judge_model=os.getenv("JUDGE_MODEL") or model,
            effort=os.getenv("LLM_EFFORT", "low"),
            max_tokens=int(os.getenv("LLM_MAX_TOKENS", "1500")),
            fallbacks=_flag("LLM_FALLBACKS", "1"),
            mock_llm=_flag("MOCK_LLM", "1"),
            embedding_model=os.getenv("EMBEDDING_MODEL", "BAAI/bge-small-en-v1.5"),
            index_dir=path("INDEX_DIR", "data/processed"),
            top_k=int(os.getenv("TOP_K", "5")),
            retrieval_mode=os.getenv("RETRIEVAL_MODE", "dense"),
            min_retrieval_score=float(os.getenv("MIN_RETRIEVAL_SCORE", "0.66")),
            price_input_per_mtok=float(os.getenv("PRICE_INPUT_PER_MTOK", "4.00")),
            price_output_per_mtok=float(os.getenv("PRICE_OUTPUT_PER_MTOK", "20.00")),
            session_budget_usd=float(os.getenv("SESSION_BUDGET_USD", "0.50")),
            run_budget_usd=float(os.getenv("RUN_BUDGET_USD", "3.00")),
            response_cache_dir=path("RESPONSE_CACHE_DIR", ".cache/responses"),
        )
