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

## Commit 1 kanıtları
`42d4531` `feat: add the PostgreSQL passage source` (16 Aralık). Dosyalar: `src/exegesis/infrastructure/postgres.py` (`PostgresPassageSource`), `tests/integration/test_postgres_passage_source.py`. Yeni bağımlılık yok.

Kaynak: aşağıdaki satırlar oturumun araç çıktılarından aktarıldı; mutasyon koşusunun çıktısı dosyaya kaydedilmedi. Süzülen satırların dışı saklanmadı.

**Kırmızı** (adaptör yokken; `uv run --env-file .env pytest -m integration tests/integration/test_postgres_passage_source.py --tb=short`):
```
E   ImportError: cannot import name 'PostgresPassageSource' from 'exegesis.infrastructure.postgres' (C:\dev\exegesis\src\exegesis\infrastructure\postgres.py)
============================== 1 error in 0.27s ===============================
exit=2
```
**Yeşil** (aynı komut, adaptörle):
```
============================== 7 passed in 0.29s ==============================
exit=0
```
Bu koşudan sonra ayrı `missing` denetimi kaldırıldı (bilinmeyen anahtar zaten `KeyError`, yani `LookupError`). Sonraki koşular (mutasyon sonu yeşili, `test-integration`, `make check`) commit edilen koddadır.

**`uv run --env-file .env make test-integration`:**
```
===================== 129 passed, 561 deselected in 9.95s =====================
test-integration exit=0
```
**`make check`:**
```
Contracts: 2 kept, 0 broken.
Required test coverage of 70% reached. Total coverage: 90.53%
===================== 549 passed, 141 deselected in 7.97s =====================
make check exit=0
```

**Mutasyonlar.** Her mutant `postgres.py`'nin yalnızca passage bölümünü değiştirdi (bayt düzeyi, `count == 1` denetimi, her koşudan sonra özgün baytlar geri yazıldı, beşinde de `hash equal: True`). Betik `mutate_passages.py` oturumun geçici klasöründe; kalıcı bir yere kopyalanmadı.

- M1: `ORDER BY id) - 1` → `ORDER BY madde_no) - 1`
```
FAILED tests/integration/test_postgres_passage_source.py::test_returns_one_passage_per_chunk_in_the_given_order
FAILED tests/integration/test_postgres_passage_source.py::test_passage_matches_the_chunk_the_vector_search_returned
========================= 2 failed, 5 passed in 0.22s =========================
```
- M2: `PARTITION BY kanun_no ORDER BY id` → `ORDER BY id`
```
FAILED tests/integration/test_postgres_passage_source.py::test_returns_one_passage_per_chunk_in_the_given_order
FAILED tests/integration/test_postgres_passage_source.py::test_passage_matches_the_chunk_the_vector_search_returned
FAILED tests/integration/test_postgres_passage_source.py::test_numbering_follows_id_after_a_law_is_rewritten
========================= 3 failed, 4 passed in 0.21s =========================
```
- M3: `[found[key] for key in keys]` → `list(found.values())`
```
FAILED tests/integration/test_postgres_passage_source.py::test_returns_one_passage_per_chunk_in_the_given_order
FAILED tests/integration/test_postgres_passage_source.py::test_raises_lookup_error_for_an_unknown_chunk[fixed]
FAILED tests/integration/test_postgres_passage_source.py::test_raises_lookup_error_for_an_unknown_chunk[article]
========================= 3 failed, 4 passed in 0.23s =========================
```
- M4: `[found[key] for key in keys]` → `[found[key] for key in keys if key in found]`
```
FAILED tests/integration/test_postgres_passage_source.py::test_raises_lookup_error_for_an_unknown_chunk[fixed]
FAILED tests/integration/test_postgres_passage_source.py::test_raises_lookup_error_for_an_unknown_chunk[article]
========================= 2 failed, 5 passed in 0.23s =========================
```
- M5: `except psycopg.Error as error:` → `except () as error:` (passage bölümünde)
```
FAILED tests/integration/test_postgres_passage_source.py::test_a_failed_read_raises_storage_error
========================= 1 failed, 6 passed in 0.24s =========================
```
Geri alma sonrası yeşil (özgün SHA-256 `7eab2cca5a29cbe43ce54938bb5c273c81de96488f0870d4a66e693bf61ca3fa`; commit sonrası `Get-FileHash` aynı):
```
============================== 7 passed in 0.22s ==============================
exit=0
```

**Kayıtlı sınır:** madde tablosunda `sira` kolonu yok, sıra numarası `id` sırasından türetiliyor. Arama ile metin okuma arasında kanun yeniden ingest edilirse `sira` kayabilir ve başka bir parçanın metni dönebilir. Adaptörün docstring'inde yazılı; düzeltilmedi.

Veritabanı: `exegesis-db-1` bu kayıt yazılırken çalışıyordu (`Up 3 minutes (healthy)`, `127.0.0.1:5432`).

## Commit 2 kanıtları
`feat: log JSON lines with masked secrets` (16 Aralık). Dosyalar: `src/exegesis/api/logs.py`, `tests/unit/test_api_logs.py`. Yeni bağımlılık yok.

Mutasyon betiği ve aşağıdaki ham çıktılar `C:\dev\inceleme\day12-commit2\` altında (repo dışı).

Uvicorn davranışı kod yazmadan önce Context7 (`/kludex/uvicorn`) ve kurulu 0.55.0 kaynağıyla doğrulandı: `Config` varsayılan `LOGGING_CONFIG`'i uygular; `uvicorn` ve `uvicorn.access` kendi handler'larıyla `propagate: False` olur.

**İlk kırmızı** (modül yokken): `ModuleNotFoundError: No module named 'exegesis.api.logs'`, çıkış 2. Çıktısı dosyaya kaydedilmedi.

**İlk mutasyon koşusunda M1 hayatta kaldı** (26 passed): uvicorn handler'ları silinmeyince maskesiz ikinci kopya yazılıyordu, test yalnızca JSON akışına bakıyordu. Teste "stdout ve stderr boş" denetimi eklendi.

**İkinci tur kırmızısı** (`handleError`, `captureWarnings`, iç içe `args`; düzeltmeden önce):
```
..........................FFFFFFFF                                       [100%]
============================== warnings summary ===============================
tests/unit/test_api_logs.py::test_warnings_are_written_by_the_json_handler
  C:\dev\exegesis\tests\unit\test_api_logs.py:231: UserWarning: password=hunter2 is deprecated
    warnings.warn("password=hunter2 is deprecated", UserWarning, stacklevel=1)

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
=========================== short test summary info ===========================
FAILED tests/unit/test_api_logs.py::test_a_record_that_cannot_be_formatted_becomes_a_safe_line
FAILED tests/unit/test_api_logs.py::test_a_closed_log_stream_does_not_break_the_caller
FAILED tests/unit/test_api_logs.py::test_warnings_are_written_by_the_json_handler
FAILED tests/unit/test_api_logs.py::test_exception_inside_a_container_argument_is_reduced_to_its_type[list]
FAILED tests/unit/test_api_logs.py::test_exception_inside_a_container_argument_is_reduced_to_its_type[tuple]
FAILED tests/unit/test_api_logs.py::test_exception_inside_a_container_argument_is_reduced_to_its_type[dict value]
FAILED tests/unit/test_api_logs.py::test_exception_inside_a_container_argument_is_reduced_to_its_type[dict key]
FAILED tests/unit/test_api_logs.py::test_exception_inside_a_container_argument_is_reduced_to_its_type[nested]
8 failed, 26 passed, 1 warning in 0.84s
exit=1
```

**Yeşil** (`uv run pytest tests/unit/test_api_logs.py -q`):
```
..................................                                       [100%]
34 passed in 0.88s
exit=0
```

**Mutasyonlar** (`mutate_logs.py`):
```
original sha256 726d85e2ee086e6f341336b32459fa9cffcbef3b69e695469b90da0547499de9

M1 keep uvicorn handlers: exit=1
FAILED tests/unit/test_api_logs.py::test_uvicorn_logs_are_only_masked_json[uvicorn]
FAILED tests/unit/test_api_logs.py::test_uvicorn_logs_are_only_masked_json[uvicorn.error]
FAILED tests/unit/test_api_logs.py::test_access_log_has_no_query_string_or_client_address
3 failed, 31 passed in 0.82s
restored: True

M2 keep query string: exit=1
FAILED tests/unit/test_api_logs.py::test_access_log_has_no_query_string_or_client_address
1 failed, 33 passed in 0.83s
restored: True

M3 keep exception args: exit=1
FAILED tests/unit/test_api_logs.py::test_exception_passed_to_a_log_call_is_reduced_to_its_type
FAILED tests/unit/test_api_logs.py::test_exception_inside_a_container_argument_is_reduced_to_its_type[list]
FAILED tests/unit/test_api_logs.py::test_exception_inside_a_container_argument_is_reduced_to_its_type[tuple]
FAILED tests/unit/test_api_logs.py::test_exception_inside_a_container_argument_is_reduced_to_its_type[dict value]
FAILED tests/unit/test_api_logs.py::test_exception_inside_a_container_argument_is_reduced_to_its_type[dict key]
FAILED tests/unit/test_api_logs.py::test_exception_inside_a_container_argument_is_reduced_to_its_type[nested]
6 failed, 28 passed in 0.83s
restored: True

M4 keep traceback text: exit=1
FAILED tests/unit/test_api_logs.py::test_traceback_text_logged_as_a_message_is_dropped
1 failed, 33 passed in 0.82s
restored: True

M5 drop the cause chain: exit=1
FAILED tests/unit/test_api_logs.py::test_exception_log_has_types_and_frames_but_no_message[_raise_chained-exegesis.sample]
FAILED tests/unit/test_api_logs.py::test_exception_log_has_types_and_frames_but_no_message[_raise_chained-uvicorn.error]
2 failed, 32 passed in 0.82s
restored: True

M6 no masking: exit=1
FAILED tests/unit/test_api_logs.py::test_masks_secrets_and_personal_data[postgresql://app:hunter2@localhost:5432/exegesis-hunter2]
FAILED tests/unit/test_api_logs.py::test_masks_secrets_and_personal_data[postgresql://app:hun@ter2@localhost/exegesis-ter2]
FAILED tests/unit/test_api_logs.py::test_masks_secrets_and_personal_data[key is sk-aaaaaaaaaaaaaaaaaaaa-sk-aaaaaaaaaaaaaaaaaaaa]
FAILED tests/unit/test_api_logs.py::test_masks_secrets_and_personal_data[Bearer bbbbbbbbbbbbbbbbbbbb-bbbbbbbbbbbbbbbbbbbb]
FAILED tests/unit/test_api_logs.py::test_masks_secrets_and_personal_data[Authorization: Basic cccccccccccc-cccccccccccc]
FAILED tests/unit/test_api_logs.py::test_masks_secrets_and_personal_data[password=hunter2 accepted-hunter2]
FAILED tests/unit/test_api_logs.py::test_masks_secrets_and_personal_data[{"api_key": "hunter2"}-hunter2]
FAILED tests/unit/test_api_logs.py::test_masks_secrets_and_personal_data[EXEGESIS_LLM_API_KEY=hunter2-hunter2]
FAILED tests/unit/test_api_logs.py::test_masks_secrets_and_personal_data[access_token=hunter2&x=1-hunter2]
FAILED tests/unit/test_api_logs.py::test_masks_secrets_and_personal_data[parola: hunter2-hunter2]
FAILED tests/unit/test_api_logs.py::test_masks_secrets_and_personal_data[mail from someone@example.com-someone@example.com]
FAILED tests/unit/test_api_logs.py::test_masks_secrets_and_personal_data[identity 10000000146 given-10000000146]
FAILED tests/unit/test_api_logs.py::test_masks_secrets_and_personal_data[phone 0532 123 45 67-123 45 67]
FAILED tests/unit/test_api_logs.py::test_masks_secrets_and_personal_data[phone +905321234567-5321234567]
FAILED tests/unit/test_api_logs.py::test_uvicorn_logs_are_only_masked_json[uvicorn]
FAILED tests/unit/test_api_logs.py::test_uvicorn_logs_are_only_masked_json[uvicorn.error]
FAILED tests/unit/test_api_logs.py::test_warnings_are_written_by_the_json_handler
17 failed, 17 passed in 0.83s
restored: True

M7 ignore suppressed context: exit=1
FAILED tests/unit/test_api_logs.py::test_exception_log_leaves_out_a_suppressed_context
1 failed, 33 passed in 0.83s
restored: True

M8 default handleError: exit=1
FAILED tests/unit/test_api_logs.py::test_a_record_that_cannot_be_formatted_becomes_a_safe_line
FAILED tests/unit/test_api_logs.py::test_a_closed_log_stream_does_not_break_the_caller
2 failed, 32 passed in 0.83s
restored: True

M9 broken stream raises: exit=1
FAILED tests/unit/test_api_logs.py::test_a_closed_log_stream_does_not_break_the_caller
1 failed, 33 passed in 0.84s
restored: True

M10 warnings not captured: exit=1
FAILED tests/unit/test_api_logs.py::test_warnings_are_written_by_the_json_handler
1 failed, 33 passed, 1 warning in 0.82s
restored: True

M11 list not recursed: exit=1
FAILED tests/unit/test_api_logs.py::test_exception_inside_a_container_argument_is_reduced_to_its_type[list]
FAILED tests/unit/test_api_logs.py::test_exception_inside_a_container_argument_is_reduced_to_its_type[nested]
2 failed, 32 passed in 0.83s
restored: True

M12 tuple not recursed: exit=1
FAILED tests/unit/test_api_logs.py::test_exception_passed_to_a_log_call_is_reduced_to_its_type
FAILED tests/unit/test_api_logs.py::test_exception_inside_a_container_argument_is_reduced_to_its_type[list]
FAILED tests/unit/test_api_logs.py::test_exception_inside_a_container_argument_is_reduced_to_its_type[tuple]
FAILED tests/unit/test_api_logs.py::test_exception_inside_a_container_argument_is_reduced_to_its_type[dict value]
FAILED tests/unit/test_api_logs.py::test_exception_inside_a_container_argument_is_reduced_to_its_type[dict key]
FAILED tests/unit/test_api_logs.py::test_exception_inside_a_container_argument_is_reduced_to_its_type[nested]
6 failed, 28 passed in 0.84s
restored: True

M13 dict not recursed: exit=1
FAILED tests/unit/test_api_logs.py::test_exception_passed_to_a_log_call_is_reduced_to_its_type
FAILED tests/unit/test_api_logs.py::test_exception_inside_a_container_argument_is_reduced_to_its_type[dict value]
FAILED tests/unit/test_api_logs.py::test_exception_inside_a_container_argument_is_reduced_to_its_type[dict key]
FAILED tests/unit/test_api_logs.py::test_exception_inside_a_container_argument_is_reduced_to_its_type[nested]
4 failed, 30 passed in 0.83s
restored: True

M14 dict keys kept: exit=1
FAILED tests/unit/test_api_logs.py::test_exception_inside_a_container_argument_is_reduced_to_its_type[dict key]
1 failed, 33 passed in 0.83s
restored: True
```

**`make check`** (son satırlar):
```
TOTAL                                        1453    131    91%
Required test coverage of 70% reached. Total coverage: 90.98%
===================== 583 passed, 141 deselected in 8.56s =====================
exit=0
```

**Bilinen sınırlar:**
- Maskeleme biçime dayanır: anahtar adı olmadan yazılan parola veya log'a doğrudan yazılan soru metni maskelenmez.
- Mesaja önceden gömülen istisna (`f"{error}"`, `str(error)`) tür adına inmez; yalnızca desen maskesi uygulanır. `asyncio`'nun "Task exception was never retrieved" mesajı da böyledir.
- `warnings` mesajı ve kaynak satırı log'a yazılır; yalnızca desen maskesi uygulanır.
- `args` içinde yalnızca `list`, `tuple`, `dict` taranır; `set` ve özel nesnelerin içindeki istisna taranmaz.
- `ExceptionGroup`'un alt istisnaları yazılmaz.
- Kimlik numarası olmayan 11 haneli sayılar da maskelenir.
- Access logunda sorgu dizesi ve istemci IP'si yazılmaz.
- `configure_logging`'den sonra yapılan bir uvicorn yapılandırması onu ezer (`log_config=None` veya import edilen modülden çağrı gerekir).
- Testler süreç içindedir; gerçek uvicorn koşusu commit 7'de.

Sıradaki: commit 3 (request-id middleware).
