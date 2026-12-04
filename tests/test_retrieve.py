import pytest

from afya_guide_rag.embed import HashingEmbedder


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
