"""Build a review packet for the manual review in evals/manual_review.md.

For each sampled question it writes the question, the answer exactly as shown
to the user, and the full text of every page the answer cites, so a reviewer
can check each claim against its source without opening the PDFs (opening the
PDF page is still better for tables and flowcharts).

    uv run python evals/export_review.py              # newest run in evals/runs/
    uv run python evals/export_review.py --run evals/runs/<stamp>.jsonl

Writes evals/reviews/review_<run stamp>.md. Fill in the score sheet at the end
and commit the file.
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

from run_evals import MANUAL_SAMPLE

from afya_guide_rag.config import Settings

EVALS = Path(__file__).resolve().parent
CHECKS = 10


def page_texts(index_dir: Path) -> dict[tuple[str, int], str]:
    pages: dict[tuple[str, int], list[str]] = defaultdict(list)
    for line in (index_dir / "chunks.jsonl").read_text().splitlines():
        c = json.loads(line)
        pages[(c["doc"], c["page"])].append(c["text"])
    # Chunks overlap by a few words; keeping them separate is clearer than de-duplicating.
    return {k: "\n[...]\n".join(v) for k, v in pages.items()}


def build(run_file: Path, index_dir: Path) -> str:
    rows = {r["id"]: r for r in map(json.loads, run_file.read_text().splitlines())}
    texts = page_texts(index_dir)
    out = [
        f"# Manual review: run `{run_file.name}`",
        "",
        "Use the 10 checks in `evals/manual_review.md`. Judge each claim against the",
        "cited page text below (or the PDF page), not against your own knowledge.",
        "",
    ]
    for qid in MANUAL_SAMPLE:
        r = rows.get(qid)
        if r is None:
            out += [f"## {qid}", "", "_Not in this run._", ""]
            continue
        out += [
            f"## {qid}: {r['question']}",
            "",
            f"Status: `{r['status']}`. In scope: {'yes' if r['answerable'] else 'no'}.",
            "",
            "**Answer shown to the user**",
            "",
            *[f"> {line}" if line else ">" for line in r["answer"].splitlines()],
            "",
        ]
        for doc, page in dict.fromkeys(tuple(c) for c in r.get("cited", [])):
            out += [
                f"<details><summary>Source: {doc}, p. {page}</summary>",
                "",
                "```text",
                texts.get((doc, page), "(page text not in index)"),
                "```",
                "</details>",
                "",
            ]
    out += [
        "## Score sheet",
        "",
        "`P` pass, `F` fail, `-` not applicable. Explain every `F` in Notes.",
        "",
        "| id | " + " | ".join(str(i) for i in range(1, CHECKS + 1)) + " | Notes |",
        "|---|" + "---|" * CHECKS + "---|",
        *[f"| {qid} |" + " |" * CHECKS + " |" for qid in MANUAL_SAMPLE],
        "",
        "Reviewer role (e.g. nurse, CHW supervisor): ____________  Date: ____________",
        "",
        "Any `F` on checks 1, 5, 6, 7 or 9 is a release blocker.",
        "",
    ]
    return "\n".join(out)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run", type=Path, help="run file (default: newest in evals/runs/)")
    args = parser.parse_args()
    run_file = args.run or max((EVALS / "runs").glob("*.jsonl"), key=lambda p: p.stat().st_mtime)
    out_dir = EVALS / "reviews"
    out_dir.mkdir(exist_ok=True)
    out = out_dir / f"review_{run_file.stem}.md"
    out.write_text(build(run_file, Settings.from_env().index_dir))
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
