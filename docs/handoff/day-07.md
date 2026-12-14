# Gün 7 (kapandı)

Durum: Gün 7 kapandı; kabul 56 geçti ve anlat testi yapıldı (aşağıda). Bu dosya durum kaydıdır.

## Anlat testi
Yapıldı (11 Aralık 2026, Ali kendi cümleleriyle); konu: "Embedding ve cosine benzerlik, Recall@k". Düzeltilen noktalar:
- Soru ve parçalar aynı model ve revizyonla gömülmelidir (indeks kimlik denetimi; uyuşmazlıkta çıkış 5).
- Vektörler normalizedir.
- `k` parça sayısıdır, eşleştirme madde düzeyindedir ve Recall soru başına, bulunan beklenen maddelerin oranıdır.
- Dev setin 12 cevaplanabilir sorusunda beklenen fıkra girdisi sayıları 1×8, 2×2, 3×2'dir; madde düzeyinde (`retrieval_eval.py:54`) 11 soruda tek, 1 soruda iki beklenen madde kalır. Bu koşuda 9 soruda Recall 1, 3 soruda 0'dır; genel olarak ortalama Recall soru sayısı olarak okunmaz.

(iii-b) tamam ve commit edildi (`0ac35e0`, CI #32 yeşil): `make check` 327 passed, `make test-integration` 41 passed, `make test-model` 12 passed, mutasyon 17/17 öldü. Gerçek modelle elle ingest yapıldı (11 Aralık, `HEAD` `59fd2b8`; 356 sabit parça gömülü).

(iv) tamam ve commit edildi (`7d1a0dc`, CI #33 yeşil): `VectorRetriever` + `PgVectorSearch`; `make check` 349 passed, `make test-integration` 52 passed, mutasyon 19/19 öldü (E16–E31, E29b, E29c, E27b). Test dağılımı (kabul 22): 349 birim, 52 entegrasyon, 12 model.

Eval raporu (`c75ce50`) ve salt okunur bağlantı (`8592df1`) tamam. `8592df1` CI yeşil (koşu 48750783256: check, security, integration). Testler: 378 birim, 59 entegrasyon; eval raporu 27. Mutasyon: rapor 14/14, salt okunur bağlantı 6/6 (E53 yeni birim testte assert ile öldü). Önceki adımların ham mutasyon çıktıları: `C:\dev\inceleme\mutation-output-*.txt` (repo dışı); rapor ve salt okunur mutantlarının çıktısı orada yok.

Eval CLI tamam (`4159331`, CI 48782276451: üç iş yeşil): 401 birim, 63 entegrasyon. Mutasyon: 13 mutant assert ile öldü (N2b dahil); N6 gerekçeli yaşıyor.

## İlk dev ölçümü
Recall@5 0.7500, MRR@5 0.5833; 12 ölçülen / 3 cevaplanamaz / 0 taslak. Rapor (`41d859f`): `eval/reports/fixed-dev-20261211T122919Z-4159331.json` ve `.md`.

## Gün 7 hedefi ve kanıt (ROADMAP)
| Hedef | Kanıt |
| --- | --- |
| İlk Recall@5 ve MRR | yukarıdaki rapor |
| Altın set 25 soru | `eval/gold_set.jsonl` (`c50ea57`) |
| Ölçüm: 15 dev | 15 dev sorusu seçildi: 12 ölçüldü, 3 cevaplanamaz |
| Kabul 56 | Geçti: rapor dosyası |
| Anlat testi | yapıldı (11 Aralık 2026) |

## Bugünkü commit'ler (`4159331`'e kadar push'landı; push'u Ali yapar; `Co-Authored-By: Claude Sonnet 5.5`)
| Hash | Mesaj |
| --- | --- |
| `c50ea57` | `docs: verify day 7 gold set questions` |
| `a67cc49` | `docs: record fixed chunk storage decision` |
| `ad06526` | `docs: propose embedding model decision` |
| `c1f3703` | `feat: add fixed-size chunker` |
| `c201fb4` | `docs: record fixed chunker parameters` |
| `6a8a06a`, `251e6f0` | `feat: add embedder port and deterministic fake`; `docs: record embedder port contract` |
| `2b83551`, `759f870`, `6e12ecd`, `b092f25` | `build: add embedding dependency group`; dependency and model docs; `docs: forbid printing environment variable values` |
| `de55b3a`, `efdffd2`, `48d0a7c`, `c82af85` | `feat: add bge-m3 embedder adapter`; adapter decisions; `perf: set measured bge-m3 batch size`; measurements |
| `ad51d96`, `a61e0b5`, `e8c46d7` | `test: run embedder contract against bge-m3`; model test results; cleanup note |
| `0464add` | `feat: store fixed-size chunks` |
| `0233a7b` | `feat: ingest fixed-size chunks with --chunking fixed` |
| `6b63bd2` | `feat: add embedding identity to the Embedder port` |
| `0ac35e0` | `feat: embed fixed-size chunks during ingest` (CI #32) |
| `49da33d` | `docs: record fixed-chunk schema and close the embedding step` |
| `7d1a0dc` | `feat: add vector retriever over fixed-size chunks` (CI #33) |
| `59fd2b8` | `docs: record vector search design and update status` (CI #34) |
| `33459b9` | `docs: record the manual fixed-chunk ingest` |
| `c75ce50` | `feat: add the retrieval eval report` |
| `8592df1` | `feat: add a read-only database connection` (koşu 48750783256) |
| `96129db` | `docs: record the eval report and the read-only connection` |
| `4159331` | `feat: add the eval command for the fixed-chunk baseline` (koşu 48782276451) |
| `41d859f` | `docs: add the first fixed-chunk baseline eval report` |
| `deb426e` | `docs: close day 7 with the first baseline numbers` (push'landı; CI yeşil (check, security, integration)) |

Kaynak: `git log --oneline c50ea57^..HEAD`. (Ara docs commit'leri `81ced64`, `0910c49`, `06a6105` dahildir.)

## Sabit parçalayıcı
- Kod: `src/exegesis/ingestion/fixed_chunker.py` (`chunk_fixed`, `FixedChunk`, `fixed_chunk_set_hash`); testler `tests/unit/test_fixed_chunker.py`. Parametreler (geçici, Gün 10'a kadar ayarlanmaz): `size` 1000, `overlap` 200. Tanım ve bilinen sınır: `docs/adr/0001-madde-bazli-parcalama.md`, "Baseline A".
- Plan dışı değişiklik (Ali onayladı, `c1f3703`): `_windows` içine ilerleme assert'i (`each window must start after the previous one`); M1b'de sonsuz döngüyü `AssertionError`'a çevirir. `python -O` ile devre dışı kalır; ilerlemeyi ayrı bir test de sınar.

### Mutasyon kanıtı (klonda, repoya girmez; M0: 45 passed)
| Mutasyon | Sonuç | Düşen test |
| --- | --- | --- |
| M1: sonraki başlangıç +1 | 2 failed | `..._overlaps_by_whole_words`, `..._in_document_order` |
| M1b: ham başlangıç `end - overlap - 1` | 17 failed | 6 eski test ve ilerleme testinin 11 kombinasyonu |
| M2: `a_start < end` yerine `<=` | 1 failed | `test_chunk_ending_exactly_at_article_start_excludes_that_article` |
| M3: kelime başına çekme kaldırıldı | 5 failed | sınır ve örtüşme testleri |
| M4: sert kesme kaldırıldı | 15 failed | sert kesme testi ve ilerleme testinin 13 kombinasyonu |
| M5: `a_end > start` yerine `>=` | 45 passed, yaşadı | Yok (eşdeğer: boş aralıklar `_join` filtresiyle atılır; filtreyi M7 korur) |
| M6: sondaki boşluk koruması kaldırıldı | 1 failed | `test_ignores_trailing_whitespace_left_after_the_last_cut` |
| M7: boş metinli madde filtresi kaldırıldı | 1 failed | `test_empty_text_article_is_never_listed` |

## Embedder portu ve kimlik
- `Embedder`, `EMBEDDING_DIMENSION` (1024), `EmbeddingError`, `EmbeddingIdentity(model, revision)` (frozen/slots) ve salt okunur `Embedder.identity` `src/exegesis/ingestion/ports.py`'de; `FakeEmbedder` `tests/fake_embedder.py`'de (sha256 kelime torbası, L2 normalize, sabit kimlik `fake-hash-embedder`/`1`).
- Sözleşme: norm sapması en çok 1e-5 (bge-m3'te ölçülen en büyük 1,45e-7). Kimlik girdi dönüşümünü kapsamaz; Gün 8'de embedding girdisi (başlık) değişirse kimliğe girdi biçimi sürümü eklenir (ADR-0002 notu docs commit'inde).
- `identity` bge-m3'te `(MODEL_ID, REVISION)`; okumak modeli yüklemez.
- Embedder mutasyonları (M0 12 passed): normalizasyon, boyut 1023, ters sıra, `hash()`, boş kelime koruması, norm 1.0001 hepsi öldü; M6b (norm 1.000001, tolerans içi) yaşadı (sözleşme içinde, beklenen); `EMBEDDING_DIMENSION = 1023` şema testiyle öldü.
- Kimlik mutasyonları (8/8 KILLED; `-m "not model"`, iki test dosyası): I1 yanlış revizyon, I2 yükleme (`self._model = object()` ile simüle), I3 her okumada farklı kimlik, I4 boş model, I5 `frozen=False`, I6 `embed` farklı revizyon yükler, I7/I8 property yerine düz öznitelik. I5/I7/I8 `DID NOT RAISE` (assertion sayılır), I6 "other exception" (`cannot load bge-m3`).

## bge-m3 adaptörü ve model
- Bağımlılık: `embedding` grubu (`uv sync --locked --group embedding`; `torch` CPU); düz `uv sync` grubu kaldırır (29 paket), `uv run` ve `make` kaldırmaz. `make check` ve CI bu grubu kurmaz. Model: 10 dosya, revizyon `5617a9f…`, MIT; SHA-256/blob doğrulaması ADR-0002 "Model dosyaları" ekinde.
- Adaptör `src/exegesis/infrastructure/bge_m3.py`: yükleme kapıları (`TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD`, `HF_HUB_OFFLINE`, `use_kernels=False`) kodda ve modelsiz testlerde; mutasyon 11/11 öldü. Kural: adaptörden önce `huggingface_hub` içe aktarılmaz.
- Ölçümler (ADR-0002 "Adaptör ölçümleri"): tepe bellek 2,51 GiB; norm sapması en çok 1,45e-7; dolgu farkı en çok 6,53e-7; hız batch 1'de en yüksek: 2,26 parça/sn (64 sabit parça, batch 1, CPU); 356 sabit parça ≈ 2,6 dk, model yükleme 9–33 sn ek. `DEFAULT_BATCH_SIZE = 1`; `BATCH_TOLERANCE = 1e-5` (Ali).
- Model testleri: `make test-model` 12 passed (38,88 sn; `.env` olmadan; model işaretli bge-m3 parametreleri ve `tests/model/`).
- Sınır: `use_kernels=False`, `trust_remote_code=False`, `device="cpu"` yalnızca `_load_kwargs` eşitlik testiyle korunur.

## Sabit parça depolama ve ingest
- (i) `0464add`: `chunks_fixed`, `chunks_fixed_sets` tabloları (`schema.sql`, idempotent), `FixedChunkStore` portu, `PostgresFixedChunkStore`, bellek içi fake, sözleşme testleri. Mutasyon 11/11 öldü.
- (ii) `0233a7b`: `exegesis ingest --chunking {article,fixed}` (varsayılan `article`); `fixed` = madde bazlı + sabit parçalar, ayrı transaction'larda; sabit yol düşerse o kanunun madde bazlı parçaları kalır, yeniden çalıştırmak güvenli; metin iki kez okunur (bilinçli tolerans); toplam satırına ek `total fixed_chunks=N`. Mutasyon 15/15 öldü (M0 67 passed, `docs/adr` klonda yoktu).
- Doğrulama (kimlik commit'i `6b63bd2` içeriği, DB değişkenleri yokken): `make check` 308 passed, 46 deselected, kapsama %92,86, "Contracts: 2 kept, 0 broken.", 75 dosya biçimli, mypy 24 kaynak dosyada temiz. `.venv`'de çıkış kodu yakalanmadı (kanıt çıktı satırları); ci2-venv çıkış 0. `make test-integration` (`(ii)` çalışma ağacı, `exegesis_test`): 34 passed, `infrastructure/postgres.py` %87. CI #27 (`e8c46d7`) yeşil; `0464add` (CI #28), `0233a7b` ve `6b63bd2` CI yeşil.

## (iii-b) planı (onaylı; uygulandı: `0ac35e0`)
- `EmbeddedChunk(chunk, embedding)`: `__post_init__` boyut (1024) ve sonlu değer (NaN/inf) denetler, `EmbeddingError` fırlatır. `FixedChunkStore.replace_fixed_chunks(kanun_no, chunks: Sequence[EmbeddedChunk], state)`; kimliksiz durum `StorageError`.
- `ingest_fixed_law(source, raw_dir, fixed_store, embedder)`: önce atla mı (model çağrılmaz), değilse tek `embed` çağrısı ve sayı denetimi, sonra veritabanı işlemi (gömme işlemden önce; yarım yazım yok). Atlama koşulu tüm durum eşitliği (hash, size, overlap, model, revision).
- CLI: `EXIT_EMBEDDING_ERROR = 4`; `main(argv=None, embedder=None)` (gerçek `BgeM3Embedder` yalnızca `fixed` modunda ve tembel). `AGENTS.md`: çıkış 4, gömme, ölçülen süre.
- Postgres: `%s::vector` metin biçimi (yeni bağımlılık yok); NaN/inf `EmbeddedChunk`'ta engellenir.
- Testler: 19 yeni birim (327 passed beklenir), 7 yeni entegrasyon (41 beklenir), model 12 değişmez, toplam 380. Kırmızı durum yukarıda.
- Mutantlar (hedef: hepsi beklenen testle öldürülür):

| | Değişiklik | Öldürücü |
| --- | --- | --- |
| E1 | atlama `embedding_revision`'ı yok sayar | `test_rewrites_when_the_embedding_revision_changed` |
| E2 | atlama `embedding_model`'i yok sayar | `test_rewrites_when_the_embedding_model_changed` |
| E3 | atlamadan önce gömer | `test_skips_without_calling_the_embedder_when_state_is_unchanged` |
| E4 | durum kimliği `None` yazılır | `test_fixed_state_carries_the_embedder_identity` |
| E5 | vektörler ters eşlenir | `test_stores_the_embedding_of_every_chunk_text_in_order` |
| E6 | `article` modunda da gömücü çağrılır | `test_article_chunking_never_uses_the_embedder` |
| E7 | mağaza gömmeyi yazmaz (Postgres; fake: E7f) | `test_embeddings_are_stored_with_their_chunks` |
| E8 | servis sayı denetimini kaldırır (`strict=False`) | `test_rejects_a_wrong_number_of_vectors[fewer]`, `[more]` |
| E9 | `EmbeddingError` çıkış 3'e eşlenir veya yutulur | `test_embedding_failure_exits_4_and_keeps_the_article_chunks` |
| E10 | durum ve boş parçalar gömmeden önce yazılır | `test_embedding_failure_leaves_the_stored_chunks_untouched` |
| E12 | `EmbeddedChunk` sonlu değer denetimini kaldırır | `test_rejects_a_non_finite_component[...]` |
| E13 | `EmbeddedChunk` boyut denetimini kaldırır | `test_rejects_a_vector_of_the_wrong_length[...]` |
| E14 | mağaza kimliksiz durumu kabul eder | `test_replace_without_an_embedding_identity_is_rejected` |
| E15 | `EmbeddedChunk` doğru uzunluktaki vektörü reddeder | `test_accepts_a_vector_with_the_schema_dimension` ("other exception", mesaj `length`) |

- Entegrasyon mutantları `.env` ister (yalnızca `EXEGESIS_TEST_DATABASE_URL`); `_test` ile biten ve ana veritabanından farklı ad koruması, alt süreçlerden LLM anahtarı değişkeninin silinmesi, çıktıda URL taraması korunur.
- Gerçek-model elle ingest (yapıldı, 11 Aralık, 3m35s): `exegesis` veritabanı, `data/sources.json` (4857, 6502, 6698), `data/raw/`.

## Docs commit'ine girecek notlar
- ADR-0006 şema eki (`schema.sql` yorumu zorunlu kılıyor): iki tablo, `ON DELETE CASCADE`, `UNIQUE (kanun_no, sira)`, kimlik çifti `CHECK`; M5 iki katman (NOT NULL + test, test tek başına kanıtlanmadı); `test_replace_for_a_law_that_was_never_stored...` mutasyonla sınanmadı; okuma hatası kolları (`stored_hashes`, `stored_fixed_state`) test edilmiyor.
- ADR-0002: kimlik girdi dönüşümünü kapsamaz (yukarıdaki not).
- `REVISION` ve ADR'deki hash birlikte değişirse `test_revision_is_the_one_recorded_in_adr_0002` yakalamaz.
- mypy yalnızca `src`'yi tarar; test dosyaları tip denetimi dışında (`FakeEmbedder`/fake mağaza uyumu testlerden gelir).
- Mutasyon: M1/M8 aynı satırdan (`test_ingest_fixed.py:94`) düşer, M4/M15 aynı satırdan (`test_ingest_fixed_service.py:138`), testler ikisini ayırmaz; (ii) koşusu yalnızca dört test dosyasını çalıştırdı. I2 gerçek yükleme yerine simülasyon; `test_identity_is_the_same_before_and_after_embedding[bge-m3]` model işaretli olduğundan mutasyon kapsamı dışı (fake tarafı I3 ile sınandı). I7/I8 `DID NOT RAISE` kanıtının kaynağı. Mutasyon betiği ADR'yi okuyan testler kapsamdaysa `docs/adr`'yi klona kopyalamalı. Betik çıktısındaki yol bozulması (`Bahad?r`) yalnızca görüntü.
- (iii-b) kırmızısında servis testleri assertion değil `TypeError` ile, fake sözleşme testleri geçerek düştü/geçti; fake'in gerçek kırmızısı Postgres tarafında.
- Doğrulama notu: `.venv`'de `make check` çıkış kodu yakalanmadı.

## Güvenlik olayı (değer yazılmaz)
- Ortam değişkeni kontrolü sırasında bir Hugging Face token'ının değeri araç çıktısına basıldı; dosyaya, diff'e veya commit'e girmedi (`git grep`, `git grep --cached`, `git log --all -G`, çalışma ağacı taraması boş). Token indirmede kullanılmadı.
- Durum: Hugging Face token'ı Ali tarafından iptal edildi ve ortam değişkeni silindi (9 Aralık 2026); yeni PowerShell oturumunda Process, User ve Machine kapsamlarında `HF_` veya `HUGGING` adlı değişken yok (Ali'nin yerel kontrolü). Önlem: `AGENTS.md`'de ortam değişkeni değeri yazdırma yasağı (`b092f25`).

## Açık işler (Gün 7'den)
- Sıradaki: Gün 8.
- `tests/integration/test_ingest_fixed.py:21` başka bir test modülünü içe aktarıyor.
- Parçasız kanun için servis testi yok.
- `schema.sql:19` "Day 7" ile ADR-0006 "Gün 8" çelişiyor (kod dosyası, ayrı küçük commit).
- Rapor, salt okunur ve eval mutasyonlarının ham çıktıları diskte yok; yalnızca özet sayıları var.
- Eval süresi ve tepe belleği ölçülmedi.
- `ci.yml` `pip-audit` adımına `--group embedding` (günün sonunda, ayrı commit).
- Gün kapanışı temizliği (Ali izniyle, mutlak yol ve ReparsePoint kontrolüyle): geçici mutasyon klonları ve betikleri, CI benzeri sanal ortam, ölçüm betiği ve ham ölçüm sonuçları, inceleme klasörü `C:\dev\inceleme`, geçici komut çıktıları. Ham mutasyon çıktıları Ali'ye yüklendikten sonra silinir.

## Ek: (iii-b) ve (iv) mutasyon notları (STATUS.md'den taşındı, 14 Aralık 2026)
- (iii-b) kanıtı: mutasyon E1–E10, E12–E15, E7f, E4b, E7b; 17/17 öldü (E11 numarası kullanılmadı). E4 kimlik assert'ine ulaşmadan (`StorageError`), E7 karşılaştırma yapılmadan (`ValueError`) düşmüştü; bu iki assert E4b ve E7b ile kanıtlandı. Açık: servis düzeyinde parçasız kanun testi yok (`BgeM3Embedder` boş listede modeli yüklemeden `[]` döner, `test_bge_m3.py:163`); `_local_embedder()` hiçbir testte çalışmıyor.
- (iv) kanıtı: mutasyon E16–E31, E29b, E29c, E27b; 19/19 öldü. E27 assert'e ulaşmadan (`ValueError`) düşmüştü; E27b (iki değişiklik) `[1]` assert'ini kanıtladı. E29c sızıntı testinin "dimensions" assert'ini kanıtladı. E11 numarası kullanılmadı. Açık: `tests/integration/test_ingest_fixed.py:21` başka bir test modülünü içe aktarıyor (önceden var).
