# STATUS (güncel durum)

Son güncelleme: 4 Aralık 2026, Gün 4 açık (kapanış yapılmadı).

## Şu an
- Gün: 4, AÇIK. Kalan commit'ler ve kapanış adımları "Sıradaki"de.
- Repo: `main` dalı `127ad87` + bu docs commit'i; `origin/main` `e765ecd`. Push edilmemiş 13 commit var (Gün 4'ün 12 commit'i + bu docs commit'i).
- CI: push bekliyor. Push'u Ali GitHub Desktop'tan yapar; CI yeşil görülmeden gün tamamlanmış sayılmaz.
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
- Araç zinciri: uv + `uv.lock`, ruff (C90 max-complexity 10 ve S608 dahil), mypy (strict), pytest + kapsama, `make check` (Makefile yalnızca `uv run` çağırır); ayrıntı `AGENTS.md` "Komutlar"
- Güvenlik araçları ayrı uv projesidir (`tools/security/`, kendi kilidi): semgrep ve fastapi `opentelemetry-api` için çakışan aralıklar ister
- Test HTTP istemcisi `httpx2` (Starlette `TestClient` `httpx`'i kullanımdan kaldırdı)
- CI: `check` işi Makefile hedeflerini çağırır; `security` işi gitleaks (sabit sürüm + `sha256sum -c`, action yok), semgrep, pip-audit; action'lar commit SHA ile sabit
- Salt okunur `reviewer` ajanı: `.claude/agents/reviewer.md`
- Kanun metni kaynağı mevzuat.gov.tr; `.doc` elle indirilir, LibreOffice ile UTF-8 metne çevrilir; ham dosyalar `data/raw/` (Git dışı), kayıt ve hash'ler `data/sources.json`
- Madde bazlı parçalama ve kaynak metin kararları: ADR-0001 (`Accepted`)
- (Gün 4) PostgreSQL sürücüsü psycopg 3 (`[binary]`); katman denetimi için import-linter (dev). Dolaylı paketleri kabul edildi: tzdata, grimp, rich, markdown-it-py, mdurl
- (Gün 4) pgvector image digest ile sabit (`pgvector/pgvector:0.8.7-pg18-bookworm@sha256:38681dc6…9782`); compose portu yalnızca `127.0.0.1`
- (Gün 4) Katmanlar: `ChunkStore` arayüzü `ingestion/ports.py`'de, PostgreSQL uygulaması `infrastructure/postgres.py`'de; somut depoyu yalnızca `cli.py` kurar (composition root). Sürücü hataları yalnızca `StorageError` olarak dışarı çıkar (sabit metin + sınıf adı + SQLSTATE, `from None`)
- (Gün 4) Idempotency: `text_sha256` + `chunk_set_hash`; durumlar `written` / `metadata_updated` / `skipped`; parça eşiği 1500 karakter (geçici)
- (Gün 4) `fikra_no` "(n) " önekinden türetilir; baştaki tek işaret satırı fıkra 1 ile birleşir (kural 4)
- (Gün 4) `kaynak_tarihi` = `indirme_tarihi` (`spec.md` FR-2)
- (Gün 4) Test izolasyonu: entegrasyon testleri yalnızca `EXEGESIS_TEST_DATABASE_URL` kullanır; guard değişken yoksa, ad `_test` ile bitmiyorsa veya ingest veritabanıyla aynı host, port ve veritabanını gösteriyorsa (localhost, 127.0.0.1, ::1 aynı sayılır) hata verir, atlamaz. `make check` veritabanısızdır; `make test-integration` ayrıdır

## Açık işler
- Gün 4 kalan commit'ler: `build: enforce layer contracts with import-linter`, `ci: run integration tests against pgvector service`, `docs: add ADR-0006 on layers and chunk store port` (spec §6, §12, §13, ADR-0001 notu, `exegesis ingest` çıkış kodları), `docs: close day 4`
- Gün 4 kapanışı: reviewer ajanı çalıştırılmadı; Gün 4 anlat testi ("Parametrik sorgu SQL injection'ı neden önler") yapılmadı
- Gün 3 anlat testi ikinci denemesi yapılmadı (hash ve altın set öncelikli; ilk cevaplar `docs/handoff/day-03.md`'de)
- Kabul 42 açık (import-linter sözleşmeleri yok); kabul 43 kısmi (sözleşmeyle kapanacak)
- semgrep `tests/` klasörünü taramıyor: CI komutu `src tests` verse de semgrep'in varsayılan `.semgrepignore`'u test dosyalarını atlıyor (4 Aralık yerel koşu: 18 dosya tarandı, 16 test dosyası atlandı). Düzeltme kararı yok
- 6502 md. 77 tutar tablosu: seçenek A (dışarıda, `refused`) veya B (ayrı parça), karar Gün 6'ya kadar
- Gün 7: madde başlığının embedding girdisine eklenip eklenmeyeceği (dev sette ölçülecek); `Article`'da başlık alanı yok
- Gün 7: sabit ve madde bazlı parçalar için şema göçü (ADR-0006'ya ek veya yeni ADR)
- Gün 8: 1500'ü aşan 10 parça (fıkra altında bölme yok)
- 4857 kapanış satırı sınırı (sezgisel ölçüm 10 madde) ADR-0006'ya yazılacak; düzeltilmeyecek
- Chunker boş paragraflı maddede boş metinli parça üretebilir; gerçek veride 0 (`btrim(metin) = ''` sorgusu)
- ruff isort `integration`'ı birinci taraf saymıyor (import sırası); `known-first-party` önerisi, karar yok
- Gün 5 öncesi: reviewer ajanının araç kısıtı zorlaması çalışma anında ölçülecek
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
- Entegrasyon testleri henüz CI'da çalışmıyor
- semgrep test dosyalarını taramıyor (yukarıda, Açık işler)
- `httpx2-jsfetch` doğrulanamadı (PyPI kaydında kaynak adresi yok); yalnızca emscripten için, kurulmuyor ve pip-audit'te taranmıyor
- semgrep `p/python` kural seti sürümlenmedi
- `uv_build` kilitte değil; yalnızca `pyproject.toml` aralığıyla sınırlı
- Güvenlik kapılarının kırmızı yolu CI'da denenmedi

## Doğrulama durumu
- Son `make check` (DB değişkenleri yokken): exit 0; 88 birim test geçti, 12 entegrasyon testi seçilmedi; kapsama %89,20
- Son `make test-integration` (`.env` ile, `exegesis_test`): 12 passed, exit 0. Değişkensiz: 12 ERROR (`EXEGESIS_TEST_DATABASE_URL is not set`), exit 2, atlama yok
- CI adımlarının yerel karşılıkları (4 Aralık, `127ad87`): gitleaks 35 commit "no leaks found" exit 0; semgrep 151 kural, 0 bulgu, exit 0 (yalnızca `src`, testler atlandı); pip-audit "No known vulnerabilities found" exit 0
- Son CI: run #7 (`e765ecd`, `docs: record day 3 CI result`) success; Gün 4 commit'leri push edilmedi (CI: push bekliyor)
- Gerçek ingest: 268 madde, 624 parça (4857: 137/291, 6502: 95/249, 6698: 36/84); ikinci koşu üçü de `skipped`; test koşusu `exegesis` veritabanını değiştirmedi (snapshot diff exit 0)
- Son eval sayıları: yok (Gün 7'de ilk ölçüm)
- Kabul maddeleri: Gün 1: 2, 6, 7, 14, 26 geçti; 10 kısmi. Gün 2: 1, 5, 11, 23, 24, 32 geçti; 4 kısmi. Gün 3: 17, 25, 28 geçti. Gün 4: 18, 22, 33 geçti; 43 kısmi; 42 açık. Kanıtlar `docs/handoff/day-0N.md`'de. Not: repo private, CI rozeti yetkili hesapla görünür

## Sıradaki
Gün 4 devam: önce Gün 3 anlat testi ikinci denemesi. Ardından `build: enforce layer contracts with import-linter` → `ci: run integration tests against pgvector service` → `docs: add ADR-0006 on layers and chunk store port` → reviewer ajanı → Gün 4 anlat testi → `docs: close day 4`. Başlamadan Docker Desktop açık mı bakılır (`docker compose ps`). Ayrıntı: `docs/handoff/day-04.md`.
