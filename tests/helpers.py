from __future__ import annotations

import dataclasses
import json

from afya_guide_rag.budget import Budget, BudgetGuard
from afya_guide_rag.cache import ResponseCache
from afya_guide_rag.config import Settings
from afya_guide_rag.generate import Assistant
from afya_guide_rag.llm import LLMResult


class FakeLiveLLM:
    """Pretends to be the paid API: fixed reply, fixed token usage, records prompts."""

    is_mock = False

    def __init__(self, payload: dict, input_tokens=1000, output_tokens=200, stop="end_turn"):
        self.model = "fake-live"
        self.payload = payload
        self.input_tokens = input_tokens
        self.output_tokens = output_tokens
        self.stop = stop
        self.prompts: list[str] = []
        self.calls = 0

    def count_tokens(self, system: str, user: str) -> int:
        self.prompts.append(user)
        return self.input_tokens

    def complete(self, system, user, schema, max_tokens) -> LLMResult:
        self.calls += 1
        self.prompts.append(user)
        return LLMResult(
            json.dumps(self.payload), self.input_tokens, self.output_tokens, self.model, self.stop
        )


def make_settings(**overrides) -> Settings:
    base = Settings.from_env()
    defaults = dict(min_retrieval_score=0.1, top_k=3, max_tokens=500)
    return dataclasses.replace(base, **{**defaults, **overrides})


def make_assistant(retriever, llm, tmp_path, session_cap=1.0, run_cap=10.0, **overrides):
    settings = make_settings(**overrides)
    guard = BudgetGuard(Budget("session", session_cap), Budget("run", run_cap))
    return Assistant(settings, retriever, llm=llm, guard=guard, cache=ResponseCache(tmp_path / "c"))
