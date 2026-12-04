import pytest

from afya_guide_rag.chunk import chunk_pages, detect_section, looks_like_heading, split_words
from afya_guide_rag.ingest import Page, clean_text


def words(n: int) -> str:
    return " ".join(f"w{i}" for i in range(n))


def test_split_words_overlap_is_exact():
    windows = split_words(words(100), size=40, overlap=10)
    assert [len(w.split()) for w in windows] == [40, 40, 40]  # starts 0, 30, 60
    first, second = windows[0].split(), windows[1].split()
    assert first[-10:] == second[:10]


def test_split_words_covers_every_word_once_at_least():
    text = words(257)
    seen = {w for window in split_words(text, 50, 12) for w in window.split()}
    assert seen == set(text.split())


def test_split_words_short_text_is_one_chunk():
    assert split_words("only five words in here", 180, 40) == ["only five words in here"]


def test_split_words_empty():
    assert split_words("   ", 10, 2) == []


@pytest.mark.parametrize("size,overlap", [(0, 0), (10, 10), (10, -1)])
def test_split_words_rejects_bad_params(size, overlap):
    with pytest.raises(ValueError):
        split_words("a b c", size, overlap)


def test_chunks_keep_doc_page_and_never_cross_pages():
    pages = [Page("doc-a", 3, words(300)), Page("doc-a", 4, words(20))]
    chunks = chunk_pages(pages, size=100, overlap=20)
    assert {c.page for c in chunks} == {3, 4}
    assert all(c.doc == "doc-a" for c in chunks)
    assert [c.chunk_id for c in chunks if c.page == 4] == ["doc-a:p4:c0"]
    assert len({c.chunk_id for c in chunks}) == len(chunks)


def test_section_carries_forward_within_a_document_only():
    pages = [
        Page("doc-a", 1, "2.1 Measuring blood pressure\nUse a validated device."),
        Page("doc-a", 2, "keep the cuff at heart level and repeat the reading."),
        Page("doc-b", 1, "plain text with no heading at all on this page."),
    ]
    chunks = chunk_pages(pages)
    assert [c.section for c in chunks] == [
        "2.1 Measuring blood pressure",
        "2.1 Measuring blood pressure",
        "",
    ]


@pytest.mark.parametrize(
    "line,expected",
    [
        ("3.2 Lifestyle counselling", True),
        ("HEALTHY-LIFESTYLE COUNSELLING", True),
        ("Diagnosis and Management of Type 2 Diabetes", True),
        ("This is an ordinary sentence that ends with a full stop.", False),
        ("12", False),
    ],
)
def test_looks_like_heading(line, expected):
    assert looks_like_heading(line) is expected


def test_detect_section_falls_back_to_previous():
    assert detect_section("no heading here, just text.", "Previous") == "Previous"


def test_clean_text_rejoins_hyphenation_and_spaces():
    assert clean_text("hyper-\ntension   is  common \n\n\n\nyes") == "hypertension is common\n\nyes"
