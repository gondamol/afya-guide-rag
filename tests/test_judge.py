import json

import pytest

from afya_guide_rag.budget import Budget, BudgetExceeded, BudgetGuard, Prices
from afya_guide_rag.judge import lexical_judge, llm_judge
from afya_guide_rag.llm import LLMResult

from .helpers import FakeLiveLLM, make_assistant

FEET = "How often should people with diabetes check their feet?"


def answer_with(retriever, tmp_path, *statements):
    payload = {
        "status": "answered",
        "claims": [{"statement": s, "source_ids": ["S1"]} for s in statements],
    }
    return make_assistant(retriever, FakeLiveLLM(payload), tmp_path).ask(FEET)


def test_lexical_judge_labels(retriever, tmp_path):
    answer = answer_with(
        retriever,
        tmp_path,
        "People with diabetes should check their feet every day for cuts.",
        "Chew neem leaves to cure ulcers overnight.",
    )
    judgement = lexical_judge(answer)
    assert judgement.labels == ["supported", "unsupported"]
    assert judgement.score == 0.5


class ScriptedJudge(FakeLiveLLM):
    def complete(self, system, user, schema, max_tokens):
        self.calls += 1
        self.prompts.append(user)
        verdicts = {"verdicts": [{"claim": 1, "label": "partial", "reason": "adds detail"}]}
        return LLMResult(json.dumps(verdicts), 300, 50, "judge", "end_turn")


def test_llm_judge_scores_and_charges_budget(retriever, tmp_path):
    answer = answer_with(retriever, tmp_path, "Check feet daily.", "Second claim.")
    guard = BudgetGuard(Budget("session", 1.0), Budget("run", 1.0))
    judge = ScriptedJudge({})
    result = llm_judge(answer, judge, guard, Prices(4.0, 20.0))
    # claim 2 got no verdict, so it counts as unsupported
    assert result.labels == ["partial", "unsupported"]
    assert result.score == 0.25
    assert guard.run.spent_usd == pytest.approx(300 * 4e-6 + 50 * 20e-6)
    assert "Check feet daily." in judge.prompts[-1]


def test_llm_judge_respects_budget(retriever, tmp_path):
    answer = answer_with(retriever, tmp_path, "Check feet daily.")
    guard = BudgetGuard(Budget("session", 0.0001), Budget("run", 1.0))
    with pytest.raises(BudgetExceeded):
        llm_judge(answer, ScriptedJudge({}), guard, Prices(4.0, 20.0))
