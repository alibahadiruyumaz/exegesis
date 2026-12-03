from exegesis.ingestion.normalize import normalize_text, text_hash


def test_collapses_spaces_and_tabs_when_line_has_runs() -> None:
    assert normalize_text("  mor \t\u00a0 kitap  \nraf ") == "mor kitap\nraf"


def test_keeps_line_breaks_when_input_uses_crlf() -> None:
    assert normalize_text("mor\r\n\r\nraf\r\n") == "mor\n\nraf\n"


def test_composes_characters_when_input_is_decomposed() -> None:
    assert normalize_text("I\u0307s\u0327") == "\u0130\u015f"


def test_preserves_letter_case_when_text_has_dotted_and_dotless_i() -> None:
    assert normalize_text("İ I i ı") == "İ I i ı"


def test_returns_pinned_sha256_when_text_is_hashed() -> None:
    assert text_hash("çay") == "168b80f985a501c0438f1683c311865c67e69da0d2cd6c768d99b307e1f0c462"


def test_removes_artifact_when_conversion_reference_error_is_present() -> None:
    source = "Mor kitap sayılır.Error: Reference source not found\nRaf boş kalır."
    assert normalize_text(source) == "Mor kitap sayılır.\nRaf boş kalır."


def test_keeps_one_space_when_artifact_follows_parenthesis_mid_line() -> None:
    source = "Raf (mor olan)Error: Reference source not found sayımda kullanılır."
    assert normalize_text(source) == "Raf (mor olan) sayımda kullanılır."
