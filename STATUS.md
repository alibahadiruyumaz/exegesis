# STATUS (güncel durum)

Son güncelleme: 8 Aralık 2026, Gün 6 sürüyor. Ayrıntı, kararlar ve sonraki günlerin açık işleri: `docs/status-ek.md`.

## Şu an
- Gün: 6 (altın set şeması, eval iskeleti), 8 Aralık. Gün 5 tamamlandı: kapanış CI'ı yeşil (`day-06.md`).
- Repo: `main` = `origin/main` = `06a54e5` (Gün 6 başında). Push'u Ali GitHub Desktop'tan yapar.
- Claude Code: kullanımda (masaüstü uygulaması)
- Veritabanı: `exegesis-db-1` (pgvector 0.8.7, PostgreSQL 18) yalnızca `127.0.0.1:5432`; volume `exegesis_pgdata`; veritabanları `exegesis` (ingest) ve `exegesis_test` (testler)

## Geçerli kurallar (tam karar listesi `docs/status-ek.md`)
- Birden fazla dosyaya dokunan işte önce plan ve Ali'nin onayı; commit öncesi tam diff, `git status --short`, `make check`.
- `.env` hiçbir biçimde okunmaz; diff ve komut çıktıları ham olarak mesaj metnine konur.
- Commit: Conventional Commits konu, boş satır, `Co-Authored-By` (değişikliği yazan model).
- Kendi port'larımız için bellek içi fake serbest; mock yalnızca LLM sınırında.
- Mimari ve parçalama kararları: ADR-0001, ADR-0006.

## Açık işler (bu hafta)
- Karpathy kurallarının (`~/.claude/CLAUDE.md`) oturum davranışına etkisi Gün 5–9 (7–11 Aralık) gözlenecek; çakışma görülürse kaldırılır.
- Gün 6 açılışı: `ingest_law`'un üç karar dalı (`written`, `metadata_updated`, `skipped`) için fake depo ile birim testleri (day-04 bulgu 2'nin kalanı, bağımsız inceleme orta 2; ADR-0006 eki). Kabul 4 bu testlerle yeniden değerlendirilecek (`week-01.md`)
- 6502 md. 77 tutar tablosu: karar A (8 Aralık); ADR-0001 güncellemesi ve README'deki bilinen sınır yazılacak. Tutar sorusu dev sette cevaplanamaz.
- Gün 7–8 konuları ADR-0006 Sonuçlar'da: başlığın embedding girdisine eklenmesi (Gün 7), şema göçü (Gün 7), 1500'ü aşan 10 parça (Gün 8), FR-2 metaveri JOIN testi (Hafta 2)
- Gün 0'dan kalan: LLM API anahtarı ve bütçe kararı
- Anlat testi (haftanın mimarisi): 8 Aralık'ta içerik geçti ama notlara bakılarak cevaplandı; notsuz tekrar gün kapanışında.
- Gün 13 ve sonrasına ertelenen ve tarihsiz maddeler: `docs/status-ek.md`. Gün 7, 8, 13, 15, 17, 18, 19 açılışında okunur.

## Bilinen sorunlar
- Windows yeniden başlayınca Docker Desktop otomatik açılmıyor; container `Exited (255)` kalıyor (4 Aralık). Çözüm: Docker Desktop'ı açıp `docker compose up -d --wait db`
- Diğerleri: `docs/status-ek.md`.

## Doğrulama durumu
- Son `make check` (DB değişkenleri yokken, `5ed5c6f`): exit 0; 97 birim test geçti, 14 entegrasyon testi seçilmedi; kapsama %89,22; "Contracts: 2 kept, 0 broken."; ruff format "47 files already formatted"
- Son `make test-integration` (`.env` ile, `exegesis_test`, `f8a0575`): 14 passed, exit 0; kapsama toplam %87, `infrastructure/postgres.py` %84 (eksik 68-69, 77-78, 90-91, 139-140)
- Son eval sayıları: yok (Gün 7'de ilk ölçüm)
- Kabul maddeleri: Gün 1: 2, 6, 7, 14, 26 geçti; 10 kısmi. Gün 2: 1, 5, 11, 23, 24, 32 geçti; 4 kısmi. Gün 3: 17, 25, 28 geçti. Gün 4: 18, 22, 33, 42, 43 geçti. Gün 5: 13 geçti. Kanıtlar `docs/handoff/day-0N.md`'de; kritik maddelerin güncel durumu `docs/audit/week-01.md`. Not: repo private, CI rozeti yetkili hesapla görünür

## Sıradaki
Gün 6 (`ROADMAP.md`): karar dalı birim testleri → md. 77 (ADR-0001, README) → altın set şeması ve yükleyici → 15 soru → retrieval-only eval → izlenebilirlik tablosu; kabul 19, 56; anlat testi "Altın set nedir; dev/test ayrımı neden".
