# STATUS (güncel durum)

Son güncelleme: 7 Aralık 2026, Gün 5 başladı.

## Şu an
- Gün: 5 (Hafta 1 denetimi), 7 Aralık. Gün 4 kapanışının CI'ı yeşil (#14); Gün 4 tamamlandı.
- Repo: `main` dalı `9a6646e` + bu commit; `origin/main` `9a6646e`. Push edilmemiş 1 commit (bu commit).
- CI: son koşu #14 (`9a6646e`, `docs: close day 4`) success (check 14s, security 17s, integration 34s). Push'u Ali GitHub Desktop'tan yapar.
- Claude Code: kullanımda (masaüstü uygulaması)
- Veritabanı: `exegesis-db-1` (pgvector 0.8.7, PostgreSQL 18) yalnızca `127.0.0.1:5432`; volume `exegesis_pgdata`; veritabanları `exegesis` (ingest) ve `exegesis_test` (testler)

## Alınan kararlar
- Ay 1 projesi: Exegesis (çalışma adı), Türkçe mevzuat RAG soru-cevap + eval
- Veri katmanı: PostgreSQL + pgvector (+ PostgreSQL tam metin araması), Qdrant yok
- Kanunlar: 4857, 6502, 6698
- Eval: 50 soruluk altın set (30 dev / 20 test), 3 yapılandırma (sabit, madde bazlı, hibrit), değerlendirici model üretici modelden farklı
- Kabul kriterleri: `docs/kabul-kriterleri.md` (58 madde, 16 Kritik); bu projede uygulanmayanlar `spec.md` bölüm 11'de
- Her gün ayrı oturum; devir `STATUS.md` + `docs/handoff/day-NN.md` ile yapılır
- Sistemde `ANTHROPIC_API_KEY` bilerek yok (tanımlı olsa Claude Code abonelik yerine API ücreti keserdi); projenin LLM anahtarı `EXEGESIS_LLM_API_KEY` adıyla yalnızca `.env`'de durur
- Altın set: dev/test dondurma Gün 10 başında (`ROADMAP.md`)
- Lisans: MIT
- Git yazar e-postası: GitHub noreply (yalnızca bu repo)
- Kişisel çalışma notları Git dışında tutulur (bkz. `.gitignore`)
- Araç zinciri: uv + `uv.lock`, ruff (C90 max-complexity 10 ve S608 dahil), mypy (strict), pytest + kapsama, import-linter, `make check` (6 hedef; Makefile yalnızca `uv run` çağırır); ayrıntı `AGENTS.md` "Komutlar"
- Python 3.12: `.python-version` kökte ve `tools/security/`'de (uv `--project tools/security` kökteki dosyayı devralmıyor); CI'da üç iş CPython 3.12.16
- Güvenlik araçları ayrı uv projesidir (`tools/security/`, kendi kilidi): semgrep ve fastapi `opentelemetry-api` için çakışan aralıklar ister
- Test HTTP istemcisi `httpx2` (Starlette `TestClient` `httpx`'i kullanımdan kaldırdı)
- CI: `check` işi Makefile hedeflerini çağırır (`make arch` dahil); `security` işi gitleaks (sabit sürüm + `sha256sum -c`, action yok), semgrep, pip-audit; `integration` işi pgvector servis konteynerine karşı `make test-integration`; action'lar commit SHA ile sabit
- Salt okunur `reviewer` ajanı: `.claude/agents/reviewer.md`
- Kanun metni kaynağı mevzuat.gov.tr; `.doc` elle indirilir, LibreOffice ile UTF-8 metne çevrilir; ham dosyalar `data/raw/` (Git dışı), kayıt ve hash'ler `data/sources.json`
- Madde bazlı parçalama ve kaynak metin kararları: ADR-0001 (`Accepted`)
- (Gün 4) Katmanlar, port/adaptör, hata sarma, CLI çıkış kodları, idempotency, import-linter sözleşmeleri ve parçalama kuralları: ADR-0006 (`Accepted`)
- (Gün 4) PostgreSQL sürücüsü psycopg 3 (`[binary]`); katman denetimi için import-linter (dev). Dolaylı paketleri kabul edildi: tzdata, grimp, rich, markdown-it-py, mdurl
- (Gün 4) pgvector image digest ile sabit (`pgvector/pgvector:0.8.7-pg18-bookworm@sha256:38681dc6…9782`); compose portu yalnızca `127.0.0.1`
- (Gün 4) Katmanlar: `ChunkStore` arayüzü `ingestion/ports.py`'de, PostgreSQL uygulaması `infrastructure/postgres.py`'de; somut depoyu yalnızca `cli.py` kurar (composition root). Sürücü hataları yalnızca `StorageError` olarak dışarı çıkar (sabit metin + sınıf adı + SQLSTATE, `from None`)
- (Gün 4) import-linter: `layers` (`containers = ["exegesis"]`, `exhaustive = true`, `cli | api` kardeş) ve `forbidden` (çekirdek → psycopg, fastapi, uvicorn); `make arch` = `lint-imports --no-cache`
- (Gün 4) Idempotency: `text_sha256` + `chunk_set_hash`; durumlar `written` / `metadata_updated` / `skipped`; parça eşiği 1500 karakter (geçici)
- (Gün 4) `fikra_no` "(n) " önekinden türetilir; baştaki tek işaret satırı fıkra 1 ile birleşir (kural 4)
- (Gün 4) `kaynak_tarihi` = `indirme_tarihi` (`spec.md` FR-2)
- (Gün 4) Test izolasyonu: entegrasyon testleri yalnızca `EXEGESIS_TEST_DATABASE_URL` kullanır; guard değişken yoksa, ad `_test` ile bitmiyorsa veya ingest veritabanıyla aynı host, port ve veritabanını gösteriyorsa (localhost, 127.0.0.1, ::1 aynı sayılır) hata verir, atlamaz. `make check` veritabanısızdır; `make test-integration` ayrıdır
- (Gün 4) Süreç: birden fazla dosyaya dokunan commit'te plan gösterilir, Ali'nin onayı olmadan repoya yazılmaz; commit öncesi tam diff, `git status --short`, `make check` (`day-04.md` "Süreç önlemi")
- (6 Aralık) Kullanıcı düzeyinde `~/.claude/CLAUDE.md` oluşturuldu (Karpathy davranış kuralları; kaynak andrej-karpathy-skills; dosyadaki ifade: "Lisans: MIT (README ve plugin.json beyanı; repoda LICENSE dosyası yok)"). Ali'nin kuralı: proje kurallarıyla (AGENTS.md, CLAUDE.md) çakışırsa proje kuralları uygulanır; Claude Code bu önceliği otomatik sağlamaz, çakışma görülürse bildirilir. Repoya dosya eklenmedi.

## Açık işler
- Karpathy kurallarının (`~/.claude/CLAUDE.md`) oturum davranışına etkisi Gün 5–9 (7–11 Aralık) gözlenecek; çakışma görülürse kaldırılır.
- Gün 5 (reviewer bulguları, `day-04.md` "Bağımsız inceleme"):
  - Bulgu 2: CLI çıkış kodu 1 (`ParseError`) ve bağlantı dışı `StorageError` ile 3 için entegrasyon testleri; kendi port'umuz (`ChunkStore`) için sahte depo kararı
  - Bulgu 5: `StorageError` altyapıda (`infrastructure/postgres.py:54`); port'un yanına taşı veya ADR-0006'da karar olarak yaz
  - Bulgu 6: test guard'ı URL'de host/port yoksa `localhost:5432` varsayıyor (`tests/integration/db_guard.py:70-71`), libpq `PGHOST`/`PGPORT` kullanır
  - Bulgu 9: `tests/unit/test_postgres_connect.py:18-22` libpq davranışına bağlı; docstring notu
- Gün 5: `infrastructure/postgres.py` birim kapsamı %48 (52 satır, 27 eksik)
- Gün 5: öneksiz `(Ek: …)` için birim test yok (yalnızca gerçek veride doğrulandı: 4857, 8 madde)
- Gün 5: reviewer araç kısıtı kısmi: yazma denemesi 0/41, engelleme sınanmadı
- Gün 5 başında: Gün 3 ve Gün 4 anlat testi konuları ipucusuz, tek seferde yeniden anlatılacak (5 Aralık sonuçları `day-04.md` "Anlat testleri"nde)
- 4857 Ek 1: kapanış satırı sınırının somut örneği (resmî fıkra 2, bizde 3); sezgiyle bulunan 10 madde arasında olup olmadığı doğrulanmadı
- semgrep `tests/` klasörünü taramıyor: CI komutu `src tests` verse de semgrep'in varsayılan `.semgrepignore`'u test dosyalarını atlıyor (4 Aralık yerel koşu: 18 dosya tarandı, 16 test dosyası atlandı). Düzeltme kararı yok
- 6502 md. 77 tutar tablosu: seçenek A (dışarıda, `refused`) veya B (ayrı parça), karar Gün 6'ya kadar
- Gün 7–8 konuları ADR-0006 Sonuçlar'da: başlığın embedding girdisine eklenmesi (Gün 7), şema göçü (Gün 7), 1500'ü aşan 10 parça (Gün 8), FR-2 metaveri JOIN testi (Hafta 2)
- Chunker boş paragraflı maddede boş metinli parça üretebilir; gerçek veride 0 (`btrim(metin) = ''` sorgusu)
- ruff isort `integration`'ı birinci taraf saymıyor (import sırası); `known-first-party` önerisi, karar yok
- Gün 13: CI güvenlik kapılarının kırmızı yolu (semgrep dahil) denenecek
- Gün 17 öncesi: ham kanun metninin repoya/image'a konması kararı
- Gün 17: `.gitattributes` gerekirse değerlendirilecek (`autocrlf=true`, indeks LF)
- Gün 18: Ay 2 proje seçimi sohbeti (hafta dosyaları, Exegesis README'si ve kabul-kriterleri.md ile)
- Gün 19: README Status bölümü eskidi, düzeltilecek (kabul 10 de orada)
- Kullanım koşulu: FSEK md. 31 okundu (resmen yayımlanan kanunların çoğaltılması serbest); mevzuat.gov.tr telif bildirimi bulunamadı; `spec.md` açık soru 1 açık
- Gün 0'dan kalan: LLM API anahtarı ve bütçe kararı
- `spec.md` açık soruları (bölüm 14) ve Gün 1 gözden geçirme bulguları (6 madde, `day-01.md`'de) hâlâ açık
- `README.md` kanun adları: Türkçe başlıklar dosyalarla doğrulandı; resmî İngilizce ad doğrulanamadı, açıklamalar "unofficial"

## Bilinen sorunlar
- Windows yeniden başlayınca Docker Desktop otomatik açılmıyor; container `Exited (255)` kalıyor (4 Aralık). Çözüm: Docker Desktop'ı açıp `docker compose up -d --wait db`
- Bugün boş geçen sözleşme kuralları: `evaluation`, `generation`, `retrieval` boş paket olduğu ve `src`'de uvicorn import'u olmadığı için bu kurallar şu an bir şey denetlemiyor
- Çok kanunlu ingest tek transaction değil: bir kanunda hata olursa önceki kanunlar yazılmış kalır (yeniden çalıştırmak güvenli; ADR-0006)
- `exegesis ingest`'te `SourceError`, `ParseError`, `StorageError` dışındaki beklenmeyen hatalar traceback ile çıkar (kabul 41 ile ele alınacak)
- semgrep test dosyalarını taramıyor (yukarıda, Açık işler)
- `httpx2-jsfetch` doğrulanamadı (PyPI kaydında kaynak adresi yok); yalnızca emscripten için, kurulmuyor ve pip-audit'te taranmıyor
- semgrep `p/python` kural seti sürümlenmedi
- `uv_build` kilitte değil; yalnızca `pyproject.toml` aralığıyla sınırlı
- Güvenlik kapılarının kırmızı yolu CI'da denenmedi

## Doğrulama durumu
- Son `make check` (DB değişkenleri yokken): exit 0; 88 birim test geçti, 12 entegrasyon testi seçilmedi; kapsama %89,20; "Contracts: 2 kept, 0 broken."
- Son `make test-integration` (`.env` ile, `exegesis_test`): 12 passed, exit 0. Değişkensiz: 12 ERROR (`EXEGESIS_TEST_DATABASE_URL is not set`), exit 2, atlama yok
- CI adımlarının yerel karşılıkları (4 Aralık, `127ad87`): gitleaks 35 commit "no leaks found" exit 0; semgrep 151 kural, 0 bulgu, exit 0 (yalnızca `src`, testler atlandı); pip-audit "No known vulnerabilities found" exit 0
- CI: #8 `d7e855d`, #9 `6c3ab20` (2 kept, 0 broken), #10 `2c1e505` (integration 12 passed), #11 `2370666`, #12 `2442f1e` (üç iş CPython 3.12.16), #13 `0a69be0`, #14 `9a6646e`; yedisi de success. Ayrıntı `day-04.md` "CI koşuları"
- Gerçek ingest: 268 madde, 624 parça (4857: 137/291, 6502: 95/249, 6698: 36/84); ikinci koşu üçü de `skipped`; test koşusu `exegesis` veritabanını değiştirmedi (snapshot diff exit 0)
- Bağımsız inceleme (reviewer ajanı, 5 Aralık, `e765ecd..0a69be0`): kritik 0, orta 3, küçük 8
- Son eval sayıları: yok (Gün 7'de ilk ölçüm)
- Kabul maddeleri: Gün 1: 2, 6, 7, 14, 26 geçti; 10 kısmi. Gün 2: 1, 5, 11, 23, 24, 32 geçti; 4 kısmi. Gün 3: 17, 25, 28 geçti. Gün 4: 18, 22, 33, 42, 43 geçti. Kanıtlar `docs/handoff/day-0N.md`'de. Not: repo private, CI rozeti yetkili hesapla görünür

## Sıradaki
Gün 5 (`ROADMAP.md`): Hafta 1 denetimi: Kritik madde kontrolü, ilk bağımsız inceleme (yeni oturum), STATUS; kabul 13; anlat testi "Haftanın mimarisini çizerek anlat". Gün 5 açık işleri yukarıda. Başlamadan Docker Desktop açık mı bakılır (`docker compose ps`).
