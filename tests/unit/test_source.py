from pathlib import Path

from exegesis.ingestion.source import read_law_text


def test_drops_byte_order_mark_when_file_is_read(tmp_path: Path) -> None:
    path = tmp_path / "law.txt"
    path.write_bytes(b"\xef\xbb\xbfMADDE 1- mor\r\n")
    assert read_law_text(path) == "MADDE 1- mor\n"
