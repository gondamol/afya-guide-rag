"""Choose the section-retrieval setting on development questions, not the eval set.

The eval set (questions.jsonl) is the test set: tuning on it would make its
numbers meaningless. These 7 list questions cover other topics and sections
(none is about referral). Each has two phrases, the first and last item of a
list that runs over more than one chunk. "complete" counts questions where both
phrases are in the text sent to the model; "hit" counts questions where any
source is on a page containing a phrase.

    uv run python evals/dev_retrieval.py            # dev questions (for choosing)
    uv run python evals/dev_retrieval.py --eval     # eval questions (report once)

History: a general "best-matching section" step (add the opening chunks of the
section whose heading and opening text best match the question) scored the same
as plain top-5 on these questions and did not reach the a23 referral list on the
eval set: its best section was the general HYPERTENSION one. It was replaced by
referral routing (retrieve.py, ROUTES), a fixed rule chosen after seeing a23
fail. These dev questions check that routing changes nothing for questions
that are not about referral.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from build_questions import normalise

from afya_guide_rag.config import PROJECT_ROOT, Settings
from afya_guide_rag.ingest import load_corpus
from afya_guide_rag.retrieve import Retriever

EVALS = Path(__file__).resolve().parent

# (id, question, phrases: first and last item of a list that spans chunks)
DEV = [
    ("d01", "What are the risk factors for type 2 diabetes?",
     ["overweight/obesity", "polycystic ovary syndrome"]),
    ("d02", "What are the key principles of motivational interviewing?",
     ["tell the person what to do", "Roll with resistance"]),
    ("d03", "How do I test a foot for loss of protective sensation with a monofilament?",
     ["Conduct the test on three sites", "Repeat this application twice"]),
    ("d04", "What should be finalized before scaling up NCD services nationally?",
     ["Finalize the national protocols", "Agree on the monitoring and evaluation system"]),
    ("d05", "Which governance questions should an assessment of NCD services ask?",
     ["Is NCD risk management in primary health care included",
      "What is the frequency of district management meetings"]),
    ("d06", "What social determinants and drivers lead to cardiovascular disease?",
     ["Globalization", "Housing"]),
    ("d07", "How is heart disease risk reduced in people with diabetes?",
     ["Thiazide diuretics and ACE inhibitors", "Antiplatelet treatment"]),
]  # fmt: skip

# Settings compared: (name, top_k, referral routing on)
POLICIES = [
    ("chunks only, k=5", 5, False),
    ("chunks only, k=8", 8, False),
    ("k=5 + referral routing", 5, True),
]


def dev_questions() -> list[dict]:
    texts = [(p.doc, p.page, normalise(p.text)) for p in load_corpus(PROJECT_ROOT / "data" / "raw")]
    rows = []
    for qid, question, phrases in DEV:
        gold = sorted({(d, p) for d, p, t in texts for ph in phrases if normalise(ph) in t})
        if not gold:
            sys.exit(f"{qid}: evidence phrase not found")
        rows.append({"id": qid, "question": question, "gold": gold, "phrases": phrases})
    return rows


def eval_questions() -> list[dict]:
    rows = [json.loads(line) for line in (EVALS / "questions.jsonl").read_text().splitlines()]
    return [
        {**r, "gold": [(g["doc"], g["page"]) for g in r["gold"]]} for r in rows if r["answerable"]
    ]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--eval", action="store_true", help="score the eval set instead")
    args = parser.parse_args()
    questions = eval_questions() if args.eval else dev_questions()
    retriever = Retriever.load(Settings.from_env().index_dir)
    print(f"{'setting':58} hit  complete  sources  incomplete")
    for name, k, routes in POLICIES:
        hits, complete, n_sources, misses = 0, 0, 0, []
        for q in questions:
            found = retriever.search(q["question"], k, routes=routes)
            pages = {(h.chunk.doc, h.chunk.page) for h in found}
            sent = normalise(" ".join(h.chunk.text for h in found))
            n_sources += len(found)
            hits += bool(pages & set(map(tuple, q["gold"])))
            if q.get("phrases") and all(normalise(p) in sent for p in q["phrases"]):
                complete += 1
            elif not args.eval:
                misses.append(q["id"])
        print(
            f"{name:58} {hits:>2}/{len(questions)}  "
            f"{f'{complete}/{len(questions)}' if not args.eval else 'n/a':>5}"
            f"  {n_sources / len(questions):>5.1f}    {' '.join(misses)}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
