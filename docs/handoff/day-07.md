# Gün 7 (sürüyor)

Durum: Gün 7 kapanmadı. Altın set 25 soru `verified` (dev 15, test 10; `c50ea57`). Sabit parçalayıcı (baseline A'nın parçalama kısmı) yazıldı; embedding, depolama, retriever ve ilk ölçüm sırada. Bu dosya `/clear` öncesi durum kaydıdır; gün kapanışında yeniden yazılır.

## Bugünkü commit'ler (`c50ea57`'den `c201fb4`'e)
| Hash | Mesaj |
| --- | --- |
| `c50ea57` | `docs: verify day 7 gold set questions` |
| `a67cc49` | `docs: record fixed chunk storage decision` |
| `ad06526` | `docs: propose embedding model decision` |
| `c1f3703` | `feat: add fixed-size chunker` |
| `c201fb4` | `docs: record fixed chunker parameters` |

Kaynak: `git log --oneline c50ea57^..c201fb4`.

## Sabit parçalayıcı
- Kod: `src/exegesis/ingestion/fixed_chunker.py` (`chunk_fixed`, `FixedChunk`); testler: `tests/unit/test_fixed_chunker.py` (45 test).
- Parametreler (geçici, Gün 10'a kadar ayarlanmaz): `size` 1000, `overlap` 200. Tanım ve bilinen sınır ve yanlılık: `docs/adr/0001-madde-bazli-parcalama.md`, "Baseline A: sabit boy parçalama" (`c201fb4`).

### Mutasyon kanıtı (klonda, repoya girmez)
M0 (mutasyonsuz): 45 passed. Her satırda beklenen test düştü, M5 hariç.

| Mutasyon | Sonuç | Düşen test |
| --- | --- | --- |
| M1: sonraki başlangıç +1 karakter kaydırıldı | 2 failed | `test_cuts_at_the_last_space_and_overlaps_by_whole_words`, `test_lists_every_article_a_chunk_overlaps_in_document_order` |
| M1b: ham başlangıç `end - overlap - 1` (ilerlemeyebilir) | 17 failed (`AssertionError`) | 6 eski test ve `test_every_chunk_starts_and_ends_after_the_previous_one`'in 11 kombinasyonu |
| M2: `a_start < end` yerine `<=` | 1 failed | `test_chunk_ending_exactly_at_article_start_excludes_that_article` |
| M3: kelime başına çekme kaldırıldı | 5 failed | `..._overlaps_by_whole_words`, `test_chunks_start_and_end_on_word_boundaries`, `..._in_document_order`, `test_article_spanning_several_chunks_appears_in_each`, `test_multi_paragraph_article_maps_by_its_joined_span` |
| M4: sert kesme kaldırıldı | 15 failed | `test_hard_cuts_a_word_longer_than_the_window_and_still_terminates`, `test_chunk_ending_exactly_at_article_start_...` ve ilerleme testinin 13 kombinasyonu |
| M5: `a_end > start` yerine `>=` | 45 passed, yaşadı | Yok (eşdeğer, aşağıda) |
| M6: sondaki boşluk koruması kaldırıldı | 1 failed | `test_ignores_trailing_whitespace_left_after_the_last_cut` |
| M7: boş metinli madde filtresi (`_join`) kaldırıldı | 1 failed | `test_empty_text_article_is_never_listed` |

- M5 eşdeğer gerekçesi: boş aralıklar `_join` filtresiyle atıldığı için madde aralıkları boş değildir. Bir parçanın başlangıcı boş olmayan bir maddenin bitiş indeksine (`"\n"` ayırıcısı veya metin sonu) ancak parça bir boşlukta başlarsa denk gelir. `_next_start` başlangıcı boşluklardan sonraya kaydırır, bu yüzden olmaz. M5 yalnızca filtre sayesinde eşdeğerdir; filtreyi M7 korur. Filtre olmasaydı `>=` boş aralıkları farklı listelerdi.
- M1b'nin ilk koşusu 30 sn zaman aşımına uğradı (paket sonsuz döngüde, düşen test adı yok). Aşağıdaki assert eklendikten sonra `AssertionError` ile düşüyor.

### Doğrulama
- `make check` (`c1f3703` kodu üzerinde, DB değişkenleri yokken): son satır `217 passed, 14 deselected in 2.73s`, exit 0. Toplam kapsama %94,97, `fixed_chunker.py` %100; "Contracts: 2 kept, 0 broken."; "62 files already formatted"; mypy "Success: no issues found in 23 source files".
- `c201fb4` (yalnızca ADR eki) için `make check` çalıştırılmadı; kod değişmedi.

## Plan dışı değişiklik
- `_windows` içine ilerleme assert'i eklendi: `assert following > start, "each window must start after the previous one"`.
- Gerekçe: M1b. Başlangıç ilerlemezse döngü sonsuza kadar döner ve hiçbir test düşmez, yalnızca zaman aşımı olur. Assert, sonsuz döngüyü `AssertionError`'a çevirir. `python -O` ile devre dışı kalır; ilerlemeyi `test_every_chunk_starts_and_ends_after_the_previous_one` ayrıca sınar. Ali onayladı (assert dahil commit, `c1f3703`). ADR-0001 ekinde de yazılı.

## Embedder portu
- Commit'ler: `6a8a06a` (`feat: add embedder port and deterministic fake`), `251e6f0` (`docs: record embedder port contract`, ADR-0002 eki). `Co-Authored-By: Claude Sonnet 5.5`.
- Kod: `Embedder` ve `EMBEDDING_DIMENSION` (1024) `src/exegesis/ingestion/ports.py`'de; `FakeEmbedder` `tests/fake_embedder.py`'de (sha256 ile kelime torbası, L2 normalize); testler `tests/unit/test_embedder.py` (12 test). bge-m3 adaptörü, bağımlılık ve model indirme yok.
- Planda olmayan test: `test_every_component_is_finite` (sözleşmedeki "bileşenler sonlu" maddesi için; plan 11 test diyordu, 12 oldu). Mentor denetiminde kapsam içi kabul edildi.
- Sözleşme toleransı: vektör normu 1'den en çok 1e-5 sapar. Bu değer ölçülmedi; float32 çıktıya pay bırakır. Gerçek sapma adaptör adımında ölçülür ve gerekirse sınır sıkılaştırılır. İlk taslaktaki "gerçek model daha sıkı sınırı karşılayamaz" ifadesi ölçülmemiş iddia olduğu için üç yerde (port docstring'i, test yorumu, ADR-0002 eki) bu anlama çevrildi.
- Kırmızı kanıt: testler yazıldıktan sonra yalnızca `ModuleNotFoundError: No module named 'fake_embedder'` (collection hatası, exit 2). Gerçek kırmızıyı mutasyon tablosu verir.
- `make check` (HEAD `251e6f0` ile aynı içerik, DB değişkenleri yokken): son satır `229 passed, 14 deselected in 3.06s`, exit 0 (önceki 217 + 12). "Contracts: 2 kept, 0 broken."; "65 files already formatted"; mypy "Success: no issues found in 23 source files"; `ingestion/ports.py` kapsama %100.
- mypy sınırı: `mypy` yalnızca `src`'yi denetler; `FakeEmbedder`'ın `Embedder`'a uyumu tip denetiminden değil testlerden gelir.

### Mutasyon kanıtı (klonda, repoya girmez)
M0 (mutasyonsuz): 12 passed. Klon HEAD `81ced64`'ten açıldı, üç dosya kopyalandı; her mutasyondan sonra dosya geri yazıldı, sonda klon yine 12 passed.

| Mutasyon | Sonuç | Düşen test |
| --- | --- | --- |
| M1: normalizasyon kaldırıldı | 1 failed | `test_every_vector_has_unit_length` |
| M2: vektör boyu 1023 | 1 failed | `test_every_vector_has_the_schema_dimension` |
| M3: çıktı sırası ters | 3 failed | `test_returns_one_vector_per_text_in_input_order`, `test_vector_does_not_depend_on_other_texts_in_the_batch`, `test_texts_sharing_words_are_closer_than_unrelated_texts` |
| M4: sha256 yerine `hash()` | 1 failed | `test_vector_is_the_same_in_a_process_with_another_hash_seed` |
| M5: boş kelime koruması kaldırıldı | 1 failed | `test_whitespace_only_text_still_gives_a_unit_vector` |
| M6: norm 1.0001 (tolerans dışı) | 2 failed | `test_every_vector_has_unit_length`, `test_whitespace_only_text_still_gives_a_unit_vector` |
| M6b: norm 1.000001 (tolerans içi) | 12 passed, yaşadı | Yok (sözleşme içinde olduğu için beklenen) |
| M7: `EMBEDDING_DIMENSION = 1023` | 1 failed | `test_dimension_matches_the_schema_column` |

M6 mentor denetiminde istendi; M6b ve M7 uygulayan tarafından eklendi. M6/M6b 1e-5 sınırının iki yanını, M7 şema testinin gerçekten bir şey denetlediğini gösterir.

### Bu oturumun scratchpad kalemleri (silme gün kapanışında)
- `exegesis-mut` (yeni mutasyon klonu, `81ced64`'ten; içinde `.venv` ve `.git` var)
- `mutate_embedder.py` (mutasyon betiği)
- `check.txt`, `check2.txt` (`make check` tam çıktıları; ikincisi ifade düzeltmesinden sonra)
- Önceki oturumlardan kalan `exegesis-mut`, `mutate.py`, `check.txt` bu oturumdan erişilemez; aşağıdaki silme listesi onları kapsar. Başka oturum klasörlerinde de `mutate.py`, `mutation-clone` gibi kalemler var; gün kapanışında tek tek bakılır.

## Scratchpad silme listesi (silme gün kapanışında)
- `exegesis-mut` (mutasyon klonu; içinde `.venv` ve `.git` var)
- `mutate.py` (mutasyon betiği)
- `check.txt` (`make check` tam çıktısı)

## Açık (Gün 7 kalanı)
- bge-m3 adaptörü (ADR-0002, Proposed; indirme öncesi dosya, kaynak ve boyut Ali'ye söylenir, onay alınır)
- `chunks_fixed` tablosu ve yazımı (ADR-0006 eki)
- `PgVectorRetriever`
- eval komutu
- ilk ölçüm (baseline A, 15 dev; kabul 56)
