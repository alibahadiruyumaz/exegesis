# STATUS (güncel durum)

Son güncelleme: 8 Aralık 2026, Gün 6 kapanışı. Ayrıntı, kararlar ve sonraki günlerin açık işleri: `docs/status-ek.md`.

## Şu an
- Gün: 6 (altın set şeması, eval iskeleti), 8 Aralık: hedefler karşılandı, 15 soru `verified` (9 dev, 6 test); ölçüm yapılmadı. Gün, push sonrası CI yeşil olunca tamamlanmış sayılır. Ayrıntı: `docs/handoff/day-06.md`.
- Repo: `origin/main` = `06a54e5`; Gün 6 commit'leri push bekliyor, CI'da koşmadı. Push'u Ali GitHub Desktop'tan yapar.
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
- **Gün 7:** ölçümden önce 6 yeni dev sorusu yazılıp doğrulanacak (ilk ölçüm 15 dev); ayrıca 4 yeni test sorusu yazılıp doğrulanacak (ROADMAP: Gün 7 sonunda 25 soru). Test seti Gün 16'ya kadar ölçümde kullanılmaz.
- Gün 6 push'unun CI sonucu `day-06.md`'ye yazılacak; yeşilse kabul 4 yeniden değerlendirilecek (`week-01.md`)
- Gün 7–8 konuları ADR-0006 Sonuçlar'da: başlığın embedding girdisine eklenmesi (Gün 7), şema göçü (Gün 7), 1500'ü aşan 10 parça (Gün 8), FR-2 metaveri JOIN testi (Hafta 2)
- Gün 0'dan kalan: LLM API anahtarı ve bütçe kararı
- Gün 13 ve sonrasına ertelenen ve tarihsiz maddeler: `docs/status-ek.md`. Gün 7, 8, 13, 15, 17, 18, 19 açılışında okunur.

## Bilinen sorunlar
- Windows yeniden başlayınca Docker Desktop otomatik açılmıyor; container `Exited (255)` kalıyor (4 Aralık). Çözüm: Docker Desktop'ı açıp `docker compose up -d --wait db`
- Diğerleri: `docs/status-ek.md`.

## Doğrulama durumu
- Son `make check` (DB değişkenleri yokken, `3d6b983`): exit 0; 172 birim test geçti, 14 entegrasyon testi seçilmedi; kapsama %94,39; "Contracts: 2 kept, 0 broken."; ruff format "59 files already formatted"
- Son `make test-integration` (`.env` ile, `exegesis_test`, `f8a0575`): 14 passed, exit 0; kapsama toplam %87, `infrastructure/postgres.py` %84 (eksik 68-69, 77-78, 90-91, 139-140)
- Son eval sayıları: yok (Gün 7'de ilk ölçüm)
- Kabul maddeleri: Gün 1: 2, 6, 7, 14, 26 geçti; 10 kısmi. Gün 2: 1, 5, 11, 23, 24, 32 geçti; 4 kısmi. Gün 3: 17, 25, 28 geçti. Gün 4: 18, 22, 33, 42, 43 geçti. Gün 5: 13 geçti. Gün 6: 19 ve 56 kısmi. Kanıtlar `docs/handoff/day-0N.md`'de; kritik maddelerin güncel durumu `docs/audit/week-01.md`. Not: repo private, CI rozeti yetkili hesapla görünür

## Sıradaki
Gün 7 (`ROADMAP.md`): 6 yeni dev sorusunun yazılıp doğrulanması → baseline A (sabit bölme + vektör) → ilk Recall@5 ve MRR; altın set 25 soru; kabul 56; anlat testi "Embedding ve cosine benzerlik, Recall@k".
