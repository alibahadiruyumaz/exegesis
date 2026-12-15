# STATUS (güncel durum)

Son güncelleme: 15 Aralık 2026, Gün 10 (açık: soru hazırlığı ve dondurma bitti; ölçüm ve iyileştirme açık; kabul 13 ve 56 henüz ele alınmadı). Sıradaki: Gün 10'un kalanı. Ayrıntı, kararlar ve sonraki günlerin açık işleri: `docs/status-ek.md`.

Gün 9: C (madde bazlı + hibrit) dev sette ölçüldü ve B'nin altında çıktı; A ve B aynı altın setle yeniden ölçüldü. Ürünün varsayılan retriever'ı seçilmedi.

## Şu an
- Gün 10 (15 Aralık, açık): beş soru (q046–q050, `day-10`) Ali'nin ham metin doğrulamasıyla `verified` yazıldı; altın set 50 soru (dev 30, test 20, cevaplanamaz 10), `gold_set_sha256` `2c9225594ea2a3171b089c14cb5970706f879436862a3e763abf98c3c219f0e3`. Altın set donduruldu (tanım: `docs/eval/gold-set.md` "Dondurma", soru commit'i `6d675e6`); iyileştirme turu ve A/B/C yeniden ölçümü yapılmadı. Aşağıdaki eval sayıları ve raporlar eski sete (45 soru, `b63dcd93…`) aittir. Ayrıntı: `docs/handoff/day-10.md`.
- Gün: 9 kapandı; anlat testi "FTS ve vektör farkı, RRF": geçti (14 Aralık, iki düzeltme turu ve ipucuyla). Altın set 45 soru (dev 27, test 18). RRF (`c08028e`), `TextSearch` (`628627b`), `HybridRetriever` (`b6d850c`), `eval --config hybrid` (`4d83c86`), soru bazlı JSON rapor (`75dfa66`), raporlar (`4d80e3d`) tamam. ADR-0002 `Accepted`. Kanıtlar ve mutasyonlar: `docs/handoff/day-09.md`.
- Gün 8: kapandı (`docs/handoff/day-08.md`).
- Repo: push'u Ali GitHub Desktop'tan yapar. CI (`gh run list`, 14 Aralık): #46 `213aba9`, #51 `0dd6a76`, #52 `4d80e3d` success. Güncel durum: `git status -sb`.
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
- Test seti Gün 16'ya kadar ölçümde kullanılmaz.
- Ürünün varsayılan retriever'ı Gün 10 dev turundan sonra seçilecek (ADR-0002). Gün 10 adayları: `docs/handoff/day-09.md`.
- `tests/integration/test_ingest_fixed.py:21` başka bir test modülünü içe aktarıyor.
- Parçasız kanun için servis testi yok; `_local_embedder()` hiçbir testte çalışmıyor.
- Rapor, salt okunur ve eval mutasyonlarının ham çıktıları diskte yok; yalnızca özet sayıları var.
- Eval ve `ingest --embed-articles` tepe belleği ölçülmedi.
- Gün 10 iyileştirme turuna kaldı (yalnızca dev set; ADR-0006, 14 Aralık eki): başlığın gömme girdisine eklenmesi ve 1500 karakter eşiği / uzun parçalar. FR-2 metaveri JOIN testi (Hafta 2).
- Gün 0'dan kalan: LLM API anahtarı ve bütçe kararı
- Gün 13 ve sonrasına ertelenen ve tarihsiz maddeler: `docs/status-ek.md`. Gün 7, 8, 13, 15, 17, 18, 19 açılışında okunur.

## Bilinen sorunlar
- Windows yeniden başlayınca Docker Desktop otomatik açılmıyor; container `Exited (255)` kalıyor (4 Aralık). Çözüm: Docker Desktop'ı açıp `docker compose up -d --wait db`
- Gün 11 ilk iş: `eval/gold_set.jsonl` SHA-256 kilidi birim testi (hash `2c92…f0e3`). Sıra: önce `spec.md:69`'a tek satır (altın set hash'i testle kilitlidir), sonra test; `AGENTS.md:16` spec kapsamı dışında iş eklemeyi yasaklar. Satır sonu kontrolü (15 Aralık): `.gitattributes` yok; `git ls-files --eol eval/gold_set.jsonl` → `i/lf w/lf attr/`; `core.autocrlf=true`. Yeni bir checkout dosyayı CRLF yapabilir ve hash'i değiştirir; testin bunu nasıl ele alacağı Gün 11'de seçilir.
- `tests/unit/test_retrieval_eval.py:80-81`: iki ayrı soru da `id="q001"` taşıyor (yardımcı `item()` `:48` kimliği sabitliyor); test `QuestionResult.id` eşlemesini ayırt etmiyor. Mutasyonla doğrulanmadı.
- `src/exegesis/cli.py:229`: `hybrid` için `text_search` yoksa `ValueError` atılır; bu tür `_eval_command`'ın yakaladığı hata türlerinde yok, traceback çıkar. Yalnızca enjeksiyonla ulaşılır, gerçek CLI yolunda `PostgresTextSearch` her zaman verilir.
- `spec.md` FR-3 metni (`rrf_k`=60, derinlik 20, OR, "Aramalardan biri hata verirse tek listeye düşülmez") `4d83c86` ile (14 Aralık, `feat: add the hybrid eval config`) eklendi. Ali'nin bu metin değişikliğine onayı repoda kayıtlı bulunamadı: belirsiz. `docs/handoff/day-09.md:17,20` yalnızca `spec.md` FR-3 ve FR-8'in o adımın içeriği olduğunu yazar.
- Diğerleri: `docs/status-ek.md`.

## Doğrulama durumu
- Son yerel `make check` (14 Aralık, `4d80e3d`): 477 passed (kapsama %90,01), çıkış 0. Son `make test-integration` (`75dfa66` içeriği; sonrasında kod değişmedi): 122 passed, çıkış 0. Mutasyon (Gün 9): E74–E99 ve ek mutantlar, sonuçlar `docs/handoff/day-09.md`; ham çıktılar `C:\dev\inceleme\` (repo dışı).
- Son `make test-model` (`.env` olmadan): 12 passed, 39,02 sn. Ayrıntı: ADR-0002 "Model testleri ve tolerans" eki
- Gerçek modelle `ingest --embed-articles` (14 Aralık 2026, `HEAD` `70658a5`): çıkış 0, 234,6 sn; 624 madde parçası gömülü, model `BAAI/bge-m3`, revizyon `5617a9f61b028005a4858fdac845db406aefb181`.
- Gerçek modelle elle ingest (11 Aralık 2026, `HEAD` `59fd2b8`): `uv run --env-file .env exegesis ingest --chunking fixed`, çıkış 0, süre 3m35s. Model yükleme 2,5 sn (ADR-0002'deki 9–33 sn aralığından hızlı; büyük olasılıkla dosya önbelleği, doğrulanmadı). Sabit parça: 4857 153, 6502 148, 6698 55, toplam 356; hepsi gömülü, NULL 0, boyut 1024; model `BAAI/bge-m3`, revizyon `5617a9f61b028005a4858fdac845db406aefb181`. Madde bazlı tablolar değişmedi (`skipped`). Tepe bellek ölçülmedi.
- Son eval sayıları (dev, k=5, commit `0dd6a76`, `dirty: false`, aynı `gold_set_sha256` `b63dcd93…`; ölçülen 22, cevaplanamaz 5, taslak 0):
  - A (`fixed`): Recall@5 0.7955, MRR@5 0.6288. Rapor: `eval/reports/fixed-dev-20261214T152844Z-0dd6a76.{json,md}`
  - B (`article`): Recall@5 0.7955, MRR@5 0.6227. Rapor: `eval/reports/article-dev-20261214T153216Z-0dd6a76.{json,md}`
  - C (`hybrid`): Recall@5 0.6136, MRR@5 0.4386. Rapor: `eval/reports/hybrid-dev-20261214T153238Z-0dd6a76.{json,md}`
  - n=22 küçük; A ile B arasında üstünlük iddiası yapılmaz. C'nin B'den farkı: ADR-0002 "Hibrit arama sonucu" eki.
  - Gün 8 sayıları eski altın sete aittir (`59acfeea…`) ve bunlarla karşılaştırılamaz.
- Kabul maddeleri: Gün 1: 2, 6, 7, 14, 26 geçti; 10 kısmi. Gün 2: 1, 5, 11, 23, 24, 32 geçti. Gün 3: 17, 25, 28 geçti. Gün 4: 18, 22, 33, 42, 43 geçti. Gün 5: 13 geçti. Gün 6: 19 kısmi; kabul 4 Kısmi → Geçti (CI #17, `c195e7d`). Gün 7: 56 geçti (`eval/reports/fixed-dev-20261211T122919Z-4159331.json`). Gün 8: 56 geçti (yukarıdaki A ve B raporları); 13 geçti (bağımsız `reviewer`, `63fbb6f..ebdccad`; bloklayıcı yok, bulgular işlendi, `docs/handoff/day-08.md`). Gün 9: 28 geçti (üç ADR de `Accepted`); 56 geçti (yukarıdaki A, B, C raporları). Kanıtlar `docs/handoff/day-0N.md`'de; kritik maddelerin güncel durumu `docs/audit/week-01.md`. Not: repo private, CI rozeti yetkili hesapla görünür

## Sıradaki
Gün 10 (`ROADMAP.md`): "Altın set dondurma + iyileştirme turu (yalnızca dev set)"; altın set 50 soru (dev 30 / test 20); kabul 13, 56; anlat testi "Dev sete aşırı uyum nedir".
