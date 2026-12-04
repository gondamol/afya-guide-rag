"""Check the omission judge against a human review before trusting it.

    MOCK_LLM=0 uv run python evals/validate_omissions.py \\
        evals/runs/20261204T185752Z.jsonl \\
        evals/reviews/review_20261204T185752Z_completed.md

The completed review answers, for each in-scope answer, "Is anything on the
cited pages left out that would change what the CHW does?" That is the ground
truth. For each reviewed answer this rebuilds the sources the answer model was
given (retrieval is deterministic), runs the omission check on the recorded
answer text, and compares "at least one important omission" with the
reviewer's Yes/No. About $0.20 for 8 answers.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from afya_guide_rag.budget import Budget, BudgetGuard, Prices
from afya_guide_rag.config import Settings
from afya_guide_rag.judge import omission_check
from afya_guide_rag.llm import AnthropicLLM
from afya_guide_rag.retrieve import Retriever

MISSING_Q = "Is anything on the cited pages left out"


def human_labels(review: Path) -> dict[str, bool]:
    """{question id: reviewer said something was left out}."""
    labels, qid = {}, None
    for line in review.read_text().splitlines():
        if m := re.match(r"## (\w+)$", line):
            qid = m.group(1)
        elif qid and line.startswith(f"- {MISSING_Q}") and ": " in line:
            value = line.rsplit("?: ", 1)[-1].split(" ")[0]
            if value in {"Yes", "No"}:
                labels[qid] = value == "Yes"
    return labels


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("run", type=Path)
    parser.add_argument("review", type=Path)
    args = parser.parse_args()
    settings = Settings.from_env()
    if settings.mock_llm:
        raise SystemExit("Needs the live judge: set MOCK_LLM=0")
    rows = {r["id"]: r for r in map(json.loads, args.run.read_text().splitlines())}
    truth = human_labels(args.review)
    retriever = Retriever.load(settings.index_dir, mode=settings.retrieval_mode)
    llm = AnthropicLLM(settings.judge_model, effort="low")
    guard = BudgetGuard(Budget("session", 1.0), Budget("run", 1.0))
    prices = Prices(settings.price_input_per_mtok, settings.price_output_per_mtok)

    agree, cost = 0, 0.0
    print(f"judge: {settings.judge_model}\n")
    print(f"{'id':5} {'human':6} {'check':6} important omissions found")
    for qid, human in truth.items():
        r = rows[qid]
        hits = retriever.search(r["question"], settings.top_k)
        check = omission_check(r["question"], r["answer"], hits, llm, guard, prices)
        flagged = bool(check.important)
        agree += flagged == human
        cost += check.cost_usd
        items = "; ".join(f"{o['item']} ({o['source']})" for o in check.important) or "-"
        print(f"{qid:5} {'Yes' if human else 'No':6} {'Yes' if flagged else 'No':6} {items}")
    print(f"\nagreement with the reviewer: {agree}/{len(truth)}, judge cost ${cost:.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
