# STATUS (güncel durum)

Son güncelleme: 7 Aralık 2026, Gün 5 kapanış commit'i (CI bekliyor).

## Şu an
- Gün: 5 (Hafta 1 denetimi), 7 Aralık. Kapanış commit'i atıldı; Gün 5, bu commit'in CI'ı yeşil görülünce tamamlanmış sayılır (Gün 4 kuralı).
- Repo: `main` dalı `5ed5c6f` + bu commit; `origin/main` `f8a0575`. Push edilmemiş 6 commit (5 düzeltme + bu commit).
- CI: son koşu #15 (`f8a0575`, `build: report coverage in integration tests`) success; toplam 35s, iş başına süre alınmadı. Push'u Ali GitHub Desktop'tan yapar.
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
- (Gün 4, Gün 5'te güncellendi) Katmanlar: `ChunkStore` arayüzü ve `StorageError` `ingestion/ports.py`'de (`19079c0`), PostgreSQL uygulaması `infrastructure/postgres.py`'de; somut depoyu yalnızca `cli.py` kurar (composition root). Sürücü hataları yalnızca `StorageError` olarak dışarı çıkar (sabit metin + sınıf adı + SQLSTATE, `from None`)
- (Gün 4) import-linter: `layers` (`containers = ["exegesis"]`, `exhaustive = true`, `cli | api` kardeş) ve `forbidden` (çekirdek → psycopg, fastapi, uvicorn); `make arch` = `lint-imports --no-cache`
- (Gün 4) Idempotency: `text_sha256` + `chunk_set_hash`; durumlar `written` / `metadata_updated` / `skipped`; parça eşiği 1500 karakter (geçici)
- (Gün 4) `fikra_no` "(n) " önekinden türetilir; baştaki tek işaret satırı fıkra 1 ile birleşir (kural 4)
- (Gün 4) `kaynak_tarihi` = `indirme_tarihi` (`spec.md` FR-2)
- (Gün 4, Gün 5'te güncellendi) Test izolasyonu: entegrasyon testleri yalnızca `EXEGESIS_TEST_DATABASE_URL` kullanır; guard değişken yoksa, URL'de host veya port yoksa (tanımlıysa ingest URL'si için de; `008409e`), ad `_test` ile bitmiyorsa veya ingest veritabanıyla aynı host, port ve veritabanını gösteriyorsa (localhost, 127.0.0.1, ::1 aynı sayılır) hata verir, atlamaz. `make check` veritabanısızdır; `make test-integration` ayrıdır
- (Gün 4) Süreç: birden fazla dosyaya dokunan commit'te plan gösterilir, Ali'nin onayı olmadan repoya yazılmaz; commit öncesi tam diff, `git status --short`, `make check` (`day-04.md` "Süreç önlemi")
- (6 Aralık) Kullanıcı düzeyinde `~/.claude/CLAUDE.md` oluşturuldu (Karpathy davranış kuralları; kaynak andrej-karpathy-skills; dosyadaki ifade: "Lisans: MIT (README ve plugin.json beyanı; repoda LICENSE dosyası yok)"). Ali'nin kuralı: proje kurallarıyla (AGENTS.md, CLAUDE.md) çakışırsa proje kuralları uygulanır; Claude Code bu önceliği otomatik sağlamaz, çakışma görülürse bildirilir. Repoya dosya eklenmedi.
- (Gün 5) Test dublörleri: kendi port'larımız için bellek içi fake serbest (durum doğrulaması); mock (çağrı kaydı/doğrulaması) yalnızca LLM sınırında (ADR-0006 eki, AGENTS.md "Test kuralları"; `88d2a7d`)
- (Gün 5) Kapsama: `make test` kapısı %70 (değişmedi); `make test-integration` kapsama raporu basar (`term-missing`), eşik yok, kapı değil (`f8a0575`)
- (Gün 5) Reviewer araç kısıtı: ajana `Write` verilmedi, oturum kaydıyla kanıtlı (kırmızı yol, sonuç B)
- (Gün 5) Süreç: `.env` hiçbir biçimde okunmaz (yalnızca `AGENTS.md`'de belgelenmiş `--env-file .env` komutları); diff ve komut çıktıları elle yeniden yazılmaz, ham olarak mesaj metnine konur
- (Gün 5) Hafta 1 kritik madde denetimi: `docs/audit/week-01.md` (7 Geçti, 3 Kısmi, 4 Bekliyor, 2 Uygulanamaz)

## Açık işler
- Karpathy kurallarının (`~/.claude/CLAUDE.md`) oturum davranışına etkisi Gün 5–9 (7–11 Aralık) gözlenecek; çakışma görülürse kaldırılır.
- Gün 6 açılışı: `ingest_law`'un üç karar dalı (`written`, `metadata_updated`, `skipped`) için fake depo ile birim testleri (day-04 bulgu 2'nin kalanı, bağımsız inceleme orta 2; ADR-0006 eki). Kabul 4 bu testlerle yeniden değerlendirilecek (`week-01.md`)
- `infrastructure/postgres.py`: üç `except psycopg.Error` dalı hiçbir testte çalışmıyor (77-78 `apply_schema`, 90-91 `stored_hashes`, 139-140 `update_law_metadata`); birim %47, entegrasyon %84 (iki rapor ayrı)
- reviewer ajanının araç tanımında `tools:` satırında olmayan `advisor` (advisor_20260301, defer_loading) var; ne yaptığı doğrulanamadı; bağımsız incelemede reviewer'ın araç çağrıları oturum kaydından yeniden sayılacak. (7 Aralık incelemesinde sunuldu, çağrılmadı)
- ruff 0.17.6 format --check .md dosyalarını da sayıyor (31 py + 16 md = 47); Markdown'da neyi biçimlendirdiği doğrulanmadı. ruff format çalıştırılırsa doküman diff'i ayrıca kontrol edilir.
- gitleaks `git` kipi 49 commit taradığını söylüyor, `rev-list` 50 (kök commit ayrıca tarandı, temiz); nedeni belirlenmedi (`week-01.md` Notlar)
- Bağımsız inceleme küçük 3: kapsama eşiği (%70) gerekçesi (Gün 15)
- Bağımsız inceleme küçük 6: test guard'ının `hostaddr` / `PGHOSTADDR` sınırı (Gün 13)
- Bağımsız inceleme küçük 7: kabul 25 yeniden sayım (Gün 15)
- 4857 Ek 1: kapanış satırı sınırının somut örneği (resmî fıkra 2, bizde 3); sezgiyle bulunan 10 madde arasında olup olmadığı doğrulanmadı
- semgrep `tests/` klasörünü taramıyor: CI komutu `src tests` verse de semgrep'in varsayılan `.semgrepignore`'u test dosyalarını atlıyor (7 Aralık yerel koşu: 18 dosya tarandı, 16 atlandı). Düzeltme kararı yok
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
- Gün 6 açılışı: 5. konu (haftanın mimarisi) notsuz, ipucusuz tekrar.

## Bilinen sorunlar
- Windows yeniden başlayınca Docker Desktop otomatik açılmıyor; container `Exited (255)` kalıyor (4 Aralık). Çözüm: Docker Desktop'ı açıp `docker compose up -d --wait db`
- Bugün boş geçen sözleşme kuralları: `evaluation`, `generation`, `retrieval` boş paket olduğu ve `src`'de uvicorn import'u olmadığı için bu kurallar şu an bir şey denetlemiyor
- Çok kanunlu ingest tek transaction değil: bir kanunda hata olursa önceki kanunlar yazılmış kalır (yeniden çalıştırmak güvenli; ADR-0006)
- `exegesis ingest`'te `SourceError`, `ParseError`, `StorageError` dışındaki beklenmeyen hatalar traceback ile çıkar (kabul 41 ile ele alınacak)
- `SourceError` mesajı dosya yolunu bilerek gösterir (`source.py:33, 35, 40, 55, 68, 70`); CLI stderr'i, istemci yanıtı değil
- semgrep test dosyalarını taramıyor (yukarıda, Açık işler)
- `httpx2-jsfetch` doğrulanamadı (PyPI kaydında kaynak adresi yok); yalnızca emscripten için, kurulmuyor ve pip-audit'te taranmıyor
- semgrep `p/python` kural seti sürümlenmedi
- `uv_build` kilitte değil; yalnızca `pyproject.toml` aralığıyla sınırlı
- Güvenlik kapılarının kırmızı yolu CI'da denenmedi

## Doğrulama durumu
- Son `make check` (DB değişkenleri yokken, `5ed5c6f`): exit 0; 97 birim test geçti, 14 entegrasyon testi seçilmedi; kapsama %89,22; "Contracts: 2 kept, 0 broken."; ruff format "47 files already formatted"
- Son `make test-integration` (`.env` ile, `exegesis_test`, `f8a0575`): 14 passed, exit 0; kapsama toplam %87, `infrastructure/postgres.py` %84 (eksik 68-69, 77-78, 90-91, 139-140)
- Hafta 1 denetimi (7 Aralık, HEAD `b6abfb3`, `docs/audit/week-01.md`): gitleaks `git` kipi "no leaks found"; semgrep 151 kural, 0 bulgu (18 dosya); pip-audit "No known vulnerabilities found"; hepsi exit 0
- Bağımsız inceleme (7 Aralık, yeni oturum, HEAD `f8a0575`): kritik 0, orta 3, küçük 7; day-04 bulgu 5, 6, 9 kapandı, bulgu 2 kısmen. Reviewer araç sayımı: 47 çağrı (Read 39, Grep 8), yazma/komut 0, is_error 0, yasaklı yol okunmadı
- Bulgu 2 mutasyon kanıtı (klon, M1–M4): her mutasyon beklenen testte kırmızı, geri alınınca 14 passed (`day-05.md`)
- CI: #8–#14 (`day-04.md`); #15 `f8a0575` success (toplam 35s, iş başına süre alınmadı)
- Gerçek ingest: 268 madde, 624 parça (4857: 137/291, 6502: 95/249, 6698: 36/84); ikinci koşu üçü de `skipped` (4–5 Aralık; Gün 5'te yeniden çalıştırılmadı)
- Son eval sayıları: yok (Gün 7'de ilk ölçüm)
- Kabul maddeleri: Gün 1: 2, 6, 7, 14, 26 geçti; 10 kısmi. Gün 2: 1, 5, 11, 23, 24, 32 geçti; 4 kısmi. Gün 3: 17, 25, 28 geçti. Gün 4: 18, 22, 33, 42, 43 geçti. Gün 5: 13 geçti. Kanıtlar `docs/handoff/day-0N.md`'de; kritik maddelerin güncel durumu `docs/audit/week-01.md`. Not: repo private, CI rozeti yetkili hesapla görünür

## Sıradaki
Gün 6 (`ROADMAP.md`): Altın set şeması, eval iskeleti; 15 doğrulanmış soru, retrieval-only eval, izlenebilirlik tablosu başlangıcı; kabul 19, 56; anlat testi "Altın set nedir; dev/test ayrımı neden". Açılışta önce: Gün 5 kapanış CI'ı (yeşil değilse Gün 5 kapanmaz), sonra üç karar dalının birim testleri (Açık işler). Başlamadan Docker Desktop açık mı bakılır (`docker compose ps`).
