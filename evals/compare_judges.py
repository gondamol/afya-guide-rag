"""Compare two judges' claim labels on the same answers.

    JUDGE_MODEL=claude-sonnet-5-5 MOCK_LLM=0 uv run python evals/run_evals.py --use-cache
    MOCK_LLM=0 uv run python evals/run_evals.py --use-cache   # same answers, default judge
    uv run python evals/compare_judges.py evals/runs/<first>.jsonl evals/runs/<second>.jsonl

--use-cache makes the second run reuse the first run's answers, so only the
judge differs. Prints the label agreement table, raw agreement, Cohen's kappa
and every claim the judges disagree on.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path


def load(path: Path) -> dict[str, dict]:
    return {r["id"]: r for r in map(json.loads, path.read_text().splitlines())}


def kappa(pairs: Counter) -> float:
    total = sum(pairs.values())
    labels = {label for pair in pairs for label in pair}
    observed = sum(v for (a, b), v in pairs.items() if a == b) / total
    expected = (
        sum(
            sum(v for (a, _), v in pairs.items() if a == label)
            * sum(v for (_, b), v in pairs.items() if b == label)
            for label in labels
        )
        / total**2
    )
    return (observed - expected) / (1 - expected) if expected < 1 else 1.0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    args = parser.parse_args()
    first, second = load(args.first), load(args.second)
    names = [
        json.loads(p.read_text().splitlines()[0])["judge_method"] for p in (args.first, args.second)
    ]
    pairs: Counter = Counter()
    disagreements = []
    for qid, a in first.items():
        b = second[qid]
        if a["answer"] != b["answer"]:
            raise SystemExit(f"{qid}: answers differ; rerun the second judge with --use-cache")
        labels = zip(a.get("judge_labels") or [], b.get("judge_labels") or [], strict=True)
        for n, (la, lb) in enumerate(labels):
            pairs[(la, lb)] += 1
            if la != lb:
                disagreements.append((qid, n + 1, la, lb, b["judge_reasons"][n]))
    total = sum(pairs.values())
    agree = sum(v for (a, b), v in pairs.items() if a == b)
    print(f"first:  {names[0]}\nsecond: {names[1]}\n")
    for (a, b), v in sorted(pairs.items()):
        print(f"  {a:12} / {b:12} {v:>4}")
    print(f"\nagreement {agree}/{total} ({agree / total:.0%}), Cohen's kappa {kappa(pairs):.2f}\n")
    for qid, n, la, lb, why in disagreements:
        print(f"{qid} claim {n}: {la} / {lb}  ({why[:110]})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
