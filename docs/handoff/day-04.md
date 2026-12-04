# Gün 4 devir notu (4 Aralık 2026), AÇIK

Gün kapanmadı. Bu not ara kayıttır; kapanış `docs: close day 4` ile yapılacak.

## ROADMAP Gün 4 hedefleri
| Hedef | Durum |
| --- | --- |
| PostgreSQL + pgvector şeması | Tamam: `src/exegesis/infrastructure/schema.sql` (`laws`, `chunks`, `UNIQUE NULLS NOT DISTINCT (kanun_no, madde_no, fikra_no)`, `vector(1024)` NULL) |
| Parçalayıcı | Tamam: `ingestion/paragraphs.py`, `ingestion/chunker.py` (eşik 1500, `chunk_set_hash`) |
| `exegesis ingest` CLI | Tamam: `src/exegesis/cli.py`; gerçek veriyle iki koşu |
| Katmanlı yapı | Kısmi: port/adaptör ve composition root var; import-linter sözleşmeleri yok (kabul 42 açık) |
| FR-1 | Kısmi: embedding yok (NULL, Gün 7) |

## Commit'ler
| Hash | Mesaj |
| --- | --- |
| `383c5fb` | `test: move health test to unit tests` |
| `ce399a5` | `build: enable complexity and sql-expression lint rules` |
| `a3f155a` | `feat: derive paragraph numbers from (n) prefix` |
| `8d1acca` | `docs: define kaynak_tarihi in spec` |
| `ed2bacd` | `feat: load source manifest and verify text hash` |
| `991724f` | `feat: add article chunker with chunk set hash` |
| `1b1e46f` | `build: add psycopg and import-linter` |
| `5917606` | `chore: add compose database service` |
| `cab3aec` | `fix: ignore nested virtualenvs in docker build context` (plana ek) |
| `3de7375` | `feat: add postgres schema and chunk store behind a port` |
| `248a542` | `feat: add exegesis ingest command` |
| `127ad87` | `test: add postgres integration tests with an isolated test database` |
| (bu dosyanın commit'i) | `docs: record day 4 progress` |

CI: push bekliyor. `origin/main` `e765ecd`'de (son CI run #7, `e765ecd` için, success; run #6 `3156670` içindi, `3156670` `e765ecd`'nin atası). Bu commit'lerin hiçbiri push edilmedi.

## Kalan commit'ler (sırayla)
1. `build: enforce layer contracts with import-linter` (kabul 42, 43)
2. `ci: run integration tests against pgvector service`
3. `docs: add ADR-0006 on layers and chunk store port`: spec §6, §12, §13; ADR-0001 daraltma notu; `exegesis ingest` çıkış kodları AGENTS.md veya spec.md'ye
4. `docs: close day 4`

## Kabul maddeleri
| No | Durum | Kanıt |
| --- | --- | --- |
| 18 | Geçti | Ölçüt: linter veya karmaşıklık analiz komutunun temiz çıkması. `pyproject.toml` ruff `select` içinde `C90`, `max-complexity = 10`; `make lint`: "All checks passed!" |
| 22 | Geçti | Ölçüt 1, türler ayrı klasör veya etiketle sayılır: klasör `tests/unit/` ve `tests/integration/`, etiket `integration` (`--strict-markers`). Ölçüt 2, `pytest --collect-only -q` ile sayım: `-m "not integration"` 88/100, `-m integration` 12/100. Ölçüt 3, birim > entegrasyon > E2E: 88 > 12 > 0 (E2E testi yok). `tests/test_health.py` → `tests/unit/` (`383c5fb`) |
| 33 | Geçti | Ölçüt: kod analizinde ham SQL sorgularının parametreli yazıldığının doğrulanması. `git grep -n "execute" -- src` 6 çağrı, hepsi `infrastructure/postgres.py`'de: satır 93, 109, 121, 122, 142 sabit SQL + ayrı değer demeti (`%s`); satır 80 `conn.execute(schema)` paketteki `schema.sql` DDL'i, değer veya kullanıcı girdisi yok. ruff `S608` açık ve temiz. `test_stores_sql_metacharacters_verbatim_when_text_contains_quote_and_semicolon` gerçek PostgreSQL'de yeşil (`'mor'); DROP TABLE chunks; --` aynen saklandı, tablo duruyor). semgrep (`src`) 0 bulgu |
| 43 | Kısmi | `ChunkStore` Protocol `ingestion/ports.py`'de, uygulaması `infrastructure/postgres.py`'de; `git grep -n --untracked "psycopg" -- src` yalnızca `infrastructure/postgres.py`. Sözleşmeyle (import-linter) kapanacak |
| 42 | Açık | import-linter sözleşmeleri henüz yok |

## Kanıt sayıları
- Manifest hash'leri normalize metinle eşleşti (3/3; Notepad'de açılan 6502 sonrası yeniden doğrulandı).
- Ayrıştırma: 268 madde (4857: 137, 6502: 95, 6698: 36), `fikra_no` hatası yok.
- Parçalayıcı: 4857 291 parça (25 madde bölündü), 6502 249 (25), 6698 84 (10); toplam 624; tekil anahtar = parça sayısı; kayıp/yineleme 0; 1500'ü aşan 10 parça. 6502 md. 77: 24 blok → fıkra 1..20.
- Gerçek ingest, 1. koşu: `law=4857 articles=137 chunks=291 status=written`, `law=6502 articles=95 chunks=249 status=written`, `law=6698 articles=36 chunks=84 status=written`, `total laws=3 articles=268 chunks=624`, exit 0. Sayım sorgusu 137/95/36 madde, parcalar = tekil (291/249/84). Boş metin sorgusu (`btrim(metin) = ''`) 0 satır.
- 2. koşu: üç kanun `status=skipped`, exit 0. Anlık görüntü A = B (`id` 1–291, 292–540, 541–624; `ingested_at`, `chunk_char_limit` 1500, `chunk_set_hash` 92bda789…, 7e69e974…, ecf32819…), `diff` exit 0. INFO seviyesi açık olduğu için parser'ın `parsed N articles of law K` satırları da çıktıda görünüyor.
- `make check` (DB değişkenleri yokken): 88 passed, 12 deselected, kapsama %89,20, exit 0.
- `make test-integration`: değişkensiz 12 ERROR (`EXEGESIS_TEST_DATABASE_URL is not set`), exit 2; `.env` ile 12 passed, exit 0.
- Sızıntı kanıtı (`.env` yok, sahte parola, `_test` adlı iki URL: biri biçimi bozuk, biri 127.0.0.1'e yanlış parola): sahte parolanın geçme sayısı 0; beklenen mesaj 12'şer kez (`EXEGESIS_TEST_DATABASE_URL cannot be parsed`; `test database: cannot connect to the database (OperationalError)`).
- Test koşusu `exegesis` veritabanını değiştirmedi: `diff snapshot-a snapshot-c` ve `diff snapshot-a2 snapshot-c` exit 0.
- gitleaks: commit öncesi scratchpad klonunda CI komutuyla taranan commit'ler: `3de7375`'in 6 dosyası (`glk`, 33 commit) ve `127ad87`'nin 7 dosyası (`glk2`, 35 commit), ikisi de "no leaks found". `248a542` commit öncesi klonda taranmadı. Gerçek repoda `gitleaks git -v --redact --no-banner .` (4 Aralık, `127ad87` dahil 35 commit): "no leaks found", exit 0.
- semgrep (CI adımıyla aynı komut, `127ad87`): 151 kural, 18 dosya tarandı, 0 bulgu, exit 0. Varsayılan `.semgrepignore` 16 dosyayı atladı: `tests/` altındaki bütün test ve fixture dosyaları.
- pip-audit (CI adımıyla aynı export, `127ad87`): export 40 paket satırı (`httpx2-jsfetch` emscripten işaretli, taranmaz), "No known vulnerabilities found", exit 0. Önceki koşu (`1b1e46f` öncesi): 39 paket, bulgu yok.
- `.dockerignore` build bağlamı: `cab3aec` sonrası 693 KB; hiçbir derinlikte `.venv`, `.env*`, `__pycache__`, `.coverage` yok; `data/sources.json` var.

## Kararlar ve plandan sapmalar (Ali onaylı)
- Kural 4: baştaki tek işaret satırı (`(Değişik|Ek|Mülga|İptal ...)`) sıraya katılmaz, fıkra 1 ile birleşir; tek öğeli işaret maddesi (ör. mülga) tek parça kalır; ortadaki işaret satırı numarasını tutar; yinelenen önek `ParseError`.
- Planda adı geçmeyen 5 dolaylı paket kabul edildi: `tzdata` 2026.6 (psycopg, yalnızca Windows, çalışma zamanı), `grimp` 3.20, `rich` 15.0.0, `markdown-it-py` 4.3.0, `mdurl` 0.1.2 (import-linter zinciri, yalnızca dev).
- `.dockerignore` (plana ek commit `cab3aec`): build kontrolü geçti ama bağlam 360 MB çıktı; `.venv` yalnızca kökte eşleşiyordu, `tools/security/.venv` (352 MB) bağlama giriyordu. `.git`, `.venv`, `.coverage`, `.claude` → `**/` önekli; `**/.coverage.*` eklendi. `.env.example` davranışı değişmedi.
- `3de7375` sapmaları: (1) meta veri güncellemesi `INSERT ... ON CONFLICT ... WHERE` yerine `UPDATE laws ... WHERE kanun_no = %s AND (...) IS DISTINCT FROM (...)`; `rowcount` 1 → `metadata_updated`, 0 → `skipped`. (2) Port'ta `StoredHashes` ve üç metot (`stored_hashes`, `replace_law`, `update_law_metadata`). (3) Bağlantı autocommit; yazan metotlar kendi `conn.transaction()` bloğunda. (4) `update_law_metadata` `chunk_char_limit`'i de günceller (eşiği `chunk_set_hash`'e katma alternatifi reddedildi). (5) `connect` hatası `StorageError`, `from None`: libpq hata metni parolayı içeriyordu (kırmızı/yeşil testle kanıtlandı). Süreç sapması: dosyalar Ali'ye gösterilmeden yazıldı.
- Boş sonuç: `ingest_law`'a açık koruma eklenmedi (Ali kararı). Boş madde listesine karşı koruma `parser.py:72-73`'te (`ParseError("no article found")`); `tests/unit/test_ingest_service.py` depoya dokunmadan hatayı sabitler. Chunker boş paragraflı maddede boş metinli parça üretebilir (`chunker.py:25-27`).
- `248a542`: `--manifest` (varsayılan `data/sources.json`) ve `--raw-dir` (varsayılan `data/raw`) çalışma dizinine görelidir; komut repo kökünden çalıştırılır. Sürücü hataları `postgres.py` içinde `StorageError`'a çevrilir (sabit metin, sınıf adı, SQLSTATE; `from None`; transaction bloğunun dışında); `cli.py` psycopg import etmez. Çıkış kodları: 0 başarı; 1 manifest, metin veya ayrıştırma hatası; 2 kullanım hatası veya `EXEGESIS_DATABASE_URL` yok/boş; 3 veritabanı hatası.
- `127ad87`: (1) guard hatası oturum fixture'ında `pytest.fail(pytrace=False)`, `except` bloğunun dışında (zincirlenmiş hata basılmaz); (2) `pyproject.toml`'a `pythonpath = ["tests"]`; (3) sunucu tarafı kontrol `SELECT current_database()` `_test` ile bitmeli; (4) guard `dbname`'i olmayan URL'yi reddeder, ayrıştırma hatasında parolayı gizler, localhost, 127.0.0.1 ve ::1'i aynı host sayar; (5) test URL'si `SecretUrl` ile sarılı (repr/str gizli), `reveal()` yalnızca `connect` ve `monkeypatch.setenv`'de, `--tb=short`, `--showlocals` yok; (6) AGENTS.md "Komutlar" güncellendi. "Ortada hata" senaryosu gerçek UNIQUE ihlaliyle üretildi, mock yok.

## Ortam olayı
Windows yeniden başlatması sonrası Docker kapalıydı (container `Exited (255)`; PostgreSQL açılışta otomatik kurtarma yaptı, veri kaybı yok). Host'tan ilk TCP bağlantısında `exegesis ingest` `cannot connect to the database (OperationalError)` ile çıktı (exit 3); sunucu logu `password authentication failed for user "exegesis"`. Sebep: `.env` URL'lerinde parola yer tutucusu kalmıştı. İlk parola denetim sohbetine yapıştırıldı; bu yüzden yeni parola üretildi. Yeni değer hiçbir sohbete girmedi. Veritabanı yalnızca 127.0.0.1'de. Parola `.env` ve `ALTER ROLE` ile güncellendi; volume silinmedi.

## Açık konular
- **Gün 3 anlat testi ikinci denemesi yapılmadı** (hash ve altın set öncelikli).
- **Gün 4 anlat testi yapılmadı:** "Parametrik sorgu SQL injection'ı neden önler".
- **reviewer ajanı çalıştırılmadı.**
- Kabul 42 açık, 43 kısmi (import-linter commit'i).
- semgrep `tests/` klasörünü taramıyor: CI komutu `src tests` verse de varsayılan `.semgrepignore` test dosyalarını atlıyor (16 dosya). Düzeltme kararı yok; Gün 13 kırmızı yol denemesiyle birlikte değerlendirilebilir.
- 6502 md. 77 tutar tablosu: A (dışarıda, `refused`) veya B (ayrı parça); karar Gün 6'ya kadar.
- ADR-0006'ya yazılacaklar: bölünen parçalarda madde başlığı ve numarası metinde yok; embedding girdisine başlık eklenip eklenmeyeceği Gün 7'de karara bağlanacak ve dev sette ölçülecek. `Article` başlık tutmuyor (`models.py:35-41`; `parser.py:40-45` `drop_heading`, `parser.py:124`'te çağrılıyor); başlık alanı ayrı açık iş. 1500'ü aşan 10 parça (4857: 3, 6502: 5, 6698: 2; en uzun 6502 md. 3 fıkra 1, 3043 karakter); fıkra altında bölme yok, Gün 8'de değerlendirilecek. 4857 kapanış satırı sınırı (bentlerden sonraki kapanış satırı sırayı kaydırabilir, sezgisel ölçüm 10 madde; atıf madde düzeyinde doğru kalır). Gün 7 şema göçü notu (sabit ve madde bazlı parçalar aynı tabloda olacaksa `parcalama` sütunu ve kısmi indeksler; alternatif ayrı tablo).
- ruff isort `integration` modülünü birinci taraf saymıyor; `known-first-party` önerisi, karar yok.
- `exegesis ingest` çıkış kodları AGENTS.md veya spec.md'ye yazılacak (ADR-0006 commit'i).

## Silinecek scratchpad klasörleri (gün sonunda izin istenecek)
- `C:\Users\ALIBAH~1\AppData\Local\Temp\claude\s\460158319650\scratchpad\ctx` (352 MB, build bağlamı kopyası)
- `C:\Users\ALIBAH~1\AppData\Local\Temp\claude\s\460158319650\scratchpad\ctx2` (693 KB, build bağlamı kopyası)
- `C:\Users\ALIBAH~1\AppData\Local\Temp\claude\s\460158319650\scratchpad\wheel` (wheel build çıktısı)
- `C:\Users\ALIBAH~1\AppData\Local\Temp\claude\s\460158319650\scratchpad\glk` (gitleaks benzetim klonu)
- `C:\Users\ALIBAH~1\AppData\Local\Temp\claude\s\460158319650\scratchpad\glk2` (gitleaks benzetim klonu)
