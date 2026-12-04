import pytest

from afya_guide_rag.chunk import chunk_pages, detect_section, looks_like_heading, split_words
from afya_guide_rag.ingest import Page, clean_text


def _letters(i: int) -> str:
    out = ""
    while True:
        i, r = divmod(i, 26)
        out = chr(97 + r) + out
        if i == 0:
            return out
        i -= 1


def words(n: int) -> str:
    """n distinct letter-only words (digits would trip the number-table filter)."""
    return " ".join(f"w{_letters(i)}" for i in range(n))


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
        ("DIABETES", True),
        ("Acknowledgements 5", False),
        ("12 level teaspoons) for a person of", False),
        ("Eastern Sub-Saharan Africa (see chart)", False),
    ],
)
def test_looks_like_heading(line, expected):
    assert looks_like_heading(line) is expected


def test_detect_section_falls_back_to_previous():
    assert detect_section("no heading here, just text.", "Previous") == "Previous"


def test_clean_text_rejoins_hyphenation_and_spaces():
    assert clean_text("hyper-\ntension   is  common \n\n\n\nyes") == "hypertension is common\n\nyes"


def test_shifted_font_lines_are_decoded():
    from afya_guide_rag.ingest import repair_shifted_font

    assert repair_shifted_font("V\\VWROLF\x03EORRG\x03SUHVVXUH") == "systolic blood pressure"
    assert repair_shifted_font("DIABETES") == "DIABETES"  # no marker: untouched


def test_number_tables_are_dropped():
    from afya_guide_rag.chunk import is_mostly_text

    assert not is_mostly_text("22 24 27 29 32 28 30 33 36 39 16 17 17 <5% 10%")
    assert is_mostly_text("Measure blood pressure at every visit (140/90 mmHg).")
    pages = [Page("d", 1, "22 24 27 29 32 28 30 33 36 39 " * 20)]
    assert chunk_pages(pages) == []


def test_wrapped_heading_is_joined():
    text = "3 Identifying emergencies\nand need for referral\nA primary care visit may be."
    assert detect_section(text, "") == "3 Identifying emergencies and need for referral"


def test_url_is_not_joined_to_heading():
    text = "PALLIATIVE CARE\nhttps://apps.who.int/iris/bitstream\nSome text here."
    assert detect_section(text, "") == "PALLIATIVE CARE"
