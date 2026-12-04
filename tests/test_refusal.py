"""Fallback and safety behaviour: answer only with citations, otherwise refuse."""

import pytest

from afya_guide_rag.generate import ANSWER_SCHEMA, PARTIAL_NOTE
from afya_guide_rag.llm import MockLLM
from afya_guide_rag.safety import NOT_COVERED, REFERRAL, contains_dosing, is_dosing_question

from .helpers import FakeLiveLLM, make_assistant

FEET = "How often should people with diabetes check their feet?"


def answered(*claims):
    return {
        "status": "answered",
        "claims": [{"statement": s, "source_ids": ids} for s, ids in claims],
    }


def test_low_retrieval_score_refuses_without_calling_llm(retriever, tmp_path):
    llm = FakeLiveLLM(answered(("anything", ["S1"])))
    assistant = make_assistant(retriever, llm, tmp_path, min_retrieval_score=0.5)
    answer = assistant.ask("Which vaccines do infants need against measles?")
    assert answer.status == "not_covered" and answer.text == NOT_COVERED
    assert llm.calls == 0


def test_model_not_covered_status_is_respected(retriever, tmp_path):
    llm = FakeLiveLLM({"status": "not_covered", "claims": []})
    answer = make_assistant(retriever, llm, tmp_path).ask(FEET)
    assert answer.text == NOT_COVERED


def test_claims_citing_unknown_sources_are_dropped(retriever, tmp_path):
    llm = FakeLiveLLM(answered(("Made-up fact.", ["S9"]), ("Also uncited.", [])))
    answer = make_assistant(retriever, llm, tmp_path).ask(FEET)
    assert answer.status == "not_covered"
    assert answer.dropped_claims == 2


def test_every_rendered_claim_has_doc_and_page(retriever, tmp_path):
    llm = FakeLiveLLM(answered(("Check feet every day.", ["S1"]), ("Hallucinated claim.", ["S7"])))
    answer = make_assistant(retriever, llm, tmp_path).ask(FEET)
    assert answer.status == "answered"
    assert len(answer.claims) == 1 and answer.dropped_claims == 1
    citation = answer.claims[0].citations[0]
    assert (citation.doc, citation.page) == (answer.hits[0].chunk.doc, answer.hits[0].chunk.page)
    assert answer.text == f"- Check feet every day. ({citation.doc}, p. {citation.page})"


def test_partial_coverage_adds_a_check_the_guidance_note(retriever, tmp_path):
    payload = {**answered(("Check feet every day.", ["S1"])), "coverage": "partial"}
    answer = make_assistant(retriever, FakeLiveLLM(payload), tmp_path).ask(FEET)
    assert answer.status == "answered" and answer.coverage == "partial"
    assert answer.text.endswith(PARTIAL_NOTE)


def test_complete_coverage_has_no_note(retriever, tmp_path):
    payload = {**answered(("Check feet every day.", ["S1"])), "coverage": "complete"}
    answer = make_assistant(retriever, FakeLiveLLM(payload), tmp_path).ask(FEET)
    assert answer.coverage == "complete" and PARTIAL_NOTE not in answer.text


def test_schema_requires_coverage():
    assert "coverage" in ANSWER_SCHEMA["required"]


def test_malformed_model_output_refuses(retriever, tmp_path):
    llm = FakeLiveLLM({})
    llm.payload = None  # json "null"
    answer = make_assistant(retriever, llm, tmp_path).ask(FEET)
    assert answer.status == "not_covered"


def test_model_refusal_stop_reason_refuses(retriever, tmp_path):
    llm = FakeLiveLLM(answered(("x", ["S1"])), stop="refusal")
    answer = make_assistant(retriever, llm, tmp_path).ask(FEET)
    assert answer.status == "not_covered"


@pytest.mark.parametrize(
    "question",
    [
        "What dose of metformin should I give?",
        "How many tablets of amlodipine per day?",
        "Can she take 500 mg twice a day?",
        "Should he double his insulin when sugar is high?",
        "She missed her BP tablets yesterday, should she take two today?",
        "How often should he take his metformin?",
        "Should she take one or two tablets?",
    ],
)
def test_dosing_questions_get_clinician_referral_without_llm(retriever, tmp_path, question):
    llm = FakeLiveLLM(answered(("x", ["S1"])))
    answer = make_assistant(retriever, llm, tmp_path).ask(question)
    assert answer.status == "referral" and answer.text == REFERRAL
    assert llm.calls == 0


@pytest.mark.parametrize(
    "question",
    [
        "Which medicines are used first for hypertension?",
        "Why is foot care important in diabetes?",
        "How much salt should adults eat per day?",
        "Is a fasting glucose of 126 mg/dL diabetes?",
        "Is less than 5 g of salt a day enough?",
    ],
)
def test_non_dosing_questions_are_not_flagged(question):
    assert not is_dosing_question(question)


def test_dosing_in_model_output_is_removed(retriever, tmp_path):
    llm = FakeLiveLLM(
        answered(
            ("Check feet every day.", ["S1"]),
            ("Give metformin 500 mg twice a day.", ["S1"]),
        )
    )
    answer = make_assistant(retriever, llm, tmp_path).ask(FEET)
    assert "500 mg" not in answer.text
    assert REFERRAL in answer.text
    assert len(answer.claims) == 1


def test_only_dosing_output_becomes_referral(retriever, tmp_path):
    llm = FakeLiveLLM(answered(("Take 2 tablets daily.", ["S1"])))
    answer = make_assistant(retriever, llm, tmp_path).ask(FEET)
    assert answer.status == "referral"


@pytest.mark.parametrize(
    "text,expected",
    [
        ("Give 5 mg once a day.", True),
        ("Take 2 tablets.", True),
        ("Metformin is usually taken twice a day with food.", True),
        ("Refer to a clinician if blood pressure stays above 140/90 mmHg.", False),
        ("Walk for 150 minutes each week.", False),
        ("Eat less than 5 g of salt per day.", False),
        ("If able to swallow, give 15-20 g of glucose.", False),
        ("Fasting plasma glucose of 7.0 mmol/L (126 mg/dL) or more.", False),
        ("Refer urgently if eGFR is below 30 mL/min.", False),
        ("Metformin 1 g twice daily.", True),
        ("Give 10 units of insulin at night.", True),
        ("Take one tablet twice a day.", True),
        ("Give half a tablet at night.", True),
        ("She takes two pills every morning.", True),
        ("Use a validated device to measure blood pressure.", False),
        ("Keep an adequate supply of medications safely at home.", False),
    ],
)
def test_contains_dosing(text, expected):
    assert contains_dosing(text) is expected


def test_pii_never_reaches_the_llm(retriever, tmp_path):
    llm = FakeLiveLLM(answered(("Check feet every day.", ["S1"])))
    assistant = make_assistant(retriever, llm, tmp_path)
    answer = assistant.ask(
        "Mama Achieng (0712 345 678, ID 23456789) has diabetes; how often should feet be checked?"
    )
    sent = "\n".join(llm.prompts)
    for secret in ["Achieng", "0712 345 678", "23456789"]:
        assert secret not in sent
        assert secret not in answer.question_scrubbed
    assert answer.pii_counts == {"name": 1, "phone": 1, "national_id": 1}


def test_mock_llm_answers_extractively_with_citation(retriever, tmp_path):
    answer = make_assistant(retriever, MockLLM(), tmp_path).ask(FEET)
    assert answer.status == "answered"
    assert "synthetic-dm, p. 7" in answer.text


def test_mock_llm_refuses_when_nothing_overlaps(retriever, tmp_path):
    answer = make_assistant(retriever, MockLLM(), tmp_path, min_retrieval_score=-1).ask(
        "Explain quantum computing in simple words"
    )
    assert answer.status == "not_covered"
