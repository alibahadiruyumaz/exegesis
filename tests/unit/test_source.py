import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from exegesis.ingestion.normalize import normalize_text, text_hash
from exegesis.ingestion.source import (
    SourceError,
    load_manifest,
    read_law_text,
    read_verified_text,
)

LAW_TEXT = "MADDE 1- Mor kitaplar rafta durur.\r\n"


def manifest_entry(**overrides: Any) -> dict[str, Any]:
    entry: dict[str, Any] = {
        "kanun_no": 9999,
        "kanun_adi": "Örnek Kütüphane Kanunu",
        "resmi_gazete_tarihi": "2000-01-01",
        "indirme_tarihi": "2026-12-03",
        "text_sha256": text_hash(normalize_text(LAW_TEXT)),
    }
    entry.update(overrides)
    return entry


def write_manifest(tmp_path: Path, *entries: dict[str, Any]) -> Path:
    path = tmp_path / "sources.json"
    path.write_text(json.dumps({"sources": list(entries)}), encoding="utf-8")
    return path


def test_drops_byte_order_mark_when_file_is_read(tmp_path: Path) -> None:
    path = tmp_path / "law.txt"
    path.write_bytes(b"\xef\xbb\xbfMADDE 1- mor\r\n")
    assert read_law_text(path) == "MADDE 1- mor\n"


def test_sets_kaynak_tarihi_from_download_date_when_manifest_is_read(tmp_path: Path) -> None:
    [source] = load_manifest(write_manifest(tmp_path, manifest_entry()))
    assert source.kaynak_tarihi == date(2026, 12, 3)
    assert source.resmi_gazete_tarihi == date(2000, 1, 1)
    assert source.kanun_no == 9999
    assert source.kanun_adi == "Örnek Kütüphane Kanunu"


def test_raises_when_manifest_field_missing(tmp_path: Path) -> None:
    entry = manifest_entry()
    del entry["indirme_tarihi"]
    with pytest.raises(SourceError, match="missing field 'indirme_tarihi'"):
        load_manifest(write_manifest(tmp_path, entry))


def test_raises_when_manifest_date_is_not_iso(tmp_path: Path) -> None:
    entry = manifest_entry(indirme_tarihi="03.12.2026")
    with pytest.raises(SourceError, match="indirme_tarihi: not an ISO date"):
        load_manifest(write_manifest(tmp_path, entry))


def test_raises_when_kanun_no_repeats_in_manifest(tmp_path: Path) -> None:
    with pytest.raises(SourceError, match="kanun_no occurs twice"):
        load_manifest(write_manifest(tmp_path, manifest_entry(), manifest_entry()))


def test_raises_when_manifest_is_not_valid_json(tmp_path: Path) -> None:
    path = tmp_path / "sources.json"
    path.write_text('{"sources": [', encoding="utf-8")
    with pytest.raises(SourceError, match="not valid JSON") as excinfo:
        load_manifest(path)
    assert isinstance(excinfo.value.__cause__, json.JSONDecodeError)


def test_raises_when_manifest_has_no_sources_list(tmp_path: Path) -> None:
    path = tmp_path / "sources.json"
    path.write_text('{"kaynaklar": []}', encoding="utf-8")
    with pytest.raises(SourceError, match="expected an object with a 'sources' list"):
        load_manifest(path)


def test_raises_when_manifest_top_level_is_not_an_object(tmp_path: Path) -> None:
    path = tmp_path / "sources.json"
    path.write_text("[]", encoding="utf-8")
    with pytest.raises(SourceError, match="expected an object with a 'sources' list"):
        load_manifest(path)


def test_raises_when_manifest_entry_is_not_an_object(tmp_path: Path) -> None:
    path = tmp_path / "sources.json"
    path.write_text('{"sources": [4857]}', encoding="utf-8")
    with pytest.raises(SourceError, match=r"sources\[0\]: expected an object"):
        load_manifest(path)


def test_raises_when_kanun_no_is_a_boolean(tmp_path: Path) -> None:
    with pytest.raises(SourceError, match="kanun_no: expected an integer"):
        load_manifest(write_manifest(tmp_path, manifest_entry(kanun_no=True)))


def test_raises_when_text_sha256_is_not_64_lowercase_hex(tmp_path: Path) -> None:
    entry = manifest_entry(text_sha256="ABC123")
    with pytest.raises(SourceError, match="text_sha256: expected 64 lowercase hex digits"):
        load_manifest(write_manifest(tmp_path, entry))


def test_raises_when_manifest_field_has_wrong_type(tmp_path: Path) -> None:
    with pytest.raises(SourceError, match="kanun_adi: expected str"):
        load_manifest(write_manifest(tmp_path, manifest_entry(kanun_adi=4857)))


def test_raises_with_cause_when_manifest_file_is_missing(tmp_path: Path) -> None:
    with pytest.raises(SourceError, match="cannot read file") as excinfo:
        load_manifest(tmp_path / "missing.json")
    assert isinstance(excinfo.value.__cause__, FileNotFoundError)


def test_raises_with_cause_when_manifest_is_not_utf8(tmp_path: Path) -> None:
    path = tmp_path / "sources.json"
    path.write_bytes(b'{"sources": [], "not": "\xff"}')
    with pytest.raises(SourceError, match="not valid utf-8") as excinfo:
        load_manifest(path)
    assert isinstance(excinfo.value.__cause__, UnicodeDecodeError)


def test_raises_with_cause_when_law_text_file_is_missing(tmp_path: Path) -> None:
    [source] = load_manifest(write_manifest(tmp_path, manifest_entry()))
    with pytest.raises(SourceError, match=r"9999\.txt: cannot read file") as excinfo:
        read_verified_text(source, tmp_path)
    assert isinstance(excinfo.value.__cause__, FileNotFoundError)


def test_raises_with_cause_when_law_text_is_not_utf8(tmp_path: Path) -> None:
    # "İş" encoded as Windows-1254: not valid UTF-8.
    (tmp_path / "9999.txt").write_bytes("MADDE 1- İş\n".encode("cp1254"))
    [source] = load_manifest(write_manifest(tmp_path, manifest_entry()))
    with pytest.raises(SourceError, match="not valid utf-8-sig") as excinfo:
        read_verified_text(source, tmp_path)
    assert isinstance(excinfo.value.__cause__, UnicodeDecodeError)


def test_returns_text_when_hash_matches_manifest(tmp_path: Path) -> None:
    (tmp_path / "9999.txt").write_bytes(LAW_TEXT.encode("utf-8"))
    [source] = load_manifest(write_manifest(tmp_path, manifest_entry()))
    assert read_verified_text(source, tmp_path) == "MADDE 1- Mor kitaplar rafta durur.\n"


def test_raises_when_text_hash_differs_from_manifest(tmp_path: Path) -> None:
    (tmp_path / "9999.txt").write_bytes(b"MADDE 1- Mavi kitaplar rafta durur.\n")
    [source] = load_manifest(write_manifest(tmp_path, manifest_entry()))
    with pytest.raises(SourceError, match="does not match manifest"):
        read_verified_text(source, tmp_path)
