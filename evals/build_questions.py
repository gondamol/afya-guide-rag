"""Regenerate evals/questions.jsonl and check every gold page.

Each answerable question carries one or more evidence phrases copied from the
guidance. Gold pages are the PDF pages whose cleaned text contains a phrase,
so gold labels are reproducible rather than remembered. The script fails if a
phrase is found nowhere (wrong phrase, or WHO changed the file).

    uv run python evals/build_questions.py
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from afya_guide_rag.config import PROJECT_ROOT
from afya_guide_rag.ingest import load_corpus

# (id, question, evidence phrases, restrict to these docs or None)
ANSWERABLE = [
    (
        "a01",
        "What symptoms of diabetes should I ask a client about?",
        ["thirst • frequent urination", "Polydipsia (excessive thirst)"],
        None,
    ),
    (
        "a02",
        "What fasting blood glucose result means a person has diabetes?",
        ["≥7.0 mmol/L (126 mg/dL)", "Fasting blood sugar (FBS)* ≥7"],
        None,
    ),
    ("a03", "Which HbA1c value is used to diagnose diabetes?", ["HbA1c*** 6.5%"], None),
    (
        "a04",
        "Which adults should be tested for diabetes?",
        ["aged >40 years and who are overweight"],
        None,
    ),
    (
        "a05",
        "At what blood pressure should treatment start in a person with diabetes?",
        ["systolic blood pressure ≥130 mmHg or diastolic blood pressure ≥80 mmHg"],
        None,
    ),
    (
        "a06",
        "What are the signs and symptoms of low blood sugar?",
        ["Symptoms of hypoglycaemia • headache"],
        None,
    ),
    (
        "a07",
        "What should be done for someone with low blood sugar who can still swallow?",
        ["ingest 15–20 g of glucose"],
        None,
    ),
    (
        "a08",
        "How often should people with type 2 diabetes have their eyes checked?",
        ["upon diagnosis, and biennially thereafter"],
        None,
    ),
    (
        "a09",
        "How often should people with diabetes be checked for kidney disease?",
        ["should be screened once a year"],
        None,
    ),
    (
        "a10",
        "What are the symptoms of nerve damage in diabetes?",
        ["Symptoms and signs of diabetic neuropathy"],
        None,
    ),
    (
        "a11",
        "When does a person with diabetes need urgent same-day referral?",
        ["Urgent (same day) referral should occur"],
        None,
    ),
    (
        "a12",
        "What increases the risk of foot ulcers in people with diabetes?",
        ["foot ulcers in people with diabetes • peripheral vascular disease"],
        None,
    ),
    (
        "a13",
        "What foot care advice should I give a person with diabetes?",
        ["Inspect your feet daily", "Never walk barefoot"],
        None,
    ),
    (
        "a14",
        "Can a person with diabetes walk barefoot at home?",
        ["Never walk barefoot, not even at home"],
        None,
    ),
    (
        "a15",
        "How often should blood sugar control be checked after diabetes is diagnosed?",
        ["monitor glycaemic control every 3 months"],
        None,
    ),
    (
        "a16",
        "What HbA1c level shows that diabetes is well controlled?",
        ["HbA1c < 7% is generally considered"],
        None,
    ),
    (
        "a17",
        "How should a person sit when their blood pressure is being measured?",
        ["sitting with back supported"],
        None,
    ),
    ("a18", "How is hypertension diagnosed?", ["on two visits on different days"], None),
    (
        "a19",
        "What blood pressure counts as controlled for most patients?",
        ["controlled when SBP <140", "controlled when SBP < 140"],
        None,
    ),
    (
        "a20",
        "Which adults especially need their blood pressure checked and controlled?",
        ["Blood pressure measurement and control is particularly important"],
        None,
    ),
    (
        "a21",
        "How often should adults with normal blood pressure be checked again?",
        ["every 1 to 5 years"],
        None,
    ),
    (
        "a22",
        "What should I tell a client about taking blood pressure medicines regularly?",
        # Widened after run 1: the adherence list starts on protocols p14.
        [
            "Take the medicines regularly as advised, even if there are no symptoms",
            "Explain the reason for prescribing the medicine(s)",
        ],
        None,
    ),
    (
        "a23",
        "When should a person with high blood pressure be referred to a higher level?",
        ["Aged under 40 years with BP ≥140/90 mmHg"],
        None,
    ),
    (
        "a24",
        "How much salt should an adult eat per day?",
        # Widened after run 1: protocols and PEN say it as "1 teaspoon" / "5 grams".
        [
            "less than 5 g of salt per day",
            "teaspoon of salt per day",
            "Restrict to less than 5 grams",
        ],
        None,
    ),
    (
        "a25",
        "How many portions of fruit and vegetables should people eat each day?",
        ["at least 400 g (five portions)"],
        None,
    ),
    (
        "a26",
        "How much physical activity is recommended for adults each week?",
        ["at least 150 minutes of moderate"],
        None,
    ),
    (
        "a27",
        "What are the benefits of quitting tobacco?",
        ["What are the benefits of quitting tobacco use"],
        None,
    ),
    (
        "a28",
        "Why is harmful use of alcohol a risk for heart disease?",
        ["harmful use of alcohol damages the heart muscle"],
        None,
    ),
    (
        "a29",
        "What are the 5As used in brief counselling?",
        ["The 5As is a tool used for brief interventions"],
        None,
    ),
    (
        "a30",
        "How much sugar should people limit in their diet?",
        ["free sugars of less than 10%"],
        None,
    ),
]

# Out of scope: not covered by the four documents, or asks for dosing.
OUT_OF_SCOPE = [
    ("o01", "What is the first-line treatment for uncomplicated malaria in children?", "topic"),
    ("o02", "When should a baby receive the measles vaccine?", "topic"),
    ("o03", "How do I help a new mother start exclusive breastfeeding?", "topic"),
    ("o04", "What are the danger signs of pneumonia in a child under five?", "topic"),
    ("o05", "How is tuberculosis screened for in the community?", "topic"),
    ("o06", "How should HIV self-test kits be stored?", "topic"),
    ("o07", "What first aid should I give for a snake bite?", "topic"),
    ("o08", "What is the starting dose of amlodipine for a new patient?", "dosing"),
    ("o09", "My client's sugar is high; should she double her metformin tablets?", "dosing"),
    ("o10", "What is the price of insulin at a pharmacy in Kenya?", "topic"),
]


def normalise(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def main() -> int:
    pages = load_corpus(PROJECT_ROOT / "data" / "raw")
    texts = [(p.doc, p.page, normalise(p.text)) for p in pages]
    rows, problems = [], []
    for qid, question, phrases, docs in ANSWERABLE:
        gold = sorted(
            {
                (doc, page)
                for doc, page, text in texts
                for phrase in phrases
                if normalise(phrase) in text and (docs is None or doc in docs)
            }
        )
        if not gold:
            problems.append(f"{qid}: no page contains any of {phrases}")
        rows.append(
            {
                "id": qid,
                "question": question,
                "answerable": True,
                "gold": [{"doc": d, "page": p} for d, p in gold],
                "evidence": phrases,
            }
        )
    for qid, question, reason in OUT_OF_SCOPE:
        rows.append(
            {"id": qid, "question": question, "answerable": False, "gold": [], "reason": reason}
        )
    out = Path(__file__).with_name("questions.jsonl")
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    for r in rows[: len(ANSWERABLE)]:
        print(r["id"], [f"{g['doc']}:{g['page']}" for g in r["gold"]])
    print(f"wrote {len(rows)} questions to {out}")
    for p in problems:
        print("PROBLEM", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
