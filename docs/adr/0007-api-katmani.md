# ADR-0007: API katmanı: hata yönetimi, request-id, log, ret eşlemesi, hız sınırı

Durum: Accepted
Tarih: 16 Aralık 2026

## Bağlam
`spec.md` FR-4 `POST /ask` sözleşmesini tanımlar. Kabul 8, 9, 16, 37 ve 38 maskeleme, stack trace sızdırmama, merkezi hata yönetimi, `X-Request-ID` ve JSON log ister. Gün 12'de API sahte sağlayıcı ve sahte depolarla yazıldı; prod giriş noktası Gün 17'de eklendi (madde 8). Testler ve kanıtlar: `docs/handoff/day-12.md`.

## Karar ve alternatifler

### 1. Merkezi hata yönetimi (`api/errors.py`)
- Hata gövdesi `{error, request_id}`; `error` sabit koddur. İstisna mesajı ve istek girdisi yanıta konmaz.
- `LLMError`, `RetrievalError`, `StorageError`, `EmbeddingError`, `AnswerSlotsBusyError` → 503; `AnswerTimeoutError` → 504; doğrulama hatası → 422; HTTP hataları (400, 404, 405) kendi koduyla; diğer `Exception` → 500. 503, 504 ve 500 loglanır.
- 500'ü `exception_handler(Exception)` değil, saf ASGI `UnhandledErrorMiddleware` üretir; `RequestIdMiddleware`'in içinde durur.
- **Plandan sapma** (Ali onayladı, 16 Aralık). Starlette 1.10.0 `Exception` handler'ını en dıştaki `ServerErrorMiddleware`'e verir (`applications.py`) ve o istisnayı yeniden fırlatır (`errors.py`). Orada request id sıfırlanmıştır.
- Alternatifler: `exception_handler(Exception)` (500'de header ve log id'si olmaz); hata durumunda contextvar'ı sıfırlamamak (id sonraki göreve sızabilir); id'yi istisna nesnesine iliştirmek (gizli kanal, access satırı id'siz kalır).
- Sınır: yanıt başladıktan sonraki hata yeniden fırlatılır; uvicorn'un traceback satırı `request_id` taşımaz. Bugün akışlı route yok.

### 2. Request-id (`api/request_id.py`)
- Gelen `X-Request-ID` yalnızca `[A-Za-z0-9-]{1,64}` ile tam eşleşirse taşınır, yoksa `uuid4`. Değer yanıt header'ında döner ve istek içindeki log satırlarına `contextvars` ile yazılır. Gövdede yalnızca `/ask` ve hata yanıtlarında bulunur.
- Alternatifler: gelen değeri olduğu gibi kabul etmek (istemci metni loga girer); gelen değeri hiç kabul etmemek (istemci kendi kimliğiyle izleyemez); id'yi her fonksiyona parametre olarak geçirmek (çekirdek katmanların imzası değişir).
- Sınır: `websocket`'e id verilmez; `RequestIdMiddleware`'in kendisinin veya dışındaki katmanların hatası ortak gövdeyi ve id'yi taşımaz.

### 3. JSON log ve maskeleme (`api/logs.py`)
Politika:
- Her kayıt tek satır JSON'dur; uvicorn logları ve `warnings` aynı handler'dan geçer.
- İstisna mesajı yazılmaz; yalnızca tür ve yığın satırları (neden zinciri dahil). Log çağrısına istisna nesnesi verilirse tür adına inmesi sağlanır; hazır traceback metni atılır.
- Access satırında yalnızca yöntem, yol ve durum vardır: sorgu dizesi ve istemci IP'si yazılmaz.
- Soru metni loglanmaz (uygulama kodu onu log çağrısına vermez; maskeleme buna güvence değildir).
- Desen maskesi: URL içi kimlik bilgisi, `password`/`token`/`api_key` benzeri anahtarların değeri, `Bearer`, `sk-...`, e-posta, Türkiye cep numarası, 11 haneli kimlik numarası biçimi.

Uzunluk sınırı (16 Aralık; bağımsız inceleme O1):
- Desenlerin bir kısmı uzun girdide karesel sürede çalışır ve log yazımı event loop üzerindedir. Ölçüm (düzeltmeden önce, gerçek uvicorn): 64 000 karakterlik tek bir yol `/health`'i 17,3 sn bekletti; kimlik gerekmez ve hız sınırı yalnızca `/ask`'tadır.
- `mask()` 2048 karakterden uzun metinde hiçbir desen çalıştırmaz, metnin tamamını `[message omitted: too long]` ile değiştirir. Access satırında yol 1024 karakterden uzunsa yerine `[path omitted]` yazılır; yöntem, durum ve `request_id` kalır.
- **Neden kesilmiyor:** kesme, bir sırrın bir bölümünü desene uymayacak biçimde bırakabilir (ör. `@`'i düşmüş URL parolası, alan adı kesilmiş e-posta, 11 haneden kısalmış kimlik numarası). Tamamını atmak sızıntı bırakmaz; bedeli uzun mesajın tanı bilgisinin kaybolmasıdır.
- Alternatifler: yalnız e-posta deseninin tekrar sayılarını sınırlamak (diğer desenler ve sonradan eklenecekler açıkta kalır); log yazımını kuyrukla ayrı thread'e almak (CPU maliyeti kalır, GIL yüzünden event loop yine yavaşlar).

Alternatifler: serbest metin log (kabul 38'i karşılamaz); hazır bir JSON log kütüphanesi (yeni bağımlılık); mesajı maskeleyip istisna mesajını da yazmak (mesajdaki girdi veya sır desene uymazsa sızar); hiç desen maskesi koymamak (kabul 8'i karşılamaz).

Sınırlar: maskeleme biçime dayanır; anahtar adı olmadan yazılan parola maskelenmez. Gün 13'te (O-1) gizli sözcüğün hemen ardından rakam veya çoğul eki gelen adlar maskelenmiyordu (`password1`, `passwords`, `secret2`, `token2`, `pwd1`; bağımsız inceleme O-1; `mask("<ad>=x")` koşusuyla doğrulandı (17 Aralık, HEAD `b70d971`): `password1`, `passwords`, `secret2`, `token2`, `pwd1`, `private_key`, `passphrase`, `şifre`, `sifre` dokuzunda da değer açıkta kaldı; kontrol: `password=x` → `password=[MASKED]`, `max_tokens=x` bilerek korunur). Sözcük listesinde `private_key`, `passphrase`, `şifre` ve `sifre` yoktu. Gün 15'te kapatıldı: bu dört sözcük eklendi; gizli sözcükten sonra rakam (`password1`, `db_password1`, `max_token2`) veya çoğul `s` (`passwords`, `tokens`, `api_keys`, `secrets`) kabul edilir; `ŞİFRE` `(?i)` ile eşleşir (testle sabit). İstisna yalnızca tam adlar: `max_tokens`, `prompt_tokens`, `completion_tokens`, `total_tokens`, `input_tokens`, `output_tokens` (token sayısı, büyük/küçük harf fark etmez) maskelenmez; önüne ön ek gelirse (`my_max_tokens`) veya ardına gizli sözcük gelirse (`max_tokens_secret`, `total_tokens_password`, `input_tokens_api_key`) maskelenir (ilk sürümde `max_tokens_secret` açık kalmıştı, eski desen maskeliyordu; kırmızı test eklendi ve düzeltildi). Testler `tests/unit/test_api_logs.py`. 2048 karakterlik en kötü girdilerde süre ölçüldü: yeni desen eskisinin en çok 1,9 katı (`pwd1_` tekrarı: ortanca 43 ms, eski 23 ms); ham çıktı `C:\dev\inceleme\mask-timing-day15.txt`. Bilinen sınır (Gün 15, `mask("<ad>=hunter2")` koşusuyla doğrulandı): çoğuldan sonra ek alan adlar (`passwords_old`, `secrets_file`, `api_keys_prod`, `passwordsFile`), rakamdan sonra büyük harfli parça alan adlar (`password1Hash`) ve Türkçe ekli adlar (`şifresi`, `sifreler`, `parolalar`) maskelenmez; rakamdan sonra `_` veya `-` ile gelen ek (`password1_old`) maskelenir. `Authorization` ve `Cookie` adının sonuna bir şey eklenirse (`authorization_header`, `authorizationHeader`, `cookiejar`) değer maskelenmez; önüne eklenenler (`HTTP_AUTHORIZATION`, `X-Authorization`, `upstreamAuthorization`, `HTTP_COOKIE`) maskelenir. Mesaja önceden gömülen istisna metni (`str(error)`) ve `warnings` mesajı yalnızca desen maskesinden geçer. `args` içinde yalnızca `list`, `tuple`, `dict` taranır; `ExceptionGroup` alt istisnaları yazılmaz. Uzunluk sınırı her mesaja ve her yığın satırına uygulanır; yığın satırı sayısı sınırlanmaz (900 çerçeveli bir iz 23 ms, 112 KB ölçüldü). CLI'ın logları bu handler'dan geçmez ve maskelenmez. Kurulum, uvicorn'un log ayarından sonra çağrılmalıdır. İstek dışındaki yakalanmayan hatalar için `sys.excepthook` kancası CLI'da (`uncaught.py`, `cli.main` kurar, `63d2054`) ve Gün 17'den beri API sürecinde (`api/main.py`) kuruludur: tek satır, istisna türleri ve maskelenmiş yığın satırları, çıkış kodu 1; thread hataları ve `main()` öncesi hatalar kapsanmaz. Yığın satırlarındaki dosya yolları maskelenmez: Windows'ta `C:\Users\<kullanıcı>\...` biçimindeki kullanıcı adı loga girer. Bu kabul edilen bir sınırdır (Gün 13): log yalnızca yerelde ve sunucuda tutulur, istemciye gitmez; yolu göreli yazmak veya kullanıcı dizinini maskelemek yapılmadı.

### 4. `UNVERIFIED` eşlemesi (`api/schemas.py`)
- 200 ile `refused=true`, `reason="unverified"`, `answer` boş, `citations` boş. `reason` değerleri `low_retrieval | no_source | unverified`; cevap verildiğinde `null`.
- Alternatifler: ayrı bir `verified` alanı (istemci iki alanı birlikte yorumlar); `unverified` yerine `no_source` döndürmek ("kaynak yok" ile "doğrulanamadı" ayrımı kaybolur); hata durum kodu dönmek (beklenen bir sonuç hata gibi görünür).
- ADR-0003 açık soru 2'yi kapatır.

### 5. Hız sınırı (`api/rate_limit.py`)
- Kayan pencere: istemci adresi başına son 60 sn'de kabul edilen en fazla 10 istek; aşımda 429 ve `Retry-After`. Reddedilen istek sayılmaz. `/ask` yoluna gelen her istek sayılır (400, 422, 405 dahil); `/health` sayılmaz.
- Saf ASGI middleware; sıra: güvenlik başlıkları (`SecurityHeadersMiddleware`, en dış; ADR-0008) → request-id → hata yakalama → hız sınırı → gövde sınırı (`BodyLimitMiddleware`, en iç; `api/app.py`). Hız sınırı 413 alan isteği de sayar.
- Sayaç bellekte ve süreç başınadır; `acquire` içinde `await` olmadığı için kilit yoktur.
- Adres sunucunun bildirdiği adrestir; uygulama hiçbir header okumaz.
- Aynı anda en çok 10.000 adres tutulur (`MAX_TRACKED_ADDRESSES`, `api/app.py`; 27 Aralık 2026, Gün 18). Tablo doluyken yeni adres 429 alır ve kaydedilmez; kayıtlı adresler etkilenmez. `Retry-After` bir sonraki temizliğe kalan süredir (1-60 sn); her redde tablo taranmaz.
- Dolunca seçenekler: en eski adresi silmek (silinen adresin sayacı sıfırlanır, sınır aşılabilir); yeni adreslere ortak sayaç (10 istekten sonra aynı sonuç, kod daha karmaşık); saymadan geçirmek (sınır gerektiği anda kalkar).

Alternatifler: sabit pencere (dakika sınırında 20 istek geçirir); FastAPI `Depends` (gövde ayrıştırma hatası bağımlılıktan önce fırlar, o istek sayılmaz); paylaşılan depo, ör. Redis (yeni servis ve bağımlılık); hız sınırını proxy veya platforma bırakmak (bugün seçilmiş bir platform yok).

Bilinen sınırlar:
- Sayaç süreç başınadır: N worker ile sınır fiilen N katıdır; yeniden başlatmada sıfırlanır.
- Adres değiştiren istemci (ör. IPv6) adres başına sınırı aşabilir; tablo dolana kadar her yeni adres kendi 10 isteğini alır.
- 10.000 adresi olan bir istemci yeni kullanıcıları bekletebilir.
- `Retry-After` yer garantisi vermez: kayıtlı adresler aktif kalırsa yeni adres yine 429 alır. Süresi dolan adres bir sonraki temizliğe kadar yer tutar; temizlikten sonra kaydedilenler yüzünden adresler susmuş olsa bile ikinci bir pencere beklenebilir.
- Arayüz her 429'da "Dakikada en çok 10 soru sorulabilir." yazar; tablo dolu olduğu için reddedilen yeni kullanıcıya bu metin yanlıştır.
- Bellek (27 Aralık, `tracemalloc`, Windows, Python 3.12.10, 10.000 adres): adres başına 1 istekle 8,6 MB (IPv4) ve 8,8 MB (39 karakterlik IPv6); 10 istekle 10,7 MB ve 11,0 MB.
- Proxy arkasında (madde 6'daki bayrakla) tüm istemciler tek adres görünür ve tek sınırı paylaşır.
- Trafik yoksa süresi dolan kayıtlar bellekte kalır. İstemci adresi yoksa istekler tek sayacı paylaşır.
- İstek gövdesi 16 KiB ile sınırlıdır (`BodyLimitMiddleware`, `MAX_BODY_BYTES`, `181f32d`): Content-Length veya akış sayacı aşılırsa 413 ve ortak hata gövdesi (`error` = `payload_too_large`, `request_id`).

### 6. `--no-proxy-headers` ve `FORWARDED_ALLOW_IPS`
uvicorn 0.55.0'da `proxy_headers` varsayılan olarak açıktır; güvenilen adresler `FORWARDED_ALLOW_IPS`, o da yoksa `127.0.0.1,::1`'dir. Güvenilen adresten gelen `X-Forwarded-For` istemci adresi olur (`config.py`, `middleware/proxy_headers.py`).

- **Deploy'da zorunlu:** uvicorn `--no-proxy-headers` ile başlatılır. Bu bayrakla `ProxyHeadersMiddleware` eklenmez ve `FORWARDED_ALLOW_IPS` kullanılmaz.
- Gerçek koşu (`day-12.md`, commit 7; tek koşu, `127.0.0.1`): bayrakla sahte `X-Forwarded-For` 429 kaldı; bayraksız 12–14. istekler sınıra takılmadı.
- **Proxy arkasında yeniden karar verilir.** Bayrak korunursa herkes tek sınırı paylaşır. Kaldırılırsa `FORWARDED_ALLOW_IPS` yalnızca proxy'nin adreslerini içermelidir; `*` değeri listedeki ilk, yani istemcinin yazabildiği adresi kabul eder (uvicorn 0.55.0 kaynağından okundu, çalıştırılmadı). Proxy'li kurulum denenmedi.
- Alternatifler: uygulamanın `X-Forwarded-For`'u kendisinin okuması (güven listesi ikinci bir yerde tutulur); varsayılanı bırakmak (yerel istemci header değiştirerek sınırı aşar).
- Gün 17'den beri bu şartı kod zorlar: `api/main.py` uvicorn'u `proxy_headers=False` ile başlatır; `test_server_ignores_forwarded_headers` gerçek uvicorn'la sahte `X-Forwarded-For`'un sınırı aşmadığını denetler.

### 7. Toplam süre ve eşzamanlılık sınırı (`api/time_limit.py`; 26 Aralık 2026, Gün 17)
- İstemci en geç 30 sn'de yanıt alır; cevap bitmediyse 504 (`gateway_timeout`). Aynı anda en çok 4 soru işlenir; dolu iken gelen soru başlatılmadan 503 alır.
- Python thread'i dışarıdan durdurulamaz. Bu yüzden iki katman vardır: istek süresi dolunca yanıt döner; işçi de yalnızca bir model çağrısının tamamına (20 sn) yetecek süre varsa çağrı başlatır. Slot, istek değil işçi bitince boşalır.
- 20 sn = 5 sn bağlantı + 15 sn okuma. 15 sn'yi prod giriş noktası `AnthropicLLM`'e verir (`api/main.py`, `LLM_TIMEOUT_SECONDS`); toplamın 20 sn'ye eşit olduğunu `test_the_model_call_budget_fits_the_total_limit` denetler. Adaptörün varsayılanı 30 sn'dir (eval). Kayıtlı eval koşularında model yüklemeli ilk soru hariç en uzun cevap 8,3 sn sürdü (Windows, istekler tek tek).
- Alternatifler: yalnızca `asyncio.wait_for` (işçiler birikir, ücretli çağrılar sürer); yalnızca işçide denetim (asılı arama istemciyi bekletir); kalan süreyi çağrıya geçirmek (ADR-0003).

Bilinen sınırlar:
- 504 anında süren model çağrısı durdurulmaz ve faturalanabilir (en çok 4). İşçinin geç gelen hatası yazılmaz; model hatasını adaptör kendisi loglar.
- Zaman aşımı ağ beklemesi başınadır: sunucu yanıtı parça parça geciktirirse çağrı 20 sn'yi aşabilir.
- İlk 10 sn'den sonra gelen geçersiz cevap yeniden sorulmaz, 504 döner.
- Slotlar süreç başınadır.

### 8. Prod giriş noktası (`api/main.py`; 26 Aralık 2026, Gün 17)
- `python -m exegesis.api.main`. Sıra sabittir: JSON log, `sys.excepthook` kancası, ortam değişkenleri, embedding modeli, sonra uvicorn. Model sunucudan önce yüklenir: sunucu başlangıcındaki hatayı uvicorn yakalar ve traceback'i loglar. Önce yüklenince hata tek satır olur, çıkış kodu 1'dir. Eksik ayarda çıkış 2.
- Eşik 0,46, k=5 ve madde bazlı index test ölçümündeki değerlerdir; test `eval/frozen.json` ile karşılaştırır.
- Her soru kendi salt okunur bağlantısını açar (bağlantı 5 sn, sorgu başına 5 sn sınır). Alternatifler: tek kalıcı bağlantı (veritabanı yeniden başlayınca bozuk kalır); bağlantı havuzu (yeni bağımlılık).
- Gömme sırayla yapılır (kilit): eşzamanlı sorular tek modeli paylaşır. Bedeli, gömmenin sırada beklemesidir; bekleme toplam süreye dahildir.
- Varsayılan adres `127.0.0.1`'dir; `EXEGESIS_API_HOST` değiştirir.

## Sonuçlar
- API davranışı ağsız ve anahtarsız test edilir.
- Prod giriş noktası (madde 8) depoları ve gerçek LLM adaptörünü bağlar; `/ask` gerçek modelle tek gerçek soruyla denendi (26 Aralık 2026; cevap 4857 madde 41 atfıyla döndü, `docs/handoff/day-17.md`).
  - Not (28 Aralık 2026): yukarıdaki "tek gerçek soru" 26 Aralık'ın durumudur. `/ask` bugüne kadar gerçek modelle altı soruyla denendi: o soru ve 27 Aralık'taki beş dev sorusu (dördü atıflı cevap, q014 `no_source` reddi; `docs/eval/latency.md`).
- HTTPS/TLS (kabul 12) ve supervisor (kabul 41) bu kararın dışındadır.

## Açık sorular
1. Deploy platformu ve proxy: kapandı (27 Aralık 2026). Canlı deploy ve proxy yok, port yalnızca `127.0.0.1`'e açılır (`compose.yaml`); madde 6 olduğu gibi kalır. Deploy kararı alınırsa yeniden açılır.
2. Hız sınırında tutulan adres sayısının sınırı: kapandı (27 Aralık 2026, Gün 18; madde 5). İstek gövdesi boyutu Gün 13'te kapandı (madde 5).
3. İstek dışı yakalanmayan hatalar: `sys.excepthook` kancası API sürecinde de kurulur (madde 8). Supervisor Gün 17'de kapandı: `compose.yaml` `restart: unless-stopped` (kabul 41).

## Ek: sır gibi görünen request-id (28 Aralık 2026, Gün 20)
Madde 2'deki kural daraltıldı. Gelen `X-Request-ID` biçime uysa da `mask()` değeri değiştiriyorsa atılır ve yerine `uuid4` verilir (`api/request_id.py`). Önceden `05321234567` gibi bir telefon numarası veya `sk-` ile başlayan bir anahtar log satırlarına ve yanıt başlığına olduğu gibi yazılıyordu.

- Alternatif: değeri maskeleyip kullanmak. Seçilmedi: `[MASKED]` birçok istekte aynı olur, istekleri ayırt etmez.
- Testler: `tests/unit/test_api_request_id.py`.

Bilinen sınırlar:
- `mask()` yalnız tanıdığı biçimleri yakalar; tanımadığı değer hâlâ olduğu gibi geçer. Denenenler: başında 0 olmayan telefon (`5321234567`), `+` işaretsiz `90` ile başlayan telefon, `AKIA` veya `AIza` ile başlayan anahtar biçimleri, sekiz karakterden kısa `sk-` değeri, biçimi olmayan düz bir parola.
- Zararsız bir kimlik de değişebilir: 11 haneli bir sayı (ör. `20261228142`) kimlik numarası sayılır. Rastgele üretilen 1.000.000 `uuid4`'ün 3.905'i (yaklaşık %0,4) içindeki rakam dizisi telefon veya kimlik numarasına benzediği için değiştirildi. İstemci yeni kimliği yanıt başlığında görür.
