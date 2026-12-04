"""LLM backends: the Anthropic API, and an offline mock for tests and CI.

Both take the same (system, user, schema) and return JSON text matching the
schema, so the rest of the pipeline runs the same code either way.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Protocol

from .budget import estimate_tokens


@dataclass
class LLMResult:
    text: str
    input_tokens: int
    output_tokens: int
    model: str
    stop_reason: str


class LLM(Protocol):
    model: str
    is_mock: bool

    def count_tokens(self, system: str, user: str) -> int: ...

    def complete(self, system: str, user: str, schema: dict, max_tokens: int) -> LLMResult: ...


class AnthropicLLM:
    """Calls Claude with structured JSON output.

    Server-side refusal fallbacks (beta) are on by default: if a safety
    classifier declines, the API re-runs the request on a fallback model in the
    same call. Set LLM_FALLBACKS=0 to turn them off.
    """

    is_mock = False
    FALLBACK_BETA = "server-side-fallback-2026-07-01"

    def __init__(self, model: str, effort: str = "low", fallbacks: bool = True):
        import anthropic

        self.client = anthropic.Anthropic()  # ANTHROPIC_API_KEY or `ant auth login`
        self.model = model
        self.effort = effort
        self.fallbacks = fallbacks

    def count_tokens(self, system: str, user: str) -> int:
        resp = self.client.messages.count_tokens(
            model=self.model, system=system, messages=[{"role": "user", "content": user}]
        )
        return resp.input_tokens

    def complete(self, system: str, user: str, schema: dict, max_tokens: int) -> LLMResult:
        kwargs = dict(
            model=self.model,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
            output_config={
                "effort": self.effort,
                "format": {"type": "json_schema", "schema": schema},
            },
        )
        if self.fallbacks:
            response = self.client.beta.messages.create(
                **kwargs, betas=[self.FALLBACK_BETA], fallbacks="default"
            )
        else:
            response = self.client.messages.create(**kwargs)
        text = next((b.text for b in response.content if b.type == "text"), "")
        return LLMResult(
            text=text,
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
            model=response.model,
            stop_reason=response.stop_reason or "",
        )


_SOURCE = re.compile(r'<source id="(S\d+)"[^>]*>\n(.*?)\n</source>', re.DOTALL)
_QUESTION = re.compile(r"<question>\n?(.*?)\n?</question>", re.DOTALL)
_WORD = re.compile(r"[a-z0-9]+")
_STOP = frozenset(
    "a about an and are as at be by can do does for from how i in is it of on or "
    "should that the their them they this to what when which who why will with "
    "my our person people patient client someone".split()
)


def content_words(text: str) -> set[str]:
    """Lower-cased words minus stopwords, cut to 6 letters as a crude stem."""
    return {w[:6] for w in _WORD.findall(text.lower()) if w not in _STOP and len(w) > 2}


class MockLLM:
    """Deterministic, offline, zero-cost stand-in for the API.

    Answers extractively: picks the source sentences that share the most
    content words with the question and cites them. If nothing overlaps
    enough, it returns not_covered. It is a plumbing test, not a model.
    """

    is_mock = True

    def __init__(self, model: str = "mock", min_overlap: int = 2, max_claims: int = 3):
        self.model = model
        self.min_overlap = min_overlap
        self.max_claims = max_claims

    def count_tokens(self, system: str, user: str) -> int:
        return estimate_tokens(system + user)

    def complete(self, system: str, user: str, schema: dict, max_tokens: int) -> LLMResult:
        q_match = _QUESTION.search(user)
        question_words = content_words(q_match.group(1) if q_match else "")
        scored = []
        for source_id, text in _SOURCE.findall(user):
            for sentence in re.split(r"(?<=[.!?])\s+", text):
                overlap = len(question_words & content_words(sentence))
                if overlap >= self.min_overlap and 30 <= len(sentence) <= 400:
                    scored.append((overlap, source_id, sentence.strip()))
        scored.sort(key=lambda t: -t[0])
        claims, seen = [], set()
        for _, source_id, sentence in scored:
            if sentence not in seen:
                seen.add(sentence)
                claims.append({"statement": sentence, "source_ids": [source_id]})
            if len(claims) == self.max_claims:
                break
        payload = {
            "status": "answered" if claims else "not_covered",
            "claims": claims,
            "coverage": "complete",
        }
        text = json.dumps(payload)
        return LLMResult(
            text=text,
            input_tokens=self.count_tokens(system, user),
            output_tokens=estimate_tokens(text),
            model=self.model,
            stop_reason="end_turn",
        )
