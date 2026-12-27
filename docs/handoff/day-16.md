# Gün 16 devir notu (kapandı, 26 Aralık 2026)

Sonuçlar ve kapanış "5. Kapanış (26 Aralık)" bölümündedir. Aradaki bölümler yazıldıkları günün kaydıdır.

Plan modunda yazılan eski plan dosyası (`~/.claude/plans/linked-wondering-salamander-of-0ff4df35-…md`) **geçersizdir**. Geçerli plan bu dosyadakidir.

## 1. Adım 1: üretici adaptörü

Commit'ler (taban `feff3ec`; 22 Aralık 12:49'da push edildi; CI koşusu 51026535409 bu not yazılırken sürüyordu):
- `8248e29a465a6e44e880ecdb553dd275653b4cfc` `feat: add the Claude adapter behind the LLM port`
- `582142491f807f8dcc33c878b0dbdd7d91a4ba08` `docs: record the retry and time limits in ADR-0003`

İçerik: `infrastructure/anthropic_llm.py` (`claude-haiku-5-5`, `max_tokens` 4096, `effort` low, uyarlanabilir düşünme, JSON şemalı çıktı, zaman aşımı 30 sn / bağlantı 5 sn), `generation/ports.py` (`Usage`), `generation/parse.py` (`REPLY_SCHEMA`). Yeniden deneme: `/ask` 0, eval için `EVAL_MAX_RETRIES` = 2 (çağıran kod Adım 3'te). Anahtar yalnız `EXEGESIS_LLM_API_KEY`'den.

### Kanıtlar
- Maske kapısı (başlamadan önce): `2a0eda5` HEAD'de; `private_key`, `passphrase`, `şifre`, `sifre`, `password1`, `token2` → `[MASKED]`; `136 passed, 47 deselected`.
- Paketler: `anthropic==2.21.0` (yayın 14 Aralık), `jiter` 0.19.0 (6 Kasım), `docstring-parser` 0.18.0 (14 Nisan), `sniffio` 1.3.1 (25 Şubat 2024). `httpx2>=2.17.0` çalışma bağımlılığı oldu; bu eklemede kilitte hiçbir paketin sürümü değişmedi.
- `make check` çıkış 0: 1082 passed, 147 deselected, kapsama %92,80 (adaptör %100), import sözleşmeleri 2 kept.
- `pip-audit`: No known vulnerabilities found. `gitleaks` geçmiş taraması: 234 commit, no leaks found.
- `/ask` 503: `test_ask_answers_503_when_the_provider_fails` PASSED.
- Başlık açığı: `ANTHROPIC_CUSTOM_HEADERS` içindeki `Authorization` / `x-api-key` proje anahtarının yerine geçiyor veya yanında gidiyordu. Testler önce kırmızı (3 failed), düzeltmeden sonra yeşil.
- TLS (anahtarsız el sıkışma, adaptörün TLS ayarıyla): TLSv1.3, `TLS_AES_256_GCM_SHA384`, `CERT_REQUIRED`, `check_hostname` True, alt sınır TLSv1_2, sertifika `api.anthropic.com` (Google Trust Services WE1).
- Mutasyon (yalnız özet; ham çıktı diskte yok): yönlendirme izleme, `base_url` sabitinin kaldırılması, sertifika denetimi, hata zinciri, boş anahtar denetimi, `stop_reason` denetimi, SDK log seviyesi, kimlik kancası, `x-api-key` silme, varsayılan deneme sayısı, deneme argümanı, TLS alt sınırını 1.0'a indirme → testler düştü. TLS alt sınırı satırını silen mutant yaşıyor: bu makinedeki Python varsayılanı zaten TLSv1_2.
- `make test-integration` koşulmadı (veritabanı koduna dokunulmadı).

### Bilinen sınırlar
- 30 sn her ağ beklemesini sınırlar, çağrının toplamını değil; `/ask` için toplam süre sınırı yok (Gün 17).
- Yeniden deneme açıkken SDK `retry-after`'ı üst sınırsız bekler (eval bunu kullanacak).
- `ANTHROPIC_CUSTOM_HEADERS` ile kimlik dışı başlıklar (ör. `Cookie`, `Proxy-Authorization`) hâlâ eklenebilir.
- TLS ayarı testi istemcinin özel alanlarını okur.
- Adaptörü kuran bir giriş noktası yok.

## 2. Adım (e): tek gerçek çağrı

Betik repo dışında: `C:\dev\inceleme\day16_smoke.py` (SHA-256 `6bd3dea090498d17ad793361ec944990bc7aefab8efb62bcf5855d2dcbe21155`), uydurma soru ve parça. Komut: `uv run --no-sync --env-file .env python -P -B C:\dev\inceleme\day16_smoke.py`.

| Koşu | status | stop_reason | token | error | parse |
|---|---|---|---|---|---|
| 1 (boş anahtar) | none | none | none | `LLMError` | failed |
| 2 | 401 | none | none | `LLMError` | failed |
| 3 (yeni anahtar) | 401 | none | none | `LLMError` | failed |
| 4 (service account anahtarı) | 200 | end_turn | input=741 output=90 | none | ok |

- Koşu 1: `.env` yüklendiğinde değişken dolu değildi (yalnız True/False kontrolü). Adaptör istemci kurulmadan hata verir (`anthropic_llm.py:71-73`), istek gönderilmedi.
- Ali `.env`'i düzeltti; kontrol: dolu True, `sk-ant-` ile başlıyor True.
- Koşu 2: istek sunucuya ulaştı, kimlik reddedildi (401). Tekrar denenmedi.
- Maliyet (koşu 1-3): token bildirilmedi.
- Başlık biçimi 401'in nedeni değil: kişisel anahtar (`sk-ant-usr-`), adaptörü ve SDK'yı atlayan model listesi isteğinde hem `x-api-key` hem `Authorization: Bearer` ile reddedildi; service account anahtarı iki biçimle de kabul edildi (aşağıdaki tablo). **Kişisel anahtarın neden reddedildiği belirlenmedi**; o türün Bearer ile çalışıp çalışmadığı da bu testlerden söylenemez.
- Koşu 3: Ali `.env`'e yeni anahtar yazdı; kontrol: dolu True, `sk-ant-` ile başlıyor True. Yine 401, tekrar denenmedi. Adaptör logu: `type=AuthenticationError status=401 provider_request_id=req_011CiGZfP6f3RV3wwJJ9yd6i`. Neden hâlâ belirlenmedi.
- Koşu 3'ten önce betikte log ayarı değişti: `logging.disable` yerine yalnız adaptörün log satırı görünür, SDK ve HTTP logları kapalı. Yeni SHA-256 `6ecbf7a9d719c5ccf9a416facefda3b8515a93f5d28a181eb0456b2ce4ecf41c` (yukarıdaki SHA koşu 1-2'ye aittir).
- Koşu 4: kullanılan anahtar türü service account (`exegesis-local-sa`). Başarılı koşuda adaptör log satırı yazmaz.
- Koşu 4 maliyeti (hesaplanan): 741 × 0,10 / 1.000.000 + 90 × 0,50 / 1.000.000 = **0,000119 USD** (`claude-haiku-5-5`, 100K token altı fiyat, vergi hariç). Console kullanım sayfasından doğrulanmadı.
- API, adaptörün `thinking` (uyarlanabilir), `effort` ve JSON şeması ayarlarını kabul etti; dönen metin `parse_model_reply`'dan geçti. Kanıt tek istektir.
- Her yeni gerçek çağrı ayrı onay ister.

### Model listesi testleri (`GET /v1/models`)
Betik repo dışında: `C:\dev\inceleme\day16_models.py` (SHA-256 `475d8566e394b89b51001228740757a8fd8bfe2d59d2b30d26b3730e0f1a381c`, TLS alt sınırı 1.3). `anthropic-version` ve tek kimlik başlığı gönderir; yeniden deneme ve yönlendirme yok, ortamdan ayar almaz.

| Anahtar | Yöntem | status | error | request_id |
|---|---|---|---|---|
| kişisel (`sk-ant-usr-`) | `x-api-key` | 401 | `authentication_error`: invalid x-api-key | `req_011CiGaKLwV2Hkgsaw2HJQBj` |
| kişisel (`sk-ant-usr-`) | Bearer | 401 | `authentication_error`: invalid x-api-key | `req_011CiGaKN2jAd6zZEPytp1tc` |
| service account | `x-api-key` | 200 | yok | `req_011CiGbTfVHxAweWEB1ncAJv` |
| service account | Bearer | 200 | yok | `req_011CiGbTgxqkxK89WUqsVyg1` |

## 3. Bütçe ve limitler
- Bütçe (Ali, 22 Aralık): 5 USD kredi + 1 USD vergi, tek sefer; workspace sınırı 4 USD.
- AI Studio (Ali, 22 Aralık): `gemini-3.5-flash-lite` RPM 15, TPM 250K, RPD 500. `gemini-3.8-flash` ve `gemini-3.6-flash` RPM 5, TPM 250K, RPD 20.

## 4. Adım 2-7 planı

Yön uygun (Ali); her adım ayrı commit ve ayrı onay. Sıra: **2 → 3 → 4a → 4b → 4c → 6 → 5 → 6b → 7**. Her commit öncesi tam diff, `git status --short`, `make check`; push öncesi `gitleaks`. CI'da gerçek LLM çağrısı yok.

### Model ve yedek kuralı
- Değerlendirici: `gemini-3.5-flash-lite` (ücretsiz katman), çağrılar arası en az 5 sn.
- Lite, istem bir kez değiştirildikten sonra da geçme ölçütünü karşılamazsa `gemini-3.8-flash`'a geçilir (en az 12 sn ara): aynı ölçüt, yeni sahte iddialar, değiştirilmiş istem, ikinci istem değişikliği yok. Kör etiketler yeniden kullanılır.
- 3.8-flash da geçemezse test onunla koşulur, faithfulness "doğrulanmamış" etiketlenir.
- Model yalnız dondurmadan önce değişir. Değişirse dev değerlendirmesi baştan yapılır; iki modelin puanları aynı tabloda birleştirilmez.

### Kota
Dev değerlendirme üst sınırı **30** (model cevaplanamaz 6 soruya da cevap verebilir). Kodda henüz böyle bir sınır yok; Adım 3'te yazılacak.

| İş | Çağrı | +%30 yeniden deneme |
|---|---|---|
| Dev değerlendirme | 30 | 39 |
| Sahte iddialar | 5 | 7 |
| İstem değişirse tekrar | 35 | 46 |
| Test | 20 | 26 |
| Toplam | 90 | 118 |

Lite'ta hepsi bir günlük kotaya sığar. 3.8-flash'a geçilirse (RPD 20) dev ve yeni sahte iddialar 35-46 çağrıyla 2-3 gün, test 1-2 gün. %30 payı tahmindir. TPM için dakikada 12 çağrıda çağrı başına ortalama ~20.000 token'ın altı gerekir (ölçülmedi).

### Adım 2 `feat:` değerlendirici adaptörü
- `evaluation/judge.py` (port, istem, ayrıştırma), `infrastructure/gemini_judge.py`, `AGENTS.md`, `.env.example` (`EXEGESIS_JUDGE_API_KEY=`), çekirdek katmanlara `httpx2` yasağı (`pyproject.toml`).
- Doğrudan HTTP (`httpx2`, bağımlılık eklendi). Sabit model kimliği; anahtar `x-goog-api-key` başlığında (URL'de değil); yönlendirme izlenmez; TLS ≥ 1.2; JSON şemalı çıktı; sabit zaman aşımı ve çıktı sınırı. Alan adları yazılırken güncel belgeden doğrulanır.
- 429: sunucunun bekleme süresine uyulur, en çok 3 deneme; bekleme 60 sn'yi aşıyor veya günlük kota bitmişse sonuçlar kaydedilip durulur. 5xx: sınırlı deneme.
- Girdi: soru, getirilen parçalar (`sanitize`), model cevabı; referans cevap yok. Çıktı: `{claim, supported}` listesi; faithfulness = desteklenen / toplam.
- Testler: 429'un iki dalı, bozuk JSON, boş iddia listesi, anahtar sızmaması, TLS, parça metnindeki talimat sistem istemine girmiyor.

### Adım 3 `feat:` cevap eval'i
- `evaluation/answer_eval.py`, `answer_report.py`, `run_store.py`, `cli.py`. `eval --config article --answers` ve `judge --run <klasör>`.
- `eval/runs/<id>/` (`manifest.json`, `answers.jsonl`, `judgements.jsonl`), **git'te izlenir**; commit öncesi `gitleaks`. Her soru biter bitmez yazılır.
- (d) Getirilen parçaların metni değil kimliği ve hash'i tutulur. `judge --run` parçaları veritabanından okur; hash tutmazsa durur.
- (c) `--resume` yalnız sağlayıcı hatası alan soruyu yeniden dener; deneme üst sınırı ön kayıtta yazılır. `UNVERIFIED` veya ret alan soru yeniden denenmez. Manifest uyuşmazsa veya `src/` değişmişse reddeder.
- Kirli ağaç denetimi `eval/runs/` ve `eval/reports/` dışına bakar ve `--resume` ile `judge --run`'ı kilitlemez (testli).
- Çağrı üst sınırı (dev değerlendirme 30); token, tahmini maliyet, çağrı sayısı, süre raporda. `EVAL_MAX_RETRIES` burada kullanılır (ADR-0003 cümlesi güncellenir).
- `spec.md` FR-8 ve `AGENTS.md` aynı commit'te.

### Adım 4a `docs:` ön kayıt (ölçümden ÖNCE, tek commit)
- Eşik: 24 cevaplanabilir dev sorusunun en yüksek B skorlarının en küçüğü, 0,01'e aşağı yuvarlanır. Sonradan değişmez.
- Cevaplanamaz soruda `UNVERIFIED` doğru ret sayılmaz, ayrı yazılır; cevaplanabilirde yanlış retten ayrı sayılır.
- (f) `UNVERIFIED` spec'te `refused=true`'dur; ret doğruluğunda ayrı sayıldığı `spec.md` bölüm 8'e yazılır.
- Boş iddia listesi ortalamaya girmez, sayısı yazılır. Faithfulness asıl ölçü soru bazında ortalama; iddia bazındaki oran ek bilgi.
- `error` olan soru paydada kalır ve başarısız sayılır. Değerlendirilemeyen cevap varsa rapor "eksik".
- Atıf doğruluğu: `ANSWERED` cevaplanabilir sorularda atıfların beklenen maddelerde olan payı.
- `--resume` üst sınırı: soru başına en çok 2 deneme (ilk koşu hariç); sonra soru `error` kalır ve paydada başarısız sayılır.
- Değerlendirici geçme ölçütü: eklenen sahte iddiaların en az %80'i yakalanır (5'te 4) ve kör etiketlerle uyum en az 10'da 8. Geçmezse istem bir kez değişir, yeni sahte iddialarla tekrar; sonrası "Model ve yedek kuralı".
- (a) Kör etiket cevap düzeyinde ikili: "bütün iddialar kaynakta var / yok". Değerlendirici karşılığı: desteklenen = toplam ise "var". Ali her cevabın yanında getirilen parçaları görür.
- (b) Sahte iddialar zor türden: değiştirilmiş süre veya sayı, ters çevrilmiş koşul, yanlış maddeye bağlanan hüküm; her türden en az bir. "Yanlış maddeye bağlanan hüküm" sahte iddiası cevap **metnine** yazılır: değerlendiriciye atıf listesi gitmez (Ali, 22 Aralık: faithfulness = iddia getirilen parçalarda destekleniyor mu; atıf doğruluğu ayrı metrik).
- **Karar B** (Ali, 22 Aralık): `provider_refusal` (sağlayıcının cevap vermeyi reddetmesi) ret sayılmaz (ne doğru ne yanlış), paydada kalır, sayısı iki ret oranının yanına yazılır. Ön kayıt `6b1520e` (`docs/eval/day-16-on-kayit.md`); rapor kodunda uygulandı: `26c0b4c`.
- Test sonucu varsayılan retriever'ı değiştirmez (B kalır); B geride kalırsa ADR-0002'ye not. Testten sonra eşik, istem, retriever ayarlanmaz.

### Adım 4b `docs:` dev ölçümü
Skorlar (LLM'siz) → eşik → üretim → değerlendirici. `LOW_RETRIEVAL`, `NO_SOURCE`, `UNVERIFIED`, sağlayıcı reddi ayrı; yeniden üretim faydası; yanlış ret (düşürülen etiketler listelenir, Ali onaylar); tepe bellek (`PeakWorkingSet64`, tek model süreci). İstem değişikliği yalnız burada, ayrı commit ve yeniden ölçüm.

### Adım 4c `docs:` değerlendirici kontrolü (dondurmadan önce)
Bağlayıcı metin `docs/eval/day-16-on-kayit.md`'dir. Tam 5 dev cevabının kopyasına birer sahte iddia (en az 4'ü yakalanmalı; yakalanma tanımı "Ek"). Tam 10 dev cevabını Ali kör etiketler (en az 8 uyuşmalı), 2×2 tabloyla. 1. tur sonrası "Ek 2": kimlik sırasıyla 11-20'lik ek örnek (en az 8).

(Düzeltme, 26 Aralık: bu paragraf önceden "en az 5" sahte iddia ve "en az 10" etiket diyordu; ön kayıtla çelişiyordu.)

### Adım 6 `feat:` test split koruması
`--split test --confirm-test`; mevcut test raporu, kirli ağaç, eksik veya uyuşmayan `eval/frozen.json` → ret; yarım koşu yalnız `--resume`. FR-8 aynı commit'te. Testler uydurma altın setle.

### Adım 5 `chore:` dondurma
`eval/frozen.json`: eşik, k, iki istemin SHA-256'sı, model kimlikleri, üretim ayarları, test yapılandırmaları, `gold_set_sha256`, embedding model revizyonu, madde ve sabit parça kümesi özetleri. Birim test kodla eşleşmeyi denetler.

### Adım 6b `docs:` test koşusu
Yalnız Ali'nin "koş" demesiyle, tek sefer. Retrieval A/B/C; üretim ve faithfulness yalnız B (test 16 cevaplanabilir + 4 cevaplanamaz). Değerlendirme bitmeden ham test cevapları okunup hiçbir şey ayarlanmaz. Raporlar `docs:` ile commit'lenir.

### Adım 7 `docs:` ADR-0004 ve kapanış
ADR-0004 (`Proposed`): sağlayıcı ayrımı ve değerlendirici yanlılığı; veri kullanımı (ücretsiz katmanda girdiler ürün geliştirmede kullanılır ve insanlar okuyabilir; gönderilen: kamuya açık kanun metni, altın set soruları, model cevapları, kişisel veri yok); n sınırı (tek soru 16'da 6,25, 4'te 25 puan); eşiğin dev'e göre seçilmesi; **üretim deterministik değil, test tek koşudur; koşular arası değişkenlik ölçülmedi**; model seçim gerekçesi kota, sınırı daha küçük model olması; bütçe. `spec.md`, `STATUS.md`, bu devir notu. Kabul 28 ve 57; kabul 12 Kısmi kalır (gelen HTTPS).

Gün kapanışı anlat testi: "Faithfulness, değerlendirici yanlılığı, n sınırı" (Ali kendi cümleleriyle).

## Gerçek koşulardan önce (Ali)
- Adım 2 sonrası `EXEGESIS_JUDGE_API_KEY`. (`EXEGESIS_LLM_API_KEY` geçerli: service account anahtarı.)
- Gemini koşullarının (18+, profesyonel kullanım) uygunluğunu teyit.

## Adım 2 sonucu (22 Aralık)
- Tamamlandı: `b2d47476d388a1e5d3da0453e4f18724c7a6dd26` `feat: add the Gemini judge adapter behind the LLM port`.
- Gemini hakemi tek gerçek istekle doğrulandı: `result: ok`, 2 iddia, `supported: [True, False]`, `input=278 output=43`. Bu, hakem kalitesini ölçmez; kalite 4c'de ölçülecek.
- TLS alt sınırı değerlendiricide 1.3, üreticide 1.2.
- Adım 3'ün `spec.md` commit'inde faithfulness tanımı yazılacak: "cevaptaki iddiaların getirilen parçalarda desteklenen payı".

## Adım 3 sonucu (22 Aralık)
- Tamamlandı: `7fe35eea49f0bd65a8d5b636cd6cf68f621a48e4` `feat: add the answer eval and judge commands`. Gerçek model ve veritabanıyla **koşulmadı**.
- Bilinen sınır: Gemini içerik engeli sağlayıcı hatası sayılır (üç ardışık hata sayacına da girer).
- Gün kapanışı: `spec.md` FR-5 ve FR-7 satırlarındaki "gerçek LLM adaptörü yok" ifadeleri güncellenecek.

## Adım 4b: ret eşiği (22 Aralık)
- **Eşik: 0.46** (ön kayıt bölüm 1). En küçük değer `q028`'in `top_score`'u, 0.4624.
- Kaynak: `eval/reports/article-dev-20261222T194843Z-d4a9468.json` (commit `d4a9468`, `dirty: false`, 24 ölçülen soru). LLM veya hakem çağrısı yok.
- Bilinen sınır: eşik tek bir sorunun skoruna dayanıyor.
- Retrieval raporu cevaplanamaz soruların skorunu listelemiyor; `AGENTS.md`'deki "yalnız dev soruları listelenir" ifadesi gün kapanışında netleştirilecek.

## Sıradaki
Adım 4b dev ölçümü; test setine dokunulmaz.
- Workspace sınırı (4 USD), anahtarın workspace'i ve auto-reload'un kapalı olduğu 22 Aralık'ta Ali tarafından ekran görüntüsüyle doğrulandı.
- Sıradaki: Docker'ı açıp db'yi başlat, sonra dev üretimi (ayrı onayla):
  `uv run --no-sync --env-file .env exegesis eval --config article --answers --min-top-score 0.46`
- Sonra: getirilen parçaları hash'ten gösteren repo dışı betik (hakem kararlarını göstermez), sahte iddialar ve kör etiketler, commit, ardından hakem. Ön kayıttaki sıra geçerli.

## Adım 4b-4c sonucu: hakem kontrolü (26 Aralık)
- 1. tur: sahte iddia 5/5, kör etiket uyumu 6/10 (eşik 8/10), kaldı. İddia tanımı değiştirildi (ön kayıt Ek 2; `10d1f21`).
- 2. tur: sahte iddia 5/5, ilk 10 uyumu 10/10, ek 10 uyumu 8/10 (tam eşik). Üç ölçüt karşılandı; ön kayda göre faithfulness "doğrulanmış".
- Rapor: `eval/reports/answers-article-dev-20261226T165513Z-2189989.{json,md}` (soru ortalaması 0,9621, iddia oranı 82/87).

### Sınırlar
- İlk 10 bağımsız doğrulama değil: tanım o cevaplar görüldükten sonra yazıldı.
- 20 kör etiketin hepsi "var": uyum yalnız hakemin yanlış yere "yok" demesini ölçer.
- Bu 20 cevapta 12 hukuk cümlesi (veya cümle parçası) iddia listesine hiç girmedi; faithfulness yalnız listelenen iddiaları kapsar. "Hukuk hakkında / değil" ayrımını ajan yaptı.
- 0,46 ret eşiği dev koşusunda hiç tetiklenmedi (`low_retrieval` 0).
- Sahte iddia testi, atlanan cümleyi ölçmez.

## 5. Kapanış (26 Aralık)

### Test koruması, dondurma, koşu
- `12e757f` `feat: guard the test split behind a frozen configuration`
- `45ebd5e` `chore: freeze the eval configuration` (`eval/frozen.json`)
- `bf5ee64` `docs: add the test split results`; CI koşusu 51984574785 success.

Test seti tek sefer ölçüldü (commit `45ebd5e`; 16 cevaplanabilir, 4 cevaplanamaz).

| Retrieval | Recall@5 | MRR@5 | Rapor (`eval/reports/`) |
| --- | --- | --- | --- |
| A (sabit parça, vektör) | 0.8750 | 0.6687 | `fixed-test-20261226T173447Z-45ebd5e` |
| B (madde, vektör) | 0.9375 | 0.7656 | `article-test-20261226T173604Z-45ebd5e` |
| C (madde, hibrit) | 0.6250 | 0.5469 | `hybrid-test-20261226T173720Z-45ebd5e` |

Cevap (B), `answers-article-test-20261226T174254Z-45ebd5e` (`tam`): doğru ret 4/4, yanlış ret 0/16, atıf 13/22 (soru ortalaması 0.6771), faithfulness soru ortalaması 0.9458 ve iddia 69/75; üretim 20 çağrı, tahmini 0.0129 USD; hakem 16 çağrı.

B testte geride değil: varsayılan retriever B kalır, ADR-0002'ye not gerekmez (ön kayıt bölüm 6). Sınırlar: ADR-0004 "Bilinen sınırlar" (1-10).

### Ölçümler
- Yeniden üretim dev ve testte hiç tetiklenmedi (`asked_twice` 0), `unverified` 0: faydası ve katı eşleşmenin yanlış reddi bu veriyle ölçülemedi.
- Tepe bellek (test koşusu, süreç `PeakWorkingSetSize`, `day16_mem.py`; loglar `C:\dev\inceleme\day16-test-*.log`): retrieval A, B, C 1,91 GiB; cevap 1,92 GiB; hakem 0,10 GiB. Sınır: tek ölçüm, db konteyneri dahil değil. Gün 17 kaynak limitine (kabul 48) girdi.

### Kabul eşlemesi
| Kabul | Sonuç | Kanıt |
| --- | --- | --- |
| 28 | Geçti | `docs/adr/` 0001, 0002, 0003, 0004, 0006, 0007, 0008; her birinde `Durum:` satırı (`grep -n "^Durum" docs/adr/*.md`); 0004 `fc1197a` |
| 57 | Geçti (ADR-0004 sınırlarıyla) | `eval/reports/answers-article-test-20261226T174254Z-45ebd5e.{json,md}` (`tam`, 16 cevap, 69/75), dev cevap raporları, `docs/eval/day-16-on-kayit.md` hakem kontrolü, `bf5ee64`, CI 51984574785 |

### ROADMAP Gün 16 hedefi (`ROADMAP.md:44`)
| Hedef | Kanıt |
| --- | --- |
| Test setinde tek seferlik sonuç tablosu | yukarıdaki tablo, `bf5ee64` |
| Farklı sağlayıcılı değerlendirici | `gemini-3.5-flash-lite` (üretici `claude-haiku-5-5`) |
| ADR-0004 | `docs/adr/0004-degerlendirici-model-ayrimi.md`, `Accepted` |

### Kapanan küçük işler
- `gitleaks dir tests` bulgusu (maskeleme testinin uydurma değeri): satıra `gitleaks:allow` (`bb1dce6`); `dir` ve geçmiş taraması temiz.
- `AGENTS.md`: retrieval raporunun yalnız cevaplanabilir dev sorularını listelediği yazıldı. `spec.md` FR-3..FR-8 satırları güncellendi.

### Anlat testi
"Faithfulness, değerlendirici yanlılığı, n sınırı": geçti (26 Aralık; ikinci turda depo dosyalarına bakarak).

### Sıradaki
Gün 17: prod Docker (`ROADMAP.md`).
