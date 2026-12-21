from dataclasses import replace
from datetime import date

import pytest

from exegesis.ingestion.chunker import chunk_article, chunk_law, chunk_set_hash
from exegesis.ingestion.models import Article
from exegesis.ingestion.normalize import text_hash
from exegesis.ingestion.parser import ParseError

# Shape of 6502 article 77: items and a closing line inside paragraph (1).
LONG_BLOCKS = (
    "(1) Bu Kanunun;\na) 4 üncü maddesine,\nb) 5 inci maddesine,",
    "aykırı davranan kedi bakıcısına ceza uygulanır.",
    "(2) Bu ceza her yıl güncellenir.",
    "(3) (Mülga: 3/3/2002-3/3 md.)",
)


def make_article(blocks: tuple[str, ...], madde_no: str = "77") -> Article:
    return Article(
        kanun_no=9999,
        kanun_adi="Örnek Kütüphane Kanunu",
        madde_no=madde_no,
        bolum="BİRİNCİ KISIM Genel",
        paragraphs=blocks,
        resmi_gazete_tarihi=date(2000, 1, 1),
        metin_hash=text_hash("\n".join(blocks)),
    )


def test_keeps_article_whole_when_shorter_than_limit() -> None:
    article = make_article(LONG_BLOCKS)
    [chunk] = chunk_article(article, limit=10_000)
    assert chunk.fikra_no is None
    assert chunk.metin == "\n".join(LONG_BLOCKS)
    assert chunk.metin_hash == article.metin_hash
    assert (chunk.kanun_no, chunk.madde_no, chunk.bolum) == (9999, "77", "BİRİNCİ KISIM Genel")


def test_keeps_article_whole_when_length_equals_limit() -> None:
    article = make_article(LONG_BLOCKS)
    [chunk] = chunk_article(article, limit=len("\n".join(LONG_BLOCKS)))
    assert chunk.fikra_no is None


def test_splits_by_paragraph_when_article_exceeds_limit() -> None:
    chunks = chunk_article(make_article(LONG_BLOCKS), limit=20)
    assert [chunk.fikra_no for chunk in chunks] == [1, 2, 3]
    assert {chunk.madde_no for chunk in chunks} == {"77"}


def test_groups_items_and_closing_line_when_splitting() -> None:
    first = chunk_article(make_article(LONG_BLOCKS), limit=20)[0]
    assert first.metin == (
        "(1) Bu Kanunun;\na) 4 üncü maddesine,\nb) 5 inci maddesine,\n"
        "aykırı davranan kedi bakıcısına ceza uygulanır."
    )


def test_adds_no_label_or_heading_when_splitting() -> None:
    chunks = chunk_article(make_article(LONG_BLOCKS), limit=20)
    assert chunks[1].metin == "(2) Bu ceza her yıl güncellenir."


def test_chunk_hash_matches_chunk_text_when_split() -> None:
    for chunk in chunk_article(make_article(LONG_BLOCKS), limit=20):
        assert chunk.metin_hash == text_hash(chunk.metin)


def test_joined_chunks_equal_article_text_when_split() -> None:
    chunks = chunk_article(make_article(LONG_BLOCKS), limit=20)
    assert "\n".join(chunk.metin for chunk in chunks) == "\n".join(LONG_BLOCKS)


def test_adds_article_key_when_paragraph_prefix_repeats() -> None:
    blocks = ("(1) Birinci fıkra metni.", "(1) Yine birinci fıkra metni.")
    with pytest.raises(ParseError, match=r"law 9999 article 5: paragraph prefix \(1\)"):
        chunk_article(make_article(blocks, madde_no="5"), limit=10)


def test_chunk_set_hash_changes_when_limit_changes() -> None:
    articles = [make_article(LONG_BLOCKS)]
    assert chunk_set_hash(chunk_law(articles, limit=10_000)) != chunk_set_hash(
        chunk_law(articles, limit=20)
    )


def test_chunk_set_hash_is_stable_when_input_repeats() -> None:
    articles = [make_article(LONG_BLOCKS), make_article(("Kısa madde.",), madde_no="78")]
    assert chunk_set_hash(chunk_law(articles, limit=20)) == chunk_set_hash(
        chunk_law(articles, limit=20)
    )


def test_splits_when_article_is_one_character_over_limit() -> None:
    length = len("\n".join(LONG_BLOCKS))

    chunks = chunk_article(make_article(LONG_BLOCKS), limit=length - 1)

    assert [chunk.fikra_no for chunk in chunks] == [1, 2, 3]


def test_chunk_set_hash_changes_when_only_the_section_changes() -> None:
    article = make_article(LONG_BLOCKS)
    other_section = replace(article, bolum="İKİNCİ KISIM Özel")

    assert chunk_set_hash(chunk_law([article], limit=20)) != chunk_set_hash(
        chunk_law([other_section], limit=20)
    )


def test_chunk_set_hash_keeps_its_recorded_value() -> None:
    # Stored in laws.chunk_set_hash and compared on every ingest: a change of the value
    # (for example the JSON separators) would rewrite every law. The hex below was produced
    # by running chunk_set_hash on exactly these articles with limit=20 on 21 December 2026
    # (day 15, before any change to the hash format); it is not derived from the test.
    articles = [make_article(LONG_BLOCKS), make_article(("Kısa madde.",), madde_no="78")]

    assert (
        chunk_set_hash(chunk_law(articles, limit=20))
        == "1217d9eebfb5b95b28689e10ab70bae46903bbd2625f7213e3eb1cefaa492ba2"
    )
