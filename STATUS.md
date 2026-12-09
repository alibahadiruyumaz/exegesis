# STATUS (güncel durum)

Son güncelleme: 9 Aralık 2026, Gün 7 (devam ediyor; kabul 56 açık). Ayrıntı, kararlar ve sonraki günlerin açık işleri: `docs/status-ek.md`.

**Çalışma ağacı temiz değil ve `make check` bilinçli kırmızı** ((iii-b) test-önce kırmızı durumu, commit edilmez; ayrıntı `docs/handoff/day-07.md`). Kırmızı dosyalar yalnızca yerel diskte, GitHub'da YOK.

## Şu an
- Gün: 7, 9 Aralık. Altın set 25 soru `verified` (dev 15, test 10). Baseline A: sabit parça depolama ve ingest tamam (`0464add`, `0233a7b`), gömme kimliği tamam (`6b63bd2`); sırada (iii-b) gömme + çıkış kodu 4, `PgVectorRetriever`, eval komutu, ilk ölçüm.
- (iii-b) durumu: `ports.py`'de `EmbeddedChunk` iskeleti (doğrulama yok), yeni `tests/embedder_doubles.py` ve `tests/unit/test_embedded_chunk.py`, 6 değişen test dosyası, hepsi commit edilmemiş. Birim kırmızı: 23 failed, 304 passed, 53 deselected; entegrasyon kırmızısı henüz koşulmadı. Sıradaki adım: entegrasyon kırmızısı (ayrı izinle), sonra implementasyon.
- Repo: push'u Ali GitHub Desktop'tan yapar; `0464add` (CI #28), `0233a7b` ve `6b63bd2` push'landı, CI yeşil. Güncel durum: `git status -sb`.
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
- **Gün 7:** kalan: (iii-b) kapanışı, `PgVectorRetriever`, eval komutu, baseline A ilk ölçüm (15 dev; kabul 56). Test seti Gün 16'ya kadar ölçümde kullanılmaz.
- Gün 8 ve sonrası konuları ADR-0006'da: başlığın embedding girdisine eklenmesi (Gün 8, B ile ölçülür), 1500'ü aşan 10 parça (Gün 8), FR-2 metaveri JOIN testi (Hafta 2). Sabit parçalar için şema kararı verildi: ayrı `chunks_fixed` tablosu (ADR-0006 eki).
- Gün 0'dan kalan: LLM API anahtarı ve bütçe kararı
- Gün 13 ve sonrasına ertelenen ve tarihsiz maddeler: `docs/status-ek.md`. Gün 7, 8, 13, 15, 17, 18, 19 açılışında okunur.

## Bilinen sorunlar
- Windows yeniden başlayınca Docker Desktop otomatik açılmıyor; container `Exited (255)` kalıyor (4 Aralık). Çözüm: Docker Desktop'ı açıp `docker compose up -d --wait db`
- Diğerleri: `docs/status-ek.md`.

## Doğrulama durumu
- Son yeşil `make check` (`6b63bd2` içeriği, DB değişkenleri yokken): 308 passed, 46 deselected; kapsama %92,86; "Contracts: 2 kept, 0 broken."; mypy 24 kaynak dosyada temiz; ci2-venv çıkış 0 (`.venv` çıkış kodu yakalanmadı). Şu an çalışma ağacında kırmızı (yukarıda).
- Son `make test-model` (`.env` olmadan): 12 passed, 38,88 sn. Ayrıntı: ADR-0002 "Model testleri ve tolerans" eki
- Son `make test-integration` (`(ii)` çalışma ağacı, `exegesis_test`): 34 passed. CI #27 (`e8c46d7`) yeşil; `0464add` (CI #28), `0233a7b` ve `6b63bd2` CI yeşil
- Son eval sayıları: yok (Gün 7'de ilk ölçüm)
- Kabul maddeleri: Gün 1: 2, 6, 7, 14, 26 geçti; 10 kısmi. Gün 2: 1, 5, 11, 23, 24, 32 geçti. Gün 3: 17, 25, 28 geçti. Gün 4: 18, 22, 33, 42, 43 geçti. Gün 5: 13 geçti. Gün 6: 19 ve 56 kısmi; kabul 4 Kısmi → Geçti (CI #17, `c195e7d`). Kanıtlar `docs/handoff/day-0N.md`'de; kritik maddelerin güncel durumu `docs/audit/week-01.md`. Not: repo private, CI rozeti yetkili hesapla görünür

## Sıradaki
Gün 7 (`ROADMAP.md`): (iii-b) kapanışı → baseline A (sabit bölme + vektör) → ilk Recall@5 ve MRR; kabul 56; anlat testi "Embedding ve cosine benzerlik, Recall@k".
