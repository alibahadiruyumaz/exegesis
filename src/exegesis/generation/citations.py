"""Checks that the articles an answer cites are among the retrieved passages (FR-5)."""

from collections.abc import Sequence

from exegesis.generation.models import CitedArticle, Passage, ValidationResult


class CitationValidator:
    """Matches cited articles to retrieved ones by law number and exact label."""

    def validate(
        self, cited: Sequence[CitedArticle], passages: Sequence[Passage]
    ) -> ValidationResult:
        retrieved = {article for passage in passages for article in passage.articles}
        matched: list[CitedArticle] = []
        unmatched: list[CitedArticle] = []
        # dict.fromkeys drops repeats and keeps the order of first citation.
        for article in dict.fromkeys(cited):
            found = (article.kanun_no, article.madde_no) in retrieved
            (matched if found else unmatched).append(article)
        return ValidationResult(tuple(matched), tuple(unmatched))
