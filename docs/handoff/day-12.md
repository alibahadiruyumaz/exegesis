# Gün 12: API katmanı

Durum: açık (16 Aralık 2026).

## Onaylı plan (özet)
Kaynak: Ali'nin onayladığı revize plan ve onayla gelen ekler. `/clear` sonrası plan kaybolmasın diye yazıldı; yeni karar içermez.

**Hedef:** `POST /ask`, merkezi hata yönetimi, request-id, JSON log ve maskeleme, rate limit (kabul 8, 9, 12, 16, 37, 38, 41). Ön koşul: `PassageSource` PostgreSQL adaptörü.

**Kararlar (Ali, 16 Aralık):**
- `UNVERIFIED` API'de `refused=true` + `reason` (`low_retrieval | no_source | unverified`; cevapta `null`).
- FR-4 çıktısı: `{answer, citations[{kanun_no, madde_no, snippet}], refused, reason, disclaimer, request_id}`.
- Soru 1–1000 karakter; uzunluk baş ve sondaki boşluklar kırpıldıktan sonra ölçülür.
- IP başına 10 istek/dk; aşımda 429 ve `Retry-After`.
- Soru metni loglanmaz.
- LLM: bugün sahte sağlayıcı, SDK yok. `api`'nin somut depoyu kurması ve prod kablolaması ertelendi (ADR-0006 ve `spec.md` mimari satırı bugün değişmez).

**Teknik kurallar:**
- 500 yanıtında da `X-Request-ID` header'ı ve gövdede `request_id` bulunur; 500'ün hata log satırı aynı id'yi taşır. İkisi de testle kanıtlanır (`raise_server_exceptions=False`).
- `uvicorn`, `uvicorn.error`, `uvicorn.access` logları da JSON ve maskelidir; traceback de maskelenir.
- Loglarda istisna mesajı yazılmaz; yalnızca tür ve yığın satırları (zincirli istisnalar dahil). Test: mesajında soru işaretleyicisi ve sahte sır olan istisna hiçbir log satırında görünmez.
- 422 yanıtı girdiyi geri yansıtmaz ve loglamaz.
- Log ve excepthook kurulumu `src` içinde bir fonksiyondur; `tests/smoke_app.py` aynısını çağırır.
- `LLMError`, `RetrievalError`, `StorageError` → 503; diğer `Exception` → 500; doğrulama → 422. Gövde `{"error","request_id"}`.
- Gelen `X-Request-ID` yalnızca `^[A-Za-z0-9-]{1,64}$` ise taşınır, yoksa `uuid4`; 200, 422, 429, 500, 503 yanıtlarının hepsinde header. Gövdede `request_id` yalnızca `/ask` ve hata yanıtlarında; `/health` yalnızca header taşır.
- Access logunda sorgu dizesi yazılmaz. `X-Forwarded-For`'a güvenilmez.
- `create_app()` argümansız çağrıda yalnızca `/health` kayıtlıdır, `/ask` yoktur.
- Passage adaptörü: aramayla aynı `sira` (`row_number`, `ORDER BY id`), parametreli SQL, eksik parça → `LookupError`, `psycopg.Error` → `StorageError`.
- Her commit: test önce kırmızı, sonra yeşil; mutasyon kırmızı, geri alma yeşil; `make check` çıkış kodu; ham diff, `git status --short`; onay; `git add <dosyalar>`.

**Kabul kapsamı:**
- 12: ertelendi (gelen HTTPS Gün 18, giden TLS gerçek adaptörle).
- 41: kısmi (supervisor Gün 17).
- 8 ve 38: sınırlı; prod giriş noktası yok, log kurulumu yalnızca test uygulamasının çağırdığı fonksiyonla kanıtlanır.

**Commit sırası:**
0. `docs:` STATUS'a CI #66 ve bu dosya.
1. `feat: add the PostgreSQL passage source` (entegrasyon testleri; kritik: aramanın döndürdüğü parça ile aynı metin).
2. `feat: log JSON lines with masked secrets`.
3. `feat: add the request id middleware` (saf ASGI).
4. `feat: handle errors in one place`.
5a. `docs:` `spec.md` FR-4 satırları; ham diff commit 5'ten önce gösterilir ve onaylanır.
5. `feat: add POST /ask`.
6. `feat: limit the request rate per client`.
7. `test:` gerçek uvicorn koşusunun logları (`make check` dışında; kanıt bu dosyaya).
8. `feat: log and exit on uncaught errors`.
9. `docs:` ADR-0007 (`Proposed`), ADR-0003 açık soru 2'ye ek.
10. `docs:` gün kapanışı.

Kesme sırası (alttan): 8 Gün 13'e; 7 yerine elle koşu ve bu dosyada kayıt. Kesilmez: 1, 3, 4, 5a, 5, 6.

**Kapsam dışı:** gerçek LLM adaptörü ve SDK, `serve` komutu, web arayüzü, Docker/supervisor, HTTPS deploy, test seti ölçümü, ret eşiği seçimi, cevap metnindeki madde numaralarının denetimi.

**Açık sorular (bugünü bloklamaz):** model kimliği; bütçe ve harcama limiti; anahtarın `.env`'e ne zaman konacağı; SDK mı ham HTTP mi; Gün 16 değerlendiricisi için ikinci sağlayıcı ve bütçe; gerçek adaptörün günü; prod ret eşiği.
