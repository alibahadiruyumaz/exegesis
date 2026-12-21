"""The citation validator accepts only articles that were retrieved, exactly as labelled."""

import pytest

from exegesis.generation.citations import CitationValidator
from exegesis.generation.models import CitedArticle, Passage, ValidationResult


def _passage(kanun_no: int, *articles: str) -> Passage:
    return Passage(
        kanun_no=kanun_no,
        articles=tuple((kanun_no, madde_no) for madde_no in articles),
        text="text",
    )


def _validate(cited: list[CitedArticle], passages: list[Passage]) -> ValidationResult:
    return CitationValidator().validate(cited, passages)


def test_matches_article_present_in_a_retrieved_passage() -> None:
    result = _validate([CitedArticle(4857, "17")], [_passage(4857, "17")])

    assert result.ok
    assert result.matched == (CitedArticle(4857, "17"),)
    assert result.unmatched == ()


def test_matches_ek_article_by_its_full_label() -> None:
    assert _validate([CitedArticle(4857, "Ek 1")], [_passage(4857, "Ek 1")]).ok


def test_matches_gecici_article_by_its_full_label() -> None:
    assert _validate([CitedArticle(4857, "Geçici 1")], [_passage(4857, "Geçici 1")]).ok


def test_matches_lettered_article_by_its_full_label() -> None:
    assert _validate([CitedArticle(4857, "5/A")], [_passage(4857, "5/A")]).ok


def test_ek_article_does_not_match_plain_article_of_same_number() -> None:
    result = _validate([CitedArticle(4857, "Ek 1")], [_passage(4857, "1")])

    assert not result.ok
    assert result.unmatched == (CitedArticle(4857, "Ek 1"),)


def test_gecici_article_does_not_match_plain_article_of_same_number() -> None:
    result = _validate([CitedArticle(4857, "Geçici 1")], [_passage(4857, "1")])

    assert not result.ok
    assert result.unmatched == (CitedArticle(4857, "Geçici 1"),)


def test_lettered_article_does_not_match_its_plain_number() -> None:
    assert not _validate([CitedArticle(4857, "5/A")], [_passage(4857, "5")]).ok


@pytest.mark.parametrize("written", ["geçici 1", "Geçici madde 1", "05", "5/a", " 5", "26+27"])
def test_does_not_match_a_form_that_is_not_canonical(written: str) -> None:
    passages = [_passage(4857, "5", "5/A", "Geçici 1", "26", "27")]

    assert not _validate([CitedArticle(4857, written)], passages).ok


def test_rejects_article_number_from_another_law() -> None:
    result = _validate([CitedArticle(6502, "5")], [_passage(4857, "5")])

    assert not result.ok
    assert result.unmatched == (CitedArticle(6502, "5"),)


def test_rejects_article_that_was_not_retrieved() -> None:
    result = _validate([CitedArticle(4857, "18")], [_passage(4857, "17")])

    assert not result.ok
    assert result.unmatched == (CitedArticle(4857, "18"),)


def test_rejects_answer_with_no_citation() -> None:
    result = _validate([], [_passage(4857, "17")])

    assert not result.ok
    assert result.matched == ()
    assert result.unmatched == ()


def test_reports_only_the_unmatched_articles_when_some_match() -> None:
    result = _validate(
        [CitedArticle(4857, "17"), CitedArticle(4857, "18")],
        [_passage(4857, "17")],
    )

    assert not result.ok
    assert result.matched == (CitedArticle(4857, "17"),)
    assert result.unmatched == (CitedArticle(4857, "18"),)


def test_counts_repeated_citation_of_one_article_once() -> None:
    cited = [CitedArticle(4857, "17"), CitedArticle(4857, "17")]

    result = _validate(cited, [_passage(4857, "17")])

    assert result.ok
    assert result.matched == (CitedArticle(4857, "17"),)


def test_reports_a_repeated_unmatched_citation_once() -> None:
    cited = [CitedArticle(4857, "18"), CitedArticle(4857, "18")]

    result = _validate(cited, [_passage(4857, "17")])

    assert result.unmatched == (CitedArticle(4857, "18"),)


def test_matches_every_article_a_chunk_spans() -> None:
    cited = [CitedArticle(4857, "26"), CitedArticle(4857, "27")]

    assert _validate(cited, [_passage(4857, "26", "27")]).ok


def test_keeps_the_order_of_first_citation_in_both_lists() -> None:
    cited = [
        CitedArticle(4857, "17"),
        CitedArticle(4857, "99"),
        CitedArticle(4857, "5"),
        CitedArticle(4857, "98"),
        CitedArticle(4857, "17"),
    ]

    result = _validate(cited, [_passage(4857, "5", "17")])

    assert result.matched == (CitedArticle(4857, "17"), CitedArticle(4857, "5"))
    assert result.unmatched == (CitedArticle(4857, "99"), CitedArticle(4857, "98"))
