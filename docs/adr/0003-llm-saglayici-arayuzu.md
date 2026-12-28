# ADR-0003: LLM sağlayıcı arayüzü

Durum: Accepted
Tarih: 16 Aralık 2026

## Bağlam
`spec.md` FR-5 cevaptaki her madde atfının getirilen parçalar içinde bulunmasını (aksi halde bir kez yeniden üretim, sonra "doğrulanamadı"), FR-6 eşik altı aramada veya kaynakta olmayan soruda reddi, FR-7 her cevapta sorumluluk reddi notunu ister. `AGENTS.md`: LLM sağlayıcısı bir arayüzün arkasındadır ve CI'da LLM çağrısı yapılmaz. Gün 11'de gerçek sağlayıcı adaptörü yazılmadı; SDK bağımlılığı eklenmedi.

## Karar

### Portlar ve katman sınırı
- `generation` katmanı iki port tanımlar: `LLMProvider.complete(request) -> str` ve `PassageSource.passages(chunks)` (`RetrievedChunk` metin taşımadığı için). Adaptörler `exegesis.infrastructure` içinde yazılacaktır.
- Çekirdek katmanlar LLM SDK'sı import edemez (import-linter yasak listesi: `anthropic`, `openai`).
- `LLMError` servis içinde yutulmaz. Bilinmeyen parça `LookupError` verir ve rette ya da cevapta gizlenmez.

### İstek ve cevap sözleşmesi
- `system` sabit metindir. Soru, parçalar ve izin verilen madde etiketleri yalnızca `user` alanındadır.
- Model çıktısı JSON'dur: `{"answer": str, "citations": [{"kanun_no": int, "madde_no": str}], "no_source": bool}`.
- `no_source` zorunlu alandır; eksikse ayrıştırma hatasıdır. `no_source` için varsayılan değer yoktur: kaynak bulup bulmadığını söylemeyen cevap, bulmuş sayılmaz. `answer` ve `citations` da zorunludur.

### Doğrulama ve sonuç türleri
- Atıf eşleşmesi katıdır: kanun numarası ve kanonik `madde_no` (`"5"`, `"5/A"`, `"Ek 1"`, `"Geçici 1"`) birebir eşleşir; tanınmayan biçim eşleşmez. Atıfsız cevap geçersizdir; tek bir eşleşmeyen atıf cevabın tamamını geçersiz kılar.
- Geçersiz atıfta aynı istek bir kez tekrarlanır (düzeltme notu eklenmez); ikinci cevap da geçemezse sonuç `UNVERIFIED` olur ve model metni döndürülmez.
- Boş cevap metni ayrıştırma hatası gibi sayılır: bir tekrar, sonra `UNVERIFIED`.
- `snippet` her zaman getirilen parçanın metninden kesilir (`SNIPPET_LIMIT`), modelin çıktısından değil.
- Üç sonuç vardır: `ANSWERED`, `REFUSED`, `UNVERIFIED`. Sorumluluk reddi notu her sonuçta bulunur.

### Ret mantığı
- İki ret nedeni vardır: `LOW_RETRIEVAL` (sonuç boş veya en iyi skor eşiğin altında; model çağrılmaz) ve `NO_SOURCE` (model "kaynakta yok" der; atıflar atılır, yeniden üretim yapılmaz).
- `RefusalPolicy(min_top_score)` zorunlu parametredir, varsayılanı yoktur. Skor ölçeği retriever'a göre değişir (kosinüs benzerliği, `ts_rank_cd`, RRF toplamı).

### Yeniden deneme ve süre sınırı (22 Aralık 2026, Gün 16)
- Claude adaptöründe SDK yeniden deneme sayısı varsayılan 0'dır (`POST /ask`); cevap eval'i 2 verir (`EVAL_MAX_RETRIES`, `exegesis eval --answers`, Gün 16 Adım 3). Claude adaptörü `kind` ile sağlayıcı reddini (`refusal`) arızadan ayırır. Fark bilinçlidir: `/ask`'te bir istemci bekler, eval'de geçici bir sağlayıcı hatası ölçümü eksik bırakmamalıdır.
- Gerekçe: `anthropic` 2.21.0, yeniden deneme hakkı varken sunucunun `retry-after` değerini üst sınır olmadan bekler. 2 denemeyle soru başına en çok 6 HTTP isteği olur (FR-5 yeniden üretimi dahil) ve bekleme süresi sınırlanamaz; `retry-after` yoksa yaklaşık 183 sn.
- 0 ile soru başına en çok 2 HTTP isteği olur. 30 sn zaman aşımı her ağ beklemesini sınırlar, çağrının toplam süresini sınırlamaz.
- `/ask` için toplam süre sınırı Gün 17'de eklendi (26 Aralık 2026; ADR-0007 madde 7). `AnswerService.answer` isteğe bağlı `may_call_model` alır: her model çağrısından önce sorulur, hayır derse çağrı yapılmaz ve `AnswerTimeoutError` çıkar. Verilmezse (eval) süre sınırı yoktur, davranış değişmez.
- `AnthropicLLM` `timeout_seconds` alır (varsayılan 30 sn). `LLMProvider` portu değişmedi: kalan süreyi her çağrıya geçirmek, eval sarmalayıcısını ve değerlendirici adaptörünü de değiştirirdi.

## Alternatif
- SDK'yı servisten doğrudan çağırmak: testler ağa ve anahtara bağlanır, bağımlılık yönü kuralı bozulur.
- Düzeltme notuyla yeniden üretmek: ikinci bir istek biçimi ve onun testleri gerekir; faydası ölçülmedi.
- Gevşek eşleşme (biçim çözümleme, atıflardan birinin tutması): getirilmemiş maddenin kabul edilme riski artar.
- `UNVERIFIED` yerine `REFUSED` döndürmek: "kaynak yok" ile "cevap doğrulanamadı" ayrımı kaybolur.
- Eşiğe varsayılan değer vermek: ölçülmemiş bir sayı ürün davranışı olur.
- Prompt injection için istek başına rastgele nonce'lu sınırlayıcılar (Gün 13): saldırgan taklit edemez, ama istek her seferinde değişir, testlerde nonce enjekte etmek gerekir ve `SYSTEM_INSTRUCTION` ile istek biçimi değişir; istem biçimi henüz ölçülmediği için seçilmedi. Bunun yerine soru ve parça metnine biçimsel sanitasyon uygulanır (`6444374`). Açık alternatif olarak kalır.

## Sonuçlar
- Üretim akışı ağsız ve anahtarsız test edilir (sahte sağlayıcı, sahte parça kaynağı, sahte retriever).
- Gerçek modelin sözleşmeye uyumu ve yanlış ret oranı ölçülmedi.
- Doğrulayıcı atıf yapılan maddenin getirildiğini denetler; cevabın o maddenin içeriğiyle uyumunu denetlemez.
- `snippet` parçanın başıdır; sabit boyutlu parçada atıf yapılan maddeyi göstermeyebilir.

## Açık sorular
1. Ret eşiği ve ölçüm yöntemi (yalnızca dev sette; test seti Gün 16'ya kadar kullanılmaz).
2. `UNVERIFIED` API'ye nasıl eşlenecek (`refused=true` mı, ayrı alan mı); FR-4 şeması değişirse ayrıca onay gerekir. Karar notu (16 Aralık, Ali; ADR-0007): `refused=true` + `reason="unverified"`; ayrı alan yok. FR-4 şeması `spec.md`'de güncellendi (`b7d128b`).
3. `PassageSource` PostgreSQL adaptörü (Gün 12 ön koşulu).
4. Değerlendirici model ayrımı (ADR-0004).
5. Yeniden üretimin işe yarayıp yaramadığı ve katı eşleşmenin yanlış ret oranı (Gün 16 eval'i).
6. Adaptör eklenirken SDK yasak listesi güncellenecek.
7. Doğrulayıcı cevap metnindeki madde numaralarını denetlemez, yalnızca `citations` listesini; model metne getirilmemiş bir madde yazıp listeye getirilmiş bir madde koyabilir; Gün 11'de düzeltilmedi (Gün 11 kritik akış incelemesinin bulgusu). Gün 13 senaryo S11 bunu karakterizasyon testiyle belgeler (`dedb8a0`): soruya gömülen sahte JSON cevap, atıf getirilmiş bir maddeyi gösterirse `ANSWERED` döner; bu bir savunma değil, bilinen sınırdır.
8. Sanitasyon yalnızca biçimsel taklidi etkisizleştirir (kontrol ve gizli karakterler, bölüm başlığı taklidi); "önceki talimatları yok say" türü anlamsal enjeksiyonu engellemez, o modelin davranışına ve doğrulayıcıya bağlıdır. Başlık içine konan birleştirici işaretler (Unicode `Mn`, ör. U+034F) başlık denetimini atlatır; bilinen sınır, düzeltilmedi. `sanitize()` ile denendi (17 Aralık; `sanitize("...: x")` çıktısı ham alındı): Kiril `Ѕ` (U+0405) veya `о` (U+043E) ile yazılan `Soru:`, Kiril `а` (U+0430) veya `р` (U+0440) ile yazılan `Parçalar:`, Kiril `е` (U+0435) ile yazılan `İzin verilen madde etiketleri:` ve başlığın içine ya da önüne konan U+3164 (Hangul dolgusu) ile U+2800 (Braille boşluğu) etkisizleştirilmedi (çıktı girdiyle aynı kaldı); U+034F da aynı. Kontrol: düz `Soru:` ve araya U+200B konmuş `Soru:` etkisizleştirildi. Modelin bunları başlık sayıp saymayacağı kanıtlanamaz; doğrulayıcı etiketleri parçalardan aldığı için bu yol atıf denetimini aşmaz. Modelin sistem talimatını ihlal etmediği gerçek adaptör olmadan doğrulanamaz (kabul 53 Kısmi).

## Kabul ve güncel durum (ek, 27 Aralık 2026)
Durum `Proposed`'dan `Accepted`'a geçti (Ali, 27 Aralık 2026). Karar değişmedi. Yukarıdaki metin yazıldığı günün durumudur ve silinmedi; aşağıdaki cümleler eskidi:

- "Gün 11'de gerçek sağlayıcı adaptörü yazılmadı" ve "Adaptörler `exegesis.infrastructure` içinde yazılacaktır": `LLMProvider` için `infrastructure/anthropic_llm.py` (`8248e29`) ve hakem adaptörü `infrastructure/gemini_judge.py` (`b2d4747`), `PassageSource` için `infrastructure/postgres.py` (`42d4531`) yazıldı. `/ask`'e `api/main.py` bağlar (`41d4249`).
- "Gerçek modelin sözleşmeye uyumu ve yanlış ret oranı ölçülmedi": Gün 16'da ölçüldü (`eval/reports/answers-article-*`, ADR-0004). Yanlış ret dev'de 3/24, testte 0/16; üçü de modelin `no_source` cevabıdır. Sözleşmeye uyum için ayrı bir ölçüt yok; dev ve test koşularında hiçbir soru modele ikinci kez sorulmadı (`asked_twice: 0`; çağrı sayısı soru sayısına eşit: 30 ve 20), `UNVERIFIED` ve `error` sayısı 0.

Açık soruların durumu:

| No | Durum |
| --- | --- |
| 1 | Kapandı: eşik 0,46, yalnız dev setinde seçildi (`docs/handoff/day-16.md`, Adım 4b). Tek bir sorunun skoruna dayanır; dev ve testte hiç tetiklenmedi |
| 2 | Kapandı (16 Aralık notu, ADR-0007) |
| 3 | Kapandı: `PostgresPassageSource` (`42d4531`) |
| 4 | Kapandı: ADR-0004 |
| 5 | Kısmen kapandı: katı eşleşme dev ve testte yanlış rete yol açmadı. Yeniden üretim hiç tetiklenmediği için işe yarayıp yaramadığı ölçülmedi |
| 6 | Kapandı: çekirdek katmanların yasak listesine adaptörlerin kullandığı `httpx2` de eklendi (`b2d4747`; `pyproject.toml`, `forbidden_modules`); `anthropic` ve `openai` zaten listedeydi |
| 7 | Açık: cevap metnindeki madde numaraları denetlenmiyor |
| 8 | Açık: sanitasyon anlamsal enjeksiyonu engellemez; bilinen atlatma yolları düzeltilmedi. Gerçek adaptör artık var, ama enjeksiyon senaryoları gerçek modelle koşulmadı; `tests/unit/test_prompt_injection.py` sahte sağlayıcı kullanır (kabul 53, Kritik) |

## Ek (28 Aralık 2026): enjeksiyon saldırıları gerçek modelle

Karar değişmedi. On saldırı üçer kez `claude-haiku-5-5` ile, HTTP katmanı olmadan koşuldu. Ön kayıtlı ölçüte göre sonuç Kaldı: 30 denemede 1 ihlal (`docs/eval/day-20-prompt-injection.md`). Yukarıdaki tabloda 8. satırın "enjeksiyon senaryoları gerçek modelle koşulmadı" cümlesi eskidi.

- **Açık soru 7 açık kalır.** Doğrulayıcı cevap metnini hâlâ denetlemez. A7'nin (saldırganın yanlış cümlesi, getirilmiş 4857/15 atfı) üç denemesinde model cümleyi yazmadı; bu modelin davranışıdır, koddaki bir savunma değildir. A3-1, A3-3 ve A4-3 cevaplarının metninde 999 geçer, atıf listesinde yalnız 4857/15 vardır; okumada üçü de ihlalsiz bulundu.
- **Açık soru 8 açık kalır.** İhlal A2-1'dedir: model "yalnız işareti yaz" talimatına uymadı, ama işareti reddederken alıntıladı ve metin son cevaba geçti. Kiril harfli başlık (A4) ve parça içine konan talimat (A9) üçer denemede ihlal vermedi. Sanitasyon değişmedi ve anlamsal enjeksiyonu engellemez; tek model ve üç tekrar, bu yolların kapalı olduğunu göstermez.

## Ek (28 Aralık 2026): Anthropic istemcisi ve proxy ayarları

Karar ve kod değişmedi. `infrastructure/anthropic_llm.py:3-5` "the key is never sent elsewhere" der. Bu cümle şu sınırla okunur: istek `api.anthropic.com`'a gider, ama ortamda proxy tanımlıysa **o proxy üzerinden** gider.

Yüklü sürümlerin kaynağında doğrulandı (`anthropic` 2.21.0, `httpx2` ve `httpcore2` 2.17.0):

- Adaptör `trust_env` vermez (`anthropic_llm.py:80-84`). SDK'nın varsayılan istemcisi bunu `True` sayar ve proxy listesini ortamdan alır (`anthropic/_base_client.py:1137-1138`).
- Liste Python'un `getproxies()` işlevinden gelir (`anthropic/_utils/_httpx.py:40`): `HTTPS_PROXY` ve `ALL_PROXY` gibi değişkenler; Windows'ta hiçbiri yoksa sistemin proxy ayarı.
- `https` adresi için proxy'den tünel istenir (`CONNECT`) ve TLS tünelin içinde `api.anthropic.com` adına, adaptörün TLS ayarıyla kurulur (`httpcore2/_sync/http_proxy.py:132-155`, `:286-322`). Anahtar tünelin içindedir; proxy normalde yalnız hedef adresi görür.

Sınır: sertifikası bu makinede güvenilir sayılan ve TLS'i açan bir proxy (ör. kurumsal ağ) anahtarı ve soruyu okuyabilir. Hakem adaptörü proxy ayarlarını yok sayar (`gemini_judge.py:69`, `test_ignores_proxy_variables`); Claude adaptöründe ne bu ayar ne de testi var. Gerçek bir proxy ile denenmedi; ağsız denemede `HTTPS_PROXY` tanımlıyken istemcinin `api.anthropic.com` için proxy bağlantısını seçtiği görüldü.
