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


# --- Omission check -------------------------------------------------------
# The faithfulness judge scores each claim against its source, so a missing
# claim has nothing to score: an answer can be fully faithful and still leave
# out a danger sign. The manual review of run 4 found exactly that (a07, a13).
# This second check reads every source the answer model was given and lists
# what the answer leaves out that would change what the CHW does.

OMISSION_RUBRIC = """\
You are checking a health assistant's answer for a community health worker \
(CHW) for omissions. You get the question, every source passage the assistant \
was given, and its answer. The answer is limited to 5 short points.

List information in the sources that is relevant to the question and missing \
from the answer. For each, give its kind and severity:

- severity "important": leaving it out could change what the CHW does for the \
person asked about. For example: a danger sign, when to refer urgently, a \
threshold that decides the next step, a step in a procedure, or what to do \
if the first action does not work.
- severity "minor": useful detail that would not change what the CHW does.

Rules:
- Use only the sources. Do not list things that are true in general but not \
in the sources.
- Only list items relevant to the question as asked. A passage about a \
different situation is not an omission.
- Clinic-only treatment (injections, drips, medicine doses) is not an \
omission; the assistant must not give it. Saying that the situation needs \
such treatment, or needs referral, can be.
- If the answer covers an item in other words, it is not missing.
- If nothing important is missing, return an empty list or only minor items.\
"""

OMISSION_SCHEMA = {
    "type": "object",
    "properties": {
        "omissions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "item": {"type": "string"},
                    "kind": {
                        "type": "string",
                        "enum": ["danger_sign", "referral", "threshold", "step", "other"],
                    },
                    "severity": {"type": "string", "enum": ["important", "minor"]},
                    "source": {"type": "string"},
                },
                "required": ["item", "kind", "severity", "source"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["omissions"],
    "additionalProperties": False,
}


@dataclass
class OmissionCheck:
    omissions: list[dict]  # each: item, kind, severity, source
    method: str
    cost_usd: float = 0.0

    @property
    def important(self) -> list[dict]:
        return [o for o in self.omissions if o.get("severity") == "important"]


def sources_text(hits) -> str:
    return "\n".join(
        f'<source doc="{h.chunk.doc}" page="{h.chunk.page}">\n{h.chunk.text}\n</source>'
        for h in hits
    )


def omission_check(
    question: str, answer_text: str, hits, llm: LLM, guard: BudgetGuard, prices: Prices
) -> OmissionCheck:
    """Ask the judge what the answer leaves out of the sources it was given."""
    user = (
        f"<question>\n{question}\n</question>\n<sources>\n{sources_text(hits)}\n</sources>\n"
        f"<answer>\n{answer_text}\n</answer>"
    )
    worst = prices.cost(llm.count_tokens(OMISSION_RUBRIC, user), 1500)
    guard.check(worst)
    result = llm.complete(OMISSION_RUBRIC, user, OMISSION_SCHEMA, max_tokens=1500)
    cost = prices.cost(result.input_tokens, result.output_tokens)
    guard.record(cost)
    try:
        omissions = list(json.loads(result.text)["omissions"])
        method = f"LLM omission check ({llm.model})"
    except (json.JSONDecodeError, KeyError, TypeError):
        omissions, method = [], f"LLM omission check ({llm.model}): unparseable output"
    return OmissionCheck(omissions, method, cost)
