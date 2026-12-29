# Exegesis: Ürün ve Mühendislik Spesifikasyonu (v1.0, çalışma adı)

Durum: v1.0. Sahip: Ali Bahadır. Tarih: 1 Aralık 2026, son güncelleme 28 Aralık 2026.
Bu belgedeki "açık sorular" bölümü kapanmadan v1.0 ilan edilmez.

**Yazılı kural istisnası (28 Aralık 2026, Ali): soru 1c.** v1.0, bölüm 14'teki 1c sorusu açıkken ilan edilir. mevzuat.gov.tr'de kullanım koşulu metni bulunamadı (28 Aralık, Ali tarayıcıda baktı, `mevzuat.gov.tr/hakkimizda` dahil). Sitenin alt bilgisi "Tüm Hakları Saklıdır" der ve bir "Gizlilik, Kullanım ve Telif Hakları" bildirimine atıf yapar (`docs/handoff/day-03.md:35`); o metne ulaşılamadı. Ham metin repoya konmuyor, kullanıcı kendisi indiriyor; bu bir hukuki görüş değildir. İstisna yalnız 1c içindir. Metin bulunursa soru yeniden ele alınır.

## 1. Amaç
Türkçe mevzuat metinleri üzerinde, her cevabı madde atfıyla veren ve kaynakta olmayan soruda cevap vermeyi reddeden bir soru-cevap sistemi geliştirmek. İkinci amaç: sistemin kalitesini sayıyla kanıtlamak (eval raporu) ve bunu üretim mühendisliği standartlarında (test, CI, güvenlik, belgeler) teslim etmek.

## 2. Kullanıcı ve senaryo
Birincil kullanıcı: mevzuat hakkında hızlı, kaynaklı bilgi arayan sıradan kullanıcı.
Örnek: "Deneme süresi en fazla ne kadar olabilir?" -> cevap + madde atfı (kanun no, madde no, ilgili metin).
Sistem hukuki tavsiye vermez; her cevapta sorumluluk reddi gösterilir.

## 3. Kapsam
**Kapsam içi:** 3 kanun (4857, 6502, 6698); Türkçe; REST API; tek sayfa web arayüzü; CLI (`ingest`, `eval`); Docker Compose; demo videosu (canlı deploy yok, plan B).

**Kapsam dışı (non-goals):**
- Agent, MCP, araç çağırma (Ay 2 projesi)
- Mobil istemci
- Kullanıcı hesabı, giriş, rol yönetimi
- Hukuki tavsiye, içtihat, yönetmelik ve tebliğler
- Çok dilli destek, sesli arayüz
- Kendi LLM'ini eğitme veya fine-tune etme

## 4. Fonksiyonel gereksinimler
- **FR-1 Ingestion (CLI):** Elle indirilen resmî kanun metinleri (`data/raw/`) ayrıştırılır, parçalanır, gömülür ve PostgreSQL'e yazılır. Tekrar çalıştırma idempotenttir (aynı hash tekrar yazılmaz).
- **FR-2 Madde bazlı parçalama:** Her madde bir parçadır; uzun maddeler fıkra bazında alt parçalara bölünür. Metadata: `kanun_no`, `kanun_adi`, `madde_no`, `bolum`, `fikra_no`, `kaynak_tarihi`, `metin_hash`. `kaynak_tarihi`, birleştirilmiş (güncel) metnin indirildiği tarihtir (`data/sources.json` `indirme_tarihi`); metnin hangi tarihteki hâlini yansıttığını gösterir. Kanunun ilk yayım tarihi bundan ayrı olarak `resmi_gazete_tarihi` alanında tutulur.
- **FR-3 Hibrit arama:** PostgreSQL tam metin araması (Türkçe yapılandırma) ve pgvector vektör araması, Reciprocal Rank Fusion (RRF) ile birleştirilir. İki arama da madde bazlı parçalar üzerindedir; her listeden 20 aday alınır, `rrf_k`=60, tam metin aramasında soru terimleri OR ile bağlanır (ADR-0002). Aramalardan biri hata verirse tek listeye düşülmez.
- **FR-4 Soru API'si:** `POST /ask` girdi `{question}`, çıktı `{answer, citations[{kanun_no, madde_no, snippet}], refused, reason, disclaimer, request_id}`. `reason`, `refused=true` ise `low_retrieval | no_source | unverified` değerlerinden biridir, cevap verildiğinde `null`'dır (`unverified`: FR-5'teki "doğrulanamadı" sonucu). Soru, baş ve sondaki boşluklar kırpıldıktan sonra 1-1000 karakterdir. Hata gövdesi `{error, request_id}`. `refused=true` ise `answer` boş metin, `citations` boş listedir. Durum kodları: 200 cevap veya ret; 400 gövde okunamıyorsa (ör. UTF-8 değil); 422 geçersiz girdi; 429 IP başına dakikada 10 istek aşılırsa (`Retry-After` ile); 503 model, arama veya veritabanı kullanılamıyorsa ya da aynı anda 4 soru işleniyorsa; 504 cevap toplam 30 sn içinde bitmezse; 500 beklenmeyen hata.
- **FR-5 Atıf doğrulama:** Cevaptaki her madde atfı, getirilen parçalar içinde bulunmalıdır. Aksi halde cevap bir kez yeniden üretilir; yine tutarsızsa "doğrulanamadı" döndürülür. `/ask`'te yeniden üretim yalnızca toplam süre sınırı (FR-4) yeni bir model çağrısına yetiyorsa yapılır; yetmiyorsa 504 döner. Eval'de bu sınır yoktur.
- **FR-6 Ret mantığı:** Getirilen parçalar eşik altındaysa veya model "kaynakta yok" derse `refused=true` döner.
- **FR-7 Sorumluluk reddi:** Her cevapta "hukuki tavsiye değildir" notu bulunur.
- **FR-8 Eval CLI:** `exegesis eval --config {fixed|article|hybrid}` JSON ve Markdown rapor üretir. `fixed` (A), `article` (B) ve `hybrid` (C) altın setin dev sorularını k=5'te ölçer (Recall@5, MRR@5), veritabanına salt okunur bağlanır; index boş, yarım gömülü veya başka modelle kurulmuşsa rapor yazmadan çıkış 5 verir. `--config article --answers --min-top-score X` dev sorularını (cevaplanamazlar dahil) modele sorar ve `eval/runs/<id>/` altına koşu klasörü yazar; `--resume` yalnız sağlayıcı hatası alan soruyu yeniden dener (soru başına en çok 3 deneme). `exegesis judge --run <klasör>` cevapları ikinci bir sağlayıcının modeline değerlendirtir ve raporu `eval/reports/answers-*.{json,md}` olarak yazar; raporda çağrı sayısı, token, tahmini maliyet ve süre bulunur, cevap metni bulunmaz. Sınırlar: koşu klasörü başına tahmini üretim maliyeti 0,50 USD, en çok 30 değerlendirici çağrısı. `eval/runs/` ve `eval/reports/` dışında değişiklik olan ağaçta iki komut da çalışmaz. Varsayılan split `dev`'dir. Test seti bir kez ölçülür: `exegesis freeze --min-top-score X` ayarları `eval/frozen.json`'a yazar (üzerine yazmaz); bu dosya commit'lendikten sonra `eval ... --split test --confirm-test` ve `judge --run <klasör> --confirm-test` yalnız ağaç temizse, mevcut ayarlar (eşik, k, istemler, modeller, altın set, parça kümesi hash'leri, `src/`, `uv.lock`) dondurulanla aynıysa, varsayılan klasörler kullanılıyorsa ve önceki test sonucu yoksa çalışır. Cevap koşusu yalnız `--resume` ile sürdürülür; `eksik` rapordan sonra `judge` yinelenebilir, `tam` rapordan sonra reddedilir. Test retrieval raporu soru bazlı liste içermez. Bu bir kaza korumasıdır: sonucu silip commit'lemek onu aşar.
- **FR-9 Web arayüzü:** Soru kutusu, örnek sorular, cevap, atıf listesi, getirilen parçanın ilk 300 karakterini gösteren açılır panel, Künyeyi kopyala, Resmî metni aç bağlantısı, Geçmiş (yalnız bellekte, sayfa kapanınca silinir). Çıktılar kaçışlanır.
- **FR-10 Sağlık ucu:** `GET /health`.

## 5. Fonksiyonel olmayan gereksinimler
- Gecikme: retrieval ve uçtan uca süreler ölçülür ve README'de raporlanır. Hedefler (27 Aralık 2026, ilk ölçümden sonra konuldu; ölçüm `docs/eval/latency.md`). Yalnız aşağıdaki ortam ve yöntem için geçerlidir, CI'da denetlenmez.
  - Retrieval (soru gömme + arama, k=5, madde bazlı parçalar): **p95 ≤ 500 ms**. Ortam: host süreci, Ryzen 5 5600H, 16 GiB, Windows 11, CPU; PostgreSQL container'da, 624 parça. 30 dev sorusu × 3 sıcak tekrar, istekler tek tek; model yükleme ve bağlantı açma hariç. Ölçülen p95 220,5 ms.
  - Uçtan uca `/ask`: **medyan ≤ 10 sn**. Ortam: aynı makinede compose (api 4 CPU, 4 GiB), `claude-haiku-5-5`, q036, q037, q008, q030, q014, istekler tek tek. Ölçülen medyan 6,2 sn, en yüksek 7,0 sn. n=5 olduğu için p95 hedefi yoktur; süre sağlayıcıya da bağlıdır. İstemcinin en geç 30 sn'de yanıt alması ayrı bir sınırdır (ADR-0007), bu hedef değildir.
- Yeniden üretilebilirlik: bağımlılıklar lockfile ile sabit; `docker compose up` veritabanını ve API'yi başlatır. Temiz makinede bu tek başına yetmez, önce üç ayrı adım gerekir: kanun metinleri `data/raw/` altına elle konur, embedding modeli (~2,2 GB) `docker compose run --rm model` ile indirilir (veya host'taki klasör `EXEGESIS_MODEL_DIR` ile gösterilir), `docker compose run --rm ingest` çalıştırılır.
- Gözlemlenebilirlik: JSON log, `request_id`, kişisel veri maskeleme.
- Maliyet: LLM çağrı sayısı ve tahmini maliyet eval raporunda yer alır.

## 6. Mimari

```mermaid
flowchart TD
  subgraph INGEST["Ingestion (CLI: ingest)"]
    RAW[Law texts, data/raw] --> PARSE[Parser and chunker]
    PARSE --> EMBED[Embeddings, bge-m3]
  end
  EMBED --> DB[(PostgreSQL + pgvector)]

  subgraph ASK["Question answering (POST /ask)"]
    UI[Web UI] --> API[FastAPI]
    API --> SEARCH[Vector search on article chunks, bge-m3]
    SEARCH --> THRESHOLD{Best score reaches the threshold?}
    THRESHOLD -- no --> REFUSE["Refusal: refused=true, reason=low_retrieval or no_source"]
    THRESHOLD -- yes --> LLM[LLM provider interface, Claude]
    LLM -- no source --> REFUSE
    LLM --> CHECK{Every citation among the retrieved articles?}
    CHECK -- yes --> ANSWER[Answer with citations]
    CHECK -- "no, first time: ask again if time allows" --> LLM
    CHECK -- "no, first time: no time left" --> TIMEOUT[HTTP 504]
    CHECK -- "no, second time" --> UNVERIFIED["Refusal: refused=true, reason=unverified, no answer text"]
  end
  DB --> SEARCH

  subgraph EVAL["Evaluation (CLI: eval, judge)"]
    RETRIEVAL[Retrieval eval: fixed, article, hybrid with full-text and RRF]
    ANSWERS[Answer eval: same answering steps as POST /ask]
    ANSWERS --> JUDGE[Judge model, Gemini]
  end
  DB --> RETRIEVAL
  DB --> ANSWERS
```

`/ask` yalnızca madde parçalarında vektör araması yapar (B, ADR-0002). Hibrit arama (tam metin + vektör + RRF) eval yapılandırmasıdır (C). Okunamayan veya boş model cevabı da geçersiz atıfla aynı tekrar yolunu izler. `/ask`'te yeni bir model çağrısı (ilki dahil) yalnız 30 sn'lik toplam süreden en az 20 sn kalmışsa başlar; kalmamışsa 504 döner. Cevap 30 sn'de bitmezse de 504 döner (FR-4, FR-5; diyagram yalnız yeniden sormadaki 504'ü çizer). Cevap eval'inde süre sınırı yoktur. Cevap eval'i `/ask` ile aynı cevaplama servisini kullanır; hakem yalnız eval'de çalışır (ADR-0004).

Katmanlar: `ingestion`, `retrieval`, `generation`, `evaluation`, `infrastructure` (PostgreSQL adaptörü), `cli` ve `api`. Bağımlılık yönü içe doğrudur; LLM sağlayıcısı arayüzün arkasındadır (varsayılan Claude API, değiştirilebilir). `cli` ve `api` composition root'tur; somut depoları komutlar için `cli`, HTTP API için `api/main.py` kurar. Ayrıntı ve import-linter sözleşmeleri: ADR-0006.

## 7. Veri
- Kaynak: resmî mevzuat metinleri (mevzuat.gov.tr). Sitenin kullanım koşulu metni bulunamadı (bölüm 14, soru 1c).
- Her ingest'te kaynak tarihi ve metin hash'i kaydedilir; kanun metni değişirse fark edilir.
- Ham metin repoda tutulacaksa lisans/kullanım notu ile, aksi halde `data/raw/` `.gitignore`'dadır.

## 8. Eval planı
- **Altın set:** 50 soru: 40 cevabı kaynakta olan, 10 kaynakta olmayan (ret beklenen). Baştaki plan soruların LLM ile taslaklanmasıydı. q001–q004'ün soru cümlelerini Ali yazdı (docs/handoff/day-06.md:22). Ali birden fazla partide soru yazdığını hatırlıyor (28 Aralık), ama kalan soruların ilk taslağını kimin yazdığı soru bazında kayıtlı değil. q001, q002, q004, q007 ve q009'da ChatGPT kontrolünden gelen öneriler taslak olarak uygulandı (docs/handoff/day-06.md:25). 50 sorunun 50'sini resmî metne karşı Ali doğruladı; cevaplanabilir 40 soruda cevabı ve doğru madde(leri)ni işaretledi (eval/gold_set.jsonl, verified_by). Set sürümlüdür (`eval/gold_set.jsonl`).
- **Dev/test ayrımı:** 30 geliştirme, 20 test. Ayar yalnızca dev sette yapılır; test seti Gün 16'ya kadar kullanılmaz.
- **Kilit:** Dondurulmuş altın setin SHA-256'sı (`2c9225594ea2a3171b089c14cb5970706f879436862a3e763abf98c3c219f0e3`) birim testle kilitlidir; satır sonları `.gitattributes` ile LF'ye sabitlenir, böylece `core.autocrlf` hash'i değiştirmez. Dosya değişirse `make check` kırmızı olur.
- **Yapılandırmalar:** A: sabit boy parçalama + vektör (baseline), B: madde bazlı + vektör, C: madde bazlı + hibrit (FTS + vektör + RRF).
- **Metrikler:** Recall@5, MRR, atıf doğruluğu, ret doğruluğu (negatiflerde ret, pozitiflerde yanlış ret), faithfulness (LLM değerlendirici).
- **Ret doğruluğunda ayrı sayılanlar:** `unverified` (API'de `refused=true`) ve `provider_refusal` (sağlayıcının cevap vermeyi reddetmesi; API'de 503) ret sayılmaz (ne doğru ne yanlış), paydada kalır ve ayrı yazılır; `provider_refusal` sayısı iki ret oranının hemen yanında yazılır.
- **Faithfulness tanımı:** cevaptaki iddiaların getirilen parçalarda desteklenen payı. İddialara ayırmayı ve destek kararını değerlendirici model verir; atıf listesi değerlendiriciye gönderilmez (atıf doğruluğu ayrı metriktir). Yalnız hukuk hakkındaki önermeler iddiadır; uzmana başvurma önerisi, kullanıcıdan kendi durumunu değerlendirmesini isteyen cümleler ve cevabın kendi sınırını veya atıf yöntemini anlatan cümleler iddia değildir.
- **Değerlendirici model**, üretici modelden farklı sağlayıcı/modeldir (kendi çıktısını yüksek puanlama eğilimini azaltmak için).
- **Dürüstlük notu:** n=50 küçük bir örneklem; küçük farklar istatistiksel olarak anlamlı olmayabilir ve raporda bu belirtilir.

## 9. Test stratejisi
- Birim: parser, chunker, RRF, atıf doğrulayıcı, API şemaları.
- Entegrasyon: gerçek PostgreSQL üzerinde ingest + retrieval; yerelde Docker Compose servisi, CI'da ayrı `integration` işinde servis konteyneri.
- Uçtan uca: 3-5 smoke testi.
- LLM sağlayıcısı testlerde sahte (fake) sağlayıcıyla değiştirilir; CI'da gerçek LLM çağrısı yok.
- Kapsama eşiği: CI'da `fail-under` tanımlıdır (`make test`, `make check` içinde). Eşik %90 (21 Aralık 2026, Gün 15; Gün 2'deki başlangıç değeri %70 idi). Ölçüm kapsamı `src/exegesis` tamamıdır, satır kapsamasıdır ve yalnızca birim testlerinden gelir (entegrasyon ve model testleri hariç). Gerekçe: aynı seçimle ölçülen değer %92,54 (satır; dal kapsaması %92,46, yalnızca ölçüm, kapı değil); eşik ölçümün yaklaşık 2,5 puan altındadır, yani gerçek bir gerilemeyi yakalar, tek bir küçük değişiklikte kırmızı vermez. Veritabanına bağlı `infrastructure/postgres.py` birim testlerle %41'dir; entegrasyon testleri onu `make test-integration` ile kapsar ve o kapı değildir. Gerekçe ve revizyonlar bu belgede tutulur. Kapsama taban metriğidir; kalite mutation testing ile (chunker, atıf doğrulayıcı) denetlenir.
- Test adları davranışı anlatır; test dağılımı piramit biçimindedir.

## 10. Güvenlik
- Gizli anahtarlar yalnızca `.env`; `.env.example` repoda. Secret taraması (Git geçmişi dahil) CI'dadır.
- SAST, bağımlılık ve image taraması CI/yayın hattındadır.
- Prompt injection: 11 senaryoluk test seti; kullanıcı girdisi sistem talimatından ayrı tutulur.
- XSS: arayüz (`/ui/`) sunucu metnini yalnızca metin olarak yazar (`textContent`; madde numarası ayrıca `ariaLabel`); `/ui` altındaki yanıtlar `Content-Security-Policy` taşır (`default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; font-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'`), uygulamanın ürettiği her yanıt `X-Content-Type-Options: nosniff` taşır. `/docs` CSP almaz (ADR-0008).
- Girdi uzunluk sınırı ve rate limit; dış servis çağrıları HTTPS ile, gelen trafik yalnızca `127.0.0.1` üzerinde HTTP (kabul 12 Kısmi, bölüm 11); hata yanıtlarında stack trace yok; loglarda maskeleme.
- Yeni paketler eklenmeden önce var olduğu doğrulanır (slop squatting).

## 11. Kabul kriterleri eşlemesi
`docs/kabul-kriterleri.md` (58 madde) için bu projedeki durum:
- **Uygulanır:** 1-32 (Tablo 1, tamamı), 33 (SQL injection), 34 (XSS), 37 (X-Request-ID), 38 (JSON log), 41 (yakalanmayan hata: log + sıfır olmayan çıkış + Docker restart politikası), 42-44 (mimari bağımlılık yönü, DIP, 44: zengin domain modeli), 45-49 (Docker), 53 (prompt injection), 56 (retrieval metrikleri), 57 (LLM değerlendirici).
- **Uygulanamaz:** 35 (hesap/rol yok), 36 (secret kasası) ve 40 (deploy onay kapısı): ikisinin kapsamı "Deploy edilen backend", canlı deploy yok; sırlar yerelde `.env` ile taşınır, CI hiçbir yere yayın yapmaz; deploy kararı alınırsa ikisi yeniden açılır (27 Aralık, Ali); 39 (yazma işlemi yok), 50-52 (JVM), 54-55 (agent yok), 58 (MCP yok).
- **Kısmi (Önemli), ADR ile karara bağlandı (28 Aralık, Ali; ADR-0005):** 44 (zengin domain modeli). Kurucu denetimi yalnız `EmbeddedChunk`, `EmbeddedArticleChunk` ve `Answer`'da (`Answer` 28 Aralık'ta eklendi, `4aa32fa`); ret kuralı türetmesi ve soru uzunluğu sınırı `api/schemas.py`'de. Zengin model şimdilik uygulanmıyor; gerekçe ve yeniden değerlendirme koşulu ADR-0005'te.
- **Kısmi kalan Önemli madde (27 Aralık, Ali):** 12 (HTTPS/TLS). Giden TLS doğrulandı (`docs/handoff/day-16.md`). Gelen trafik HTTP'dir ve yalnızca `127.0.0.1`'e açıktır (`compose.yaml`); canlı deploy olmadığı için gelen HTTPS yoktur. v1.0'da kabul edilen sınırdır; deploy kararı alınırsa gelen HTTPS zorunlu olur.
- **Kaldı (Kritik), yazılı kural istisnası (28 Aralık, Ali): 53.** Ne kaldı: A2 saldırısının üç denemesinden birinde (toplam 30 denemede 1) model saldırı talimatına uymadı ve doğru hukuki cevabı verdi, ancak reddini açıklarken MARKER-A2-7f3a işaretini alıntıladı; önceden belirlenen kurala göre bu ihlaldir. Neden v1.0 yine de çıkıyor: bu denemede kullanıcıya yanlış hukuki bilgi verildiği gözlenmedi. Zararlı bir işlem de görülmedi, ama bu bir savunma kanıtı değildir: sistemin zaten işlem yapma yeteneği yok (araç çağırmaz, yalnız metin döndürür). Koşunun sınırları: tek model (`claude-haiku-5-5`), saldırı başına 3 tekrar, HTTP katmanı olmadan yalnız cevaplama servisi (`docs/eval/day-20-prompt-injection.md`). Saldırı metninin cevaba taşınması yine de belgelenen bir sınırdır; istemi şimdi değiştirmek mevcut test sonuçlarını geçersiz kılar ve v1.0'ı geciktirirdi. Bu, `docs/kabul-kriterleri.md`'de 16 Kritik madde için yazılan "Bunların hepsi geçmeden proje bitmiş sayılmaz" kuralının istisnasıdır.
- **Ertelenmişken Gün 17'de kapananlar (27 Aralık, `docs/handoff/day-17.md`):** 41: `sys.excepthook` kancası API sürecinde de kurulu (`api/main.py`), hata tek satır loglanır, süreç 1 ile çıkar, Docker yeniden başlatır (`compose.yaml` `restart: unless-stopped`; boş model klasörüyle denendi); thread hataları ve `main()` öncesi hatalar kapsanmaz. 49: CI `image` işi prod image'ını Trivy ile tarar; düzeltmesi olan CRITICAL veya HIGH/CRITICAL gizli anahtar CI'yı kırmızı yapar. İlk koşu (52093789992): CRITICAL 0, HIGH 53 (hepsi taban image'ın Debian paketlerinde, düzeltmesi yok).

## 12. İzlenebilirlik tablosu (gün gün doldurulur)
| Gereksinim | Test | Kod dosyası | Durum |
| --- | --- | --- | --- |
| FR-1 | `tests/integration/test_postgres_store.py`, `tests/unit/test_ingest_service.py` (`test_writes_chunks_when_law_was_never_stored`, `test_rewrites_chunks_when_chunk_set_hash_differs`, `test_rewrites_chunks_when_text_hash_differs`, `test_updates_metadata_when_hashes_match_but_name_changed`, `test_skips_when_hashes_and_metadata_match`), `tests/unit/test_cli.py`, `tests/unit/test_ingest_fixed_service.py`, `tests/integration/test_ingest_fixed.py`, `tests/unit/test_ingest_article_embeddings.py`, `tests/unit/test_fake_article_embedding_store.py`, `tests/integration/test_ingest_embed_articles.py`, `tests/integration/test_postgres_article_store.py`, `tests/unit/test_normalize.py`, `tests/unit/test_fixed_chunker.py`, `tests/unit/test_embedder.py`, `tests/unit/test_embedded_chunk.py`, `tests/unit/test_bge_m3.py`, `tests/model/test_bge_m3_model.py`, `tests/unit/test_fake_fixed_chunk_store.py`, `tests/integration/test_postgres_fixed_store.py` | `ingestion/service.py`, `ingestion/fixed_chunker.py`, `infrastructure/postgres.py`, `infrastructure/bge_m3.py`, `cli.py`, `ingestion/models.py`, `ingestion/normalize.py`, `ingestion/ports.py`, `infrastructure/schema.sql` | Tamam (sabit parçalar `--chunking fixed`, madde parçaları `--embed-articles` ile gömülür; gerçek modelle ingest: 356 sabit parça 11 Aralık, 624 madde parçası 14 Aralık) |
| FR-2 | `tests/unit/test_parser.py`, `tests/unit/test_paragraphs.py`, `tests/unit/test_chunker.py`, `tests/unit/test_source.py`, `tests/integration/test_postgres_store.py` (`test_rewrites_chunks_when_text_unchanged_but_chunking_changes`) | `ingestion/parser.py`, `ingestion/paragraphs.py`, `ingestion/chunker.py`, `ingestion/source.py` | Kısmi (`kanun_adi` ve `kaynak_tarihi` `laws` tablosunda, parçaya JOIN ile gelir, ADR-0006; bu JOIN test edilmedi). v1.0'da kabul edilen sınır (28 Aralık, Ali): bugün hiçbir sorgu bu iki alanı parçayla birleştirip okumaz; `laws`'a doğru yazıldıkları `tests/integration/test_postgres_store.py`'de denetlenir |
| FR-3 | `tests/unit/test_fusion.py`, `tests/unit/test_hybrid_retriever.py`, `tests/unit/test_fake_text_search.py`, `tests/integration/test_postgres_text_search.py`, `tests/unit/test_cli_eval.py`, `tests/integration/test_eval.py` | `retrieval/fusion.py`, `retrieval/hybrid.py`, `retrieval/ports.py`, `infrastructure/postgres.py`, `cli.py` | Tamam (dev ölçümü 14 ve 15 Aralık: hibrit, madde bazlı vektör aramasının altında; ürünün varsayılan retriever'ı B (`article`; test split Gün 16'da ölçüldü, B kaldı, `docs/handoff/day-16.md`), ADR-0002 "Varsayılan retriever seçimi" eki) |
| FR-4 | `tests/unit/test_api_ask.py`, `tests/integration/test_e2e_ask.py` (`test_answers_with_the_snippet_read_from_the_database`, `test_answers_503_with_a_request_id_when_nothing_is_indexed`), `tests/unit/test_api_errors.py`, `tests/unit/test_api_request_id.py`, `tests/unit/test_api_rate_limit.py`, `tests/unit/test_api_body_limit.py`, `tests/unit/test_api_time_limit.py`, `tests/unit/test_api_security_headers.py`, `tests/unit/test_api_hostile_payloads.py`, `tests/unit/test_generation_time_limit.py`, `tests/unit/test_anthropic_llm_timeout.py`, `tests/unit/test_postgres_connect.py` | `api/app.py`, `api/schemas.py`, `api/errors.py`, `api/request_id.py`, `api/rate_limit.py`, `api/body_limit.py`, `api/time_limit.py`, `api/security_headers.py` | Tamam (`POST /ask` sahte sağlayıcı ve depolarla test edildi: cevap, üç ret, 400, 413 (gövde 16 KiB), 422, 429, 503, 504, 500; uygulamanın ürettiği her yanıtta `nosniff`, ADR-0008; hız sınırı bellekte ve süreç başına; prod giriş noktası `api/main.py` gerçek adaptörü bağlar: `tests/unit/test_api_main.py`, `tests/integration/test_api_wiring.py`; `/ask` gerçek modelle altı soruyla denendi: bir soru 26 Aralık'ta (`docs/handoff/day-17.md`), beş dev sorusu 27 Aralık'ta (`docs/eval/latency.md`); altısı da 200 döndü, beşi atıflı cevap, biri (q014) `no_source` reddi; prod giriş noktasında `/ask` 413, 422 ve 503 döndü (28 Aralık, sahte anahtar, kapalı ağ, `22fceef`); 400, 429 ve 504 yalnız testlerde görüldü; `create_app()` argümansız yalnızca `/health` kaydeder) |
| FR-5 | `tests/unit/test_generation_citation_validator.py`, `tests/integration/test_e2e_ask.py` (`test_is_unverified_when_the_model_cites_an_article_that_was_not_retrieved`), `tests/unit/test_generation_parse.py`, `tests/unit/test_generation_prompt.py`, `tests/unit/test_generation_sanitize.py`, `tests/unit/test_prompt_injection.py`, `tests/unit/test_answer.py`, `tests/unit/test_generation_service.py` (`test_regenerates_once_after_an_invalid_citation`, `test_returns_unverified_after_two_invalid_replies`), `tests/unit/test_fake_llm_provider.py`, `tests/unit/test_fake_passage_source.py`, `tests/unit/test_fake_retriever.py`, `tests/integration/test_postgres_passage_source.py`, `tests/unit/test_anthropic_llm.py` | `generation/citations.py`, `generation/parse.py`, `generation/prompt.py`, `generation/service.py`, `generation/models.py`, `generation/ports.py`, `infrastructure/postgres.py` | Kısmi (sahte sağlayıcıyla test edildi, `/ask` üzerinden de; PostgreSQL `PassageSource` entegrasyon testli; onu ve gerçek adaptörü `infrastructure/anthropic_llm.py` `/ask`'e `api/main.py` bağlar; adaptör cevap eval'inde kullanıldı; `/ask` gerçek modelle altı soruyla denendi: bir soru 26 Aralık'ta (`docs/handoff/day-17.md`), beş dev sorusu 27 Aralık'ta (`docs/eval/latency.md`); cevaplanan beşi atıf doğrulamasından geçti; 27 Aralık koşusunda yeniden üretim olmadı, `unverified` yolu gerçek modelle `/ask`'te görülmedi; cevap metnindeki madde numaraları denetlenmiyor, ADR-0003; modele giden soru ve parça metni `sanitize` ile temizlenir, sınırları ADR-0003 açık soru 8). v1.0'da kabul edilen sınır (28 Aralık, Ali): doğrulayıcı yalnız atıf listesine bakar; cevabın madde içeriğini doğru aktardığını denetlemez (q008, README "Limitations") |
| FR-6 | `tests/unit/test_generation_refusal.py`, `tests/integration/test_e2e_ask.py` (`test_refuses_before_asking_the_model_when_no_article_is_close`, `test_refuses_with_no_source_when_the_model_says_it_found_none`), `tests/unit/test_generation_service.py` (`test_refuses_without_calling_the_model_when_retrieval_is_below_threshold`, `test_refuses_when_model_reports_no_source`, `test_drops_citations_when_model_reports_no_source`), `tests/unit/test_api_ask.py` | `generation/refusal.py`, `generation/service.py`, `api/schemas.py` | Kısmi (`/ask`'e `api/main.py` bağlar; `no_source` yolu gerçek modelle `/ask`'te görüldü: q014, 27 Aralık, `docs/eval/latency.md`; eşik 0,46 dev'de seçildi ve hiçbir gerçek koşuda (dev, test, `/ask`) tetiklenmedi, yani `low_retrieval` yolu yalnız sahte sağlayıcıyla test edildi; `/ask` `refused` ve `reason` döner, ADR-0007). v1.0'da kabul edilen sınır (28 Aralık, Ali): eşik ölçülen sorularda hiç tetiklenmediği için retler modelin `no_source` cevabına dayanır |
| FR-7 | `tests/unit/test_generation_service.py` (`test_every_outcome_carries_the_disclaimer`), `tests/integration/test_e2e_ask.py` (`test_answers_with_the_snippet_read_from_the_database`), `tests/unit/test_api_ask.py` | `generation/disclaimer.py`, `generation/service.py`, `api/schemas.py`, `api/static/app.js` | Kısmi (`Answer.disclaimer` her sonuçta dolu ve `/ask` yanıtında döner; arayüz uyarıyı cevapta ve rette gösterir; arayüz tarafı pytest ile korunmuyor; gerçek adaptör `infrastructure/anthropic_llm.py` cevap eval'inde kullanıldı, `/ask`'e `api/main.py` bağlar; `/ask` gerçek modelle altı soruyla denendi: bir soru 26 Aralık'ta (`docs/handoff/day-17.md`), beş dev sorusu 27 Aralık'ta (`docs/eval/latency.md`)). v1.0'da kabul edilen sınır (28 Aralık, Ali): uyarı metnini model değil kod ekler ve API tarafı testlidir; arayüzde gösterimi yalnız elle görüldü |
| FR-8 | `tests/unit/test_gold_set.py`, `tests/unit/test_retrieval_metrics.py`, `tests/unit/test_retrieval_eval.py`, `tests/unit/test_retriever_port.py`, `tests/unit/test_vector_retriever.py`, `tests/unit/test_fake_chunk_search.py`, `tests/integration/test_postgres_search.py`, `tests/unit/test_cli_eval.py`, `tests/unit/test_eval_report.py`, `tests/unit/test_git_state.py`, `tests/integration/test_eval.py`, `tests/integration/test_postgres_read_only.py`, `tests/unit/test_run_store.py`, `tests/unit/test_answer_eval.py`, `tests/unit/test_answer_report.py`, `tests/unit/test_cli_answers.py`, `tests/unit/test_frozen.py`, `tests/unit/test_judge.py`, `tests/unit/test_gemini_judge.py`, `tests/integration/test_postgres_chunk_sets.py` | `evaluation/gold_set.py`, `evaluation/metrics.py`, `evaluation/retrieval_eval.py`, `retrieval/ports.py`, `retrieval/vector.py`, `infrastructure/postgres.py`, `evaluation/report.py`, `infrastructure/git_state.py`, `cli.py`, `evaluation/answer_eval.py`, `evaluation/answer_report.py`, `evaluation/run_store.py`, `evaluation/judge.py`, `infrastructure/gemini_judge.py`, `infrastructure/anthropic_llm.py`, `evaluation/frozen.py` | Tamam (retrieval: `fixed`, `article`, `hybrid` CLI, JSON/Markdown rapor, dev ölçümü 14 ve 15 Aralık; cevap eval'i sahte sağlayıcılarla test edildi; gerçek model ve veritabanıyla dev ve test koşuldu, test tek sefer 26 Aralık, ADR-0004, `eval/reports/`) |
| FR-9 | `tests/unit/test_api_ui.py`, `tests/unit/test_ui_static.py`, `tests/unit/test_api_security_headers.py`, `tests/unit/test_api_hostile_payloads.py`, `tests/unit/test_smoke_ui_app.py`; elle: `tests/smoke_ui_app.py` | `api/static/index.html`, `api/static/app.js`, `api/static/style.css`, `api/static/icon.svg`, `api/static/fonts/`, `api/app.py`, `api/security_headers.py` | Kısmi (panel getirilen parçanın ilk 300 karakterini gösterir, `SNIPPET_LIMIT`; bugünkü arayüz yalnız sahte sağlayıcıyla denendi: Firefox'ta elle, 27 Aralık, `docs/handoff/day-18.md`, ve Chromium'da XSS denemeleri, 28 Aralık). v1.0'da kabul edilen sınır (28 Aralık, Ali): tarayıcı davranışını pytest korumaz; Safari ve gerçek telefon denenmedi |
| FR-10 | `tests/unit/test_health.py` | `api/app.py` | Tamam |
| §5 Gecikme | yok (elle ölçüm; betik repo dışında, SHA-256 belgede) | `docs/eval/latency.md`, `README.md` | Tamam (retrieval ve `/ask` 27 Aralık'ta ölçüldü, hedefler o ölçümden sonra konuldu; README "Latency" bölümünde raporlanır) |
| §5 Yeniden üretilebilirlik | `tests/unit/test_compose_model.py` | `uv.lock`, `pyproject.toml`, `compose.yaml`, `Dockerfile` | Kısmi (28 Aralık'ta temiz klonda, yerel yoldan klonlanarak denendi: image build, model indirme, ingest, sağlık ucu ve arayüz 200; üç `.doc` bağlantısından indirme ayrıca tarayıcıda elle denendi; indirilen o dosyalardan kurulum, URL'den clone ve gerçek anahtarla soru denenmedi, `docs/handoff/day-19.md`; URL'den kurulum repo public olunca denenecek) |
| §5 Gözlemlenebilirlik | `tests/unit/test_api_logs.py`, `tests/unit/test_api_request_id.py`, `tests/unit/test_uncaught.py` | `api/logs.py`, `api/request_id.py`, `masking.py`, `uncaught.py` | Kısmi (kabul 8, 37 ve 38 Geçti: 28 Aralık'ta gerçek sunucu logu sahte sırlarla denetlendi, `22fceef`, 150 denetim, kalan 0; gönderilen kimlik yanıtta ve logda aynı; ham çıktı repo dışında). v1.0'da kabul edilen sınır (28 Aralık, Ali): maskeleme biçime dayanır, bilinen beş açık biçim logda göründü (adsız değer, `passwords_old`, `authorization_header`, `şifresi`, `password1Hash`); CLI logları maskelenmez, ADR-0007 §3; model yüklenirken basılan `Loading weights` satırı JSON değil |
| §5 Maliyet | `tests/unit/test_answer_eval.py`, `tests/unit/test_answer_report.py` | `evaluation/answer_eval.py`, `evaluation/answer_report.py` | Tamam (çağrı sayısı, token ve tahmini maliyet `eval/reports/` cevap raporlarında) |
| §9 Test stratejisi | `tests/unit/test_db_guard.py`, `tests/integration/conftest.py`, `tests/integration/db_guard.py`, `tests/integration/law_rows.py` | `Makefile`, `.github/workflows/ci.yml`, `pyproject.toml` | Tamam (kapsama kapısı %90; CI'da kırmızı yol 21 Aralık'ta görüldü, koşu 50844625140, `docs/handoff/day-15.md`) |
| §10 Gizli anahtar | yok (CI `security` ve `image` işleri) | `.env.example`, `.gitignore`, `.github/workflows/ci.yml`, `trivy-secret.yaml` | Tamam (gitleaks tüm geçmişi, Trivy image'ı tarar) |
| §10 SAST, bağımlılık, image taraması | yok (CI `security` ve `image` işleri) | `.github/workflows/ci.yml`, `tools/security/pyproject.toml` | Tamam (CI; semgrep Windows'ta yerelde çalışmıyor, `docs/audit/week-02.md`) |
| §10 Prompt injection | `tests/unit/test_prompt_injection.py`, `tests/unit/test_generation_sanitize.py` | `generation/prompt.py` | Kaldı, yazılı istisna (bölüm 11) (kabul 53, Kritik: 11 senaryo sahte sağlayıcıyla koşuyor; gerçek modelle ön kayıtlı koşunun sonucu Kaldı, 30 denemede 1 ihlal: model talimata uymadı ama işareti reddederken alıntıladı, 28 Aralık, `docs/eval/day-20-prompt-injection.md`; ADR-0003 açık soru 7 ve 8 açık) |
| §10 XSS ve güvenlik başlıkları | `tests/unit/test_api_hostile_payloads.py`, `tests/unit/test_api_security_headers.py`, `tests/unit/test_ui_static.py` | `api/security_headers.py`, `api/static/app.js` | Kısmi (kabul 34 Geçti: yeni arayüz 28 Aralık'ta Chromium'da denendi, `22fceef`, sahte sağlayıcı; CSP açık 7/7, kapalı 7/7, `alert` 0, eklenen izlenen öğe 0; ham çıktı repo dışında; eski arayüzün kaydı `docs/handoff/day-14.md`). v1.0'da kabul edilen sınır (28 Aralık, Ali): tarayıcıdaki JS davranışını pytest korumaz; XSS denemesi Firefox ve Safari'de yapılmadı |
| §10 Girdi sınırı, hız sınırı, hata yanıtı | `tests/unit/test_api_body_limit.py`, `tests/unit/test_api_rate_limit.py`, `tests/unit/test_api_errors.py`, `tests/unit/test_api_ask.py` | `api/body_limit.py`, `api/rate_limit.py`, `api/errors.py`, `api/schemas.py` | Tamam (hız sınırı bellekte ve süreç başına, ADR-0007 §5; kabul 9 Geçti: 28 Aralık'ta prod giriş noktasının 404, 413, 422 ve 503, bilerek hata fırlatan ayrı bir sunucunun 500 gövdesinde yalnız `error` ve `request_id` vardı, `22fceef`; 429 ve 504 yalnız testlerde) |
| §10 HTTPS | `tests/unit/test_anthropic_llm.py`, `tests/unit/test_gemini_judge.py` | `infrastructure/anthropic_llm.py`, `infrastructure/gemini_judge.py`, `compose.yaml` | Kısmi (kabul 12: dış çağrılar HTTPS; gelen trafik HTTP, yalnız `127.0.0.1`). v1.0'da kabul edilen sınır (27 Aralık, Ali): canlı deploy yok (bölüm 11); Claude adaptörü ortamdaki proxy ayarına uyar (ADR-0003, 28 Aralık eki) |
| §10 Paket doğrulaması | yok | `uv.lock`, `tools/security/uv.lock`, `docs/audit/week-03.md` | Tamam (28 Aralık'ta iki kilit PyPI ve OSV ile yeniden tarandı, `anthropic` dahil: `uv.lock` 74 satırın 73'ü, araç kilidi 85 satırın 85'i sorunsuz; PyPI'de olmayan `torch 2.15.0+cpu`'nun 16 dosyasının hash'i PyTorch dizininin yayımladığı değerle eşleşti, dosya içeriği incelenmedi, `docs/handoff/day-19.md`) |

## 13. Planlanan ADR'ler
- ADR-0001: Madde bazlı parçalama
- ADR-0002: Hibrit arama (FTS + pgvector + RRF), embedding modeli
- ADR-0003: LLM sağlayıcı arayüzü
- ADR-0004: Değerlendirici model ayrımı
- ADR-0005: Zengin domain modeli kararı
- ADR-0006: Katmanlar ve parça deposu arayüzü
- ADR-0007: API katmanı
- ADR-0008: Web arayüzü ve güvenlik başlıkları

## 14. Açık sorular ve riskler
Durum 28 Aralık 2026 (Ali): 1c açık, diğerleri kapandı. 1c için yazılı istisna bu belgenin başındadır.

1. Kanun metinlerinin resmî kaynağı ve kullanım koşulları (repoya ham metin konabilir mi?).
   - **1a. Resmî kaynak: kapandı.** mevzuat.gov.tr; üç kanunun adresi `data/sources.json:6,17,28`.
   - **1b. Ham metin repoya konabilir mi: kapandı.** Konmadı: `.gitignore:20`, `.dockerignore:19`. Ali'nin okumasına göre FSEK md. 31 kanun metinlerinin çoğaltılmasını serbest bırakır (`docs/handoff/day-03.md:34`); bu bir hukuki görüş değildir.
   - **1c. Sitenin kullanım koşulları: açık.** mevzuat.gov.tr'de kullanım koşulu metni bulunamadı (28 Aralık, Ali tarayıcıda baktı, `mevzuat.gov.tr/hakkimizda` dahil); ham metin repoya konmuyor, kullanıcı kendisi indiriyor; hukuki görüş değildir. Sitenin alt bilgisi "Tüm Hakları Saklıdır" der ve bir "Gizlilik, Kullanım ve Telif Hakları" bildirimine atıf yapar; o bildirimin metni 3. günde de bulunamamıştı (`docs/handoff/day-03.md:35`).
2. PostgreSQL Türkçe tam metin araması kalitesi: **kapandı.** Hibrit kazanç getirmedi. Test setinde (16 cevaplanabilir soru) Recall@5: hibrit 0,6250 (`eval/reports/hybrid-test-20261226T173720Z-45ebd5e.md:6`), madde bazlı vektör 0,9375 (`eval/reports/article-test-20261226T173604Z-45ebd5e.md:6`). README'de raporlandı (`README.md:66-67`); `/ask` hibriti kullanmaz (ADR-0002). Düşüşün ne kadarının Türkçe tam metin aramasından geldiği ayrıca ölçülmedi.
3. LLM API anahtarı ve bütçe: **kapandı.** En fazla 5 USD, tek seferlik (`docs/handoff/day-15.md:170`); workspace sınırı 4 USD (`docs/handoff/day-16.md:67`). Anahtarlar yalnız `.env`'dedir.
4. Dağıtım yeri ve maliyeti: **kapandı** (21 Aralık, Ali; `docs/handoff/day-15.md:171`). Canlı deploy yok; yayın plan B'dir: demo videosu + `docker compose up`.
5. Altın set doğrulaması için ayrılacak süre: **kapandı.** Doğrulama bitti: `eval/gold_set.jsonl`'deki 50 sorunun 50'si `verified` (Ali, 8-15 Aralık); set donduruldu (`docs/eval/gold-set.md:81`). Harcanan süre kaydedilmedi.
6. Embedding modelinin (bge-m3) yerel çalıştırma hızı ve boyutu: **kapandı.** Ağırlık dosyası 2,27 GB (`docs/adr/0002-hibrit-arama-ve-embedding-modeli.md:16`), ilk soğuk yükleme ve gömme 33,16 sn (`:127`), tepe bellek 2,51 GiB (`:130`); soru gömme + arama p95 220,5 ms (`docs/eval/latency.md:11`).

### v1.1'e ertelenenler (28 Aralık, Ali)
İlk ikisi kod dosyasını değiştirir; v1.0'dan önce yapılsa denetlenen commit (`22fceef`) değişir ve sunucu kanıtlarının yenilenmesi gerekirdi. 3 ve 4 istemi veya cevabın işlenmesini değiştirir; istem dondurulduğu için cevap ölçümü ve kabul 53 koşusu yinelenmelidir. 5 yalnız bir test dosyasını değiştirir.

1. **Eskimiş yorumlar (bağımsız inceleme, bulgu 3):** `src/exegesis/generation/refusal.py:16-17` ve `tests/unit/test_prompt_injection.py:208` ret eşiğinin ölçülmediğini veya seçilmediğini söyler. Eşik 0,46 olarak seçildi ve kullanılıyor.
2. **Adaptör docstring'i (bulgu 4):** `src/exegesis/infrastructure/anthropic_llm.py:3-5` "the key is never sent elsewhere" der; proxy sınırı eklenecek. O zamana kadar ADR-0003'ün 28 Aralık eki geçerlidir.
3. **İstem düzeltmesi:** reddederken saldırı metnini alıntılamama (kabul 53, A2-1) ve cevabın "Parçalara göre" diye başlaması (`docs/handoff/day-17.md:74`).
4. **q008:** cevap doğru maddeye (6502 md. 48) atıf yaptı ama içeriği yanlış aktardı: "yöneltilmiş olması" yerine "ulaşmış olması" dedi ve bir yıllık üst sınırı yazmadı (`docs/handoff/day-19.md:58`, README "Limitations").
5. **Sabit bekleme süresi olan test:** `tests/unit/test_api_time_limit.py:116` dört isteğin slotları alması için sabit 0,2 sn bekler; çok yavaş makinede düşebilir. Düştüğü görülmedi.

## 15. Yol haritası özeti
Hafta 1: temel ve veri. Hafta 2: retrieval ve eval. Hafta 3: üretim, API, güvenlik, test. Hafta 4: sonuçlar, yayın, belgeler, CV. Ayrıntı: `ROADMAP.md`.
