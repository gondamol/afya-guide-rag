import pytest

from afya_guide_rag.chunk import chunk_pages, group_sections
from afya_guide_rag.embed import HashingEmbedder, build_index
from afya_guide_rag.ingest import Page
from afya_guide_rag.retrieve import Retriever


def test_hashing_embedder_is_deterministic_and_unit_length():
    emb = HashingEmbedder()
    a, b = emb.embed(["salt and blood pressure"]), emb.embed(["salt and blood pressure"])
    assert (a == b).all()
    assert abs(float((a * a).sum()) - 1.0) < 1e-5


def test_search_returns_relevant_page_first(retriever):
    hits = retriever.search("how often should people with diabetes check their feet", k=3)
    assert hits[0].chunk.doc == "synthetic-dm" and hits[0].chunk.page == 7
    assert hits[0].score >= hits[-1].score


def test_search_metadata_survives_round_trip(retriever):
    hit = retriever.search("sit quietly before blood pressure reading", k=1)[0]
    assert (hit.chunk.doc, hit.chunk.page, hit.chunk.section) == (
        "synthetic-bp",
        2,
        "Measuring Blood Pressure",
    )


def test_unrelated_question_scores_low(retriever):
    assert retriever.search("malaria bed nets for children", k=1)[0].score < 0.2


def test_mismatched_embedder_is_rejected(index_dir):
    from afya_guide_rag.retrieve import Retriever

    class Other(HashingEmbedder):
        def __init__(self):
            super().__init__()
            self.name = "other-model"

    with pytest.raises(ValueError):
        Retriever.load(index_dir, embedder=Other())


def test_hybrid_and_dense_both_find_the_page(index_dir):
    from afya_guide_rag.retrieve import Retriever

    for mode in ("dense", "hybrid"):
        r = Retriever.load(index_dir, mode=mode)
        hit = r.search("foot ulcer clinician referral", k=1)[0]
        assert (hit.chunk.doc, hit.chunk.page) == ("synthetic-dm", 7), mode


def test_hybrid_score_stays_dense_cosine(index_dir):
    from afya_guide_rag.retrieve import Retriever

    dense = Retriever.load(index_dir, mode="dense").search("salt tobacco", k=3)
    hybrid = Retriever.load(index_dir, mode="hybrid").search("salt tobacco", k=3)
    by_id = {h.chunk.chunk_id: h.score for h in dense}
    for h in hybrid:
        assert h.score == by_id[h.chunk.chunk_id]


def test_bm25_prefers_rare_matching_terms():
    from afya_guide_rag.retrieve import BM25

    bm25 = BM25([["salt", "diet"], ["walk", "daily"], ["salt", "salt", "limit"]])
    scores = bm25.scores(["salt"])
    assert scores[1] == 0 and scores[2] > scores[0] > 0


def test_unknown_mode_rejected(index_dir):
    from afya_guide_rag.retrieve import Retriever

    with pytest.raises(ValueError):
        Retriever.load(index_dir, mode="magic")


ROUTING_PAGES = [
    Page(
        "synthetic-ref",
        3,
        "Measuring Blood Pressure\nTake two readings of blood pressure and use the lower "
        "one. High blood pressure readings need a repeat visit.",
    ),
    Page(
        "synthetic-ref",
        9,
        "Criteria for Referral\nRefer the person the same day if they have chest pain, "
        "signs of stroke, or very high readings with symptoms.",
    ),
    Page(
        "synthetic-ref",
        10,
        "Aged under forty with raised readings. Pregnant women with raised readings. "
        "Readings that stay raised on two medicines.",
    ),
]


def _routing_retriever(tmp_path):
    out = tmp_path / "routing"
    build_index(chunk_pages(ROUTING_PAGES), HashingEmbedder(), out)
    return Retriever.load(out)


def test_referral_question_gets_whole_referral_section(tmp_path):
    r = _routing_retriever(tmp_path)
    hits = r.search("When should a person with high blood pressure be referred?", k=1)
    pages = [(h.chunk.doc, h.chunk.page) for h in hits]
    # The continuation page has no "referral" word but belongs to the section.
    assert ("synthetic-ref", 9) in pages and ("synthetic-ref", 10) in pages
    assert len(pages) == len(set(pages))


def test_routing_keeps_top_hit_first_for_the_gate(tmp_path):
    r = _routing_retriever(tmp_path)
    q = "When should high blood pressure be referred?"
    assert r.search(q, k=1)[0].chunk == r.search(q, k=1, routes=False)[0].chunk


def test_non_referral_question_is_not_routed(tmp_path):
    r = _routing_retriever(tmp_path)
    assert len(r.search("How do I take two blood pressure readings?", k=1)) == 1


def test_routes_can_be_switched_off(tmp_path):
    r = _routing_retriever(tmp_path)
    assert len(r.search("When should someone be referred?", k=1, routes=False)) == 1


def test_sections_group_consecutive_chunks():
    chunks = chunk_pages(ROUTING_PAGES)
    groups = group_sections(chunks)
    sections = [chunks[g[0]].section for g in groups]
    assert sections == ["Measuring Blood Pressure", "Criteria for Referral"]
