import pytest

from exegesis.ingestion.paragraphs import paragraph_numbers
from exegesis.ingestion.parser import ParseError


def test_paragraph_number_follows_prefix_when_closing_line_follows_items() -> None:
    # Shape of 6502 article 77: items, then a closing line, then paragraph (2).
    blocks = (
        "(1) Bu Kanunun;\na) 4 üncü maddesine,\nb) 5 inci maddesine,",
        "aykırı davranan kedi bakıcısına ceza uygulanır.",
        "(2) Bu ceza her yıl güncellenir.",
    )
    assert paragraph_numbers(blocks) == (1, 1, 2)


def test_unprefixed_first_entry_is_paragraph_one_when_later_entries_have_prefix() -> None:
    blocks = ("(Ek: 4/4/2003-4/4 md.)", "(1) Kedilere minder verilir.", "(2) Minder mor olur.")
    assert paragraph_numbers(blocks) == (1, 1, 2)


def test_uses_position_when_article_has_no_prefix() -> None:
    blocks = ("Raf görevlisi kitapları sayar.", "Sayım her salı yapılır.")
    assert paragraph_numbers(blocks) == (1, 2)


def test_skips_leading_marker_when_numbering_by_position() -> None:
    blocks = ("(Değişik: 1/1/2000-1/1 md.)", "Raf görevlisi kitapları sayar.", "Sayım yazılır.")
    assert paragraph_numbers(blocks) == (1, 1, 2)


@pytest.mark.parametrize(
    "marker",
    [
        "(Ek: 4/4/2015-6645/35 md.)",  # 4857 Ek 2 (data/raw/4857.txt:777), with a space
        "(Ek:21/2/2019-7166/12 md.)",  # 4857 Geçici 9 (data/raw/4857.txt:810), without a space
    ],
)
def test_skips_leading_ek_marker_when_numbering_by_position(marker: str) -> None:
    # A sole (Ek: ...) line, then entries without a (n) prefix; only the marker is real data.
    blocks = (marker, "Raf görevlisi kitapları sayar.", "Sayım yazılır.")
    assert paragraph_numbers(blocks) == (1, 1, 2)


def test_numbers_sole_marker_entry_as_paragraph_one_when_article_is_repealed() -> None:
    assert paragraph_numbers(("(Mülga: 20/6/2012-6331/37 md.)",)) == (1,)


def test_keeps_position_of_marker_when_it_is_not_the_first_entry() -> None:
    blocks = ("Raf görevlisi kitapları sayar.", "(Mülga: 3/3/2002-3/3 md.)", "Sayım yazılır.")
    assert paragraph_numbers(blocks) == (1, 2, 3)


def test_keeps_gap_when_prefixes_skip_numbers() -> None:
    blocks = ("(1) Birinci.", "(2) İkinci.", "(6) Altıncı.", "(7) Yedinci.")
    assert paragraph_numbers(blocks) == (1, 2, 6, 7)


def test_takes_first_number_when_prefix_is_a_range() -> None:
    # Shape of 6698 article 30: "(2) ila (5) - (... ile ilgili olup ...)".
    blocks = ("(1) Birinci.", "(2) ila (5) - (Başka kanunla ilgili olup yerine işlenmiştir.)")
    assert paragraph_numbers(blocks) == (1, 2)


def test_does_not_read_marker_as_number_when_entry_starts_with_amendment_note() -> None:
    blocks = ("(1) Birinci.", "(Değişik: 1/1/2000-1/1 md.) Ek açıklama.", "(2) İkinci.")
    assert paragraph_numbers(blocks) == (1, 1, 2)


def test_raises_when_paragraph_prefix_repeats() -> None:
    with pytest.raises(ParseError, match=r"\(2\) occurs twice"):
        paragraph_numbers(("(1) Birinci.", "(2) İkinci.", "(2) Yine ikinci."))
