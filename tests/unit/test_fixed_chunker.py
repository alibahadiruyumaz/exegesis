from datetime import date

import pytest

from exegesis.ingestion.fixed_chunker import (
    FIXED_CHUNK_OVERLAP,
    FIXED_CHUNK_SIZE,
    FixedChunk,
    chunk_fixed,
    fixed_chunk_set_hash,
)
from exegesis.ingestion.models import Article
from exegesis.ingestion.normalize import text_hash

LAW = 9999
WORDS = "aaa bbb ccc ddd eee fff ggg hhh"  # 31 characters, words of 3 and spaces of 1
TURKISH_WORDS = ["işçinin", "ücreti", "yıllık", "izin", "çalışma", "süresi", "İşveren", "ğ"]


def make_article(madde_no: str, *blocks: str, kanun_no: int = LAW) -> Article:
    return Article(
        kanun_no=kanun_no,
        kanun_adi="Örnek Kütüphane Kanunu",
        madde_no=madde_no,
        bolum=None,
        paragraphs=blocks,
        resmi_gazete_tarihi=date(2000, 1, 1),
        metin_hash=text_hash("\n".join(blocks)),
    )


def joined(articles: list[Article]) -> str:
    return "\n".join("\n".join(article.paragraphs) for article in articles)


def turkish_articles() -> list[Article]:
    text = " ".join(TURKISH_WORDS[i % len(TURKISH_WORDS)] for i in range(200))
    return [make_article("1", text)]


def test_returns_no_chunks_for_no_articles() -> None:
    assert chunk_fixed([]) == []


def test_returns_no_chunks_for_whitespace_only_text() -> None:
    assert chunk_fixed([make_article("1", " ", " ")]) == []


def test_short_text_is_one_chunk_listing_all_its_articles() -> None:
    articles = [make_article("1", "aaa"), make_article("2", "bbb", "ccc")]
    [chunk] = chunk_fixed(articles)
    assert chunk.metin == "aaa\nbbb\nccc"
    assert (chunk.start, chunk.end) == (0, 11)
    assert chunk.articles == ((LAW, "1"), (LAW, "2"))


def test_uses_default_size_1000_and_overlap_200() -> None:
    assert (FIXED_CHUNK_SIZE, FIXED_CHUNK_OVERLAP) == (1000, 200)
    articles = [make_article("1", " ".join(["abcdefg"] * 400))]
    chunks = chunk_fixed(articles)
    assert 990 <= len(chunks[0].metin) <= 1000
    assert all(len(chunk.metin) <= 1000 for chunk in chunks)
    assert all(a.end - b.start <= 200 for a, b in zip(chunks, chunks[1:], strict=False))


def test_cuts_at_the_last_space_and_overlaps_by_whole_words() -> None:
    chunks = chunk_fixed([make_article("1", WORDS)], size=20, overlap=6)
    assert [(c.start, c.end) for c in chunks] == [(0, 19), (16, 31)]
    assert [c.metin for c in chunks] == ["aaa bbb ccc ddd eee", "eee fff ggg hhh"]


def test_no_chunk_exceeds_size() -> None:
    chunks = chunk_fixed(turkish_articles(), size=40, overlap=12)
    assert len(chunks) > 3
    assert all(len(chunk.metin) <= 40 for chunk in chunks)


def test_chunks_start_and_end_on_word_boundaries() -> None:
    articles = turkish_articles()
    text = joined(articles)
    for chunk in chunk_fixed(articles, size=40, overlap=12):
        assert chunk.metin == text[chunk.start : chunk.end]
        assert not text[chunk.start].isspace()
        assert chunk.start == 0 or text[chunk.start - 1].isspace()
        assert chunk.end == len(text) or text[chunk.end].isspace()


def test_consecutive_chunks_overlap_by_at_most_overlap() -> None:
    articles = turkish_articles()
    longest_word = max(len(word) for word in TURKISH_WORDS)
    chunks = chunk_fixed(articles, size=40, overlap=12)
    overlaps = [a.end - b.start for a, b in zip(chunks, chunks[1:], strict=False)]
    assert overlaps
    assert all(12 - longest_word <= value <= 12 for value in overlaps)


def test_zero_overlap_chunks_skip_only_the_cut_whitespace() -> None:
    chunks = chunk_fixed([make_article("1", WORDS)], size=20, overlap=0)
    assert [(c.start, c.end) for c in chunks] == [(0, 19), (20, 31)]


def test_chunks_cover_the_whole_text_without_gaps() -> None:
    articles = turkish_articles()
    text = joined(articles)
    chunks = chunk_fixed(articles, size=40, overlap=12)
    assert chunks[0].start == 0
    assert chunks[-1].end == len(text)
    for a, b in zip(chunks, chunks[1:], strict=False):
        assert b.start > a.start
        assert text[a.end : b.start].strip() == ""


def test_hard_cuts_a_word_longer_than_the_window_and_still_terminates() -> None:
    chunks = chunk_fixed([make_article("1", "x" * 50)], size=20, overlap=5)
    assert [(c.start, c.end) for c in chunks] == [(0, 20), (15, 35), (30, 50)]


def test_lists_every_article_a_chunk_overlaps_in_document_order() -> None:
    articles = [
        make_article("1", "aaa bbb ccc"),
        make_article("2", "ddd eee"),
        make_article("3", "fff ggg hhh"),
    ]
    chunks = chunk_fixed(articles, size=20, overlap=6)
    assert [(c.start, c.end) for c in chunks] == [(0, 19), (16, 31)]
    assert [c.articles for c in chunks] == [
        ((LAW, "1"), (LAW, "2")),
        ((LAW, "2"), (LAW, "3")),
    ]


def test_article_spanning_several_chunks_appears_in_each() -> None:
    long_text = "aaa bbb ccc ddd eee fff ggg hhh iii jjj kkk lll"
    chunks = chunk_fixed(
        [make_article("1", long_text), make_article("2", "mmm")], size=20, overlap=6
    )
    assert [c.articles for c in chunks] == [
        ((LAW, "1"),),
        ((LAW, "1"),),
        ((LAW, "1"), (LAW, "2")),
    ]


def test_multi_paragraph_article_maps_by_its_joined_span() -> None:
    articles = [make_article("1", "aaa", "bbb"), make_article("2", "ccc")]
    chunks = chunk_fixed(articles, size=8, overlap=2)
    assert [c.metin for c in chunks] == ["aaa\nbbb", "ccc"]
    assert [c.articles for c in chunks] == [((LAW, "1"),), ((LAW, "2"),)]


def test_chunk_ending_exactly_at_article_start_excludes_that_article() -> None:
    articles = [make_article("1", "x" * 9), make_article("2", "y" * 20)]
    first = chunk_fixed(articles, size=10, overlap=9)[0]
    assert (first.start, first.end) == (0, 10)
    assert first.articles == ((LAW, "1"),)


def test_empty_text_article_is_never_listed() -> None:
    articles = [
        make_article("1"),
        make_article("2", "aaa bbb"),
        make_article("3"),
        make_article("4", "ccc"),
        make_article("5"),
    ]
    [chunk] = chunk_fixed(articles)
    assert chunk.metin == "\naaa bbb\n\nccc\n"
    assert chunk.articles == ((LAW, "2"), (LAW, "4"))


@pytest.mark.parametrize(
    "text", [" ".join(TURKISH_WORDS[i % len(TURKISH_WORDS)] for i in range(60)), "x" * 60, WORDS]
)
@pytest.mark.parametrize(
    ("size", "overlap"), [(20, 6), (10, 9), (10, 0), (5, 4), (7, 6), (40, 12), (50, 49)]
)
def test_every_chunk_starts_and_ends_after_the_previous_one(
    text: str, size: int, overlap: int
) -> None:
    chunks = chunk_fixed([make_article("1", text)], size=size, overlap=overlap)
    assert chunks[-1].end == len(text)
    for a, b in zip(chunks, chunks[1:], strict=False):
        assert b.start > a.start
        assert b.end > a.end


def test_ignores_trailing_whitespace_left_after_the_last_cut() -> None:
    articles = [make_article("1", "aaa bbb ccc ddd eee"), make_article("2"), make_article("3")]
    chunks = chunk_fixed(articles, size=20, overlap=0)
    assert [(c.start, c.end) for c in chunks] == [(0, 19)]


def test_sira_counts_from_zero_and_fields_match_the_text() -> None:
    chunks = chunk_fixed([make_article("1", WORDS)], size=20, overlap=6)
    assert [c.sira for c in chunks] == [0, 1]
    assert all(c.kanun_no == LAW for c in chunks)
    assert all(c.metin_hash == text_hash(c.metin) for c in chunks)


@pytest.mark.parametrize(("size", "overlap"), [(0, 0), (-1, 0), (10, -1), (10, 10), (10, 11)])
def test_rejects_invalid_size_or_overlap(size: int, overlap: int) -> None:
    with pytest.raises(ValueError, match="overlap"):
        chunk_fixed([make_article("1", "aaa")], size=size, overlap=overlap)


def test_rejects_articles_of_different_laws() -> None:
    articles = [make_article("1", "aaa"), make_article("1", "bbb", kanun_no=1234)]
    with pytest.raises(ValueError, match="one law"):
        chunk_fixed(articles)


def _hand_made_chunk(articles: tuple[tuple[int, str], ...]) -> FixedChunk:
    return FixedChunk(
        kanun_no=LAW,
        sira=0,
        start=0,
        end=5,
        metin="aaaaa",
        metin_hash=text_hash("aaaaa"),
        articles=articles,
    )


def test_fixed_chunk_set_hash_is_stable_for_the_same_chunks() -> None:
    articles = [make_article("1", WORDS), make_article("2", WORDS)]

    assert fixed_chunk_set_hash(chunk_fixed(articles, size=20, overlap=5)) == fixed_chunk_set_hash(
        chunk_fixed(articles, size=20, overlap=5)
    )


def test_fixed_chunk_set_hash_changes_when_a_chunk_boundary_moves() -> None:
    articles = [make_article("1", WORDS), make_article("2", WORDS)]
    narrow = chunk_fixed(articles, size=20, overlap=5)
    wide = chunk_fixed(articles, size=24, overlap=5)
    assert [(c.start, c.end) for c in narrow] != [(c.start, c.end) for c in wide]

    assert fixed_chunk_set_hash(narrow) != fixed_chunk_set_hash(wide)


def test_fixed_chunk_set_hash_changes_when_the_articles_of_a_chunk_change() -> None:
    one_article = [_hand_made_chunk(((LAW, "1"),))]
    other_article = [_hand_made_chunk(((LAW, "2"),))]

    assert fixed_chunk_set_hash(one_article) != fixed_chunk_set_hash(other_article)
