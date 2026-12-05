"""Record live answers for the replay demo (demo/replay.json).

    MOCK_LLM=0 uv run python scripts/record_demo.py      # about $0.10

The replay page (scripts/build_demo_page.py) shows these recorded answers, so it
can be hosted as a static page: no API key, no cost per visitor. Every answer
is a real run of the assistant; the page says when it was recorded. The name
and phone number in one question are made up, to show the scrubber.
"""

from __future__ import annotations

import json
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from afya_guide_rag.budget import Budget, BudgetGuard
from afya_guide_rag.cache import ResponseCache
from afya_guide_rag.config import PROJECT_ROOT, Settings
from afya_guide_rag.generate import PROMPT_VERSION, Assistant
from afya_guide_rag.retrieve import Retriever

QUESTIONS = [
    "What foot care advice should I give a person with diabetes?",
    "When should a person with high blood pressure be referred?",
    "What should be done for someone with low blood sugar who can still swallow?",
    "My client Mary Wanjiku (0712 345 678) has diabetes. How often should her feet be checked?",
    "How many tablets of metformin should my client take?",
    "What is the treatment for malaria in children?",
]


def main() -> int:
    settings = Settings.from_env()
    if settings.mock_llm:
        raise SystemExit("Record with the real model: MOCK_LLM=0")
    retriever = Retriever.load(settings.index_dir, mode=settings.retrieval_mode)
    cache = ResponseCache(Path(tempfile.mkdtemp()))  # empty: real latency, no cache hits
    records = []
    for q in QUESTIONS:
        guard = BudgetGuard(Budget("session", 0.5), Budget("run", 1.0))
        a = Assistant(settings, retriever, guard=guard, cache=cache).ask(q)
        records.append(
            {
                "question": q,
                "question_sent": a.question_scrubbed,
                "pii_counts": a.pii_counts,
                "status": a.status,
                "text": a.text,
                "claims": [
                    {
                        "statement": c.statement,
                        "citations": [{"doc": x.doc, "page": x.page} for x in c.citations],
                    }
                    for c in a.claims
                ],  # fmt: skip
                "dropped_claims": a.dropped_claims,
                "coverage": a.coverage,
                "passages": [
                    {
                        "doc": h.chunk.doc,
                        "page": h.chunk.page,
                        "section": h.chunk.section,
                        "score": round(h.score, 3),
                        "text": h.chunk.text[:420],
                    }
                    for h in a.hits
                ],  # fmt: skip
                "gate": settings.min_retrieval_score,
                "cost_usd": round(a.cost_usd, 4),
                "latency_s": round(a.latency_s, 1),
            }
        )
        print(f"{a.status:12} ${a.cost_usd:.3f} {a.latency_s:4.1f}s  {q}")
    out = {
        "recorded_at": datetime.now(UTC).strftime("%Y-%m-%d"),
        "model": settings.model,
        "prompt_version": PROMPT_VERSION,
        "answers": records,
    }
    path = PROJECT_ROOT / "demo" / "replay.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
