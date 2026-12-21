# STATUS (güncel durum)

Son güncelleme: 18 Aralık 2026, Gün 14 (kapandı; anlat testi geçti). Sıradaki: Gün 15 (aşağıdaki "Sıradaki"). Ayrıntı: `docs/handoff/day-14.md`; kararlar ve sonraki günlerin açık işleri: `docs/status-ek.md`.

Gün 9: C (madde bazlı + hibrit) dev sette ölçüldü ve B'nin altında çıktı; A ve B aynı altın setle yeniden ölçüldü. Gün 9'da ürünün varsayılan retriever'ı seçilmedi; Gün 10'da B seçildi (ADR-0002; geçici; test Gün 16'ya kadar ölçülmedi).

## Şu an
- Gün: 14 kapandı (18 Aralık 2026). Web arayüzü `/ui/` (`044c274`, `dee0dbd`), CSP ve nosniff (`8ea56e0`), düşmanca yük testleri (`208b06b`), elle doğrulama aracı (`52a8faf`), ADR-0008 `Accepted` (`12eabca`), alıntı etiketi düzeltmesi (`c9cfcc2`), sink ve ön değer testleri (`ecdc9f8`). ADR-0007 `Proposed` kalıyor; yalnızca §5 cümlesi güncellendi. Kabul 3, 19, 34 geçti; 13: alt ajan incelemesi yapıldı (kapsam: Gün 14 arayüz dosyaları), taze oturum incelemesi Gün 20'de, rapor taze oturumun yerine geçmez. Anlat testi "XSS nedir": geçti (18 Aralık, Ali). Ayrıntı: `docs/handoff/day-14.md`.
- Gün: 13 kapandı (17 Aralık 2026). Anlat testi "Prompt injection nasıl çalışır, savunmanın sınırı": geçti (17 Aralık, Ali'nin yanıtları, üç soru ve iki takip sorusu; eksik kalan: ikinci bir model doğrulayıcının da injection'a açık olacağı). Bağımsız inceleme (ayrı sub-agent, `35b51a7..HEAD`): kritik 0, yüksek 0; bulguların işlenişi `docs/handoff/day-13.md` bölüm 13a. Maske açıkları O2 (`85014fc`) ve D1 (`2073917`), istek gövdesi sınırı 16 KiB (`181f32d`), prompt sanitasyonu (`6444374`) ve 11 senaryo (`dedb8a0`), `starlette` doğrudan bağımlılık (`24bc14a`), pip-audit `embedding` dahil (`0127ca9`), maskeleme ortak modüle (`c740710`), `sys.excepthook` yalnızca CLI'da (`63d2054`), `docs/audit/week-03.md` (`b70d971`). CI #77 gitleaks olayı `.gitleaksignore` ile kapandı (`d4cf06a`). Kabul 1, 3, 11, 13 geçti; 8, 41, 53 kısmi; 36 ve 49 karşılanmadı. Ayrıntı: `docs/handoff/day-13.md`.
- Gün: 12 kapandı (16 Aralık 2026). API katmanı sahte sağlayıcıyla yazıldı (`42d4531`..`3f70584`): PostgreSQL `PassageSource`, `POST /ask`, merkezi hata yönetimi, `X-Request-ID`, JSON log + maskeleme, IP başına 10 istek/dk; ADR-0007 `Proposed`. İnceleme bulgusu O1 (uzun yol sunucuyu 17 sn donduruyordu) düzeltildi: maskelemede 2048, access yolunda 1024 karakter sınırı. Prod giriş noktası ve gerçek LLM adaptörü yok. Commit 8 Gün 13'e devredildi. Anlat testi "Request-id ve log neden gerekli": geçti (16 Aralık, Ali kendi cümleleriyle, bir ipucu turuyla; eksik kalan: loga yazılmayan somut alanlar). Kabul 9, 13, 16, 37 geçti; 8, 38 kısmi; 12, 41 karşılanmadı. Ayrıntı: `docs/handoff/day-12.md`.
- Gün: 11 kapandı (16 Aralık 2026). Üretim modülü sahte sağlayıcıyla yazıldı (`6b24520`..`e6ce2dc`): portlar, katı atıf doğrulayıcı, ret politikası, istek/ayrıştırma, `AnswerService`. ADR-0003 `Proposed` (`830c9a6`), `spec.md` FR-5/6/7 Kısmi (`5942973`), ADR-0006 eki (`fcdc900`). Gerçek LLM adaptörü ve `/ask` yok. Anlat testi "Atıf doğrulayıcı neyi garanti eder, neyi etmez": geçti (Q1, Q2, Q3 Ali'nin kendi cümleleriyle). Ayrıntı: `docs/handoff/day-11.md`.
- Gün: 10 kapandı; anlat testi "Dev sete aşırı uyum nedir": geçti (15 Aralık, Ali kendi cümleleriyle, birden fazla düzeltme turu ve ipucuyla). Beş soru (q046–q050, `day-10`) Ali'nin ham metin doğrulamasıyla `verified` yazıldı; altın set 50 soru (dev 30, test 20, cevaplanamaz 10), `gold_set_sha256` `2c9225594ea2a3171b089c14cb5970706f879436862a3e763abf98c3c219f0e3`. Altın set donduruldu (tanım: `docs/eval/gold-set.md` "Dondurma", soru commit'i `6d675e6`); A/B/C dev kısmında (24 ölçülen) yeniden ölçüldü: A Recall@5 0.8125 / MRR@5 0.6181, B 0.8125 / 0.6333, C 0.6458 / 0.4646 (`f844e42`). İyileştirme turu: başlığın gömme girdisine eklenmesi denendi, ön kayıtlı geri alma kuralı tetiklendiği için reddedildi ve geri alındı (ADR-0006; `84464e8`, `ecc5307`; geri alma sonrası B raporu 24 soruda birebir aynı, `5cabf48`). Ürünün varsayılan retriever'ı B (ADR-0002 "Varsayılan retriever seçimi" eki; geçici; test Gün 16'ya kadar ölçülmedi). Kabul 56 geçti; kabul 11 Geçti (CI #55: semgrep ve pip-audit success; yerel K7 Windows'ta çıkış 2, açık iş; `docs/audit/week-02.md`); kabul 13 geçti (taze oturumda reviewer, `ebdccad..17f304c`, kritik/yüksek 0; `docs/audit/week-02.md`). Ayrıntı: `docs/handoff/day-10.md`.
- Gün: 9 kapandı; anlat testi "FTS ve vektör farkı, RRF": geçti (14 Aralık, iki düzeltme turu ve ipucuyla). Altın set 45 soru (dev 27, test 18). RRF (`c08028e`), `TextSearch` (`628627b`), `HybridRetriever` (`b6d850c`), `eval --config hybrid` (`4d83c86`), soru bazlı JSON rapor (`75dfa66`), raporlar (`4d80e3d`) tamam. ADR-0002 `Accepted`. Kanıtlar ve mutasyonlar: `docs/handoff/day-09.md`.
- Gün 8: kapandı (`docs/handoff/day-08.md`).
- Repo: push'u Ali GitHub Desktop'tan yapar. CI (`gh run list`): #46 `213aba9`, #51 `0dd6a76`, #52 `4d80e3d` (14 Aralık), #53 `6be5251`, #54 `efdff2f`, #55 `17f304c`, #56 `9f62d17`, #57 `aa27822` (15 Aralık), #65 `fcdc900`, #66 `d63d2f7` (16 Aralık) success. `gh run list --commit` tam SHA ister; kısa SHA boş döner. Güncel durum: `git status -sb`.
- Claude Code: kullanımda (masaüstü uygulaması)
- Veritabanı: `exegesis-db-1` (pgvector 0.8.7, PostgreSQL 18) yalnızca `127.0.0.1:5432`; volume `exegesis_pgdata`; veritabanları `exegesis` (ingest) ve `exegesis_test` (testler). `exegesis`'te madde parçaları 624 (NULL gömme 0), sabit parçalar 356 (11 Aralık).

## Geçerli kurallar (tam karar listesi `docs/status-ek.md`)
- Birden fazla dosyaya dokunan işte önce plan ve Ali'nin onayı; commit öncesi tam diff, `git status --short`, `make check`.
- `.env` hiçbir biçimde okunmaz; diff ve komut çıktıları ham olarak mesaj metnine konur.
- Commit: Conventional Commits konu, boş satır, `Co-Authored-By` (değişikliği yazan model).
- Kendi port'larımız için bellek içi fake serbest; mock yalnızca LLM sınırında.
- Mimari ve parçalama kararları: ADR-0001, ADR-0006.

## Açık işler (bu hafta)
- Cevap metnindeki madde numaraları denetlenmiyor, yalnızca `citations` listesi (ADR-0003 açık soru 7).
- `PassageSource`: madde tablosunda `sira` kolonu yok; arama ile metin okuma arasında yeniden ingest olursa başka parçanın metni dönebilir. Prod kablolaması yok.
- Ret eşiği seçilmedi ve ölçülmedi; yalnızca dev sette ölçümle seçilir.
- Gün 15 devri (reviewer, `docs/handoff/day-13.md` bölüm 13a): maske boşlukları (rakam ve çoğul ekli adlar, `şifre`/`sifre`, `private_key`, `passphrase`; gerçek LLM adaptöründen önce); D-3 (kabul 11 ifadesi), D-4..D-8 (2048 altı süre testi, S5/S10 zayıf iddialar, `test_uncaught.py` yer değiştirme, `_frame_sections` karmaşıklığı, küçük ayrıntılar).
- Gün 15 devirleri: K7 (semgrep Windows), `p/python` sabitleme, D2 (`PassageSource` metin aramasına karşı test).
- Gün 14 sınırları: panel getirilen metnin ilk 300 karakterini gösterir; arayüzdeki üç denetim pytest korumasız; `/ui` yönlendirmesi proxy arkasında denenmedi (Gün 17-18); Windows `StaticFiles` 500 (ADR-0008).
- Gün 14 inceleme O3: smoke aracı `<body>\n` arıyor; CRLF'li checkout'ta `/ui/` hata verir (okuma, çalıştırılmadı).
- Gün 14 inceleme D2: yeni soru gönderilirken eski cevap ekranda kalır; `fetch` zaman aşımı yok.
- Gün 14 inceleme D3: statik yol testi 500'ü her platformda kabul ediyor.
- Gün 14 inceleme D4: JS davranışını (`hasOwn`, `Retry-After` sınırı, disclaimer) test korumuyor.
- Gün 14 inceleme D5: HTML satır içi kod testi dar (`<style>`, büyük harf, `<img/onerror=`).
- Gün 14 inceleme D6: CSP yol eşlemesi `root_path` sınırında `/` aramıyor (`rate_limit.py`'de aynı kalıp).
- Gün 14 inceleme D7: `app.py:57` yorumu "every response" diyor; en dıştaki 500 hariç.
- Gün 16 sabahı: gerçek LLM adaptörü (`ROADMAP.md`'de satırı yok).
- Görsel iyileştirme: yalnızca `style.css`, tek commit.
- Gün 17 devirleri: `sys.excepthook` yalnızca CLI'da kurulu; API'nin prod giriş noktasına bağlamak, supervisor, uvicorn'un `--no-proxy-headers` ile başlatılmasını zorlamak, Trivy (kabul 49).
- Gün 18 devirleri: hız sınırında tutulan IP sayısı sınırı; kabul 36 (platform secret'ları).
- Bilinen sınırlar (kabul edildi): Kiril homoglif, U+3164 ve U+2800 başlıkları `sanitize()` ile etkisizleştirilmiyor (ADR-0003 açık soru 8); sonekli başlık adları (`authorization_header`, `authorizationHeader`, `cookiejar`) maskelenmiyor (ADR-0007 §3); yığın yollarındaki kullanıcı adı loga giriyor (ADR-0007 §3); sanitasyon `Mn` karakterleriyle atlatılabilir (ADR-0003 açık soru 8); cevap metnindeki madde numaraları denetlenmiyor (ADR-0003 açık soru 7).
- Araç kilidindeki OSV kayıtları (`mcp 1.29.0`, `opentelemetry-api 1.37.0`, `wcmatch 8.5.2`; uygulamaya girmez) incelenmedi, karar bekliyor (`docs/audit/week-03.md` (d)).
- `make check` 17 Aralık geliştirme sırasında bir kez çıkış 2 verdi, çıktısı kaydedilmedi, nedeni bilinmiyor; sonraki 14 koşuda tekrarlanmadı. Tekrarlanırsa çıktı dosyaya yazılır.
- Gün 16 ölçümleri: yeniden üretimin faydası ve katı eşleşmenin yanlış ret oranı; tepe bellek (en geç Gün 16); test seti o güne kadar kullanılmaz.
- Karpathy kuralları gözlemi (Gün 5–9) bitti, çakışma görülmedi, kurallar kalıyor (Ali, 15 Aralık).
- Test seti Gün 16'ya kadar ölçümde kullanılmaz.
- Ürünün varsayılan retriever'ı B seçildi (ADR-0002, 15 Aralık eki); B'nin bölünmüş maddelerdeki zayıflığı Gün 11 sonrası yeniden değerlendirilecek.
- `tests/integration/test_ingest_fixed.py:21` başka bir test modülünü içe aktarıyor.
- Parçasız kanun için servis testi yok; `_local_embedder()` hiçbir testte çalışmıyor.
- Rapor, salt okunur ve eval mutasyonlarının ham çıktıları diskte yok; yalnızca özet sayıları var.
- Eval ve `ingest --embed-articles` tepe belleği ölçülmedi; ertelendi (Gün 11). İlk gerçek bge-m3 koşusunda, en geç Gün 16 tam eval'de ölçülür; koşul: embedding grubu kurulu, aynı anda tek model süreci.
- Gün 10 iyileştirme turu bitti: başlık denemesi reddedildi ve geri alındı, 1500 karakter eşiği elendi, başka aday denenmedi (ADR-0006 "Kapanış"). FR-2 metaveri JOIN testi (Hafta 2).
- K7 (semgrep): Windows'ta yerel hata, CI'da geçiyor; kural kümesi sabitleme kararı bekliyor. Yerelde `semgrep scan --config p/python` dört koşuda (`--debug` ve `--jobs 1` dahil) çıkış 2 verdi (semgrep 1.187.0, CI ile aynı sürüm); Hafta 1'de aynı komut çalışmıştı; neden belirlenmedi, Windows kaynaklı olduğu kanıtlanmadı. CI #55: semgrep 151 kural, 29 dosya, 0 bulgu. `p/python` uzak kayıttan çekiliyor ve sabitlenmemiş; sabitleme Ali'nin onayına bağlı. Kabul 11 CI kanıtıyla Geçti (`docs/audit/week-02.md`). Ertelendi (Gün 11): Gün 13 güvenlik turu.
- pip-audit kapsamı `embedding` grubunu (torch, transformers, sentence-transformers) içermiyor; kapsam kararı bekliyor (Gün 13 paket kaydı işiyle birlikte ele alınması önerilir; Ali onaylar). Ertelendi (Gün 11): Gün 13.
- Gün 0'dan kalan: LLM API anahtarı ve bütçe kararı
- Gün 13 ve sonrasına ertelenen ve tarihsiz maddeler: `docs/status-ek.md`. Gün 7, 8, 13, 15, 17, 18, 19 açılışında okunur.

## Bilinen sorunlar
- Windows yeniden başlayınca Docker Desktop otomatik açılmıyor; container `Exited (255)` kalıyor (4 Aralık). Çözüm: Docker Desktop'ı açıp `docker compose up -d --wait db`
- Gün 11 ilk iş grubu (1/4), kapandı (15 Aralık): `eval/gold_set.jsonl` SHA-256 kilidi (`2c92…f0e3`). `spec.md` "Kilit" satırı `dd46ca8`; `.gitattributes` `eval/gold_set.jsonl text eol=lf` `fb6f7a1` (`git ls-files --eol` → `attr/text eol=lf`; `core.autocrlf=true` hash'i artık değiştirmez); `test_frozen_gold_set_has_lf_line_endings` ve `test_frozen_gold_set_matches_its_recorded_sha256` `3216872`. Mutasyon kanıtı (betik SHA-256, komut, ham çıktı) `docs/handoff/day-11.md` "Mutasyon kanıtları" bölümünde.
- Gün 11 grubu (2/4), kapandı: `tests/unit/test_retrieval_eval.py` iki soruya ayrı kimlik (`q001`, `q002`) verir, `QuestionResult.id` eşlemesi test edilir (`055195e`; mutasyon: `item.id` → `measured[0].id` kırmızı, geri alma yeşil).
- Gün 11 grubu (3/4), kapandı: `src/exegesis/ingestion/chunker.py:11` yorumu düzeltildi (`fb9506d`): eşik geçici, ölçülmedi, Gün 10'da aday olarak elendi, değer kullanımda (ADR-0006:133 ve :194).
- Gün 11 grubu (4/4), kapandı: `cli.py` `_eval_command`, `search` enjekte edilmiş ve `hybrid` için `text_search` yoksa mesaj yazar ve çıkış 2 döner (`901456e`; `test_hybrid_config_without_text_search_exits_2`; mutasyon: `elif` bloğu kaldırılınca `ValueError` ile kırmızı, geri alma yeşil). `_measure`'daki `ValueError` mypy daraltması için kalır; gerçek CLI yolu (`search is None`) etkilenmez.
- `spec.md` FR-3 metni (`rrf_k`=60, derinlik 20, OR, "Aramalardan biri hata verirse tek listeye düşülmez") `4d83c86` ile (14 Aralık, `feat: add the hybrid eval config`) eklendi. Ali geriye dönük onayladı (15 Aralık). `docs/handoff/day-09.md:17,20` yalnızca `spec.md` FR-3 ve FR-8'in o adımın içeriği olduğunu yazar.
- Diğerleri: `docs/status-ek.md`.

## Doğrulama durumu
- CI (18 Aralık, Ali verdi): `208b06b` koşu 50250470150 success. `52a8faf`, `12eabca` ve sonraki commit'ler o tarihte push edilmemişti (aşağıdaki 21 Aralık notuna bakın).
- CI (21 Aralık, Ali): `bb0c87b` koşu 50314152339 (#89) success, check/security/integration yeşil; `52a8faf`, `12eabca`, `c9cfcc2`, `ecdc9f8`, `bb0c87b` push edildi (`gh run list`: koşu `2026-12-18T14:20:29Z`).
- CI (17 Aralık, `gh run list`): `b70d971` koşu 50035818096 success; `63d2054` 50034064696; `c740710` 50030860978; `0127ca9` 50029070949; `24bc14a` 50028334345; `dedb8a0` 50027275230; `d4cf06a` 50018106031 success. Commit 9 ve belge düzeltmeleri için CI henüz koşmadı.
- Her push öncesi yerelde `gitleaks git -v --redact --no-banner .` çalıştırılır (CI #77 olayı, `d4cf06a`).
- CI #65 (`fcdc900`, 16 Aralık): success. `830c9a6` ve `5942973` aynı push'taydı; `gh run list --commit` ikisi için koşu göstermiyor.
- Kabul (Gün 11): 17 geçti (`Mock` araması boş, 5 `test_generation_*.py`); 28 geçti (ADR-0003, `Durum: Proposed`); 15 karşılandı: PR yerine `day-11.md` (Ali kararı).
- Son yerel `make check` (18 Aralık, `ecdc9f8` içeriği): 984 passed, 141 deselected (kapsama %92,54), çıkış 0; çıktı dosyaya yazıldı (repo dışı). Son `make test-integration` (16 Aralık, HEAD `3f70584`, O1'den önce; Gün 13'te veritabanına dokunan commit yok, koşulmadı): 129 passed, 672 deselected, çıkış 0; sonrasında `exegesis` veritabanı laws 3, chunks 624, chunks_fixed 356. Mutasyon (Gün 9): E74–E99 ve ek mutantlar, sonuçlar `docs/handoff/day-09.md`; ham çıktılar `C:\dev\inceleme\` (repo dışı).
- Güvenlik taramaları (15 Aralık, HEAD `28d3fa5`, `docs/audit/week-02.md`): gitleaks 152 commit, "no leaks found"; pip-audit 40 paket satırı, "No known vulnerabilities found"; semgrep (K7) çalışmadı, çıkış 2 ("semgrep-core rule validation failed"), semgrep 1.187.0. CI #55 (`17f304c`): semgrep 151 kural, 29 dosya, 0 bulgu; pip-audit No known vulnerabilities found.
- Son `make test-model` (`.env` olmadan): 12 passed, 39,02 sn. Ayrıntı: ADR-0002 "Model testleri ve tolerans" eki
- Gerçek modelle `ingest --embed-articles` (14 Aralık 2026, `HEAD` `70658a5`): çıkış 0, 234,6 sn; 624 madde parçası gömülü, model `BAAI/bge-m3`, revizyon `5617a9f61b028005a4858fdac845db406aefb181`.
- Gerçek modelle `ingest --embed-articles` (15 Aralık 2026, başlık denemesi, ADR-0006): başlıklı ingest (`84464e8`) çıkış 0, 221,7 sn; geri alma sonrası (`ecc5307`) çıkış 0, 225,6 sn; 624 madde parçası; `laws.chunk_set_hash` 3/3 kanunda eski değerlere döndü (15 Aralık salt okunur SELECT ile doğrulandı, `docs/handoff/day-10.md`). Tepe bellek ölçülmedi.
- Gerçek modelle elle ingest (11 Aralık 2026, `HEAD` `59fd2b8`): `uv run --env-file .env exegesis ingest --chunking fixed`, çıkış 0, süre 3m35s. Model yükleme 2,5 sn (ADR-0002'deki 9–33 sn aralığından hızlı; büyük olasılıkla dosya önbelleği, doğrulanmadı). Sabit parça: 4857 153, 6502 148, 6698 55, toplam 356; hepsi gömülü, NULL 0, boyut 1024; model `BAAI/bge-m3`, revizyon `5617a9f61b028005a4858fdac845db406aefb181`. Madde bazlı tablolar değişmedi (`skipped`). Tepe bellek ölçülmedi.
- Son eval sayıları (Gün 10, dev, k=5, commit `efdff2f`, `dirty: false`, `gold_set_sha256` `2c92…f0e3`; ölçülen 24, cevaplanamaz 6, taslak 0):
  - A (`fixed`): Recall@5 0.8125, MRR@5 0.6181. Rapor: `eval/reports/fixed-dev-20261215T082959Z-efdff2f.{json,md}`
  - B (`article`): Recall@5 0.8125, MRR@5 0.6333. Rapor: `eval/reports/article-dev-20261215T083120Z-efdff2f.{json,md}`
  - C (`hybrid`): Recall@5 0.6458, MRR@5 0.4646. Rapor: `eval/reports/hybrid-dev-20261215T083211Z-efdff2f.{json,md}`
  - Ortak 22 soruda (Gün 9'un soruları) A, B, C sayıları Gün 9 sayılarıyla birebir aynı (`docs/handoff/day-10.md` "Kabul 56: ortak 22 soru karşılaştırması"; Gün 9 değerleri betiğe elle yazılmıştır, rapor dosyalarından okunmaz).
  - n=24 küçük. Karar kuralı ve B seçimi: ADR-0002 "Varsayılan retriever seçimi" eki. Başlık denemesi raporları (`84464e8`, `59225d7`) ve geri alma sonrası B (`5cabf48`): ADR-0006.
- Gün 9 sayıları (eski set, `b63dcd93…`, commit `0dd6a76`; ölçülen 22, cevaplanamaz 5, taslak 0):
  - A (`fixed`): Recall@5 0.7955, MRR@5 0.6288. Rapor: `eval/reports/fixed-dev-20261214T152844Z-0dd6a76.{json,md}`
  - B (`article`): Recall@5 0.7955, MRR@5 0.6227. Rapor: `eval/reports/article-dev-20261214T153216Z-0dd6a76.{json,md}`
  - C (`hybrid`): Recall@5 0.6136, MRR@5 0.4386. Rapor: `eval/reports/hybrid-dev-20261214T153238Z-0dd6a76.{json,md}`
  - n=22 küçük; A ile B arasında üstünlük iddiası yapılmaz. C'nin B'den farkı: ADR-0002 "Hibrit arama sonucu" eki.
  - Gün 8 sayıları eski altın sete aittir (`59acfeea…`) ve bunlarla karşılaştırılamaz.
- Kabul maddeleri: Gün 1: 2, 6, 7, 14, 26 geçti; 10 kısmi. Gün 2: 1, 5, 11, 23, 24, 32 geçti. Gün 3: 17, 25, 28 geçti. Gün 4: 18, 22, 33, 42, 43 geçti. Gün 5: 13 geçti. Gün 6: 19 kısmi; kabul 4 Kısmi → Geçti (CI #17, `c195e7d`). Gün 7: 56 geçti (`eval/reports/fixed-dev-20261211T122919Z-4159331.json`). Gün 8: 56 geçti (yukarıdaki A ve B raporları); 13 geçti (bağımsız `reviewer`, `63fbb6f..ebdccad`; bloklayıcı yok, bulgular işlendi, `docs/handoff/day-08.md`). Gün 9: 28 geçti (üç ADR de `Accepted`); 56 geçti (yukarıdaki A, B, C raporları). Gün 10: 56 geçti (yukarıdaki Gün 10 A, B, C raporları; `f844e42`, `59225d7`, `5cabf48`; ortak 22 kaydı `docs/handoff/day-10.md`); 11 Geçti (CI #55: semgrep ve pip-audit success; yerel K7 Windows'ta çıkış 2, açık iş); 13: Gün 10 turu geçti (taze oturum, `ebdccad..17f304c`; Gün 5 ve Gün 8'de de geçti). Kanıtlar `docs/handoff/day-0N.md`'de; kritik maddelerin güncel durumu `docs/audit/week-02.md` (Hafta 1: `docs/audit/week-01.md`). Gün 12: 9, 13, 16, 37 geçti; 8, 38 kısmi; 12, 41 karşılanmadı (`docs/handoff/day-12.md` "Kabul tablosu"). Gün 13: 1, 3, 11, 13 geçti; 8, 41, 53 kısmi; 36, 49 karşılanmadı (`docs/handoff/day-13.md` bölüm 13, `docs/audit/week-03.md`). Gün 14: 3, 19, 34 geçti; 13: alt ajan incelemesi yapıldı (kapsam: Gün 14 arayüz dosyaları), taze oturum incelemesi Gün 20'de, rapor taze oturumun yerine geçmez (`docs/handoff/day-14.md`). Not: repo private, CI rozeti yetkili hesapla görünür

## Sıradaki
Gün 15 (`ROADMAP.md`): test derinleştirme, kapsama eşiği, mutation testi, piramit dengesi (kabul 17, 20, 21, 22, 25), anlat testi "Kapsama ile mutation skoru farkı". İlk iş: O-1 maske boşlukları (`password1`, `passwords`, `secret2`, `token2`, `pwd1`, `private_key`, `passphrase`, `şifre`, `sifre`). LLM API anahtarı ve bütçe kararı Gün 15 sonunda. Plan Ali'ye getirilir; onaylanmadan dosya yazılmaz.
