import json

import pytest

from afya_guide_rag.budget import Budget, BudgetExceeded, BudgetGuard, Prices
from afya_guide_rag.judge import lexical_judge, llm_judge, omission_check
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


class ScriptedOmissions(FakeLiveLLM):
    def __init__(self, text):
        super().__init__({})
        self.text = text

    def complete(self, system, user, schema, max_tokens):
        self.calls += 1
        self.prompts.append(user)
        return LLMResult(self.text, 400, 60, "judge", "end_turn")


def test_omission_check_sees_all_sources_and_counts_important(retriever, tmp_path):
    answer = answer_with(retriever, tmp_path, "Check feet daily.")
    payload = {
        "omissions": [
            {"item": "Refer if ulcer", "kind": "referral", "severity": "important", "source": "p1"},
            {"item": "Use a mirror", "kind": "step", "severity": "minor", "source": "p1"},
        ]
    }
    judge = ScriptedOmissions(json.dumps(payload))
    guard = BudgetGuard(Budget("session", 1.0), Budget("run", 1.0))
    check = omission_check(FEET, answer.text, answer.hits, judge, guard, Prices(4.0, 20.0))
    assert [o["item"] for o in check.important] == ["Refer if ulcer"]
    assert len(check.omissions) == 2
    assert check.cost_usd > 0 and guard.run.spent_usd == check.cost_usd
    for hit in answer.hits:  # every source sent to the answer model, not only cited ones
        assert hit.chunk.text in judge.prompts[-1]
    assert "Check feet daily." in judge.prompts[-1]


def test_omission_check_unparseable_output_is_marked(retriever, tmp_path):
    answer = answer_with(retriever, tmp_path, "Check feet daily.")
    guard = BudgetGuard(Budget("session", 1.0), Budget("run", 1.0))
    check = omission_check(
        FEET, answer.text, answer.hits, ScriptedOmissions("not json"), guard, Prices(4.0, 20.0)
    )
    assert check.omissions == [] and "unparseable" in check.method


def test_omission_check_respects_budget(retriever, tmp_path):
    answer = answer_with(retriever, tmp_path, "Check feet daily.")
    guard = BudgetGuard(Budget("session", 1e-9), Budget("run", 1e-9))
    with pytest.raises(BudgetExceeded):
        omission_check(
            FEET, answer.text, answer.hits, ScriptedOmissions("{}"), guard, Prices(4.0, 20.0)
        )
