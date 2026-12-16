# Gün 12: API katmanı

Durum: kapandı (16 Aralık 2026). Kapanış kaydı dosyanın sonunda.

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

## Commit 3 kanıtları
`feat: add the request id middleware` (16 Aralık). Dosyalar: `src/exegesis/api/request_id.py` (yeni), `src/exegesis/api/app.py`, `src/exegesis/api/logs.py`, `tests/unit/test_api_request_id.py` (yeni). Yeni bağımlılık yok (testler dev grubundaki `httpx2`'yi kullanır).

Betikler ve ham çıktılar `C:\dev\inceleme\day12-commit3\` altında (repo dışı).

**Kırmızı** (middleware yokken; `red.txt`, özet). Geçen 2 test (istek dışında id yok, lifespan geçer) koruma testidir; M7 ve M11 ile sınandı.
```
FAILED tests/unit/test_api_request_id.py::test_response_carries_a_new_request_id_when_none_is_sent
FAILED tests/unit/test_api_request_id.py::test_keeps_a_valid_incoming_request_id[Abc-123]
FAILED tests/unit/test_api_request_id.py::test_keeps_a_valid_incoming_request_id[aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa]
FAILED tests/unit/test_api_request_id.py::test_replaces_an_invalid_incoming_request_id[empty]
FAILED tests/unit/test_api_request_id.py::test_replaces_an_invalid_incoming_request_id[too long]
FAILED tests/unit/test_api_request_id.py::test_replaces_an_invalid_incoming_request_id[space]
FAILED tests/unit/test_api_request_id.py::test_replaces_an_invalid_incoming_request_id[underscore]
FAILED tests/unit/test_api_request_id.py::test_replaces_an_invalid_incoming_request_id[semicolon]
FAILED tests/unit/test_api_request_id.py::test_replaces_an_invalid_incoming_request_id[newline]
FAILED tests/unit/test_api_request_id.py::test_replaces_an_invalid_incoming_request_id[non-ascii]
FAILED tests/unit/test_api_request_id.py::test_an_error_response_from_routing_carries_the_request_id
FAILED tests/unit/test_api_request_id.py::test_log_lines_of_a_request_carry_its_id[/sync]
FAILED tests/unit/test_api_request_id.py::test_log_lines_of_a_request_carry_its_id[/async]
FAILED tests/unit/test_api_request_id.py::test_log_lines_carry_the_generated_id_of_the_response
FAILED tests/unit/test_api_request_id.py::test_a_record_that_cannot_be_formatted_keeps_the_request_id
FAILED tests/unit/test_api_request_id.py::test_concurrent_requests_do_not_mix_their_ids
16 failed, 2 passed in 0.93s
exit=1
```
**Yeşil** (`uv run pytest tests/unit/test_api_request_id.py tests/unit/test_api_logs.py tests/unit/test_health.py -q -p no:cacheprovider`, `green.txt`):
```
.....................................................                    [100%]
53 passed in 1.07s
```

**İlk mutasyon koşusunda M7 ve M8 hayatta kaldı** (`mutations.txt`, ikisi de `53 passed`):
- M7 (`reset` yok): `TestClient` her isteği ayrı context kopyasında çalıştırıyor. Test, istek ve sonraki log satırı aynı coroutine'de olacak biçimde değiştirildi.
- M8 (contextvar yerine global): biten ikinci isteğin `reset`'i global değeri birincinin id'sine geri yazıyordu. Eşzamanlılık testine ikinci bir bariyer eklendi: iki istek de loglamadan hiçbiri bitmiyor.

**Mutasyonlar, güçlendirilmiş testlerle** (`mutate_request_id.py`, `mutations-2.txt`):
```
original sha256 70b8b5418ee15192c87d7033e2fadfe97866b06a4537839cd4139e03804e7da1 src/exegesis/api/request_id.py
original sha256 8fe281a85490c76a19c680b3c666380f20abd862a6a77d52b2331a1e42b0af5a src/exegesis/api/logs.py
original sha256 4af6600a95158d537b6df0c1c60be926298a8ca2d2742c85f8a2af7270ce1209 src/exegesis/api/app.py

M1 ignore incoming id: exit=1
FAILED tests/unit/test_api_request_id.py::test_keeps_a_valid_incoming_request_id[Abc-123]
FAILED tests/unit/test_api_request_id.py::test_keeps_a_valid_incoming_request_id[aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa]
FAILED tests/unit/test_api_request_id.py::test_an_error_response_from_routing_carries_the_request_id
FAILED tests/unit/test_api_request_id.py::test_log_lines_of_a_request_carry_its_id[/sync]
FAILED tests/unit/test_api_request_id.py::test_log_lines_of_a_request_carry_its_id[/async]
FAILED tests/unit/test_api_request_id.py::test_a_record_that_cannot_be_formatted_keeps_the_request_id
FAILED tests/unit/test_api_request_id.py::test_concurrent_requests_do_not_mix_their_ids
7 failed, 46 passed in 1.06s
restored: True

M2 accept any incoming id: exit=1
FAILED tests/unit/test_api_request_id.py::test_replaces_an_invalid_incoming_request_id[too long]
FAILED tests/unit/test_api_request_id.py::test_replaces_an_invalid_incoming_request_id[space]
FAILED tests/unit/test_api_request_id.py::test_replaces_an_invalid_incoming_request_id[underscore]
FAILED tests/unit/test_api_request_id.py::test_replaces_an_invalid_incoming_request_id[semicolon]
FAILED tests/unit/test_api_request_id.py::test_replaces_an_invalid_incoming_request_id[newline]
FAILED tests/unit/test_api_request_id.py::test_replaces_an_invalid_incoming_request_id[non-ascii]
6 failed, 47 passed in 1.05s
restored: True

M3 match instead of fullmatch: exit=1
FAILED tests/unit/test_api_request_id.py::test_replaces_an_invalid_incoming_request_id[too long]
FAILED tests/unit/test_api_request_id.py::test_replaces_an_invalid_incoming_request_id[space]
FAILED tests/unit/test_api_request_id.py::test_replaces_an_invalid_incoming_request_id[underscore]
FAILED tests/unit/test_api_request_id.py::test_replaces_an_invalid_incoming_request_id[semicolon]
FAILED tests/unit/test_api_request_id.py::test_replaces_an_invalid_incoming_request_id[newline]
FAILED tests/unit/test_api_request_id.py::test_replaces_an_invalid_incoming_request_id[non-ascii]
6 failed, 47 passed in 1.06s
restored: True

M4 limit 65: exit=1
FAILED tests/unit/test_api_request_id.py::test_replaces_an_invalid_incoming_request_id[too long]
1 failed, 52 passed in 1.07s
restored: True

M5 no response header: exit=1
FAILED tests/unit/test_api_request_id.py::test_response_carries_a_new_request_id_when_none_is_sent
FAILED tests/unit/test_api_request_id.py::test_keeps_a_valid_incoming_request_id[Abc-123]
FAILED tests/unit/test_api_request_id.py::test_keeps_a_valid_incoming_request_id[aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa]
FAILED tests/unit/test_api_request_id.py::test_replaces_an_invalid_incoming_request_id[empty]
FAILED tests/unit/test_api_request_id.py::test_replaces_an_invalid_incoming_request_id[too long]
FAILED tests/unit/test_api_request_id.py::test_replaces_an_invalid_incoming_request_id[space]
FAILED tests/unit/test_api_request_id.py::test_replaces_an_invalid_incoming_request_id[underscore]
FAILED tests/unit/test_api_request_id.py::test_replaces_an_invalid_incoming_request_id[semicolon]
FAILED tests/unit/test_api_request_id.py::test_replaces_an_invalid_incoming_request_id[newline]
FAILED tests/unit/test_api_request_id.py::test_replaces_an_invalid_incoming_request_id[non-ascii]
FAILED tests/unit/test_api_request_id.py::test_an_error_response_from_routing_carries_the_request_id
FAILED tests/unit/test_api_request_id.py::test_log_lines_carry_the_generated_id_of_the_response
FAILED tests/unit/test_api_request_id.py::test_concurrent_requests_do_not_mix_their_ids
13 failed, 40 passed in 1.10s
restored: True

M6 context variable not set: exit=1
FAILED tests/unit/test_api_request_id.py::test_log_lines_of_a_request_carry_its_id[/sync]
FAILED tests/unit/test_api_request_id.py::test_log_lines_of_a_request_carry_its_id[/async]
FAILED tests/unit/test_api_request_id.py::test_log_lines_carry_the_generated_id_of_the_response
FAILED tests/unit/test_api_request_id.py::test_a_record_that_cannot_be_formatted_keeps_the_request_id
FAILED tests/unit/test_api_request_id.py::test_concurrent_requests_do_not_mix_their_ids
5 failed, 48 passed in 1.05s
restored: True

M7 no reset: exit=1
FAILED tests/unit/test_api_request_id.py::test_log_lines_outside_a_request_have_no_request_id
1 failed, 52 passed in 1.04s
restored: True

M8 global instead of contextvar: exit=1
FAILED tests/unit/test_api_request_id.py::test_concurrent_requests_do_not_mix_their_ids
1 failed, 52 passed in 1.04s
restored: True

M9 formatter drops the id: exit=1
FAILED tests/unit/test_api_request_id.py::test_log_lines_of_a_request_carry_its_id[/sync]
FAILED tests/unit/test_api_request_id.py::test_log_lines_of_a_request_carry_its_id[/async]
FAILED tests/unit/test_api_request_id.py::test_log_lines_carry_the_generated_id_of_the_response
FAILED tests/unit/test_api_request_id.py::test_concurrent_requests_do_not_mix_their_ids
4 failed, 49 passed in 1.06s
restored: True

M10 fallback line drops the id: exit=1
FAILED tests/unit/test_api_request_id.py::test_a_record_that_cannot_be_formatted_keeps_the_request_id
1 failed, 52 passed in 1.07s
restored: True

M11 no scope type check: exit=1
FAILED tests/unit/test_api_request_id.py::test_lifespan_events_pass_through_the_middleware
1 failed, 52 passed in 1.04s
restored: True

M12 middleware not added: exit=1
FAILED tests/unit/test_api_request_id.py::test_response_carries_a_new_request_id_when_none_is_sent
FAILED tests/unit/test_api_request_id.py::test_keeps_a_valid_incoming_request_id[Abc-123]
FAILED tests/unit/test_api_request_id.py::test_keeps_a_valid_incoming_request_id[aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa]
FAILED tests/unit/test_api_request_id.py::test_replaces_an_invalid_incoming_request_id[empty]
FAILED tests/unit/test_api_request_id.py::test_replaces_an_invalid_incoming_request_id[too long]
FAILED tests/unit/test_api_request_id.py::test_replaces_an_invalid_incoming_request_id[space]
FAILED tests/unit/test_api_request_id.py::test_replaces_an_invalid_incoming_request_id[underscore]
FAILED tests/unit/test_api_request_id.py::test_replaces_an_invalid_incoming_request_id[semicolon]
FAILED tests/unit/test_api_request_id.py::test_replaces_an_invalid_incoming_request_id[newline]
FAILED tests/unit/test_api_request_id.py::test_replaces_an_invalid_incoming_request_id[non-ascii]
FAILED tests/unit/test_api_request_id.py::test_an_error_response_from_routing_carries_the_request_id
FAILED tests/unit/test_api_request_id.py::test_log_lines_of_a_request_carry_its_id[/sync]
FAILED tests/unit/test_api_request_id.py::test_log_lines_of_a_request_carry_its_id[/async]
FAILED tests/unit/test_api_request_id.py::test_log_lines_carry_the_generated_id_of_the_response
FAILED tests/unit/test_api_request_id.py::test_a_record_that_cannot_be_formatted_keeps_the_request_id
FAILED tests/unit/test_api_request_id.py::test_concurrent_requests_do_not_mix_their_ids
16 failed, 37 passed in 1.08s
restored: True
```

**`make check`** (son satırlar, `check.txt`):
```
TOTAL                                        1484    131    91%
Required test coverage of 70% reached. Total coverage: 91.17%
===================== 601 passed, 141 deselected in 8.19s =====================
make check exit=0
```

**Bilinen sınırlar:**
- 500 yanıtı bu commit'te `X-Request-ID` taşımaz ve hata log satırında id yoktur: yanıtı kullanıcı middleware'lerinin dışındaki `ServerErrorMiddleware` üretir, contextvar o sırada sıfırlanmıştır. Commit 4'ün işi (test `raise_server_exceptions=False` ile).
- 422 ve 429 yanıtları henüz yok; header testi commit 4 ve 6'da.
- Gerçek uvicorn koşusunda access log satırındaki id commit 7'de doğrulanacak.
- `websocket` isteklerine id verilmez.

Sıradaki: commit 4 (merkezi hata yönetimi). Ayrıca commit 7'de gerçek uvicorn access satırında request_id denetlenecek.

## Commit 4 kanıtları
`feat: handle errors in one place` (16 Aralık). Dosyalar: `src/exegesis/api/errors.py` (yeni), `src/exegesis/api/app.py`, `tests/unit/test_api_errors.py` (yeni). Yeni bağımlılık yok.

**Plandan sapma (Ali onayladı, 16 Aralık; commit 9'da ADR-0007'ye girecek).** Plandaki `exception_handler(Exception)` yerine 500'ü saf ASGI `UnhandledErrorMiddleware` üretir; `RequestIdMiddleware`'in içinde durur. Neden: Starlette `Exception` handler'ını en dıştaki `ServerErrorMiddleware`'e verir. Orada request id sıfırlanmıştır (yanıtta header, log satırlarında id olmaz) ve istisna yeniden fırlatılır (uvicorn id'siz traceback yazar). Elenen seçenekler: hata durumunda contextvar'ı sıfırlamamak (id sonraki göreve sızabilir); id'yi istisna nesnesine iliştirmek (gizli kanal, access satırı id'siz kalır). Bu yüzden 500'de uvicorn traceback satırı yoktur; yığın bilgisi `exegesis.api.errors` satırındadır.

**Kararlar:** `error` sabit koddur (`internal_error`, `service_unavailable`, `invalid_request`, `not_found`, `method_not_allowed`; diğer HTTP hataları durum adından türetilir). 503 ve 500 loglanır; 422, 404, 405 ayrıca loglanmaz. 405'te `Allow` korunur.

Betikler ve ham çıktılar `C:\dev\inceleme\day12-commit4\` altında (repo dışı).

**Kırmızı** (`errors.py`'de yalnızca geçirgen iskelet varken; `red.txt`). Geçen 3 test (yanıt başladıktan sonra yeniden fırlatma, `CancelledError`, lifespan) koruma testidir; M3, M2 ve M5 ile sınandı.
```
FFFFFFFFFFFF...                                                          [100%]
=========================== short test summary info ===========================
FAILED tests/unit/test_api_errors.py::test_an_unexpected_error_becomes_a_500_with_the_request_id
FAILED tests/unit/test_api_errors.py::test_an_unexpected_error_does_not_leave_the_application
FAILED tests/unit/test_api_errors.py::test_the_500_log_line_has_the_request_id_and_no_message
FAILED tests/unit/test_api_errors.py::test_an_unavailable_dependency_becomes_a_503[LLMError]
FAILED tests/unit/test_api_errors.py::test_an_unavailable_dependency_becomes_a_503[RetrievalError]
FAILED tests/unit/test_api_errors.py::test_an_unavailable_dependency_becomes_a_503[StorageError]
FAILED tests/unit/test_api_errors.py::test_an_invalid_request_is_not_echoed_back_or_logged[too long]
FAILED tests/unit/test_api_errors.py::test_an_invalid_request_is_not_echoed_back_or_logged[wrong type]
FAILED tests/unit/test_api_errors.py::test_an_invalid_request_is_not_echoed_back_or_logged[missing field]
FAILED tests/unit/test_api_errors.py::test_an_invalid_request_is_not_echoed_back_or_logged[broken json]
FAILED tests/unit/test_api_errors.py::test_an_unknown_path_is_a_404_with_the_common_body
FAILED tests/unit/test_api_errors.py::test_a_wrong_method_is_a_405_that_still_names_the_allowed_one
12 failed, 3 passed in 0.85s
exit=1
```

**Yeşil** (hata, request id, log ve health testleri; `green.txt`):
```
....................................................................     [100%]
68 passed in 1.19s
exit=0
```

**Mutasyonlar** (`mutate_errors.py`; son biçimlendirilmiş koddadır):
```
original sha256 5810aa2eb487c77dbfb11b2e9eafdc2dbdc1727867c987113777fb7fb43b7a05 src/exegesis/api/errors.py
original sha256 29273f795854263d2a97e53b6b0cfcf5a31200a39ab8810497b346bff33144a2 src/exegesis/api/app.py

M1 middleware order reversed: exit=1
FAILED tests/unit/test_api_errors.py::test_an_unexpected_error_becomes_a_500_with_the_request_id
FAILED tests/unit/test_api_errors.py::test_the_500_log_line_has_the_request_id_and_no_message
2 failed, 66 passed in 1.22s
restored: True

M2 catch BaseException: exit=1
FAILED tests/unit/test_api_errors.py::test_a_cancelled_request_is_not_turned_into_a_500
1 failed, 67 passed in 1.22s
restored: True

M3 no re-raise after start: exit=1
FAILED tests/unit/test_api_errors.py::test_an_error_after_the_response_started_is_raised_again
1 failed, 67 passed in 1.23s
restored: True

M4 500 raised again: exit=1
FAILED tests/unit/test_api_errors.py::test_an_unexpected_error_does_not_leave_the_application
1 failed, 67 passed in 1.19s
restored: True

M5 no scope type check: exit=1
FAILED tests/unit/test_api_errors.py::test_a_failed_startup_is_not_answered_as_a_request
1 failed, 67 passed in 1.19s
restored: True

M6 no 500 log line: exit=1
FAILED tests/unit/test_api_errors.py::test_the_500_log_line_has_the_request_id_and_no_message
1 failed, 67 passed in 1.19s
restored: True

M7 500 body has the message: exit=1
FAILED tests/unit/test_api_errors.py::test_an_unexpected_error_becomes_a_500_with_the_request_id
1 failed, 67 passed in 1.20s
restored: True

M8 middleware not added: exit=1
FAILED tests/unit/test_api_errors.py::test_an_unexpected_error_becomes_a_500_with_the_request_id
FAILED tests/unit/test_api_errors.py::test_an_unexpected_error_does_not_leave_the_application
FAILED tests/unit/test_api_errors.py::test_the_500_log_line_has_the_request_id_and_no_message
3 failed, 65 passed in 1.24s
restored: True

M9 LLMError not registered: exit=1
FAILED tests/unit/test_api_errors.py::test_an_unavailable_dependency_becomes_a_503[LLMError]
1 failed, 67 passed in 1.19s
restored: True

M10 RetrievalError not registered: exit=1
FAILED tests/unit/test_api_errors.py::test_an_unavailable_dependency_becomes_a_503[RetrievalError]
1 failed, 67 passed in 1.21s
restored: True

M11 StorageError not registered: exit=1
FAILED tests/unit/test_api_errors.py::test_an_unavailable_dependency_becomes_a_503[StorageError]
1 failed, 67 passed in 1.20s
restored: True

M12 no 503 log line: exit=1
FAILED tests/unit/test_api_errors.py::test_an_unavailable_dependency_becomes_a_503[LLMError]
FAILED tests/unit/test_api_errors.py::test_an_unavailable_dependency_becomes_a_503[RetrievalError]
FAILED tests/unit/test_api_errors.py::test_an_unavailable_dependency_becomes_a_503[StorageError]
3 failed, 65 passed in 1.23s
restored: True

M13 default 422 handler: exit=1
FAILED tests/unit/test_api_errors.py::test_an_invalid_request_is_not_echoed_back_or_logged[too long]
FAILED tests/unit/test_api_errors.py::test_an_invalid_request_is_not_echoed_back_or_logged[wrong type]
FAILED tests/unit/test_api_errors.py::test_an_invalid_request_is_not_echoed_back_or_logged[missing field]
FAILED tests/unit/test_api_errors.py::test_an_invalid_request_is_not_echoed_back_or_logged[broken json]
4 failed, 64 passed in 1.22s
restored: True

M14 422 echoes the input: exit=1
FAILED tests/unit/test_api_errors.py::test_an_invalid_request_is_not_echoed_back_or_logged[too long]
FAILED tests/unit/test_api_errors.py::test_an_invalid_request_is_not_echoed_back_or_logged[wrong type]
FAILED tests/unit/test_api_errors.py::test_an_invalid_request_is_not_echoed_back_or_logged[missing field]
FAILED tests/unit/test_api_errors.py::test_an_invalid_request_is_not_echoed_back_or_logged[broken json]
4 failed, 64 passed in 1.20s
restored: True

M15 default 404/405 handler: exit=1
FAILED tests/unit/test_api_errors.py::test_an_unknown_path_is_a_404_with_the_common_body
FAILED tests/unit/test_api_errors.py::test_a_wrong_method_is_a_405_that_still_names_the_allowed_one
2 failed, 66 passed in 1.25s
restored: True

M16 405 drops Allow: exit=1
FAILED tests/unit/test_api_errors.py::test_a_wrong_method_is_a_405_that_still_names_the_allowed_one
1 failed, 67 passed in 1.27s
restored: True

M17 body without request id: exit=1
FAILED tests/unit/test_api_errors.py::test_an_unexpected_error_becomes_a_500_with_the_request_id
FAILED tests/unit/test_api_errors.py::test_an_unavailable_dependency_becomes_a_503[LLMError]
FAILED tests/unit/test_api_errors.py::test_an_unavailable_dependency_becomes_a_503[RetrievalError]
FAILED tests/unit/test_api_errors.py::test_an_unavailable_dependency_becomes_a_503[StorageError]
FAILED tests/unit/test_api_errors.py::test_an_invalid_request_is_not_echoed_back_or_logged[too long]
FAILED tests/unit/test_api_errors.py::test_an_invalid_request_is_not_echoed_back_or_logged[wrong type]
FAILED tests/unit/test_api_errors.py::test_an_invalid_request_is_not_echoed_back_or_logged[missing field]
FAILED tests/unit/test_api_errors.py::test_an_invalid_request_is_not_echoed_back_or_logged[broken json]
FAILED tests/unit/test_api_errors.py::test_an_unknown_path_is_a_404_with_the_common_body
FAILED tests/unit/test_api_errors.py::test_a_wrong_method_is_a_405_that_still_names_the_allowed_one
10 failed, 58 passed in 1.23s
restored: True

M18 500 log has no traceback: exit=1
FAILED tests/unit/test_api_errors.py::test_the_500_log_line_has_the_request_id_and_no_message
1 failed, 67 passed in 1.23s
restored: True
```

**503 listesine ek (Ali, 16 Aralık).** Onaylı üç türe (`LLMError`, `RetrievalError`, `StorageError`) ek olarak `EmbeddingError` da 503 döner: `VectorRetriever` onu `RetrievalError`'a sarmadan yükseltir. Yukarıdaki kırmızı, yeşil ve M1–M18 çıktıları bu ekten öncedir; ekin kanıtları aşağıdadır (`ext\` alt klasörü).

Ek kırmızı (test eklendi, kod değişmeden):
```
......F.........                                                         [100%]
=========================== short test summary info ===========================
FAILED tests/unit/test_api_errors.py::test_an_unavailable_dependency_becomes_a_503[EmbeddingError]
1 failed, 15 passed in 0.85s
exit=1
```

Ek yeşil:
```
.....................................................................    [100%]
69 passed in 1.23s
exit=0
```

Ek mutant:
```
original sha256 2dfa33b5bfb2406a48c3bdec684718b4b5a33902c874ae4906decb76e213af48 src/exegesis/api/errors.py

M19 EmbeddingError not registered: exit=1
FAILED tests/unit/test_api_errors.py::test_an_unavailable_dependency_becomes_a_503[EmbeddingError]
1 failed, 68 passed in 1.45s
restored: True
```

**`make check`** (son satırlar, ek dahil; `ext\check.txt`):
```
TOTAL                                        1535    131    91%
Required test coverage of 70% reached. Total coverage: 91.47%
==================== 617 passed, 141 deselected in 10.30s =====================
exit=0
```

**Gerçek uvicorn koşusu** (`uvicorn_probe.py`, `127.0.0.1`, tek koşu; `uvicorn_probe.txt`): `/boom` 500 döndü, `exegesis.api.errors` ve access satırı `abc-500` taşıdı, uvicorn traceback satırı yazılmadı. `/stream` (yanıt başladıktan sonra hata) için access satırı `abc-stream` taşıdı, `uvicorn.error` "Exception in ASGI application" satırında `request_id` yoktu. İstisna mesajı logda yoktu (`marker in log: False`).

**Bilinen sınırlar:**
- Yanıt başladıktan sonraki hata yeniden fırlatılır; istemci yarım yanıt alır ve uvicorn'un traceback satırı `request_id` taşımaz. Bugün akışlı route yok.
- `RequestIdMiddleware`'in veya onun dışındaki katmanların kendi hataları ortak gövdeyi ve id'yi taşımaz.
- 429 yanıtı henüz yok (commit 6).

Sıradaki: commit 5a (`spec.md` FR-4 satırları; ham diff onaya).

## Commit 5 kanıtları
`824a944` `feat: add POST /ask` (16 Aralık). Dosyalar: `src/exegesis/api/schemas.py` (yeni), `src/exegesis/api/app.py`, `tests/unit/test_api_ask.py` (yeni), `spec.md` (§4 FR-4 durum kodları ve §12 FR-4 satırı). Yeni bağımlılık yok.

**Kurulum:** `create_app(answer_service)` verilirse `POST /ask` kaydedilir; argümansız çağrıda yalnızca `/health`. Route düz `def`'tir: FastAPI onu worker thread'de çalıştırır ve bağlamı (request id dahil) kopyalar.

Betikler ve ham çıktılar `C:\dev\inceleme\day12-commit5\` altında (repo dışı).

**Kırmızı** (route yokken; `red.txt`, özet). 22 testin hepsi aynı nedenle düştü (`TypeError: create_app() takes 0 positional arguments but 1 was given`); davranış başına ayırt edicilik mutantlarla gösterildi. Geçen 1 test (argümansız uygulamada yalnızca `/health`) koruma testidir, M9 ile sınandı.
```
=========================== short test summary info ===========================
FAILED tests/unit/test_api_ask.py::test_answers_a_question_with_its_citations
FAILED tests/unit/test_api_ask.py::test_a_refusal_names_its_reason_and_carries_the_disclaimer[low_retrieval]
FAILED tests/unit/test_api_ask.py::test_a_refusal_names_its_reason_and_carries_the_disclaimer[no_source]
FAILED tests/unit/test_api_ask.py::test_a_refusal_names_its_reason_and_carries_the_disclaimer[unverified]
FAILED tests/unit/test_api_ask.py::test_accepts_a_question_of_1_to_1000_characters_after_trimming[1]
FAILED tests/unit/test_api_ask.py::test_accepts_a_question_of_1_to_1000_characters_after_trimming[1 padded]
FAILED tests/unit/test_api_ask.py::test_accepts_a_question_of_1_to_1000_characters_after_trimming[1000]
FAILED tests/unit/test_api_ask.py::test_accepts_a_question_of_1_to_1000_characters_after_trimming[1000 padded]
FAILED tests/unit/test_api_ask.py::test_rejects_a_question_outside_1_to_1000_characters[0]
FAILED tests/unit/test_api_ask.py::test_rejects_a_question_outside_1_to_1000_characters[only spaces]
FAILED tests/unit/test_api_ask.py::test_rejects_a_question_outside_1_to_1000_characters[1001]
FAILED tests/unit/test_api_ask.py::test_rejects_a_question_outside_1_to_1000_characters[1001 padded]
FAILED tests/unit/test_api_ask.py::test_broken_json_is_a_422_that_does_not_repeat_the_input
FAILED tests/unit/test_api_ask.py::test_a_model_failure_is_a_503 - TypeError:...
FAILED tests/unit/test_api_ask.py::test_the_question_is_in_no_log_line[answered]
FAILED tests/unit/test_api_ask.py::test_the_question_is_in_no_log_line[low_retrieval]
FAILED tests/unit/test_api_ask.py::test_the_question_is_in_no_log_line[no_source]
FAILED tests/unit/test_api_ask.py::test_the_question_is_in_no_log_line[unverified]
FAILED tests/unit/test_api_ask.py::test_the_question_is_in_no_log_line[422]
FAILED tests/unit/test_api_ask.py::test_the_question_is_in_no_log_line[503]
FAILED tests/unit/test_api_ask.py::test_the_question_is_in_no_log_line[500]
FAILED tests/unit/test_api_ask.py::test_slow_answers_run_side_by_side_and_keep_their_request_ids
22 failed, 1 passed in 1.10s
exit=1
```

**Yeşil** (ask, errors, request id, logs, health testleri; `green.txt`):
```
........................................................................ [ 78%]
....................                                                     [100%]
92 passed in 1.94s
exit=0
```

**Mutasyonlar** (`mutate_ask.py`, son biçimlendirilmiş kodda):
```
original sha256 034a51b5fd78eed17dd6a2cd35b34d89e01f7caf211b1fc265466a87aa93e309 src/exegesis/api/app.py
original sha256 437bff02c7e017f8e9c8a5257c8c0cd0bfac45da39715c657a86e650aa6ae501 src/exegesis/api/schemas.py
original sha256 2dfa33b5bfb2406a48c3bdec684718b4b5a33902c874ae4906decb76e213af48 src/exegesis/api/errors.py

M1 no trimming: exit=1
FAILED tests/unit/test_api_ask.py::test_accepts_a_question_of_1_to_1000_characters_after_trimming[1000 padded]
FAILED tests/unit/test_api_ask.py::test_rejects_a_question_outside_1_to_1000_characters[only spaces]
2 failed, 21 passed in 0.91s
restored: True

M2 empty allowed: exit=1
FAILED tests/unit/test_api_ask.py::test_rejects_a_question_outside_1_to_1000_characters[0]
FAILED tests/unit/test_api_ask.py::test_rejects_a_question_outside_1_to_1000_characters[only spaces]
2 failed, 21 passed in 0.92s
restored: True

M3 minimum 2: exit=1
FAILED tests/unit/test_api_ask.py::test_accepts_a_question_of_1_to_1000_characters_after_trimming[1]
FAILED tests/unit/test_api_ask.py::test_accepts_a_question_of_1_to_1000_characters_after_trimming[1 padded]
2 failed, 21 passed in 0.92s
restored: True

M4 maximum 1001: exit=1
FAILED tests/unit/test_api_ask.py::test_rejects_a_question_outside_1_to_1000_characters[1001]
FAILED tests/unit/test_api_ask.py::test_rejects_a_question_outside_1_to_1000_characters[1001 padded]
2 failed, 21 passed in 0.91s
restored: True

M5 maximum 999: exit=1
FAILED tests/unit/test_api_ask.py::test_accepts_a_question_of_1_to_1000_characters_after_trimming[1000]
FAILED tests/unit/test_api_ask.py::test_accepts_a_question_of_1_to_1000_characters_after_trimming[1000 padded]
2 failed, 21 passed in 0.92s
restored: True

M6 route on the event loop: exit=1
FAILED tests/unit/test_api_ask.py::test_slow_answers_run_side_by_side_and_keep_their_request_ids
1 failed, 22 passed in 5.91s
restored: True

M7 thread without the context: exit=1
FAILED tests/unit/test_api_ask.py::test_slow_answers_run_side_by_side_and_keep_their_request_ids
1 failed, 22 passed in 0.92s
restored: True

M8 question logged: exit=1
FAILED tests/unit/test_api_ask.py::test_the_question_is_in_no_log_line[answered]
FAILED tests/unit/test_api_ask.py::test_the_question_is_in_no_log_line[low_retrieval]
FAILED tests/unit/test_api_ask.py::test_the_question_is_in_no_log_line[no_source]
FAILED tests/unit/test_api_ask.py::test_the_question_is_in_no_log_line[unverified]
FAILED tests/unit/test_api_ask.py::test_the_question_is_in_no_log_line[503]
FAILED tests/unit/test_api_ask.py::test_the_question_is_in_no_log_line[500]
6 failed, 17 passed in 0.95s
restored: True

M9 /ask without a service: exit=1
FAILED tests/unit/test_api_ask.py::test_an_app_without_a_service_registers_only_health
1 failed, 22 passed in 0.91s
restored: True

M10 unverified is not refused: exit=1
FAILED tests/unit/test_api_ask.py::test_a_refusal_names_its_reason_and_carries_the_disclaimer[unverified]
1 failed, 22 passed in 0.92s
restored: True

M11 unverified has no reason: exit=1
FAILED tests/unit/test_api_ask.py::test_a_refusal_names_its_reason_and_carries_the_disclaimer[unverified]
1 failed, 22 passed in 0.93s
restored: True

M12 refusal reasons swapped: exit=1
FAILED tests/unit/test_api_ask.py::test_a_refusal_names_its_reason_and_carries_the_disclaimer[low_retrieval]
FAILED tests/unit/test_api_ask.py::test_a_refusal_names_its_reason_and_carries_the_disclaimer[no_source]
2 failed, 21 passed in 0.93s
restored: True

M13 no disclaimer: exit=1
FAILED tests/unit/test_api_ask.py::test_answers_a_question_with_its_citations
FAILED tests/unit/test_api_ask.py::test_a_refusal_names_its_reason_and_carries_the_disclaimer[low_retrieval]
FAILED tests/unit/test_api_ask.py::test_a_refusal_names_its_reason_and_carries_the_disclaimer[no_source]
FAILED tests/unit/test_api_ask.py::test_a_refusal_names_its_reason_and_carries_the_disclaimer[unverified]
4 failed, 19 passed in 0.92s
restored: True

M14 no citations: exit=1
FAILED tests/unit/test_api_ask.py::test_answers_a_question_with_its_citations
1 failed, 22 passed in 0.94s
restored: True

M15 wrong snippet: exit=1
FAILED tests/unit/test_api_ask.py::test_answers_a_question_with_its_citations
1 failed, 22 passed in 0.92s
restored: True

M16 no request id: exit=1
FAILED tests/unit/test_api_ask.py::test_answers_a_question_with_its_citations
FAILED tests/unit/test_api_ask.py::test_a_refusal_names_its_reason_and_carries_the_disclaimer[low_retrieval]
FAILED tests/unit/test_api_ask.py::test_a_refusal_names_its_reason_and_carries_the_disclaimer[no_source]
FAILED tests/unit/test_api_ask.py::test_a_refusal_names_its_reason_and_carries_the_disclaimer[unverified]
4 failed, 19 passed in 0.93s
restored: True

M17 LLMError not a 503: exit=1
FAILED tests/unit/test_api_ask.py::test_a_model_failure_is_a_503
FAILED tests/unit/test_api_ask.py::test_the_question_is_in_no_log_line[503]
2 failed, 21 passed in 0.93s
restored: True

M18 default 422 body: exit=1
FAILED tests/unit/test_api_ask.py::test_rejects_a_question_outside_1_to_1000_characters[0]
FAILED tests/unit/test_api_ask.py::test_rejects_a_question_outside_1_to_1000_characters[only spaces]
FAILED tests/unit/test_api_ask.py::test_rejects_a_question_outside_1_to_1000_characters[1001]
FAILED tests/unit/test_api_ask.py::test_rejects_a_question_outside_1_to_1000_characters[1001 padded]
FAILED tests/unit/test_api_ask.py::test_broken_json_is_a_422_that_does_not_repeat_the_input
5 failed, 18 passed in 0.89s
restored: True
```

**`make check`** (son satırlar, `check.txt`). İlk koşu `ruff check` E501 (`schemas.py`, 101 karakter) ile çıkış 2 verdi; satır bölündü, biçimlendirildi ve yeniden koşuldu:
```
---------------------------------------------------------------
TOTAL                                        1572    131    92%
Required test coverage of 70% reached. Total coverage: 91.67%
===================== 640 passed, 141 deselected in 9.24s =====================
exit=0
```

**400 eki (Ali, 16 Aralık).** `spec.md` FR-4 durum kodlarına 400 eklendi; `test_an_unreadable_body_is_a_400_that_does_not_repeat_the_input` yazıldı. Test mevcut davranışı kilitler, bu yüzden ilk koşuda yeşildi (`24 passed`); ayırt ediciliği iki mutantla gösterildi (`mutate_400.py`, `mutations-400.txt`, özet). Yukarıdaki kırmızı, yeşil ve M1–M18 çıktıları bu ekten öncedir.
```
M19 default HTTP error body: exit=1
E   AssertionError: assert {'detail': 'T...ing the body'} == {'error': 'ba...d': 'abc-400'}
1 failed in 0.95s
restored: True

M20 400 logs the body: exit=1
E   assert 'MARKER-7f3a' not in '{"time": "2...quest\\""}\n'
1 failed in 0.99s
restored: True
```
400 ekiyle son `make check` (son satırlar):
```
Required test coverage of 70% reached. Total coverage: 91.67%
==================== 641 passed, 141 deselected in 10.03s =====================
exit=0
```

**Uç girdi yoklaması** (`probe.py`):
```
invalid utf-8 400 bad_request
lone surrogate 422 invalid_request
no body 422 invalid_request
```

**Bilinen sınırlar:**
- İstek gövdesinin boyutu sınırlanmıyor: uzunluk denetimi gövde okunup ayrıştırıldıktan sonra yapılır. Gün 13 güvenlik turuna devir.
- `spec.md` §12'nin FR-5, FR-6 ve FR-7 satırlarında `/ask` ve API için eski ifadeler kaldı; gün kapanışında düzeltilecek.
- 429 yok (commit 6).
- Prod giriş noktası ve depo kablolaması yok; gerçek LLM adaptörü yok.
- Soru metninin loglanmadığı testi süreç içindedir; gerçek uvicorn koşusu commit 7'de.
- `test_slow_answers_run_side_by_side_and_keep_their_request_ids` başarısız olursa bariyer 5 sn bekler.

Sıradaki: commit 6 (`feat: limit the request rate per client`).

## Commit 6 kanıtları
`feat: limit the request rate per client` (16 Aralık; bu kayıt yazılırken commit atılmadı). Dosyalar: `src/exegesis/api/rate_limit.py` (yeni), `src/exegesis/api/app.py`, `src/exegesis/api/errors.py` (`_error_response` → `error_response`), `tests/unit/test_api_rate_limit.py` (yeni), `spec.md` (§12 FR-4 satırı). Yeni bağımlılık yok.

**Kararlar (Ali onayladı, 16 Aralık):**
- Kayan pencere: IP başına son 60 sn'de kabul edilen en fazla 10 istek. Sabit pencere elendi (dakika sınırında 20 istek geçirir). 429 ile reddedilen istek sayılmaz.
- `/ask` yoluna gelen her istek sayılır (400, 422, 405 dahil). Saf ASGI middleware; `Depends` elendi, çünkü `fastapi/routing.py` gövde ayrıştırma hatasını bağımlılıklardan önce fırlatır.
- Sıra: `RequestId` (dış) → hata yakalama → hız sınırı.
- Süresi dolan kayıtlar zamanlayıcıyla değil, `/ask` isteği sırasında, en fazla 60 sn'de bir tüm sözlük taranarak silinir.
- Kilit yok: `acquire` içinde `await` yok, tek event loop.
- Saat `time.monotonic`, `create_app(clock=...)` ile enjekte edilir. `Retry-After` yukarı yuvarlanır; en eski kayıt pencereden genç olduğu için en az 1'dir.

**Planda ve onayda olmayan ek:** sunucu `--root-path` ile çalışırsa `scope["path"]` öneki de taşır; limiter öneki çıkarır, yoksa sınır atlanırdı (test ve mutant M11).

**uvicorn notu:** kurulu sürümde `proxy_headers=True` varsayılandır ve güvenilen adresler `127.0.0.1,::1`'dir (`uvicorn/config.py`; `FORWARDED_ALLOW_IPS` ortam değişkeni listeyi değiştirir). Bu adreslerden gelen `X-Forwarded-For` istemci adresi olur, yani yerel bir istemci başlığı değiştirerek sınırı aşabilir. Uygulama başlığı okumaz; ama bunu sunucu yapar. **Commit 7'deki gerçek koşu `--no-proxy-headers` ile yapılacak.** Testler süreç içindedir ve `ProxyHeadersMiddleware` onlarda yoktur.

Betik ve ham çıktılar `C:\dev\inceleme\day12-commit6\` altında (repo dışı).

**Kırmızı** (geçirgen iskelet varken; `red.txt`). Geçen 2 test (`/health` sınırsız, varsayılan saat monoton) koruma testidir; M10 ve M23 ile sınandı.
```
FFFFFFF.FFFFFFFFFF.                                                      [100%]
=========================== short test summary info ===========================
FAILED tests/unit/test_api_rate_limit.py::test_the_eleventh_request_in_a_minute_is_a_429
FAILED tests/unit/test_api_rate_limit.py::test_a_request_passes_again_once_retry_after_has_gone_by
FAILED tests/unit/test_api_rate_limit.py::test_retry_after_is_rounded_up_to_at_least_one_second
FAILED tests/unit/test_api_rate_limit.py::test_the_window_slides_instead_of_restarting_each_minute
FAILED tests/unit/test_api_rate_limit.py::test_a_rejected_request_does_not_count
FAILED tests/unit/test_api_rate_limit.py::test_each_address_is_counted_on_its_own
FAILED tests/unit/test_api_rate_limit.py::test_a_forged_x_forwarded_for_does_not_get_past_the_limit
FAILED tests/unit/test_api_rate_limit.py::test_a_request_that_is_not_answered_still_counts[invalid question]
FAILED tests/unit/test_api_rate_limit.py::test_a_request_that_is_not_answered_still_counts[broken json]
FAILED tests/unit/test_api_rate_limit.py::test_a_request_that_is_not_answered_still_counts[unreadable body]
FAILED tests/unit/test_api_rate_limit.py::test_a_request_that_is_not_answered_still_counts[wrong method]
FAILED tests/unit/test_api_rate_limit.py::test_the_limit_holds_behind_a_root_path
FAILED tests/unit/test_api_rate_limit.py::test_requests_without_a_client_address_share_one_limit
FAILED tests/unit/test_api_rate_limit.py::test_concurrent_requests_are_counted_exactly
FAILED tests/unit/test_api_rate_limit.py::test_an_error_inside_the_limiter_is_a_500_with_the_request_id
FAILED tests/unit/test_api_rate_limit.py::test_a_rejected_request_logs_neither_the_question_nor_the_address
FAILED tests/unit/test_api_rate_limit.py::test_expired_addresses_are_forgotten_at_most_once_a_minute
17 failed, 2 passed in 1.60s
exit=1
```

**Yeşil** (hız sınırı, ask, errors, request id, log, health testleri; `green.txt`):
```
........................................................................ [ 64%]
........................................                                 [100%]
112 passed in 2.35s
exit=0
```

**Mutasyonlar** (`mutate_rate_limit.py`, `mutations.txt`). Koşudan sonra yalnızca test dosyası `ruff format` ile yeniden biçimlendirildi; `src` değişmedi.
```
original sha256 5596d8393b532c23ea47a95c3586200d02e335d7d993e2816535aa0d0c56e281 src/exegesis/api/rate_limit.py
original sha256 fb429aa323d9a1adf49a057b1d80c095d2affddb5fdb875b3b0ba15f653c08eb src/exegesis/api/app.py

M1 limit 11: exit=1
FAILED tests/unit/test_api_rate_limit.py::test_the_eleventh_request_in_a_minute_is_a_429
FAILED tests/unit/test_api_rate_limit.py::test_a_request_passes_again_once_retry_after_has_gone_by
FAILED tests/unit/test_api_rate_limit.py::test_retry_after_is_rounded_up_to_at_least_one_second
FAILED tests/unit/test_api_rate_limit.py::test_the_window_slides_instead_of_restarting_each_minute
FAILED tests/unit/test_api_rate_limit.py::test_a_rejected_request_does_not_count
FAILED tests/unit/test_api_rate_limit.py::test_each_address_is_counted_on_its_own
FAILED tests/unit/test_api_rate_limit.py::test_a_forged_x_forwarded_for_does_not_get_past_the_limit
FAILED tests/unit/test_api_rate_limit.py::test_a_request_that_is_not_answered_still_counts[invalid question]
FAILED tests/unit/test_api_rate_limit.py::test_a_request_that_is_not_answered_still_counts[broken json]
FAILED tests/unit/test_api_rate_limit.py::test_a_request_that_is_not_answered_still_counts[unreadable body]
FAILED tests/unit/test_api_rate_limit.py::test_a_request_that_is_not_answered_still_counts[wrong method]
FAILED tests/unit/test_api_rate_limit.py::test_the_limit_holds_behind_a_root_path
FAILED tests/unit/test_api_rate_limit.py::test_requests_without_a_client_address_share_one_limit
FAILED tests/unit/test_api_rate_limit.py::test_concurrent_requests_are_counted_exactly
FAILED tests/unit/test_api_rate_limit.py::test_a_rejected_request_logs_neither_the_question_nor_the_address
15 failed, 4 passed in 1.67s
restored: True

M2 limit 9: exit=1
FAILED tests/unit/test_api_rate_limit.py::test_the_eleventh_request_in_a_minute_is_a_429
FAILED tests/unit/test_api_rate_limit.py::test_a_request_passes_again_once_retry_after_has_gone_by
FAILED tests/unit/test_api_rate_limit.py::test_retry_after_is_rounded_up_to_at_least_one_second
FAILED tests/unit/test_api_rate_limit.py::test_the_window_slides_instead_of_restarting_each_minute
FAILED tests/unit/test_api_rate_limit.py::test_a_rejected_request_does_not_count
FAILED tests/unit/test_api_rate_limit.py::test_each_address_is_counted_on_its_own
FAILED tests/unit/test_api_rate_limit.py::test_a_forged_x_forwarded_for_does_not_get_past_the_limit
FAILED tests/unit/test_api_rate_limit.py::test_health_is_neither_limited_nor_counted
FAILED tests/unit/test_api_rate_limit.py::test_a_request_that_is_not_answered_still_counts[invalid question]
FAILED tests/unit/test_api_rate_limit.py::test_a_request_that_is_not_answered_still_counts[broken json]
FAILED tests/unit/test_api_rate_limit.py::test_a_request_that_is_not_answered_still_counts[unreadable body]
FAILED tests/unit/test_api_rate_limit.py::test_a_request_that_is_not_answered_still_counts[wrong method]
FAILED tests/unit/test_api_rate_limit.py::test_the_limit_holds_behind_a_root_path
FAILED tests/unit/test_api_rate_limit.py::test_requests_without_a_client_address_share_one_limit
FAILED tests/unit/test_api_rate_limit.py::test_concurrent_requests_are_counted_exactly
FAILED tests/unit/test_api_rate_limit.py::test_a_rejected_request_logs_neither_the_question_nor_the_address
16 failed, 3 passed in 1.66s
restored: True

M3 window 61: exit=1
FAILED tests/unit/test_api_rate_limit.py::test_the_eleventh_request_in_a_minute_is_a_429
FAILED tests/unit/test_api_rate_limit.py::test_retry_after_is_rounded_up_to_at_least_one_second
FAILED tests/unit/test_api_rate_limit.py::test_the_window_slides_instead_of_restarting_each_minute
FAILED tests/unit/test_api_rate_limit.py::test_a_rejected_request_does_not_count
4 failed, 15 passed in 1.69s
restored: True

M4 expiry > instead of >=: exit=1
FAILED tests/unit/test_api_rate_limit.py::test_the_window_slides_instead_of_restarting_each_minute
1 failed, 18 passed in 1.71s
restored: True

M5 fixed window: exit=1
FAILED tests/unit/test_api_rate_limit.py::test_the_window_slides_instead_of_restarting_each_minute
1 failed, 18 passed in 1.89s
restored: True

M6 round down: exit=1
FAILED tests/unit/test_api_rate_limit.py::test_retry_after_is_rounded_up_to_at_least_one_second
1 failed, 18 passed in 1.65s
restored: True

M7 rejected calls counted: exit=1
FAILED tests/unit/test_api_rate_limit.py::test_a_rejected_request_does_not_count
1 failed, 18 passed in 1.67s
restored: True

M8 one shared key: exit=1
FAILED tests/unit/test_api_rate_limit.py::test_each_address_is_counted_on_its_own
1 failed, 18 passed in 1.65s
restored: True

M9 trust X-Forwarded-For: exit=1
FAILED tests/unit/test_api_rate_limit.py::test_a_forged_x_forwarded_for_does_not_get_past_the_limit
1 failed, 18 passed in 1.65s
restored: True

M10 every path limited: exit=1
FAILED tests/unit/test_api_rate_limit.py::test_health_is_neither_limited_nor_counted
1 failed, 18 passed in 1.66s
restored: True

M11 root path kept: exit=1
FAILED tests/unit/test_api_rate_limit.py::test_the_limit_holds_behind_a_root_path
1 failed, 18 passed in 1.70s
restored: True

M12 only POST counted: exit=1
FAILED tests/unit/test_api_rate_limit.py::test_a_request_that_is_not_answered_still_counts[wrong method]
1 failed, 18 passed in 1.68s
restored: True

M13 no address is not limited: exit=1
FAILED tests/unit/test_api_rate_limit.py::test_requests_without_a_client_address_share_one_limit
1 failed, 18 passed in 1.66s
restored: True

M14 await between check and record: exit=1
FAILED tests/unit/test_api_rate_limit.py::test_concurrent_requests_are_counted_exactly
FAILED tests/unit/test_api_rate_limit.py::test_expired_addresses_are_forgotten_at_most_once_a_minute
2 failed, 17 passed, 1 warning in 1.70s
restored: True

M15 no Retry-After: exit=1
FAILED tests/unit/test_api_rate_limit.py::test_the_eleventh_request_in_a_minute_is_a_429
FAILED tests/unit/test_api_rate_limit.py::test_a_request_passes_again_once_retry_after_has_gone_by
FAILED tests/unit/test_api_rate_limit.py::test_retry_after_is_rounded_up_to_at_least_one_second
FAILED tests/unit/test_api_rate_limit.py::test_the_window_slides_instead_of_restarting_each_minute
4 failed, 15 passed in 1.67s
restored: True

M16 address logged: exit=1
FAILED tests/unit/test_api_rate_limit.py::test_a_rejected_request_logs_neither_the_question_nor_the_address
1 failed, 18 passed in 1.66s
restored: True

M17 limiter outside error handling: exit=1
FAILED tests/unit/test_api_rate_limit.py::test_an_error_inside_the_limiter_is_a_500_with_the_request_id
1 failed, 18 passed in 2.41s
restored: True

M18 limiter outside request id: exit=1
FAILED tests/unit/test_api_rate_limit.py::test_the_eleventh_request_in_a_minute_is_a_429
FAILED tests/unit/test_api_rate_limit.py::test_an_error_inside_the_limiter_is_a_500_with_the_request_id
2 failed, 17 passed in 1.77s
restored: True

M19 middleware not added: exit=1
FAILED tests/unit/test_api_rate_limit.py::test_the_eleventh_request_in_a_minute_is_a_429
FAILED tests/unit/test_api_rate_limit.py::test_a_request_passes_again_once_retry_after_has_gone_by
FAILED tests/unit/test_api_rate_limit.py::test_retry_after_is_rounded_up_to_at_least_one_second
FAILED tests/unit/test_api_rate_limit.py::test_the_window_slides_instead_of_restarting_each_minute
FAILED tests/unit/test_api_rate_limit.py::test_a_rejected_request_does_not_count
FAILED tests/unit/test_api_rate_limit.py::test_each_address_is_counted_on_its_own
FAILED tests/unit/test_api_rate_limit.py::test_a_forged_x_forwarded_for_does_not_get_past_the_limit
FAILED tests/unit/test_api_rate_limit.py::test_a_request_that_is_not_answered_still_counts[invalid question]
FAILED tests/unit/test_api_rate_limit.py::test_a_request_that_is_not_answered_still_counts[broken json]
FAILED tests/unit/test_api_rate_limit.py::test_a_request_that_is_not_answered_still_counts[unreadable body]
FAILED tests/unit/test_api_rate_limit.py::test_a_request_that_is_not_answered_still_counts[wrong method]
FAILED tests/unit/test_api_rate_limit.py::test_the_limit_holds_behind_a_root_path
FAILED tests/unit/test_api_rate_limit.py::test_requests_without_a_client_address_share_one_limit
FAILED tests/unit/test_api_rate_limit.py::test_concurrent_requests_are_counted_exactly
FAILED tests/unit/test_api_rate_limit.py::test_an_error_inside_the_limiter_is_a_500_with_the_request_id
FAILED tests/unit/test_api_rate_limit.py::test_a_rejected_request_logs_neither_the_question_nor_the_address
16 failed, 3 passed in 1.64s
restored: True

M20 sweep on every call: exit=1
FAILED tests/unit/test_api_rate_limit.py::test_expired_addresses_are_forgotten_at_most_once_a_minute
1 failed, 18 passed in 1.86s
restored: True

M21 never sweeps: exit=1
FAILED tests/unit/test_api_rate_limit.py::test_expired_addresses_are_forgotten_at_most_once_a_minute
1 failed, 18 passed in 1.82s
restored: True

M22 sweep forgets everything: exit=1
FAILED tests/unit/test_api_rate_limit.py::test_the_window_slides_instead_of_restarting_each_minute
FAILED tests/unit/test_api_rate_limit.py::test_expired_addresses_are_forgotten_at_most_once_a_minute
2 failed, 17 passed in 1.71s
restored: True

M23 wall clock by default: exit=1
FAILED tests/unit/test_api_rate_limit.py::test_the_default_clock_is_monotonic
1 failed, 18 passed in 1.71s
restored: True
```

**`make check`** (son satırlar, `check.txt`). İlk koşu `format-check` ile çıkış 2 verdi (test dosyasında bir satır); biçimlendirildi ve yeniden koşuldu:
```
---------------------------------------------------------------
TOTAL                                        1623    131    92%
Required test coverage of 70% reached. Total coverage: 91.93%
==================== 660 passed, 141 deselected in 10.06s =====================
exit=0
```

**Bilinen sınırlar (Gün 13 güvenlik turuna devir):**
- Çok sayıda IP'den (ör. IPv6 adresi değiştirerek) sınır aşılabilir; pencere içinde tutulan adres sayısı sınırsızdır.
- Sayaç süreç başınadır: N worker ile sınır fiilen N katıdır; yeniden başlatmada sıfırlanır.
- Proxy arkasında tüm istemciler tek IP görünür ve tek sınırı paylaşır.

**Diğer sınırlar:**
- Trafik yoksa süresi dolan kayıtlar bellekte kalır; trafik varken bir kayıt yaklaşık 120 sn'ye kadar kalabilir.
- İstemci adresi yoksa istekler tek ortak sayacı paylaşır.
- 429 ayrıca loglanmaz; yalnızca access satırında görünür.

Sıradaki: commit 7 (gerçek uvicorn koşusu, `--no-proxy-headers`).

## Commit 7 kanıtları
`test:` (16 Aralık; bu kayıt yazılırken commit atılmadı). Repoya giren tek kod dosyası `tests/smoke_app.py` (sahte sağlayıcılı uygulama; `configure_logging` import anında). pytest toplamaz, `make check` koşmaz. Yeni bağımlılık yok.

İstekleri gönderen ve logu denetleyen `run_smoke.py` ve ham çıktılar `C:\dev\inceleme\day12-commit7\` altında (repo dışı; betik SHA-256 `04d8bca328dae17bf8ce6eff82e658ab31f7eedb9b4853dd723992538f14df03`).

**Komut** (repo kökünden, `--env-file` yok): `uv run python C:\dev\inceleme\day12-commit7\run_smoke.py`. Sunucu komutu çıktının ilk satırındadır; betik sunucuya ayrıca `PYTHONPATH=tests` verir (kontrol modülü `smoke_app`'i bulsun diye; asıl koşuda da ayarlıydı).

**Ham çıktı** (`run.txt`):
```
command: -m uvicorn smoke_app:app --app-dir tests --host 127.0.0.1 --port 53326 --no-proxy-headers
started pid: 19096
  1 POST /ask -> 200 id=smoke-01 retry-after=None
  2 POST /ask -> 200 id=smoke-02 retry-after=None
  3 POST /ask -> 200 id=smoke-03 retry-after=None
  4 POST /ask -> 200 id=smoke-04 retry-after=None
  5 POST /ask -> 200 id=smoke-05 retry-after=None
  6 POST /ask -> 200 id=smoke-06 retry-after=None
  7 POST /ask -> 200 id=smoke-07 retry-after=None
  8 POST /ask -> 200 id=smoke-08 retry-after=None
  9 POST /ask -> 503 id=smoke-09 retry-after=None
 10 POST /ask -> 422 id=50aa2d8e-efdc-494c-840f-1380c0f59cd2 retry-after=None
 11 POST /ask -> 429 id=smoke-11 retry-after=60
 12 POST /ask -> 429 id=smoke-12 retry-after=60
 13 POST /ask -> 429 id=smoke-13 retry-after=60
 14 POST /ask -> 429 id=smoke-14 retry-after=60
  H GET /health -> 200 id=smoke-health retry-after=None
stopped pid: 19096 exit code: 3

--- server log (stdout: 0 lines, total: 24) ---
{"time": "2026-12-16T13:43:44.644357+00:00", "level": "INFO", "logger": "uvicorn.error", "message": "Started server process [4636]"}
{"time": "2026-12-16T13:43:44.644357+00:00", "level": "INFO", "logger": "uvicorn.error", "message": "Waiting for application startup."}
{"time": "2026-12-16T13:43:44.646459+00:00", "level": "INFO", "logger": "uvicorn.error", "message": "Application startup complete."}
{"time": "2026-12-16T13:43:44.646459+00:00", "level": "INFO", "logger": "uvicorn.error", "message": "Uvicorn running on http://127.0.0.1:53326 (Press CTRL+C to quit)"}
{"time": "2026-12-16T13:43:44.977563+00:00", "level": "INFO", "logger": "uvicorn.access", "message": "POST /ask 200", "request_id": "smoke-01"}
{"time": "2026-12-16T13:43:44.980620+00:00", "level": "INFO", "logger": "uvicorn.access", "message": "POST /ask 200", "request_id": "smoke-02"}
{"time": "2026-12-16T13:43:44.981622+00:00", "level": "INFO", "logger": "uvicorn.access", "message": "POST /ask 200", "request_id": "smoke-03"}
{"time": "2026-12-16T13:43:44.982621+00:00", "level": "INFO", "logger": "uvicorn.access", "message": "POST /ask 200", "request_id": "smoke-04"}
{"time": "2026-12-16T13:43:44.983669+00:00", "level": "INFO", "logger": "uvicorn.access", "message": "POST /ask 200", "request_id": "smoke-05"}
{"time": "2026-12-16T13:43:44.985790+00:00", "level": "INFO", "logger": "uvicorn.access", "message": "POST /ask 200", "request_id": "smoke-06"}
{"time": "2026-12-16T13:43:44.986789+00:00", "level": "INFO", "logger": "uvicorn.access", "message": "POST /ask 200", "request_id": "smoke-07"}
{"time": "2026-12-16T13:43:44.987844+00:00", "level": "INFO", "logger": "uvicorn.access", "message": "POST /ask 200", "request_id": "smoke-08"}
{"time": "2026-12-16T13:43:44.988898+00:00", "level": "ERROR", "logger": "exegesis.api.errors", "message": "a dependency is unavailable", "request_id": "smoke-09", "exception": [{"type": "LLMError", "frames": ["C:\\dev\\exegesis\\.venv\\Lib\\site-packages\\starlette\\_exception_handler.py:42 in wrapped_app", "C:\\dev\\exegesis\\.venv\\Lib\\site-packages\\fastapi\\routing.py:161 in app", "C:\\dev\\exegesis\\.venv\\Lib\\site-packages\\fastapi\\routing.py:762 in app", "C:\\dev\\exegesis\\.venv\\Lib\\site-packages\\fastapi\\routing.py:383 in run_endpoint_function", "C:\\dev\\exegesis\\.venv\\Lib\\site-packages\\starlette\\concurrency.py:34 in run_in_threadpool", "C:\\dev\\exegesis\\.venv\\Lib\\site-packages\\anyio\\to_thread.py:65 in run_sync", "C:\\dev\\exegesis\\.venv\\Lib\\site-packages\\anyio\\_backends\\_asyncio.py:2779 in run_sync_in_worker_thread", "C:\\dev\\exegesis\\.venv\\Lib\\site-packages\\anyio\\_backends\\_asyncio.py:1124 in run", "C:\\dev\\exegesis\\.venv\\Lib\\site-packages\\fastapi\\telemetry\\_api.py:244 in _run_sync_endpoint", "C:\\dev\\exegesis\\src\\exegesis\\api\\app.py:58 in ask", "C:\\dev\\exegesis\\src\\exegesis\\generation\\service.py:60 in answer", "C:\\dev\\exegesis\\tests\\fake_llm_provider.py:20 in complete"]}]}
{"time": "2026-12-16T13:43:44.991951+00:00", "level": "INFO", "logger": "uvicorn.access", "message": "POST /ask 503", "request_id": "smoke-09"}
{"time": "2026-12-16T13:43:44.992945+00:00", "level": "INFO", "logger": "uvicorn.access", "message": "POST /ask 422", "request_id": "50aa2d8e-efdc-494c-840f-1380c0f59cd2"}
{"time": "2026-12-16T13:43:44.993945+00:00", "level": "INFO", "logger": "uvicorn.access", "message": "POST /ask 429", "request_id": "smoke-11"}
{"time": "2026-12-16T13:43:44.993945+00:00", "level": "INFO", "logger": "uvicorn.access", "message": "POST /ask 429", "request_id": "smoke-12"}
{"time": "2026-12-16T13:43:44.995448+00:00", "level": "INFO", "logger": "uvicorn.access", "message": "POST /ask 429", "request_id": "smoke-13"}
{"time": "2026-12-16T13:43:44.995448+00:00", "level": "INFO", "logger": "uvicorn.access", "message": "POST /ask 429", "request_id": "smoke-14"}
{"time": "2026-12-16T13:43:44.996603+00:00", "level": "INFO", "logger": "uvicorn.access", "message": "GET /health 200", "request_id": "smoke-health"}
{"time": "2026-12-16T13:43:45.092996+00:00", "level": "INFO", "logger": "uvicorn.error", "message": "Shutting down"}
{"time": "2026-12-16T13:43:45.201956+00:00", "level": "INFO", "logger": "uvicorn.error", "message": "Waiting for application shutdown."}
{"time": "2026-12-16T13:43:45.201956+00:00", "level": "INFO", "logger": "uvicorn.error", "message": "Application shutdown complete."}
{"time": "2026-12-16T13:43:45.201956+00:00", "level": "INFO", "logger": "uvicorn.error", "message": "Finished server process [4636]"}

--- checks ---
PASS port is free after stop
PASS stdout is empty
PASS every log line is a JSON object
PASS one access line per response, with its request_id
PASS requests 1-8 are 200, 9 is 503, 10 is 422
PASS request 11 is 429 with Retry-After 1..60
PASS forged X-Forwarded-For stays 429
PASS question text is in no log line
PASS query string is in no log line
PASS forged address is in no log line
PASS client address is in no log line (only the listening line has it)
exit=0
```

`started pid` ile logdaki `server process` numarası farklı: venv'in `python.exe`'si asıl yorumlayıcıyı alt süreç olarak başlatır. Portun durdurma sonrası boş olduğu denetlendi. Çıkış kodu 3, `CTRL_BREAK` ile durdurmadan; kapanış satırlarının dördü de yazıldı (kodun nedeni ayrıca doğrulanmadı).

**Kontrol koşusu** (aynı uygulama, uvicorn'un kendi log ayarı geri konmuş; `smoke_app_control.py`, `control.txt`). Örnek satır ve denetimler:
```
INFO:     127.0.0.1:63331 - "POST /ask?q=SORGU-ISARETI-9c1d HTTP/1.1" 200 OK

--- checks ---
PASS port is free after stop
FAIL stdout is empty
FAIL every log line is a JSON object
FAIL one access line per response, with its request_id
PASS requests 1-8 are 200, 9 is 503, 10 is 422
PASS request 11 is 429 with Retry-After 1..60
PASS forged X-Forwarded-For stays 429
PASS question text is in no log line
FAIL query string is in no log line
PASS forged address is in no log line
FAIL client address is in no log line (only the listening line has it)
exit=1
```

**İkinci kontrol koşusu: `--no-proxy-headers` olmadan** (aynı `smoke_app`, `127.0.0.1`, `.env` yok). `run_smoke_proxy.py`, `run_smoke.py`'nin tek farkı bu argümanın çıkarılmış olmasıdır (SHA-256 `3cc32e5e25cf3c3d077edbcfbade6e9b3eaaa6ef38d11c455dc6a33b33540799`). `FORWARDED` ve `UVICORN` adlı ortam değişkeni yoktu (yalnızca adlara bakıldı). Ham çıktı `proxy.txt`; aşağıda sunucu logu atlanmıştır:
```
command: -m uvicorn smoke_app:app --app-dir tests --host 127.0.0.1 --port 63088
started pid: 27596
  1 POST /ask -> 200 id=smoke-01 retry-after=None
  2 POST /ask -> 200 id=smoke-02 retry-after=None
  3 POST /ask -> 200 id=smoke-03 retry-after=None
  4 POST /ask -> 200 id=smoke-04 retry-after=None
  5 POST /ask -> 200 id=smoke-05 retry-after=None
  6 POST /ask -> 200 id=smoke-06 retry-after=None
  7 POST /ask -> 200 id=smoke-07 retry-after=None
  8 POST /ask -> 200 id=smoke-08 retry-after=None
  9 POST /ask -> 503 id=smoke-09 retry-after=None
 10 POST /ask -> 422 id=55f8dd51-73f6-4bb5-812b-140e98df5049 retry-after=None
 11 POST /ask -> 429 id=smoke-11 retry-after=60
 12 POST /ask -> 503 id=smoke-12 retry-after=None
 13 POST /ask -> 503 id=smoke-13 retry-after=None
 14 POST /ask -> 503 id=smoke-14 retry-after=None
  H GET /health -> 200 id=smoke-health retry-after=None
stopped pid: 27596 exit code: 3
...
--- checks ---
PASS port is free after stop
PASS stdout is empty
PASS every log line is a JSON object
PASS one access line per response, with its request_id
PASS requests 1-8 are 200, 9 is 503, 10 is 422
PASS request 11 is 429 with Retry-After 1..60
FAIL forged X-Forwarded-For stays 429
PASS question text is in no log line
PASS query string is in no log line
PASS forged address is in no log line
PASS client address is in no log line (only the listening line has it)
exit=1
```
Tek `FAIL` beklenen denetimdir: 12-14. istekler sınıra takılmadı (503, sahte modelin yanıtları bittiği için; yani istek servise ulaştı). Sahte adres yine logda yok (access satırı istemci adresini yazmaz).

**`make check`** (son satırlar, `check.txt`):
```
TOTAL                                        1623    131    92%
Required test coverage of 70% reached. Total coverage: 91.93%
==================== 660 passed, 141 deselected in 11.99s =====================
make check exit=0
```

**Sınırlar:**
- "Soru metni logda yok" ve "sahte adres logda yok" denetimleri iki kontrol koşusunda da geçti: kontroller bunların ayırt ettiğini göstermiyor. "sahte `X-Forwarded-For` 429 kalıyor" denetimini ikinci kontrol koşusu ayırt ediyor.
- "İstemci IP'si yok": `127.0.0.1` yalnızca "Uvicorn running on" satırında geçer; bu sunucunun dinlediği adrestir.
- Başlangıç ve kapanış satırlarında `request_id` yoktur (istek dışı).
- Tek koşu, tek worker, ardışık istekler, sahte sağlayıcı.

## Commit 8: Gün 13'e devredildi (Ali, 16 Aralık)
`feat: log and exit on uncaught errors` bugün yazılmadı.

**Gerekçe (onaylı plandan):**
- Onaylı kesme sırasında ilk sıradadır ("8 Gün 13'e").
- Kabul 41 bu commit'le de bugün kapanmazdı: supervisor Gün 17'dedir ("41: kısmi").

**Açık kalan:**
- `src` içinde `sys.excepthook` kurulumu yok (`src` ve `tests` içinde `excepthook` araması boş). Planın "log ve excepthook kurulumu" satırının yalnızca log yarısı yapıldı (`configure_logging`).
- İstek dışında yakalanmayan bir hata için log ve çıkış davranışı yazılmadı ve test edilmedi.
- CLI'da beklenmeyen hatalar hâlâ traceback ile çıkar (ADR-0006, "kabul 41 ile ele alınacak").
- Kabul 41: bugün karşılanmadı.

Kesilmeyen sıra değişmedi: 9 (ADR-0007, ADR-0003 notu), 10 (gün kapanışı; bu devir STATUS'a orada yazılacak).

## Kapanış (16 Aralık)

### Bağımsız inceleme (kabul 13)
Taze bağlamlı `reviewer` alt ajanı, `d63d2f7..3f70584` (18 commit); yalnızca okudu, bir şey çalıştırmadı. Kritik 0, yüksek 0, orta 2, düşük 4. Madde 16'yı kod incelemesiyle onayladı.

| No | Derece | Bulgu | Sonuç |
| --- | --- | --- | --- |
| O1 | orta → yüksek (Ali) | uzun yol, maskeleme yüzünden sunucuyu bekletiyor | düzeltildi (aşağıda) |
| O2 | orta | `PGPASSWORD`, `SECRET_KEY`, `AWS_SECRET_ACCESS_KEY`, `clientSecret`, `accessToken` maskelenmiyor; `Authorization: Token x` satırında `x` açık | Gün 13 |
| D1 | düşük | yüzde kodlu e-posta veya parola access logunda kalıyor | Gün 13 |
| D2 | düşük | `PassageSource` yalnızca vektör aramasına karşı test edilmiş | Gün 13 |
| D3 | düşük | `starlette` içe aktarılıyor, `pyproject.toml`'da yok | Gün 13 |
| D4 | düşük | `spec.md` FR-5/6/7 eski; kabul 12 ve 41 ertelemesinin gerekçesi `spec.md`'de yok | bu kapanışta düzeltildi |

O2 ve D1 sahte değerlerle `mask()` çalıştırılarak doğrulandı (`C:\dev\inceleme\day12-kapanis\check_mask.py`).

### O1 düzeltmesi
Bu kayıt yazılırken commit atılmadı. Dosyalar: `src/exegesis/api/logs.py`, `tests/unit/test_api_logs.py`, ADR-0007 madde 3.

**Ölçüm, gerçek uvicorn** (`run_longpath.py`, `127.0.0.1`, tek koşu):

| Yol | Önce: istek / `/health` | Sonra: istek / `/health` |
| --- | --- | --- |
| 16 000 karakter | 1,091 sn / 0,950 sn | 0,027 sn / 0,062 sn |
| 64 000 karakter | 17,533 sn / 17,334 sn | 0,002 sn / 0,002 sn |

**Kırmızı** (düzeltmeden önce): `12 failed, 37 passed in 70.81s`. Geçen üç yeni test (2048, 1024, uzun sorgu dizesi) koruma testidir; M3, M7 ve M8 ile sınandı.
**Yeşil:** `49 passed in 0.89s`.
**Mutasyonlar** (`mutations-o1.txt`; her birinden sonra özgün baytlar geri yazıldı):

| Mutant | Sonuç |
| --- | --- |
| M1 mesaj sınırı yok | 10 failed |
| M2 sınır 2049 | 1 failed |
| M3 sınır 2047 | 1 failed |
| M4 atmak yerine kesmek | 8 failed |
| M5 yol sınırı yok | 1 failed |
| M6 yol sınırı 1025 | 1 failed |
| M7 yol sınırı 1023 | 1 failed |
| M8 sınır sorgu dizesi atılmadan uygulanıyor | 1 failed |

**Diğer log yolları:** `warnings` `py.warnings` kaydı olarak aynı `mask()`'ten geçer; yığın satırları tek tek `mask()`'ten geçer (ikisi de testli). `src` içinde başka log handler'ı yalnızca CLI'ın `basicConfig`'idir. 2048 karakterlik kötü durum girdilerinde `mask()` en çok 0,025 sn (`audit_paths.py`).
**Sınırlar:** uzun mesajın tanı bilgisi kaybolur; çok uzun yöntem adı satırın tamamını yer tutucuya çevirir; yığın satırı sayısı sınırsızdır.

### Kapılar
```
make check (O1'den önce):        660 passed, 141 deselected, kapsama 91.93%, exit=0
make test-integration:           129 passed, 672 deselected, exit=0
make check (O1 ile):             675 passed, 141 deselected, kapsama 91.97%, exit=0
```
`make test-integration` sonrası `exegesis` (salt okunur oturum): `laws 3, chunks 624, chunks_fixed 356`. O1 düzeltmesinden sonra entegrasyon testleri yeniden koşulmadı (değişiklik veritabanına dokunmuyor). CI #75 (`3f70584`): success.

### Kabul 9: `curl -i` ile 500
Geçici uygulama (repoya girmedi; `C:\dev\inceleme\day12-kapanis\boom_app.py`):
```python
"""Temporary app for the acceptance 9 check: POST /ask raises an unexpected error."""

from exegesis.api.app import create_app
from exegesis.api.logs import configure_logging
from exegesis.generation.refusal import RefusalPolicy
from exegesis.generation.service import AnswerService
from fake_llm_provider import FakeLLMProvider
from fake_passage_source import FakePassageSource


class BoomRetriever:
    def retrieve(self, question: str, k: int) -> list[object]:
        raise RuntimeError("SIZINTI-ISARETI-5b7e password=hunter2 C:\\gizli\\yol.py")


configure_logging()

app = create_app(
    AnswerService(
        retriever=BoomRetriever(),
        passages=FakePassageSource({}),
        llm=FakeLLMProvider([]),
        policy=RefusalPolicy(min_top_score=0.5),
        k=5,
    )
)
```
Sunucu (yalnızca bu süreç başlatıldı ve durduruldu; `PYTHONPATH=tests`, sürücü `run_boom.py`):
```
python -m uvicorn boom_app:app --app-dir <scratchpad> --host 127.0.0.1 --port 64520 --no-proxy-headers
curl.exe -i -s -X POST http://127.0.0.1:64520/ask -H "Content-Type: application/json" -H "X-Request-ID: curl-500" -d "{\"question\": \"kidem tazminati\"}"
```
Ham çıktı:
```
HTTP/1.1 500 Internal Server Error
date: Wed, 16 Dec 2026 13:59:34 GMT
server: uvicorn
content-length: 50
content-type: application/json
x-request-id: curl-500

{"error":"internal_error","request_id":"curl-500"}
stopped pid: 27676 exit code: 3
port 64520 free after stop: True
'SIZINTI-ISARETI-5b7e' in server log: False
'hunter2' in server log: False
'gizli' in server log: False
```

### Kabul tablosu
| Kabul | Hedef | Sonuç | Kanıt |
| --- | --- | --- | --- |
| 8 | log maskeleme | Kısmi | `test_masks_secrets_and_personal_data`, commit 7 gerçek koşu; O2 ve D1 açık, prod giriş noktası yok |
| 9 | yanıtta iç detay yok | Geçti | yukarıdaki `curl -i`; `test_an_unexpected_error_becomes_a_500_with_the_request_id` |
| 12 | HTTPS/TLS | Karşılanmadı | ertelendi (`spec.md` §11) |
| 13 | bağımsız inceleme | Geçti | `reviewer`, `d63d2f7..3f70584`, 0 / 0 / 2 / 4 |
| 16 | merkezi hata yönetimi | Geçti | `api/errors.py` `install_error_handling`; reviewer kod incelemesi |
| 37 | `X-Request-ID` | Geçti | `test_api_request_id.py`; commit 7 gerçek koşuda her access satırında id |
| 38 | JSON log | Kısmi | commit 7 gerçek koşuda her satır JSON; prod giriş noktası yok |
| 41 | log and die, supervisor | Karşılanmadı | commit 8 Gün 13'e, supervisor Gün 17 |

ROADMAP Gün 12 hedefi: `/ask`, merkezi hata yönetimi, request-id, JSON log + maskeleme ve rate limit yazıldı ve sahte sağlayıcıyla test edildi (`/ask` ve rate limit FR-4 ile eşlenir); prod giriş noktası yok.

### Anlat testi
"Request-id ve log neden gerekli": **geçti** (16 Aralık, Ali kendi cümleleriyle, bir ipucu turuyla; eksik kalan: loga yazılmayan somut alanlar).

### Gün 13 devirleri
Commit 8 (log and die, `sys.excepthook`); istek gövdesi boyutu; hız sınırında IP sayısı sınırı; `--no-proxy-headers` zorlaması; O2, D1, D2, D3.
