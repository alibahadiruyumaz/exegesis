# STATUS (güncel durum)

Son güncelleme: 9 Aralık 2026, Gün 7 (altın set 25 soru verified). Ayrıntı, kararlar ve sonraki günlerin açık işleri: `docs/status-ek.md`.

## Şu an
- Gün: 7 (soru genişletme tamam; baseline A ve ilk ölçüm sırada), 9 Aralık. Gün 6 tamamlandı: 15 soru `verified` (9 dev, 6 test), ölçüm yapılmadı; CI #17 (`c195e7d`) success. Ayrıntı: `docs/handoff/day-06.md`.
- Repo: push'u Ali GitHub Desktop'tan yapar; yerel `main` `origin/main`'den önde olabilir. Güncel durum: `git status -sb`.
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
- **Gün 7:** altın set 25 soru `verified` (dev 15, test 10; `c50ea57`). Kalan: baseline A ve ilk ölçüm (15 dev). Test seti Gün 16'ya kadar ölçümde kullanılmaz.
- Gün 8 ve sonrası konuları ADR-0006'da: başlığın embedding girdisine eklenmesi (Gün 8, B ile ölçülür), 1500'ü aşan 10 parça (Gün 8), FR-2 metaveri JOIN testi (Hafta 2). Sabit parçalar için şema kararı verildi: ayrı `chunks_fixed` tablosu (ADR-0006 eki).
- Gün 0'dan kalan: LLM API anahtarı ve bütçe kararı
- Gün 13 ve sonrasına ertelenen ve tarihsiz maddeler: `docs/status-ek.md`. Gün 7, 8, 13, 15, 17, 18, 19 açılışında okunur.

## Bilinen sorunlar
- Windows yeniden başlayınca Docker Desktop otomatik açılmıyor; container `Exited (255)` kalıyor (4 Aralık). Çözüm: Docker Desktop'ı açıp `docker compose up -d --wait db`
- Diğerleri: `docs/status-ek.md`.

## Doğrulama durumu
- Son `make check` (`.env` yüklenmeden, `ad51d96` itibarıyla; `.venv` ve grupsuz `ci2-venv`): exit 0; 274 test geçti, 25 test seçilmedi (14 entegrasyon, 11 model); kapsama %95,50; "Contracts: 2 kept, 0 broken."; ruff format "69 files already formatted"; mypy "no issues found in 24 source files"
- Son `make test-model` (çalışma ağacı, `ad51d96` ile aynı kod; sonradan yalnızca bir yorum ve `AGENTS.md` değişti): 11 passed, 26,46 sn, exit 0. Ayrıntı, mutasyon tablosu ve `BATCH_TOLERANCE` 1e-5 kararı (Ali): ADR-0002 "Model testleri ve tolerans" eki
- Son `make test-integration` (`.env` ile, `exegesis_test`, `f8a0575`): 14 passed, exit 0; kapsama toplam %87, `infrastructure/postgres.py` %84 (eksik 68-69, 77-78, 90-91, 139-140). CI #17 (`c195e7d`) `integration` işi: 14 passed
- Son eval sayıları: yok (Gün 7'de ilk ölçüm)
- Kabul maddeleri: Gün 1: 2, 6, 7, 14, 26 geçti; 10 kısmi. Gün 2: 1, 5, 11, 23, 24, 32 geçti. Gün 3: 17, 25, 28 geçti. Gün 4: 18, 22, 33, 42, 43 geçti. Gün 5: 13 geçti. Gün 6: 19 ve 56 kısmi; kabul 4 Kısmi → Geçti (CI #17, `c195e7d`). Kanıtlar `docs/handoff/day-0N.md`'de; kritik maddelerin güncel durumu `docs/audit/week-01.md`. Not: repo private, CI rozeti yetkili hesapla görünür

## Sıradaki
Gün 7 (`ROADMAP.md`): baseline A (sabit bölme + vektör) → ilk Recall@5 ve MRR; kabul 56; anlat testi "Embedding ve cosine benzerlik, Recall@k".
