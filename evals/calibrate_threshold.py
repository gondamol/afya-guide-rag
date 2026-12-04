"""Choose MIN_RETRIEVAL_SCORE from evals/calibration.jsonl, never from the eval set.

Rule (fixed before looking at eval results): threshold = highest top-1 score of
an out-of-scope calibration question + 0.01, rounded to 2 decimals. It leans
towards answering, because the LLM is a second refusal gate and a false
refusal costs a health worker an answer that does exist.

    uv run python evals/calibrate_threshold.py
"""

from __future__ import annotations

import json
from pathlib import Path

from afya_guide_rag.config import Settings
from afya_guide_rag.retrieve import Retriever


def main() -> None:
    settings = Settings.from_env()
    retriever = Retriever.load(settings.index_dir, mode=settings.retrieval_mode)
    path = Path(__file__).with_name("calibration.jsonl")
    rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    for row in rows:
        row["score"] = retriever.search(row["question"], 1)[0].score
        print(f"{row['score']:.3f}  {'in ' if row['in_scope'] else 'out'}  {row['question']}")
    in_scope = [r["score"] for r in rows if r["in_scope"]]
    out_scope = [r["score"] for r in rows if not r["in_scope"]]
    threshold = round(max(out_scope) + 0.01, 2)
    print(f"\nlowest in-scope {min(in_scope):.3f}, highest out-of-scope {max(out_scope):.3f}")
    print(f"MIN_RETRIEVAL_SCORE={threshold}")
    if threshold > min(in_scope):
        print("warning: threshold would refuse some in-scope calibration questions")


if __name__ == "__main__":
    main()
