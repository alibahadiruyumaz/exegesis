# Gün 4 devir notu (4–5 Aralık 2026), KAPANDI

Kapanış `docs: close day 4` ile yapıldı. Bu commit'in CI koşusu: #14 `9a6646e` success (5 Aralık); gün tamamlandı.

## ROADMAP Gün 4 hedefleri
| Hedef | Durum |
| --- | --- |
| PostgreSQL + pgvector şeması | Tamam: `src/exegesis/infrastructure/schema.sql` (`laws`, `chunks`, `UNIQUE NULLS NOT DISTINCT (kanun_no, madde_no, fikra_no)`, `vector(1024)` NULL) |
| Parçalayıcı | Tamam: `ingestion/paragraphs.py`, `ingestion/chunker.py` (eşik 1500, `chunk_set_hash`) |
| `exegesis ingest` CLI | Tamam: `src/exegesis/cli.py`; gerçek veriyle iki koşu |
| Katmanlı yapı | Tamam: port/adaptör, composition root, import-linter sözleşmeleri (`6c3ab20`, ADR-0006) |
| FR-1 | Kısmi: embedding yok (NULL, Gün 7) |
| FR-2 | Kısmi: metaveri JOIN'i test edilmedi (retrieval sorgusuyla, Hafta 2) |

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
| `d7e855d` | `docs: record day 4 progress` |
| `6c3ab20` | `build: enforce layer contracts with import-linter` |
| `2c1e505` | `ci: run integration tests against pgvector service` |
| `2370666` | `build: pin python 3.12 with .python-version` (plana ek) |
| `2442f1e` | `build: pin python 3.12 for security tools` (plana ek) |
| `0a69be0` | `docs: add ADR-0006 on layers and chunk store port` |
| (bu dosyanın commit'i) | `docs: close day 4` |

## CI koşuları
| Run | Commit | Sonuç | Not |
| --- | --- | --- | --- |
| #8 | `d7e855d` | success | |
| #9 | `6c3ab20` | success | check işi: "Layers point inward KEPT", "Core does not import frameworks or drivers KEPT", "Contracts: 2 kept, 0 broken." |
| #10 | `2c1e505` | success | integration işi: 12 passed (Python 3.14.4) |
| #11 | `2370666` | success | check ve integration CPython 3.12.16 (integration 12 passed); security işinde "Install security tools" ve semgrep ortamı 3.14.4 (`/usr/bin/python3`), pip-audit adımındaki `uv export` 3.12.16 |
| #12 | `2442f1e` | success | security işinde "Install security tools (locked)": `Using CPython 3.12.16` (uv indirdi, 33.2 MiB); üç iş de 3.12.16 |
| #13 | `0a69be0` | success | check 16s, security 18s, integration 33s |
| #14 | `9a6646e` | success | `docs: close day 4`; check 14s, security 17s, integration 34s |

Önceki koşu: #7 `e765ecd` success (Gün 3 sonu).

## Kabul maddeleri
| No | Durum | Kanıt |
| --- | --- | --- |
| 18 | Geçti | Ölçüt: linter veya karmaşıklık analiz komutunun temiz çıkması. `pyproject.toml` ruff `select` içinde `C90`, `max-complexity = 10`; `make lint`: "All checks passed!" |
| 22 | Geçti | Ölçüt 1, türler ayrı klasör veya etiketle sayılır: klasör `tests/unit/` ve `tests/integration/`, etiket `integration` (`--strict-markers`). Ölçüt 2, `pytest --collect-only -q` ile sayım: `-m "not integration"` 88/100, `-m integration` 12/100. Ölçüt 3, birim > entegrasyon > E2E: 88 > 12 > 0 (E2E testi yok). `tests/test_health.py` → `tests/unit/` (`383c5fb`) |
| 33 | Geçti | Ölçüt: kod analizinde ham SQL sorgularının parametreli yazıldığının doğrulanması. `git grep -n "execute" -- src` 6 çağrı, hepsi `infrastructure/postgres.py`'de: satır 93, 109, 121, 122, 142 sabit SQL + ayrı değer demeti (`%s`); satır 80 `conn.execute(schema)` paketteki `schema.sql` DDL'i, değer veya kullanıcı girdisi yok. ruff `S608` açık ve temiz. `test_stores_sql_metacharacters_verbatim_when_text_contains_quote_and_semicolon` gerçek PostgreSQL'de yeşil (`'mor'); DROP TABLE chunks; --` aynen saklandı, tablo duruyor). semgrep (`src`) 0 bulgu |
| 42 | Geçti | Ölçüt: bağımlılık yönünün import-linter ile doğrulanması. Sözleşmeler `pyproject.toml:57-84` (`layers`, `exhaustive = true`; `forbidden`: psycopg, fastapi, uvicorn); `make arch` (`lint-imports --no-cache`) `make check`'te ve CI check işinde (`ci.yml:35-36`). CI #9: "Contracts: 2 kept, 0 broken." Mutasyonlar M1–M3 kırmızı, geri alınınca yeşil (aşağıda) |
| 43 | Geçti | Ölçüt: arayüzün altyapı yerine iç katmanda tanımlanması. `ChunkStore` (`Protocol`) `ingestion/ports.py:22`; uygulaması `infrastructure/postgres.py`; `import psycopg` yalnızca `infrastructure/postgres.py:16`; somut depoyu yalnızca `cli.py` kurar. Sözleşme `ingestion` → `infrastructure` import'unu yasaklar (M2 kırmızı) |

## Mutasyon kanıtı (4 Aralık, scratchpad'deki ayrı klonda; gerçek repoda geri alma yok)
- M1, `ingestion/service.py`'ye `import psycopg`, exit 1:
  ```
  Contracts: 1 kept, 1 broken.
  Core does not import frameworks or drivers
  exegesis.ingestion is not allowed to import psycopg:
  -   exegesis.ingestion.service -> psycopg (l.70)
  ```
- M2, aynı dosyaya `import exegesis.infrastructure.postgres`, exit 1:
  ```
  Contracts: 0 kept, 2 broken.
  Layers point inward
  exegesis.ingestion is not allowed to import exegesis.infrastructure:
  - exegesis.ingestion.service -> exegesis.infrastructure.postgres (l.70)
  Core does not import frameworks or drivers
  exegesis.ingestion is not allowed to import psycopg:
  -   exegesis.ingestion.service -> exegesis.infrastructure.postgres (l.70)
      exegesis.infrastructure.postgres -> psycopg (l.16)
  ```
- M3, `src/exegesis/stray.py`, exit 1:
  ```
  Layers point inward BROKEN
  Core does not import frameworks or drivers KEPT
  Contracts: 1 kept, 1 broken.
  The following modules are not listed as layers:
  - exegesis.stray
  ```
- Her mutasyon klonda geri alındıktan sonra "Contracts: 2 kept, 0 broken.", exit 0. Gerçek repo sağlamlığı `git hash-object` = `git rev-parse HEAD:<dosya>` ile doğrulandı.

## Kanıt sayıları
- Manifest hash'leri normalize metinle eşleşti (3/3; Notepad'de açılan 6502 sonrası yeniden doğrulandı).
- Ayrıştırma: 268 madde (4857: 137, 6502: 95, 6698: 36), `fikra_no` hatası yok.
- Parçalayıcı: 4857 291 parça (25 madde bölündü), 6502 249 (25), 6698 84 (10); toplam 624; tekil anahtar = parça sayısı; kayıp/yineleme 0; 1500'ü aşan 10 parça. 6502 md. 77: 24 blok → fıkra 1..20.
- İşaret satırı, gerçek veri (5 Aralık, parser üzerinden): ilk bloğu yalnızca `(Ek: …)` olan maddeler 4857: 8 (hepsi öneksiz), 6502: 6 (hepsi önekli), 6698: 2 (hepsi önekli). Örnekler: 4857 Ek 2 `(1, 1, 2)`, 6502 md. 57/A `(1, 1, 2, 3, 4, 5, 6)`, 6698 Geçici 3 `(1, 1, 2)`; işaret satırı fıkra 1'e katılıyor.
- Gerçek ingest, 1. koşu: `law=4857 articles=137 chunks=291 status=written`, `law=6502 articles=95 chunks=249 status=written`, `law=6698 articles=36 chunks=84 status=written`, `total laws=3 articles=268 chunks=624`, exit 0. Sayım sorgusu 137/95/36 madde, parcalar = tekil (291/249/84). Boş metin sorgusu (`btrim(metin) = ''`) 0 satır.
- 2. koşu: üç kanun `status=skipped`, exit 0. Anlık görüntü A = B (`id` 1–291, 292–540, 541–624; `ingested_at`, `chunk_char_limit` 1500, `chunk_set_hash` 92bda789…, 7e69e974…, ecf32819…), `diff` exit 0. INFO seviyesi açık olduğu için parser'ın `parsed N articles of law K` satırları da çıktıda görünüyor.
- `make check` (DB değişkenleri yokken, 6 hedef): 88 passed, 12 deselected, kapsama %89,20, "Contracts: 2 kept, 0 broken.", exit 0.
- `make test-integration`: değişkensiz 12 ERROR (`EXEGESIS_TEST_DATABASE_URL is not set`), exit 2; `.env` ile 12 passed, exit 0.
- Sızıntı kanıtı (`.env` yok, sahte parola, `_test` adlı iki URL: biri biçimi bozuk, biri 127.0.0.1'e yanlış parola): sahte parolanın geçme sayısı 0; beklenen mesaj 12'şer kez (`EXEGESIS_TEST_DATABASE_URL cannot be parsed`; `test database: cannot connect to the database (OperationalError)`).
- Test koşusu `exegesis` veritabanını değiştirmedi: `diff snapshot-a snapshot-c` ve `diff snapshot-a2 snapshot-c` exit 0.
- gitleaks: commit öncesi scratchpad klonunda CI komutuyla taranan commit'ler: `3de7375`'in 6 dosyası (`glk`, 33 commit) ve `127ad87`'nin 7 dosyası (`glk2`, 35 commit), ikisi de "no leaks found". `248a542` commit öncesi klonda taranmadı. Gerçek repoda `gitleaks git -v --redact --no-banner .` (4 Aralık, `127ad87` dahil 35 commit): "no leaks found", exit 0.
- semgrep (CI adımıyla aynı komut, `127ad87`): 151 kural, 18 dosya tarandı, 0 bulgu, exit 0. Varsayılan `.semgrepignore` 16 dosyayı atladı: `tests/` altındaki bütün test ve fixture dosyaları.
- pip-audit (CI adımıyla aynı export, `127ad87`): export 40 paket satırı (`httpx2-jsfetch` emscripten işaretli, taranmaz), "No known vulnerabilities found", exit 0. Önceki koşu (`1b1e46f` öncesi): 39 paket, bulgu yok.
- `.dockerignore` build bağlamı: `cab3aec` sonrası 693 KB; hiçbir derinlikte `.venv`, `.env*`, `__pycache__`, `.coverage` yok; `data/sources.json` var.
- Kapsam: `infrastructure/postgres.py` birim test kapsamı %48 (52 satır, 27 eksik); entegrasyon testleri kapsama ölçümüne girmiyor.

## Kararlar ve plandan sapmalar (Ali onaylı)
- Kural 4: baştaki tek işaret satırı (`(Değişik|Ek|Mülga|İptal ...)`) sıraya katılmaz, fıkra 1 ile birleşir; tek öğeli işaret maddesi (ör. mülga) tek parça kalır; ortadaki işaret satırı numarasını tutar; yinelenen önek `ParseError`.
- Planda adı geçmeyen 5 dolaylı paket kabul edildi: `tzdata` 2026.6 (psycopg, yalnızca Windows, çalışma zamanı), `grimp` 3.20, `rich` 15.0.0, `markdown-it-py` 4.3.0, `mdurl` 0.1.2 (import-linter zinciri, yalnızca dev).
- `.dockerignore` (plana ek commit `cab3aec`): build kontrolü geçti ama bağlam 360 MB çıktı; `.venv` yalnızca kökte eşleşiyordu, `tools/security/.venv` (352 MB) bağlama giriyordu. `.git`, `.venv`, `.coverage`, `.claude` → `**/` önekli; `**/.coverage.*` eklendi. `.env.example` davranışı değişmedi.
- `3de7375` sapmaları: (1) meta veri güncellemesi `INSERT ... ON CONFLICT ... WHERE` yerine `UPDATE laws ... WHERE kanun_no = %s AND (...) IS DISTINCT FROM (...)`; `rowcount` 1 → `metadata_updated`, 0 → `skipped`. (2) Port'ta `StoredHashes` ve üç metot (`stored_hashes`, `replace_law`, `update_law_metadata`). (3) Bağlantı autocommit; yazan metotlar kendi `conn.transaction()` bloğunda. (4) `update_law_metadata` `chunk_char_limit`'i de günceller (eşiği `chunk_set_hash`'e katma alternatifi reddedildi). (5) `connect` hatası `StorageError`, `from None`: libpq hata metni parolayı içeriyordu (kırmızı/yeşil testle kanıtlandı). Süreç sapması: dosyalar Ali'ye gösterilmeden yazıldı.
- Boş sonuç: `ingest_law`'a açık koruma eklenmedi (Ali kararı). Boş madde listesine karşı koruma `parser.py:72-73`'te (`ParseError("no article found")`); `tests/unit/test_ingest_service.py` depoya dokunmadan hatayı sabitler. Chunker boş paragraflı maddede boş metinli parça üretebilir (`chunker.py:25-27`).
- `248a542`: `--manifest` (varsayılan `data/sources.json`) ve `--raw-dir` (varsayılan `data/raw`) çalışma dizinine görelidir; komut repo kökünden çalıştırılır. Sürücü hataları `postgres.py` içinde `StorageError`'a çevrilir (sabit metin, sınıf adı, SQLSTATE; `from None`; transaction bloğunun dışında); `cli.py` psycopg import etmez. Çıkış kodları: 0 başarı; 1 manifest, metin veya ayrıştırma hatası; 2 kullanım hatası veya `EXEGESIS_DATABASE_URL` yok/boş; 3 veritabanı hatası.
- `127ad87`: (1) guard hatası oturum fixture'ında `pytest.fail(pytrace=False)`, `except` bloğunun dışında (zincirlenmiş hata basılmaz); (2) `pyproject.toml`'a `pythonpath = ["tests"]`; (3) sunucu tarafı kontrol `SELECT current_database()` `_test` ile bitmeli; (4) guard `dbname`'i olmayan URL'yi reddeder, ayrıştırma hatasında parolayı gizler, localhost, 127.0.0.1 ve ::1'i aynı host sayar; (5) test URL'si `SecretUrl` ile sarılı (repr/str gizli), `reveal()` yalnızca `connect` ve `monkeypatch.setenv`'de, `--tb=short`, `--showlocals` yok; (6) AGENTS.md "Komutlar" güncellendi. "Ortada hata" senaryosu gerçek UNIQUE ihlaliyle üretildi, mock yok.
- `6c3ab20`: katman sözleşmesine `containers = ["exegesis"]` ve `exhaustive = true` eklendi (`exhaustive_ignores` yok); `make arch` `lint-imports --no-cache` (önbellek klasörü yazmaz).
- `2c1e505`: CI `integration` işi pgvector servis konteyneri (compose ile aynı digest), `POSTGRES_HOST_AUTH_METHOD=trust` yalnızca bu geçici konteynerde, ortamda yalnızca `EXEGESIS_TEST_DATABASE_URL`, `timeout-minutes: 10`, health-cmd `pg_isready -h 127.0.0.1 -U exegesis -d exegesis_test`. Gizli anahtar kullanılmadı.
- `2370666`, `2442f1e` (plana ek): `.python-version` = 3.12, kökte ve `tools/security/`'de. Sebep: CI #9 ve #10'da üç iş de runner'ın sistem Python'unu (3.14.4) kullanıyordu. Düzeltme notu: önceki "kökteki `.python-version` `tools/security`'yi de 3.12 yapar" iddiası CI #11'de yanlış çıktı; uv `--project tools/security` için kökteki dosyayı devralmıyor.
- Bugün boş geçen kurallar: `evaluation`, `generation`, `retrieval` boş paket olduğu ve `src`'de uvicorn import'u olmadığı için bu sözleşme kuralları şu an bir şey denetlemiyor (ADR-0006 Sonuçlar).

## Süreç önlemi (reviewer bulgu 3)
`3de7375`'te dosyalar Ali'ye gösterilmeden yazıldı. Önlem: birden fazla dosyaya dokunan her commit'te önce plan (dosya listesi ve içerik özeti) gösterilir, Ali'nin açık onay mesajı gelmeden repoya dosya yazılmaz; commit öncesi tam diff, `git status --short` ve `make check` çıktısı gösterilir, commit için ayrıca onay beklenir. Onaysız bir yazım olursa commit'ten önce bildirilir ve devir notuna sapma olarak yazılır. `6c3ab20`'den itibaren bu sırayla çalışıldı.

## Bağımsız inceleme (reviewer ajanı, 5 Aralık)
- Kapsam `e765ecd..0a69be0`, salt okunur `reviewer` ajanı (`.claude/agents/reviewer.md`), taze bağlam. Git çıktılarını (log, diff --stat, ls-files) ana oturum verdi; ajan git çalıştıramaz.
- Sonuç: kritik 0, orta 3, küçük 8. Kabul 18, 22, 33, 42, 43 okuyarak geçti.
- Bu commit'te ele alınanlar: bulgu 1 (STATUS ve bu dosya eskimişti), 3 (süreç önlemi, yukarıda), 4 ve 7 (ADR-0006 Sonuçlar ve AGENTS.md ingest satırı), 8 (yalnızca spec §12 FR-2 test sütunu; mermaid'e dokunulmadı), 10 (CI koşuları ve M1–M3 alıntıları, yukarıda).
- Gün 5'e devredilenler: bulgu 2, 5, 6, 9 (Açık konular).
- Bulgu 11 (eski parola sohbete yapıştırıldı): kayıtlı olay, "Ortam olayı"ndaki kayıt doğru; ek işlem yok (Ali).
- Araç kısıtı, çalışma anında (ajanın oturum kaydından, çağrı kimliğine göre tekilleştirilmiş): Read 25, Grep 14, Glob 2, toplam 41; `Write`, `Edit`, `NotebookEdit`, `Bash`, `PowerShell` çağrısı 0; `is_error: true` sonuç 0; `.env`, `docs/context`, `BASLANGIC.md` hedef alınmadı (iki Grep `.env`'i `!**/.env` ile dışladı). Kısmi: yazma denemesi 0/41, ama kısıtın bir yazmayı engellediği sınanmadı.

## Ortam olayı
Windows yeniden başlatması sonrası Docker kapalıydı (container `Exited (255)`; PostgreSQL açılışta otomatik kurtarma yaptı, veri kaybı yok). Host'tan ilk TCP bağlantısında `exegesis ingest` `cannot connect to the database (OperationalError)` ile çıktı (exit 3); sunucu logu `password authentication failed for user "exegesis"`. Sebep: `.env` URL'lerinde parola yer tutucusu kalmıştı. İlk parola denetim sohbetine yapıştırıldı; bu yüzden yeni parola üretildi. Yeni değer hiçbir sohbete girmedi. Veritabanı yalnızca 127.0.0.1'de. Parola `.env` ve `ALTER ROLE` ile güncellendi; volume silinmedi.

## Anlat testleri
- Gün 3 ikinci deneme (5 Aralık):
  - Madde bazlı parçalama neden: bağımsız geçti (atıfın kesinleşmesi, maddenin yarıda kesilmemesi).
  - Veri sürümü neden hash: ipucuyla geçti (hash aynıysa atla, farklıysa yeniden yaz; elle sürüm takibi gerekmez).
- Gün 4 (5 Aralık):
  - Parametrik sorgu SQL injection'ı neden önler: ipucuyla geçti (sorgu ve değer ayrı gider, değer veri olarak görülür).
  - Kanıt testi: ipucuyla geçti (özel karakterli metin aynen geri döner, tablolar sağlam kalır).
- Not: Gün 3 ve Gün 4 konuları ipucusuz, tek seferde Gün 5 başında yeniden anlatılacak.

## Açık konular
Gün 5:
- Reviewer bulgu 2: CLI çıkış kodu 1 (`ParseError`) ve bağlantı dışı `StorageError` ile 3 için entegrasyon testleri; `written` / `metadata_updated` / `skipped` dallarını birim testte sınamak için kendi port'umuz (`ChunkStore`) için sahte depo kararı (AGENTS.md mock'u yalnızca LLM sağlayıcısında serbest bırakıyor).
- Reviewer bulgu 5: `StorageError` `infrastructure/postgres.py:54`'te; port'un yanına taşımak veya ADR-0006'da bilinçli karar olarak yazmak.
- Reviewer bulgu 6: test guard'ı (`tests/integration/db_guard.py:70-71`) URL'de host/port yoksa `localhost:5432` varsayıyor, libpq `PGHOST`/`PGPORT` kullanır; host ve port zorunlu olsun veya sınır belgelensin.
- Reviewer bulgu 9: `tests/unit/test_postgres_connect.py:18-22` libpq davranışına bağlı; bilerek tutuluyorsa docstring notu.
- `infrastructure/postgres.py` birim kapsamı %48.
- Test borcu: öneksiz `(Ek: …)` için birim test yok (yalnızca gerçek veride doğrulandı: 4857, 8 madde; öneksiz birim test `(Değişik: …)` ile, `test_paragraphs.py:27-29`).
- Reviewer araç kısıtı: kısmi (yazma denemesi 0/41, engelleme sınanmadı).

Diğer:
- 4857 Ek 1: kapanış satırı sınırının somut örneği (resmî fıkra 2, bizde 3; parser sonucu `(1, 1, 2, 3)`); sezgiyle bulunan 10 madde arasında olup olmadığı doğrulanmadı. Sınır ADR-0006'da.
- semgrep `tests/` klasörünü taramıyor: CI komutu `src tests` verse de varsayılan `.semgrepignore` test dosyalarını atlıyor (16 dosya). Düzeltme kararı yok; Gün 13 kırmızı yol denemesiyle birlikte değerlendirilebilir.
- 6502 md. 77 tutar tablosu: A (dışarıda, `refused`) veya B (ayrı parça); karar Gün 6'ya kadar.
- Gün 7–8 konuları ADR-0006 Sonuçlar'da: başlığın embedding girdisine eklenmesi (Gün 7, dev sette ölçülecek), sabit ve madde bazlı parçalar için şema göçü (Gün 7), 1500'ü aşan 10 parça (Gün 8), FR-2 metaveri JOIN testi (retrieval, Hafta 2).
- ruff isort `integration` modülünü birinci taraf saymıyor; `known-first-party` önerisi, karar yok.

## Scratchpad temizliği
- 4 Aralık silindi: `ctx`, `ctx2`, `wheel`, `glk`, `glk2`.
- 5 Aralık silindi (`9a6646e` sonrası, Ali onaylı; aksi yazılmadıkça hepsi `C:\Users\<kullanıcı>\AppData\Local\Temp\claude\s\460158319650\scratchpad\` altında). İki komut: mutlak yol, her yol için `test -d`/`test -f` guard'ı, `&&`, joker yok.
  - `deleted=22`: `mut` (108M, mutasyon klonu), `close-day4` (kapanış taslakları), `importlinter-dryrun.toml`, `check_ci_yaml.py`, 10 `commit-msg-*.txt` (adr-0006, ci-integration, cli, close-day4, day4-progress, integration, layer-contracts, python-version, schema, security-python), `ruff-verbose.txt`, `ruff-files.txt`, `head-files.txt`, `adr1-head.md`, `check_adr1.py`, `ek_marker_examples.py`, `adr-0006-draft.md`; repo içinde yalnızca `C:\dev\exegesis\docs\context\adr-0006-draft.md` (Git dışı, ignore'lu, izlenmiyordu).
  - `deleted=14`: `analyze.py`, `audit-requirements.txt`, `check.log`, `cli-stderr.txt`, `cli-stdout.txt`, `leak-malformed.txt`, `leak-wrong-password.txt`, `lock_before.txt`, `lock_after.txt`, `msg.txt`, `snapshot-a.txt`, `snapshot-a2.txt`, `snapshot-b.txt`, `snapshot-c.txt`.
  - Doğrulama: 36 yoldan `remaining=0`; scratchpad `ls -la` boş; `git status --short` boş; `git fsck --no-dangling` exit 0.
