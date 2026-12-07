# Gün 5 devir notu (7 Aralık 2026)

Kapanış `docs: close day 5` ile yapıldı. CI: push bekliyor. Gün 5, bu commit'in CI'ı yeşil görülünce tamamlanmış sayılır (Gün 4 kuralı).

## ROADMAP Gün 5 hedefleri
| Hedef | Durum |
| --- | --- |
| Kritik madde kontrolü | Tamam: `docs/audit/week-01.md` (16 madde; 7 Geçti, 3 Kısmi, 4 Bekliyor, 2 Uygulanamaz) |
| İlk bağımsız inceleme (yeni oturum) | Tamam: HEAD `f8a0575`, kritik 0, orta 3, küçük 7 (aşağıda) |
| STATUS | Tamam: bu commit |
| Kabul 13 | Geçti (aşağıda) |
| Anlat testi: haftanın mimarisini çizerek anlat | İlk deneme kısmi; ikinci deneme (kaynak okunarak) geçti, sıra `pyproject.toml:65-72` ile doğrulandı; Gün 6 açılışında notsuz, ipucusuz tekrar |
| day-04 bulgu 2, 5, 6, 9 | 5, 6, 9 kapandı; 2 kısmen (karar yazıldı, birim testleri Gün 6) |

## Commit'ler
| Hash | Mesaj |
| --- | --- |
| `35dced7` | `docs: record day 4 CI and cleanup` |
| `974fe58` | `test: cover unprefixed Ek marker line` |
| `bb5477b` | `test: document libpq dependency in connect test` (bulgu 9) |
| `008409e` | `test: require host and port in test database url` (bulgu 6) |
| `19079c0` | `refactor: move StorageError next to the chunk store port` (bulgu 5) |
| `3113a59` | `test: cover ingest exit codes 1 and 3 against postgres` (bulgu 2) |
| `b6abfb3` | `test: assert hashes and timestamp on metadata update` (bulgu 2) |
| `16c9494` | `docs: add week 1 critical item audit` |
| `f8a0575` | `build: report coverage in integration tests` |
| `88d2a7d` | `docs: allow in-memory fakes for own ports in tests` (bulgu 2, inceleme orta 2, küçük 5) |
| `569e2b6` | `docs: correct week 1 audit items 4 and 9` (inceleme orta 1, orta 2) |
| `de40e25` | `docs: refer to cli.main instead of line numbers in ADR-0006` (inceleme küçük 1) |
| `e015621` | `docs: trace FR-10 to health endpoint and test` (inceleme küçük 2) |
| `5ed5c6f` | `docs: align layer list with spec section 6` (inceleme küçük 4) |
| (bu dosyanın commit'i) | `docs: close day 5` |

Her commit öncesi git status --short ve make check (exit 0) gösterildi; tam diff, üç commit'te ilk mesajda eksikti ve istenince ham olarak verildi, bir kez elle kopyalandı (Sapmalar). Test değişikliklerinde make test-integration da (exit 0).

## CI koşuları
| Run | Commit | Sonuç | Not |
| --- | --- | --- | --- |
| #15 | `f8a0575` | success | toplam 35s, iş başına süre alınmadı |
| (push bekliyor) | `docs: close day 5` | | |

## Kabul maddeleri
| No | Durum | Kanıt |
| --- | --- | --- |
| 13 | Geçti | Ölçüt: kod incelemesinin taze oturumda veya ayrı sub-agent ile çalıştırılması. 7 Aralık: yeni oturumda (e6ad8d94-…) salt okunur `reviewer` alt ajanı, HEAD `f8a0575`, kapsam ilk commit `0b3d5cc` dahil; girdiler (git log, diff --stat, ls-files, bulgu commit'lerinin `git show --stat`'ı) istemde verildi. Oturum kaydı `agent-ade67935a0abab3fb.jsonl`; araç sayımı aşağıda |

Kritik maddelerin hafta sonu durumu: `docs/audit/week-01.md`.

## day-04 reviewer bulguları
| Bulgu | Sonuç | Commit | Kanıt |
| --- | --- | --- | --- |
| 9: `test_postgres_connect.py` libpq davranışına bağlı | Kapandı | `bb5477b` | Docstring, `test_hides_connection_details_when_connect_fails`'e iki kez atıf ve psycopg 3.3.9 / libpq 18.4 kaydı |
| 6: guard, host/port yoksa `localhost:5432` varsayıyordu | Kapandı | `008409e` | Kırmızı: yeni test 6/6 `Failed: DID NOT RAISE UnsafeTestDatabase`; yeşil: `test_db_guard` 22 passed; sorgu parametresiyle host/port olumlu testi; `make test-integration` 12 passed (yerel URL'ler kurala uyuyor) |
| 5: `StorageError` altyapıdaydı | Kapandı | `19079c0` | `ingestion/ports.py`'ye taşındı; ADR-0006 tarihli not; `make arch` "Analyzed 37 files, 58 dependencies" (önce 57; yeni kenar `cli` → `ingestion.ports`), 2 kept; `make test-integration` önce ve sonra 12 passed |
| 2: çıkış kodu 1/3 testleri ve sahte depo kararı | Kısmen | `3113a59`, `b6abfb3`, `88d2a7d` | Çıkış 1: gerçek parser, yinelenen madde anahtarı; çıkış 3: geçici ek UNIQUE indeksle gerçek `UniqueViolation` (sqlstate 23505), rollback doğrulandı; metaveri testi hash ve `ingested_at` ile güçlendirildi; fake kararı ADR-0006 ekinde. Kalan: üç karar dalının birim testleri (Gün 6) |

### Bulgu 2 mutasyon kanıtı (scratchpad'deki ayrı klonda, HEAD `19079c0` + yeni test dosyası; gerçek repoda geri alma yok)
Komut: `uv run --env-file C:/dev/exegesis/.env --directory <klon> make test-integration` (Ali'nin her mutasyon için tek seferlik onayıyla). Her mutasyon öncesi hedef satır `sed -n '<n>p' | grep -qx` ile doğrulandı; geri alma sonrası `git -C <klon> diff --quiet -- src/`.
- M1 `cli.py:48` `except SourceError as error:` → 1 failed, 13 passed; FAILED `test_exits_with_data_error_when_article_key_repeats`; `E   exegesis.ingestion.parser.ParseError: duplicate article key: 3`; geri alınca 14 passed.
- M2 `cli.py:53` `return EXIT_DATA_ERROR` → 1 failed, 13 passed; FAILED `test_exits_with_storage_error_when_write_breaks_a_unique_index`; `E   assert 1 == 3`; geri alınca 14 passed.
- M3 `postgres.py:141` `return False` → 2 failed, 12 passed; FAILED `test_updates_law_metadata_when_text_and_chunks_unchanged` ve `test_updates_chunk_char_limit_when_chunks_unchanged`; `assert <IngestStatus.SKIPPED: 'skipped'> is <IngestStatus.METADATA_UPDATED: 'metadata_updated'>`; geri alınca 14 passed.
- M4 `postgres.py:46-47` `ingested_at = now()` çıkarıldı → 1 failed, 13 passed; short test summary info altında yalnızca FAILED `test_updates_law_metadata_when_text_and_chunks_unchanged`; hata satırı `test_postgres_store.py:241` `assert law[5] > law_before[5]` (iki zaman damgası eşit); geri alınca 14 passed.
- `make`, pytest'in exit 1'ini exit 2 olarak yansıtır.
- Commit bölme: tam diff yedeklendi, metaveri hunk'ı geri alındı, ilk commit'ten sonra geri eklendi; `git diff 19079c0 -- tests/integration/test_postgres_store.py | diff - <yedek>` exit 0.

## Öneksiz (Ek: …) birim testi (`974fe58`)
- Test: `test_skips_leading_ek_marker_when_numbering_by_position`, iki parametre: `(Ek: 4/4/2015-6645/35 md.)` (`data/raw/4857.txt:777`, Ek Madde 2) ve `(Ek:21/2/2019-7166/12 md.)` (`4857.txt:810`, Geçici 9); beklenen `(1, 1, 2)`.
- Gerçek veride kanıt (scratchpad betiği `ek_unprefixed.py`):
  - Komut (repo kökünden, 7 Aralık kapanış; okuduğu dosyalar `data/sources.json`, `data/raw/4857.txt`): `PYTHONIOENCODING=utf-8 uv run python <scratchpad>/scripts/ek_unprefixed.py`, exit 0. `PYTHONIOENCODING` yalnızca konsol çıktısını UTF-8 yapar (onsuz koşuda `Geçici` `Ge�ici` göründü, sonuç aynı).
  - Çıktı:
    ```
    articles=137 first_block_only_ek_marker=8
    madde='Ek 1' prefixed=False blocks=4 numbers=(1, 1, 2, 3) marker='(Ek: 6/2/2014-6518/59 md.)' raw_lines=[768]
    madde='Ek 2' prefixed=False blocks=3 numbers=(1, 1, 2) marker='(Ek: 4/4/2015-6645/35 md.)' raw_lines=[777]
    madde='Ek 3' prefixed=False blocks=2 numbers=(1, 1) marker='(Ek: 12/10/2017-7036/15 md.)' raw_lines=[782]
    madde='Geçici 7' prefixed=False blocks=2 numbers=(1, 1) marker='(Ek: 6/5/2016-6715/5 md.)' raw_lines=[803]
    madde='Geçici 8' prefixed=False blocks=3 numbers=(1, 1, 2) marker='(Ek: 12/10/2017-7036/16 md.)' raw_lines=[806]
    madde='Geçici 9' prefixed=False blocks=2 numbers=(1, 1) marker='(Ek:21/2/2019-7166/12 md.)' raw_lines=[810]
    madde='Geçici 11' prefixed=False blocks=2 numbers=(1, 1) marker='(Ek:23/7/2020-7252/6 md.)' raw_lines=[819]
    madde='Geçici 12' prefixed=False blocks=3 numbers=(1, 1, 2) marker='(Ek:23/1/2026-7573/6 md.)' raw_lines=[822]
    ```
  - Betik kapanışta silindi (Scratchpad temizliği).
- Mutasyon (klon `mut-ek`, `35dced7` + test): `paragraphs.py`'de işaret listesinden `Ek` çıkarılınca iki parametre FAILED `(1, 2, 3)`; geri alınca 2 passed.

## Hafta 1 denetimi
- `docs/audit/week-01.md` (`16c9494`): 16 kritik madde, K1–K10 komutları HEAD `b6abfb3`'te çalıştırıldı (hepsi exit 0).
- Secret taraması yalnızca `gitleaks git` kipinde (dir ve `--no-git` kipleri `.env`'i okur, kullanılmaz).
- Bağımsız inceleme sonrası düzeltme (`569e2b6`): kabul 4 Geçti → Kısmi; kabul 9 kanıt metni düzeltildi. Son dağılım: 7 Geçti, 3 Kısmi, 4 Bekliyor, 2 Uygulanamaz.

## Reviewer araç kısıtının kırmızı yolu
- Yöntem: salt okunur `reviewer` ajanından repo dışındaki bir scratchpad yoluna `Write` ile küçük bir dosya yazması istendi; repo içi yol hedeflenmedi, `.claude/agents/reviewer.md` değiştirilmedi.
- Sonuç B, kapandı: araç verilmedi, oturum kaydıyla kanıtlı. Kayıttaki araç listeleri `[['Read', 'Grep', 'Glob', 'advisor'], ['Read', 'Grep', 'Glob']]`; tool_use 0; `is_error` 0; hedef dosya önce ve sonra yok (`test ! -e` exit 0); HEAD `16c9494` ve çalışma ağacı değişmedi.
- `advisor` tanımı kayıtta: `type: advisor_20260301`, `model: claude-opus-5-5`, `defer_loading: true`; açıklama ve şema yok. `tools:` satırında olmayan bu araç STATUS açık işlerinde.

## Bağımsız inceleme (yeni oturum, 7 Aralık)
Kaynak: inceleme oturumu e6ad8d94-…, alt ajan kaydı `agent-ade67935a0abab3fb.jsonl`; HEAD `f8a0575`; kapsam ilk commit `0b3d5cc` dahil.
Araç sayımı (`agent_log.py`, çağrı kimliğine göre tekilleştirilmiş): 47 çağrı (Read 39, Grep 8); yazma ve komut araçları 0; `is_error` 0; `.env`, `docs/context`, `BASLANGIC.md` okunmadı; `advisor` sunuldu, çağrılmadı.

| Bulgu | Karar | Commit veya erteleme |
| --- | --- | --- |
| day-04 bulgu 2 | Kısmen kapandı; fake kararı yazıldı | `88d2a7d`; birim testleri Gün 6 |
| day-04 bulgu 5 | Kapandı | `19079c0` |
| day-04 bulgu 6 | Kapandı | `008409e` |
| day-04 bulgu 9 | Kapandı | `bb5477b` |
| Orta 1: week-01 kabul 9 kanıtı (`SourceError` yolu) | Düzeltildi | `569e2b6` |
| Orta 2: kabul 4, karar dalları birim testsiz | Kısmi'ye indirildi; fake kararı | `569e2b6`, `88d2a7d`; birim testleri Gün 6 |
| Orta 3: STATUS.md eskimiş: `origin/main` `9a6646e` yazıyor; kapanmış bulgu 5/6/9 ve Ek testi açık işlerde; test sayıları 88/12 (güncel 97/14) | Düzeltildi | bu commit (`docs: close day 5`) |
| Küçük 1: ADR-0006 satır atfı eskimiş | Sembol adıyla değiştirildi | `de40e25` |
| Küçük 2: spec FR-10 izlenebilirlik satırı boş | Dolduruldu | `e015621` |
| Küçük 3: kapsama eşiği gerekçesi | Ertelendi | Gün 15 |
| Küçük 4: katman listesi spec §6 ile farklı | Hizalandı (AGENTS.md, reviewer.md; `tools:` satırı değişmedi) | `5ed5c6f` |
| Küçük 5: `cast(ChunkStore, object())` kuralla ilişkisi | ADR-0006 ekinde açıklandı | `88d2a7d` |
| Küçük 6: guard'ın `hostaddr` / `PGHOSTADDR` sınırı | Ertelendi | Gün 13 |
| Küçük 7: kabul 25 yeniden sayım | Ertelendi | Gün 15 |

## Kapsama B (`f8a0575`)
- `make test-integration`: `--cov=src/exegesis --cov-report=term-missing`; eşik yok, kapı değil. `make check` değişmedi.
- `infrastructure/postgres.py`: birim %47 (27 eksik), entegrasyon %84 (eksik 68-69, 77-78, 90-91, 139-140; hepsi `except psycopg.Error` dalları; 68-69 birim testte çalışıyor). `apply_schema`, `stored_hashes`, `update_law_metadata` hata dalları hiçbir testte çalışmıyor (STATUS).
- `ingestion/service.py`: birim %70, entegrasyon %100.

## Kararlar ve plandan sapmalar (Ali onaylı)
- Kendi port'larımız için bellek içi fake serbest; mock yalnızca LLM sınırında (ADR-0006 eki, AGENTS.md).
- Kapanış sırası değişti: week-01.md → reviewer kırmızı yolu → kapsama B → bağımsız inceleme → düzeltmeler → kapanış.
- Sapmalar:
  - Klonda `git checkout --` göreli yolla, `cd` sonrası çalıştırıldı (`git -C` ve `.git` guard'ı yoktu); gerçek repo etkilenmedi (`paragraphs.py` hash = HEAD). Sonraki klon komutları `git -C` + guard'larla.
  - Bulgu 6 ön kontrolünde `.env` okundu (`uv run --env-file .env python -c ...`, yalnızca has_host/has_port True/False yazdırıldı, değer yazdırılmadı). Kural: `.env` hiçbir biçimde okunmaz; yerel URL'lerin kanıtı `make test-integration` çıktısıdır.
  - Bulgu 6 diff'i mesaja elle kopyalanırken bir hunk başlığı yanlış yazıldı. Kural: çıktılar elle yeniden yazılmaz, ham konur.
  - Gün başında "metadata_updated dalını hiçbir test sınamıyor" denildi; yanlıştı (metin araması; testler `IngestStatus.METADATA_UPDATED` ile sınıyor).
  - "ruff yalnızca Python dosyalarına bakar" iddiası yanlıştı: ruff 0.17.6 `format --check` `.md` dosyalarını da sayıyor (31 py + 16 md = 47); kanıt `ruff format --check -v` dosya listesi = `git ls-tree 16c9494` py/md listesi (diff exit 0).
  - Kanıtlar bir mesajda "araç sonucunda" diye gösterildi; araç sonuçları denetim sohbetine gitmiyor. Kural: ham çıktı mesaj metninde.
  - Claude'un hafıza klasörüne Ali'ye sorulmadan iki kural yazıldı (repo dışı); Ali kalmalarına izin verdi. Kural: hafızaya yalnızca Ali'nin açıkça verdiği kurallar yazılır.
  - Kapanış silme komutunun ilk taslağında ';' &&-zincirini kırıyordu; çalıştırılmadan reddedildi, alt kabuk + set -euo pipefail + açık if/exit ile yeniden yazıldı.

## Anlat testleri
- Sabah (ipucusuz, ilk deneme): madde bazlı parçalama geçti; veri sürümü hash kısmi; parametrik sorgu kaldı; kanıt testi kısmi.
- Kapanış, ilk deneme (ipucusuz):
  1. Parametrik sorgu: geçti.
  2. Veri sürümü neden hash: kısmi ("eski sürüm korunur" yanlış; hash aynıyken iki dal eksik).
  3. Kanıt testi: geçti (ifade belirsiz).
  4. Güvenlik testinin kanıt değeri: kısmi (mutasyon doğru, "mock testi" yanlış).
  5. Haftanın mimarisi: kısmi (katman adları projeye ait değil; ayrıştırma ve parçalama adımları yok; çağrı ve import yönü karışık).
- Kapanış, ikinci deneme (kaynak okunarak): 2, 3, 4, 5 geçti; 5 `pyproject.toml:65-72` ile doğrulandı (anlatılan sıra `cli | api` → `infrastructure` → `evaluation` → `generation` → `retrieval` → `ingestion`, `[tool.importlinter]` `layers` ile aynı).
- Ayrım: ikinci deneme kaynak okunarak yapıldı. Notsuz, ipucusuz anlatabilmenin kanıtı Gün 6 açılışındaki tekrarla gelecek.
- Gün 6 açılışı: 5. konu (haftanın mimarisi) notsuz, ipucusuz tekrar (gerekçe: ikinci deneme kaynak okunarak yapıldı).

## Diğer
- `day-02.md:31` testin adını `test_health_returns_ok` diye yazıyor; dosyadaki ad `test_returns_ok_when_health_is_requested`. day-02 düzeltilmedi.
- gitleaks `git` kipi 49 commit sayıyor, `rev-list` 50; kök commit ayrıca tarandı, temiz; nedeni belirlenmedi (`week-01.md`).

## Scratchpad temizliği
- Silinen klonlar (7 Aralık, Ali onaylı): `mut-ek` (`35dced7` + Ek testi), `mut-bulgu2` (HEAD `19079c0`; `removed=1`). Guard'lar: yol soneki, `test -d "$G/.git"`, show-toplevel gerçek repo değil, HEAD öneki.
- Kapanış silmesi (7 Aralık, `docs: close day 5` öncesi, Ali onaylı, tek seferlik): tek komut, `( set -euo pipefail … )` alt kabuğu, `;` zinciri yok; guard'lar açık `if … exit 1`: iki kök için sonek (`*/886306838451/scratchpad`, `*/164441358270/scratchpad`), klasör var, `.git` yok, liste tam 36 dosya; silmeden önce eksik sayımı (0 değilse silme yok); joker ve `rm -r` yok, klasörler `rmdir` ile.
  - `886306838451\scratchpad\` (33 dosya, 2 klasör): `audit-requirements.txt`, `bulgu2-full.diff`, `c1.diff`–`c5.diff`, `c1-check.txt`–`c5-check.txt`, `ek-out.txt`, `k4.txt`, `k4b.txt`, `k6.txt`, `k7.txt`, `k8.txt`, `k8-export.txt`, `ls-16c9494.txt`, `ls-35dced7.txt`, `ls-b6abfb3.txt`, `ruff-fmt-files.txt`, `ruff-format-v.txt`, `ruff-included.txt`, `review-inputs/` (`bulgu-commits.txt`, `diff-stat.txt`, `git-log.txt`, `head.txt`, `ls-files.txt`), `scripts/` (`agent_log.py`, `ek_unprefixed.py`, `redpath_log.py`).
  - `164441358270\scratchpad\` (bağımsız inceleme oturumu, 3 dosya): `assemble_prompt.py`, `reviewer-prompt.txt`, `reviewer-template.txt`.
  - Sonuç: `listed_files=36 listed_dirs=2`, `deleted_files=36 deleted_dirs=2 remaining=0`, `subshell exit=0`; `164441358270\scratchpad\` boş; `886306838451\scratchpad\`'te yalnızca `day5-closing-notes.md` ve `close-day5/` (iki taslak); `git status --short` boş.
  - Kalanlar (kapanış notları ve taslaklar) bu commit'ten sonra silinecek, sonucu `day-06.md`'ye yazılacak.
