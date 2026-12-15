from datetime import date
from pathlib import Path

import pytest

from exegesis.ingestion.models import Article
from exegesis.ingestion.parser import ParseError, parse_articles

FIXTURES = Path(__file__).parent.parent / "fixtures"


def parse_fixture(name: str) -> list[Article]:
    return parse_articles(
        (FIXTURES / name).read_text(encoding="utf-8"),
        kanun_no=9999,
        kanun_adi="Örnek Kütüphane Kanunu",
        resmi_gazete_tarihi=date(2000, 1, 1),
    )


def by_key(name: str = "sample_law.txt") -> dict[str, Article]:
    return {article.madde_no: article for article in parse_fixture(name)}


def test_returns_articles_in_order_when_kinds_share_numbers() -> None:
    keys = [article.madde_no for article in parse_fixture("sample_law.txt")]
    assert keys == ["1", "2", "3", "4", "5/A", "Ek 1", "Geçici 1", "6"]


def test_keeps_metadata_when_article_is_parsed() -> None:
    article = by_key()["1"]
    assert article.kanun_no == 9999
    assert article.kanun_adi == "Örnek Kütüphane Kanunu"
    assert article.resmi_gazete_tarihi == date(2000, 1, 1)
    assert article.paragraphs == ("Bu uydurma metin mor kitapların raf düzenini anlatır.",)


def test_joins_items_to_their_paragraph_when_article_has_items() -> None:
    assert by_key()["2"].paragraphs == (
        "(Değişik: 1/1/2000-1/1 md.) Raf görevlisi her salı mor kitapları sayar.7",
        "Sayım sonucunda;\na) Eksik kitaplar deftere yazılır,\nb) Fazla kitaplar sepete konur.",
        "(Ek fıkra: 2/2/2001-2/2 md.) Defter mavi kalemle tutulur.",
    )


def test_keeps_number_prefix_on_each_entry_when_paragraphs_are_numbered() -> None:
    paragraphs = by_key()["3"].paragraphs
    assert [text.split()[0] for text in paragraphs] == ["(1)", "(2)", "(3)"]
    assert paragraphs[1] == "(2) (Mülga: 3/3/2002-3/3 md.)"


def test_keeps_repeal_marker_when_label_has_no_dash() -> None:
    assert by_key()["4"].paragraphs == ("(Mülga: 1/1/2000-1/1 md.)",)


def test_reads_body_from_next_line_when_label_line_has_only_marker() -> None:
    assert by_key()["Ek 1"].paragraphs == (
        "(Ek: 4/4/2003-4/4 md.)",
        "Kedilere ayrı bir minder verilir.",
    )


def test_excludes_next_heading_when_article_ends() -> None:
    assert by_key()["1"].paragraphs[-1].endswith("anlatır.")
    assert by_key()["3"].paragraphs[-1] == "(3) Fincanlar yeşil dolapta durur."


def test_keeps_heading_when_it_precedes_the_article_label() -> None:
    articles = by_key()
    assert articles["2"].baslik == "Raf görevlisi"
    assert articles["3"].baslik == "Çay saati"
    assert articles["5/A"].baslik == "Bahçe kapısı"
    assert articles["6"].baslik == "Yürürlük"


def test_keeps_heading_when_article_opens_a_section() -> None:
    articles = by_key()
    assert articles["1"].baslik == "Amaç"
    assert articles["4"].baslik == "Kaldırılan hüküm"


def test_has_no_heading_when_label_follows_body_directly() -> None:
    assert by_key()["Geçici 1"].baslik is None


def test_has_no_heading_when_line_before_first_article_is_preamble() -> None:
    text = "ÖRNEK KANUN\nMADDE 1- (1) Mor kitap."
    (article,) = parse_articles(
        text,
        kanun_no=9999,
        kanun_adi="Örnek Kütüphane Kanunu",
        resmi_gazete_tarihi=date(2000, 1, 1),
    )
    assert article.baslik is None


def parse_headed(heading: str) -> Article:
    text = f"BİRİNCİ BÖLÜM\nGenel\n{heading}\nMADDE 1- (1) Mor kitap."
    (article,) = parse_articles(
        text,
        kanun_no=9999,
        kanun_adi="Örnek Kütüphane Kanunu",
        resmi_gazete_tarihi=date(2000, 1, 1),
    )
    return article


@pytest.mark.parametrize(
    ("printed", "kept"),
    [
        ("Kabahatler1", "Kabahatler"),
        (
            "Engelli ve eski hükümlü çalıştırma zorunluluğu910",
            "Engelli ve eski hükümlü çalıştırma zorunluluğu",
        ),
        ("Yaptırım hükümleri252627", "Yaptırım hükümleri"),
        ("Raf düzeni", "Raf düzeni"),
        ("12", None),
    ],
)
def test_drops_footnote_digits_from_heading(printed: str, kept: str | None) -> None:
    assert parse_headed(printed).baslik == kept


def test_drops_footnote_digits_when_heading_ends_the_previous_article() -> None:
    text = "MADDE 1- (1) Mor kitap.\nKabahatler1\nMADDE 2- (1) Yeşil raf."
    articles = parse_articles(
        text,
        kanun_no=9999,
        kanun_adi="Örnek Kütüphane Kanunu",
        resmi_gazete_tarihi=date(2000, 1, 1),
    )
    assert [article.baslik for article in articles] == [None, "Kabahatler"]


def test_does_not_change_text_when_heading_is_kept() -> None:
    articles = by_key()
    assert articles["2"].paragraphs[0].startswith("(Değişik: 1/1/2000-1/1 md.) Raf görevlisi")
    assert "Raf görevlisi" not in "\n".join(articles["1"].paragraphs)
    assert "Çay saati" not in "\n".join(articles["2"].paragraphs)


def test_tracks_section_when_part_and_chapter_headings_appear() -> None:
    articles = by_key()
    first = "BİRİNCİ KISIM Uydurma Hükümler / BİRİNCİ BÖLÜM Başlangıç"
    assert articles["1"].bolum == first
    assert articles["4"].bolum == "BİRİNCİ KISIM Uydurma Hükümler / İKİNCİ BÖLÜM Bahçe"


def test_inherits_last_section_when_article_is_additional_or_provisional() -> None:
    articles = by_key()
    last = "BİRİNCİ KISIM Uydurma Hükümler / İKİNCİ BÖLÜM Bahçe"
    assert articles["Ek 1"].bolum == last
    assert articles["Geçici 1"].bolum == last


def test_stops_at_amendment_table_when_table_cells_look_like_articles() -> None:
    articles = by_key()
    assert articles["6"].paragraphs == ("Bu uydurma metin hiçbir zaman yürürlüğe girmez.",)
    assert articles["Geçici 1"].paragraphs == ("(1) Eski minderler bir ay daha kullanılır.",)


def test_stops_at_schedule_when_roman_numbered_cetvel_follows() -> None:
    (article,) = parse_fixture("schedule_trailer.txt")
    assert article.paragraphs[0] == "(1) Tek uydurma hüküm."
    assert len(article.paragraphs) == 2


def test_keeps_line_when_schedule_reference_is_lowercase() -> None:
    (article,) = parse_fixture("schedule_trailer.txt")
    assert article.paragraphs[1] == "(I) sayılı cetvelde yazılı uydurma görevliler çay içer."


def parse_single(section: str, heading: str, second_paragraph: str) -> Article:
    text = "\n".join(
        [section, "Uydurma Bölüm Adı", heading, "MADDE 1- (1) Mor kitap.", second_paragraph]
    )
    (article,) = parse_articles(
        text,
        kanun_no=9999,
        kanun_adi="Örnek Kütüphane Kanunu",
        resmi_gazete_tarihi=date(2000, 1, 1),
    )
    return article


def test_keeps_same_hash_when_only_heading_and_section_differ() -> None:
    first = parse_single("BİRİNCİ BÖLÜM", "Raf düzeni", "(2) Yeşil raf.")
    second = parse_single("İKİNCİ BÖLÜM", "Bambaşka başlık", "(2) Yeşil raf.")
    assert first.bolum != second.bolum
    assert first.paragraphs == second.paragraphs
    assert first.metin_hash == second.metin_hash


def test_changes_hash_when_body_differs() -> None:
    first = parse_single("BİRİNCİ BÖLÜM", "Raf düzeni", "(2) Yeşil raf.")
    second = parse_single("BİRİNCİ BÖLÜM", "Raf düzeni", "(2) Sarı raf.")
    assert first.metin_hash != second.metin_hash


def test_returns_pinned_digest_when_body_is_known() -> None:
    article = parse_single("BİRİNCİ BÖLÜM", "Raf düzeni", "(2) Yeşil raf.")
    assert article.metin_hash == "4f6f1c1ee495ffbc04ab65bd6ba5590af60bb3718819ae29549481e651f78c94"


def test_keeps_note_as_single_paragraph_when_notes_are_consecutive() -> None:
    text = "\n".join(
        [
            "Madde 1 - (Uydurma raf kuralı ile ilgili olup yerine işlenmiştir.)",
            "Madde 2 - (Uydurma bahçe kuralı ile ilgili olup yerine işlenmiştir.)",
        ]
    )
    articles = parse_articles(
        text,
        kanun_no=9999,
        kanun_adi="Örnek Kütüphane Kanunu",
        resmi_gazete_tarihi=date(2000, 1, 1),
    )
    assert [(article.madde_no, article.paragraphs) for article in articles] == [
        ("1", ("(Uydurma raf kuralı ile ilgili olup yerine işlenmiştir.)",)),
        ("2", ("(Uydurma bahçe kuralı ile ilgili olup yerine işlenmiştir.)",)),
    ]


def test_keeps_last_body_line_when_it_ends_with_closing_parenthesis() -> None:
    text = "\n".join(
        [
            "Madde 1 - Raf sırası şöyledir:",
            "(2) (Mülga: 1/1/2000-9999/1 md.)",
            "Madde 2 - Mor kitap sayılır.",
        ]
    )
    articles = parse_articles(
        text,
        kanun_no=9999,
        kanun_adi="Örnek Kütüphane Kanunu",
        resmi_gazete_tarihi=date(2000, 1, 1),
    )
    assert articles[0].paragraphs == (
        "Raf sırası şöyledir:",
        "(2) (Mülga: 1/1/2000-9999/1 md.)",
    )


def test_raises_parse_error_when_article_key_repeats() -> None:
    with pytest.raises(ParseError, match="Ek 1"):
        parse_fixture("duplicate_key.txt")


def test_raises_parse_error_when_no_article_exists() -> None:
    with pytest.raises(ParseError):
        parse_articles(
            "Yalnızca uydurma bir başlık",
            kanun_no=9999,
            kanun_adi="Örnek Kütüphane Kanunu",
            resmi_gazete_tarihi=date(2000, 1, 1),
        )
