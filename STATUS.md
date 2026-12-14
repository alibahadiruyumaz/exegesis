# STATUS (güncel durum)

Son güncelleme: 14 Aralık 2026, Gün 8 (kapandı; kabul 56 ve 13 geçti; anlat testi yapıldı). Sıradaki: Gün 9. Ayrıntı, kararlar ve sonraki günlerin açık işleri: `docs/status-ek.md`.

Gün 8: B (madde bazlı + vektör) dev sette ölçüldü, A aynı altın setle yeniden ölçüldü. Son bakılan CI: `ebdccad`, koşu 49246903440: check, security, integration yeşil.

## Şu an
- Gün: 8 kapandı; anlat testi "Parçalama retrieval'ı nasıl etkiler" iki düzeltme turu ve ipucuyla geçti (14 Aralık 2026). Altın set 35 soru (dev 21, test 14). `ingest --embed-articles` (`14aceb8`, `73ccf31`), madde araması (`3cdea69`), `eval --config article` (`70658a5`), raporlar (`ebdccad`) tamam. Kapanışta `--chunking fixed` için test (`5e4f94f`) ve yorum düzeltmeleri (`034bde7`) commit edildi.
- (iii-b) kanıtı: mutasyon E1–E10, E12–E15, E7f, E4b, E7b; 17/17 öldü (E11 numarası kullanılmadı). E4 kimlik assert'ine ulaşmadan (`StorageError`), E7 karşılaştırma yapılmadan (`ValueError`) düşmüştü; bu iki assert E4b ve E7b ile kanıtlandı. Açık: servis düzeyinde parçasız kanun testi yok (`BgeM3Embedder` boş listede modeli yüklemeden `[]` döner, `test_bge_m3.py:163`); `_local_embedder()` hiçbir testte çalışmıyor.
- (iv) kanıtı: mutasyon E16–E31, E29b, E29c, E27b; 19/19 öldü. E27 assert'e ulaşmadan (`ValueError`) düşmüştü; E27b (iki değişiklik) `[1]` assert'ini kanıtladı. E29c sızıntı testinin "dimensions" assert'ini kanıtladı. E11 numarası kullanılmadı. Açık: `tests/integration/test_ingest_fixed.py:21` başka bir test modülünü içe aktarıyor (önceden var).
- Repo: push'u Ali GitHub Desktop'tan yapar. 14 Aralık'ta bakıldı: `63fbb6f`, `14aceb8`, `73ccf31`, `28388cd`, `3cdea69`, `70658a5`, `ebdccad` CI koşuları `success`. Güncel durum: `git status -sb`.
- Claude Code: kullanımda (masaüstü uygulaması)
- Veritabanı: `exegesis-db-1` (pgvector 0.8.7, PostgreSQL 18) yalnızca `127.0.0.1:5432`; volume `exegesis_pgdata`; veritabanları `exegesis` (ingest) ve `exegesis_test` (testler). `exegesis`'te madde parçaları 624 (NULL gömme 0), sabit parçalar 356 (11 Aralık).

## Geçerli kurallar (tam karar listesi `docs/status-ek.md`)
- Birden fazla dosyaya dokunan işte önce plan ve Ali'nin onayı; commit öncesi tam diff, `git status --short`, `make check`.
- `.env` hiçbir biçimde okunmaz; diff ve komut çıktıları ham olarak mesaj metnine konur.
- Commit: Conventional Commits konu, boş satır, `Co-Authored-By` (değişikliği yazan model).
- Kendi port'larımız için bellek içi fake serbest; mock yalnızca LLM sınırında.
- Mimari ve parçalama kararları: ADR-0001, ADR-0006.

## Açık işler (bu hafta)
- Karpathy kurallarının (`~/.claude/CLAUDE.md`) oturum davranışına etkisi Gün 5–9 (7–11 Aralık) gözlenecek; çakışma görülürse kaldırılır.
- **Gün 8 kapandı.** Test seti Gün 16'ya kadar ölçümde kullanılmaz.
- Eval raporlarında soru bazlı sonuç yok (A/B soru bazlı tablo repo dışı geçici betikten; `day-08.md` "Kabul edilen sınır").
- `tests/integration/test_ingest_fixed.py:21` başka bir test modülünü içe aktarıyor.
- Parçasız kanun için servis testi yok.
- Rapor, salt okunur ve eval mutasyonlarının ham çıktıları diskte yok; yalnızca özet sayıları var.
- Eval ve `ingest --embed-articles` tepe belleği ölçülmedi.
- Gün 10 iyileştirme turuna kaldı (yalnızca dev set; ADR-0006, 14 Aralık eki): başlığın gömme girdisine eklenmesi ve 1500 karakter eşiği / uzun parçalar. FR-2 metaveri JOIN testi (Hafta 2).
- Gün 0'dan kalan: LLM API anahtarı ve bütçe kararı
- Gün 13 ve sonrasına ertelenen ve tarihsiz maddeler: `docs/status-ek.md`. Gün 7, 8, 13, 15, 17, 18, 19 açılışında okunur.

## Bilinen sorunlar
- Windows yeniden başlayınca Docker Desktop otomatik açılmıyor; container `Exited (255)` kalıyor (4 Aralık). Çözüm: Docker Desktop'ı açıp `docker compose up -d --wait db`
- Diğerleri: `docs/status-ek.md`.

## Doğrulama durumu
- Son yerel `make check` / `make test-integration` (14 Aralık, Gün 8 kapanış içeriği): 430 passed (kapsama %90,21) / 95 passed, ikisi de çıkış 0. Son bakılan CI: `ebdccad` `check`, `security`, `integration` yeşil (koşu 49246903440). Mutasyon (Gün 8): E57–E73 ve ek mutantlar, sonuçlar `docs/handoff/day-08.md`; ham çıktılar `C:\dev\inceleme\` (repo dışı).
- Son `make test-model` (`.env` olmadan): 12 passed, 39,02 sn. Ayrıntı: ADR-0002 "Model testleri ve tolerans" eki
- Gerçek modelle `ingest --embed-articles` (14 Aralık 2026, `HEAD` `70658a5`): çıkış 0, 234,6 sn; 624 madde parçası gömülü, model `BAAI/bge-m3`, revizyon `5617a9f61b028005a4858fdac845db406aefb181`.
- Gerçek modelle elle ingest (11 Aralık 2026, `HEAD` `59fd2b8`): `uv run --env-file .env exegesis ingest --chunking fixed`, çıkış 0, süre 3m35s. Model yükleme 2,5 sn (ADR-0002'deki 9–33 sn aralığından hızlı; büyük olasılıkla dosya önbelleği, doğrulanmadı). Sabit parça: 4857 153, 6502 148, 6698 55, toplam 356; hepsi gömülü, NULL 0, boyut 1024; model `BAAI/bge-m3`, revizyon `5617a9f61b028005a4858fdac845db406aefb181`. Madde bazlı tablolar değişmedi (`skipped`). Tepe bellek ölçülmedi.
- Son eval sayıları (dev, k=5, commit `70658a5`, `dirty: false`, aynı `gold_set_sha256` `59acfeea…`; ölçülen 17, cevaplanamaz 4, taslak 0):
  - A (`fixed`): Recall@5 0.7941, MRR@5 0.6176. Rapor: `eval/reports/fixed-dev-20261214T083717Z-70658a5.{json,md}`
  - B (`article`): Recall@5 0.8235, MRR@5 0.5706. Rapor: `eval/reports/article-dev-20261214T083731Z-70658a5.{json,md}`
  - n=17 küçük; bu farklar bir üstünlük iddiasına yetmez.
- Kabul maddeleri: Gün 1: 2, 6, 7, 14, 26 geçti; 10 kısmi. Gün 2: 1, 5, 11, 23, 24, 32 geçti. Gün 3: 17, 25, 28 geçti. Gün 4: 18, 22, 33, 42, 43 geçti. Gün 5: 13 geçti. Gün 6: 19 kısmi; kabul 4 Kısmi → Geçti (CI #17, `c195e7d`). Gün 7: 56 geçti (`eval/reports/fixed-dev-20261211T122919Z-4159331.json`). Gün 8: 56 geçti (yukarıdaki A ve B raporları); 13 geçti (bağımsız `reviewer`, `63fbb6f..ebdccad`; bloklayıcı yok, bulgular işlendi, `docs/handoff/day-08.md`). Kanıtlar `docs/handoff/day-0N.md`'de; kritik maddelerin güncel durumu `docs/audit/week-01.md`. Not: repo private, CI rozeti yetkili hesapla görünür

## Sıradaki
Gün 9 (`ROADMAP.md`): "C: hibrit (FTS + vektör + RRF)"; bitişte "C sayıları, altın set 45 soru (ölçüm: 27 dev), ADR-0002"; kabul 28, 56; anlat testi "FTS ve vektör farkı, RRF".
