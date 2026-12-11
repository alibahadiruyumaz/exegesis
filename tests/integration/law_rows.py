"""A ``laws`` row for tests of the tables that refer to it (fixed chunks and search).

Not a test module: pytest collects nothing from it.
"""

from datetime import date

import psycopg
from fixed_store_contract import HASH

_INSERT_LAW = """
INSERT INTO laws (kanun_no, kanun_adi, resmi_gazete_tarihi, kaynak_tarihi,
                  text_sha256, chunk_set_hash, chunk_char_limit)
VALUES (%s, %s, %s, %s, %s, %s, %s)
"""


def add_law(conn: psycopg.Connection[tuple[object, ...]], kanun_no: int) -> None:
    conn.execute(
        _INSERT_LAW,
        (kanun_no, "Örnek Kütüphane Kanunu", date(2000, 1, 1), date(2026, 12, 2), HASH, HASH, 1500),
    )
