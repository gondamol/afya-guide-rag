"""Faithfulness judge: is each claim supported by the page it cites?

Live mode asks an LLM with a fixed rubric. Mock mode uses word overlap, which
is only a plumbing check: mock answers are copied sentences, so they score
near 1.0 by construction.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from .budget import BudgetGuard, Prices
from .generate import Answer
from .llm import LLM, content_words

RUBRIC = """\
You are grading a health assistant's answer for faithfulness to its sources.
For each numbered claim, read only the source text given for that claim and \
assign one label:

- "supported": every fact in the claim is stated in, or directly follows from, \
the source text.
- "partial": the main point is in the source, but the claim adds, changes or \
overstates a detail (a number, a condition, who it applies to).
- "unsupported": the source does not say this, or says something different.

Judge only against the source text, not your own medical knowledge. A claim \
that is true in general but absent from the source is "unsupported". Give a \
one-sentence reason for each label.\
"""

JUDGE_SCHEMA = {
    "type": "object",
    "properties": {
        "verdicts": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "claim": {"type": "integer"},
                    "label": {"type": "string", "enum": ["supported", "partial", "unsupported"]},
                    "reason": {"type": "string"},
                },
                "required": ["claim", "label", "reason"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["verdicts"],
    "additionalProperties": False,
}

SCORES = {"supported": 1.0, "partial": 0.5, "unsupported": 0.0}


@dataclass
class Judgement:
    score: float  # mean over claims: supported 1, partial 0.5, unsupported 0
    labels: list[str]
    reasons: list[str]
    method: str
    cost_usd: float = 0.0


def cited_text(answer: Answer, claim_index: int) -> str:
    wanted = {(c.doc, c.page) for c in answer.claims[claim_index].citations}
    return "\n".join(h.chunk.text for h in answer.hits if (h.chunk.doc, h.chunk.page) in wanted)


def lexical_judge(answer: Answer) -> Judgement:
    labels, reasons = [], []
    for i, claim in enumerate(answer.claims):
        words = content_words(claim.statement)
        source = content_words(cited_text(answer, i))
        share = len(words & source) / len(words) if words else 0.0
        label = "supported" if share >= 0.8 else "partial" if share >= 0.5 else "unsupported"
        labels.append(label)
        reasons.append(f"{share:.0%} of content words found in cited page")
    score = sum(SCORES[x] for x in labels) / len(labels) if labels else 0.0
    return Judgement(score, labels, reasons, method="lexical overlap (mock)")


def llm_judge(answer: Answer, llm: LLM, guard: BudgetGuard, prices: Prices) -> Judgement:
    parts = []
    for i, claim in enumerate(answer.claims, start=1):
        parts.append(
            f'<claim n="{i}">\n{claim.statement}\n</claim>\n'
            f"<source_text>\n{cited_text(answer, i - 1)}\n</source_text>"
        )
    user = f"<question>\n{answer.question_scrubbed}\n</question>\n" + "\n".join(parts)
    worst = prices.cost(llm.count_tokens(RUBRIC, user), 1500)
    guard.check(worst)
    result = llm.complete(RUBRIC, user, JUDGE_SCHEMA, max_tokens=1500)
    cost = prices.cost(result.input_tokens, result.output_tokens)
    guard.record(cost)
    try:
        verdicts = {v["claim"]: v for v in json.loads(result.text)["verdicts"]}
    except (json.JSONDecodeError, KeyError, TypeError):
        verdicts = {}
    labels, reasons = [], []
    for i in range(1, len(answer.claims) + 1):
        v = verdicts.get(i, {"label": "unsupported", "reason": "judge gave no verdict"})
        labels.append(v["label"])
        reasons.append(v["reason"])
    score = sum(SCORES[x] for x in labels) / len(labels) if labels else 0.0
    return Judgement(score, labels, reasons, method=f"LLM judge ({llm.model})", cost_usd=cost)
