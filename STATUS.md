# STATUS (güncel durum)

Son güncelleme: 11 Aralık 2026, Gün 7 (devam ediyor; kabul 56 açık). Ayrıntı, kararlar ve sonraki günlerin açık işleri: `docs/status-ek.md`.

(iv) tamam (`7d1a0dc`): `VectorRetriever` ve `PgVectorSearch`; henüz hiçbir komut kullanmıyor. Eval raporu (`c75ce50`) ve salt okunur bağlantı (`8592df1`) tamam; CLI henüz yok.

## Şu an
- Gün: 7. Altın set 25 soru `verified` (dev 15, test 10). Baseline A: sabit parça depolama, ingest ve gömme tamam (`0464add`, `0233a7b`, `6b63bd2`, `0ac35e0`), vektör araması tamam (`7d1a0dc`), gerçek modelle elle ingest tamam (11 Aralık); sırada eval komutu, ilk ölçüm.
- (iii-b) kanıtı: mutasyon E1–E10, E12–E15, E7f, E4b, E7b; 17/17 öldü (E11 numarası kullanılmadı). E4 kimlik assert'ine ulaşmadan (`StorageError`), E7 karşılaştırma yapılmadan (`ValueError`) düşmüştü; bu iki assert E4b ve E7b ile kanıtlandı. Açık: servis düzeyinde parçasız kanun testi yok (`BgeM3Embedder` boş listede modeli yüklemeden `[]` döner, `test_bge_m3.py:163`); `_local_embedder()` hiçbir testte çalışmıyor.
- (iv) kanıtı: mutasyon E16–E31, E29b, E29c, E27b; 19/19 öldü. E27 assert'e ulaşmadan (`ValueError`) düşmüştü; E27b (iki değişiklik) `[1]` assert'ini kanıtladı. E29c sızıntı testinin "dimensions" assert'ini kanıtladı. E11 numarası kullanılmadı. Açık: `tests/integration/test_ingest_fixed.py:21` başka bir test modülünü içe aktarıyor (önceden var).
- Repo: push'u Ali GitHub Desktop'tan yapar; `8592df1`'e kadar push'landı; `7d1a0dc` (CI #33), `59fd2b8` (CI #34) ve `8592df1` (koşu 48750783256: check, security, integration) yeşil; `33459b9` ve `c75ce50`'nin ayrı koşusu yok. Güncel durum: `git status -sb`.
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
- **Gün 7:** kalan: eval komutu, baseline A ilk ölçüm (15 dev; kabul 56). Test seti Gün 16'ya kadar ölçümde kullanılmaz.
- Gün 8 ve sonrası konuları ADR-0006'da: başlığın embedding girdisine eklenmesi (Gün 8, B ile ölçülür), 1500'ü aşan 10 parça (Gün 8), FR-2 metaveri JOIN testi (Hafta 2). Sabit parçalar için şema kararı verildi: ayrı `chunks_fixed` tablosu (ADR-0006 eki).
- Gün 0'dan kalan: LLM API anahtarı ve bütçe kararı
- Gün 13 ve sonrasına ertelenen ve tarihsiz maddeler: `docs/status-ek.md`. Gün 7, 8, 13, 15, 17, 18, 19 açılışında okunur.

## Bilinen sorunlar
- Windows yeniden başlayınca Docker Desktop otomatik açılmıyor; container `Exited (255)` kalıyor (4 Aralık). Çözüm: Docker Desktop'ı açıp `docker compose up -d --wait db`
- Diğerleri: `docs/status-ek.md`.

## Doğrulama durumu
- Son yeşil birim testleri (`8592df1` içeriği): 378 birim (eval raporu testleri 27); CI `check` işi yeşil (koşu 48750783256). Kapsama ve mypy dosya sayısı bu içerik için kaydedilmedi. Mutasyon: eval raporu 14/14, salt okunur bağlantı 6/6 (E53 yeni birim testte assert ile öldü). Önceki adımların ham mutasyon çıktıları: `C:\dev\inceleme\mutation-output-*.txt` (repo dışı); rapor ve salt okunur mutantlarının çıktısı orada yok.
- Son `make test-model` (`.env` olmadan): 12 passed, 39,02 sn. Ayrıntı: ADR-0002 "Model testleri ve tolerans" eki
- Son entegrasyon testleri (`8592df1` içeriği): 59 entegrasyon; CI `integration` işi yeşil (koşu 48750783256). CI #27 (`e8c46d7`) yeşil; `0464add` (CI #28), `0233a7b`, `6b63bd2` ve `0ac35e0` (CI #32) CI yeşil
- Gerçek modelle elle ingest (11 Aralık 2026, `HEAD` `59fd2b8`): `uv run --env-file .env exegesis ingest --chunking fixed`, çıkış 0, süre 3m35s. Model yükleme 2,5 sn (ADR-0002'deki 9–33 sn aralığından hızlı; büyük olasılıkla dosya önbelleği, doğrulanmadı). Sabit parça: 4857 153, 6502 148, 6698 55, toplam 356; hepsi gömülü, NULL 0, boyut 1024; model `BAAI/bge-m3`, revizyon `5617a9f61b028005a4858fdac845db406aefb181`. Madde bazlı tablolar değişmedi (`skipped`). Tepe bellek ölçülmedi.
- Son eval sayıları: yok (Gün 7'de ilk ölçüm)
- Kabul maddeleri: Gün 1: 2, 6, 7, 14, 26 geçti; 10 kısmi. Gün 2: 1, 5, 11, 23, 24, 32 geçti. Gün 3: 17, 25, 28 geçti. Gün 4: 18, 22, 33, 42, 43 geçti. Gün 5: 13 geçti. Gün 6: 19 ve 56 kısmi; kabul 4 Kısmi → Geçti (CI #17, `c195e7d`). Kanıtlar `docs/handoff/day-0N.md`'de; kritik maddelerin güncel durumu `docs/audit/week-01.md`. Not: repo private, CI rozeti yetkili hesapla görünür

## Sıradaki
Gün 7 (`ROADMAP.md`): "Baseline A: sabit bölme + vektör"; bitişte "İlk Recall@5 ve MRR, altın set 25 soru (ölçüm: 15 dev)"; kabul 56; anlat testi "Embedding ve cosine benzerlik, Recall@k".

Sıradaki adım: Adım 3, `exegesis eval --config fixed` CLI (henüz yazılmadı).
