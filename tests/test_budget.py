import pytest

from afya_guide_rag.budget import Budget, BudgetExceeded, BudgetGuard, Prices, estimate_tokens

from .helpers import FakeLiveLLM, make_assistant

ANSWER = {"status": "answered", "claims": [{"statement": "Reduce salt.", "source_ids": ["S1"]}]}
QUESTION = "What lifestyle advice for high blood pressure and salt?"


def test_prices():
    prices = Prices(input_per_mtok=4.0, output_per_mtok=20.0)
    assert prices.cost(1_000_000, 0) == pytest.approx(4.0)
    assert prices.cost(1000, 200) == pytest.approx(0.004 + 0.004)


def test_estimate_tokens_overestimates_short_text():
    assert estimate_tokens("") == 0
    assert estimate_tokens("abcdefg") == 2


def test_budget_blocks_call_that_would_cross_cap():
    budget = Budget("session", cap_usd=0.01)
    budget.check(0.01)  # exactly at the cap is allowed
    budget.record(0.008)
    with pytest.raises(BudgetExceeded, match="session budget"):
        budget.check(0.003)
    assert budget.remaining_usd == pytest.approx(0.002)


def test_guard_enforces_both_session_and_run_caps():
    run = Budget("run", 0.05)
    a = BudgetGuard(Budget("session", 1.0), run)
    b = BudgetGuard(Budget("session", 1.0), run)
    a.record(0.04)
    with pytest.raises(BudgetExceeded, match="run budget"):
        b.check(0.02)  # another session, same run cap


def test_assistant_stops_calling_api_when_session_cap_reached(retriever, tmp_path):
    # Worst case per call: 1000 input * $4/M + 500 max output * $20/M = $0.014
    llm = FakeLiveLLM(ANSWER, input_tokens=1000, output_tokens=200)
    assistant = make_assistant(retriever, llm, tmp_path, session_cap=0.025)
    first = assistant.ask(QUESTION)
    second = assistant.ask(QUESTION + " in adults")
    third = assistant.ask(QUESTION + " in older adults")
    assert [first.status, second.status] == ["answered", "answered"]
    assert first.cost_usd == pytest.approx(0.008)
    assert third.status == "budget_exceeded"
    assert llm.calls == 2


def test_cache_hit_is_free_and_skips_api(retriever, tmp_path):
    llm = FakeLiveLLM(ANSWER)
    assistant = make_assistant(retriever, llm, tmp_path)
    first = assistant.ask(QUESTION)
    again = assistant.ask(QUESTION)
    assert llm.calls == 1
    assert again.cached and again.cost_usd == 0.0
    assert again.text == first.text
    assert assistant.guard.session.spent_usd == pytest.approx(first.cost_usd)


def test_mock_mode_costs_nothing(retriever, tmp_path):
    from afya_guide_rag.llm import MockLLM

    assistant = make_assistant(retriever, MockLLM(), tmp_path, session_cap=0.0, run_cap=0.0)
    answer = assistant.ask(QUESTION)
    assert answer.status == "answered"
    assert answer.cost_usd == 0.0 and answer.est_live_cost_usd > 0
