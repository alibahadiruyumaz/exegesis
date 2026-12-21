# Gün 15 devri (21 Aralık 2026): test derinleştirme

**Durum: gün KAPANDI (21 Aralık 2026).** Anlat testi, LLM bütçe kararı, yayın kararı, 6 adın düzeltilmesi ve CI kanıtları tamamlandı; kabul durumları bölüm 8'de. Kanıtsız hiçbir kabul maddesine "Geçti" yazılmadı.

## 1. Biten adımlar ve commit'ler

Hepsi `main` üzerinde ve push edildi (`origin/main` `76608c2`).

| Adım | Commit | Konu |
|---|---|---|
| 0 | `119d504` | `docs: record that the day 14 commits are pushed` |
| 1 | `2a0eda5` | `fix: mask numbered, plural and turkish secret names` (O-1; `masking.py`, ADR-0007 §3, `docs/audit/week-03.md`) |
| 2 | `dad43a1` | `chore: raise the coverage floor to 90 and align its wording` |
| 3 | `caa958b` | `test: add end-to-end tests over real PostgreSQL` |
| 4 | `f96e82a` | `test: close the seven mutants that survived the first mutation run` |
| D2 | `851bbbc` | `test: check the text search positions against the passage source` |
| 5 | `c39359a` | `docs: record day 15 progress` |
| 6 | `76608c2` | `test: name the six tests after the condition they check` (bölüm 7) |

`src/` değişikliği yalnızca `2a0eda5`'te (`masking.py`, 11 ekleme, 5 silme). Sonraki commit'lerde `src/` değişmedi.

O-1 süre ölçümü (2048 karakterlik en kötü girdi, eski desen ve yeni desen): en kötü durumda en çok 1,9 kat (`pwd1_` tekrarı: 43 ms, eski 23 ms). Ham çıktı: `C:\dev\inceleme\mask-timing-day15.txt`.

## 2. Elle mutasyon testi (kabul 20)

Betik: `C:\dev\inceleme\mutate_day15.py`, SHA-256 `ad57bf503475db5bb9afc37051419d4552d67e93cd02f8765966eda8ed14bdb3` (iki koşuda aynı, değiştirilmedi).

Yöntem: her mutant bayt düzeyinde uygulanır, `finally` ile geri yüklenir ve bayt bayt doğrulanır; her mutanttan sonra `git diff --quiet -- src`. KILLED = pytest çıkış kodu 1 ve en az bir FAILED test adı; yaşayan = birim ve entegrasyon aşamalarının ikisi de çıkış 0; diğer çıkış kodları ERROR (paydaya girmeden incelenir). Taban koşu yeşil olmazsa betik durur.

| Koşu | Tarih | Taban | Öldürülen | Skor |
|---|---|---|---|---|
| 1 (testlerden önce) | 21 Aralık | birim 1044 passed, entegrasyon 134 passed | **24/31** | %77,4 |
| 2 (7 testten sonra, `f96e82a`) | 21 Aralık | birim 1054 passed, entegrasyon 134 passed | **31/31** | %100 |

ERROR 0, uygulanamayan 0. Hiçbir yaşayan eşdeğer sayılmadı: ham skor ve düzeltilmiş skor aynı. Koşu 1'de yaşayan yedi: C2, C8, C9, V8, M2, M7, M9 (hepsi gerçek test boşluğu).

Ham çıktılar (repo dışı):
- Koşu 1: `C:\dev\inceleme\mutation-day15-run1\` (`results.json`, `raw\*.txt`, `backup\`) ve `C:\dev\inceleme\mutation-day15-run1.txt`.
- Koşu 2: `C:\dev\inceleme\mutation-day15\` ve `C:\dev\inceleme\mutation-day15-run2.txt`.

Koşu sonunda `git diff --stat -- src` boş, betik "src clean at the end: True" yazdı.

| Mutant | Dosya:satır | Eski → yeni | Koşu 1 | Koşu 2 | Koşu 2'de ilk düşen test |
|---|---|---|---|---|---|
| C1 | `ingestion/chunker.py:26` | `<= limit` → `< limit` | KILLED | KILLED | `test_keeps_article_whole_when_length_equals_limit` |
| C2 | `ingestion/chunker.py:26` | `<= limit` → `<= limit + 1` | SURVIVED | KILLED | `test_splits_when_article_is_one_character_over_limit` |
| C3 | `ingestion/chunker.py:25` | `"\n".join(article.paragraphs)` → `"\n\n".join(article.paragraphs)` | KILLED | KILLED | `test_keeps_article_whole_when_shorter_than_limit` |
| C4 | `ingestion/chunker.py:33` | `"\n".join(block` → `" ".join(block` | KILLED | KILLED | `test_groups_items_and_closing_line_when_splitting` |
| C5 | `ingestion/chunker.py:34` | `key=_first` → `key=lambda pair: 0` | KILLED | KILLED | `test_splits_by_paragraph_when_article_exceeds_limit` |
| C6 | `ingestion/chunker.py:31` | `law {article.kanun_no} article` → `article` | KILLED | KILLED | `test_adds_article_key_when_paragraph_prefix_repeats` |
| C7 | `ingestion/chunker.py:40` | `chunk_article(article, limit)` → `chunk_article(article)` | KILLED | KILLED | `test_chunk_set_hash_changes_when_limit_changes` |
| C8 | `ingestion/chunker.py:51` | `chunk.fikra_no, chunk.bolum, ` → `chunk.fikra_no, ` | SURVIVED | KILLED | `test_chunk_set_hash_changes_when_only_the_section_changes` |
| C9 | `ingestion/chunker.py:53` | `(",", ":")` → `(", ", ": ")` | SURVIVED | KILLED | `test_chunk_set_hash_keeps_its_recorded_value` |
| C10 | `ingestion/chunker.py:68` | `fikra_no=fikra_no` → `fikra_no=None` | KILLED | KILLED | `test_splits_by_paragraph_when_article_exceeds_limit` |
| V1 | `generation/citations.py:19` | `in retrieved` → `not in retrieved` | KILLED | KILLED | `test_answers_a_question_with_its_citations` |
| V2 | `generation/citations.py:14` (+1) | `{article for passage in passages for article in passage.articles}` → `{(0, article[1]) for passage in passages for article in passage.articles}` | KILLED | KILLED | `test_rejects_article_number_from_another_law` |
| V3 | `generation/citations.py:18` | `dict.fromkeys(cited)` → `cited` | KILLED | KILLED | `test_counts_repeated_citation_of_one_article_once` |
| V4 | `generation/citations.py:19` | `(article.kanun_no, article.madde_no) in retrieved` → `True` | KILLED | KILLED | `test_a_refusal_names_its_reason_and_carries_the_disclaimer[unverified]` |
| V5 | `generation/citations.py:20` | `(matched if found else unmatched).append(article)` → `matched.append(article)` | KILLED | KILLED | `test_a_refusal_names_its_reason_and_carries_the_disclaimer[unverified]` |
| V6 | `generation/citations.py:21` | `ValidationResult(tuple(matched), tuple(unmatched))` → `ValidationResult(tuple(unmatched), tuple(matched))` | KILLED | KILLED | `test_answers_a_question_with_its_citations` |
| V7 | `generation/citations.py:14` | `passage.articles}` → `passage.articles[:1]}` | KILLED | KILLED | `test_matches_every_article_a_chunk_spans` |
| V8 | `generation/citations.py:18` | `dict.fromkeys(cited)` → `reversed(list(dict.fromkeys(cited)))` | SURVIVED | KILLED | `test_keeps_the_order_of_first_citation_in_both_lists` |
| M1 | `masking.py:67` | `len(text) > MAX_MASKED_LENGTH` → `len(text) >= MAX_MASKED_LENGTH` | KILLED | KILLED | `test_a_message_of_2048_characters_is_still_masked` |
| M2 | `masking.py:19` | `f"://{MASK}@"` → `MASK` | SURVIVED | KILLED | `test_masks_only_the_credentials_of_a_url` |
| M3 | `masking.py:24` | `r"(?i)((?:proxy-)?authorization` → `r"((?:proxy-)?authorization` | KILLED | KILLED | `test_masks_secrets_and_personal_data[Authorization:` |
| M4 | `masking.py:29` | `(?:set-)?cookie` → `(?:set-)cookie` | KILLED | KILLED | `test_masks_secrets_and_personal_data[Cookie:` |
| M5 | `masking.py:44` | `\|pwd\|parola` → `\|parola` | KILLED | KILLED | `test_masks_a_numbered_plural_or_turkish_secret_name[pwd1-eq]` |
| M6 | `masking.py:46` | `(?-i:` → `(?i:` | KILLED | KILLED | `test_keeps_ordinary_lines_that_only_resemble_secret_names[tokenizer=bge-m3]` |
| M7 | `masking.py:47` | `\|\d+(?:` → `\|\d(?:` | SURVIVED | KILLED | `test_masks_a_secret_name_with_a_number_of_several_digits[password12]` |
| M8 | `masking.py:43` | `\|input\|output)` → `\|input)` | KILLED | KILLED | `test_keeps_a_token_count_name_unmasked[output_tokens-eq]` |
| M9 | `masking.py:53` | `{8,}` → `{9,}` | SURVIVED | KILLED | `test_masks_a_bare_bearer_token_of_eight_characters_but_not_seven` |
| M10 | `masking.py:92` | `None if error.__suppress_context__ else error.__context__` → `error.__context__` | KILLED | KILLED | `test_exception_log_leaves_out_a_suppressed_context` |
| M11 | `masking.py:43` | `_tokens[\"']?\s*[:=])"` → `_tokens)"` | KILLED | KILLED | `test_masks_a_secret_name_that_starts_with_a_token_count_name[max_tokens_secret-eq]` |
| R1 | `generation/refusal.py:25` | `max(chunk.score for chunk in chunks) < self.min_top_score` → `False` | KILLED | KILLED | `test_a_refusal_names_its_reason_and_carries_the_disclaimer[low_retrieval]` |
| R2 | `generation/service.py:65` | `if reply.no_source:` → `if False:` | KILLED | KILLED | `test_a_refusal_names_its_reason_and_carries_the_disclaimer[no_source]` |

R1 ve R2 (`refusal.py`, `service.py`) için beklenen e2e testlerin de düştüğü ham `raw\` dosyalarında; ilk düşen test birim aşamasındakidir.

Yedi yeni test: `test_chunker.py` (C2, C8, C9; C9'daki hex değeri mevcut koddan üretildi, testte yorumlu), `test_generation_citation_validator.py` (V8), `test_api_logs.py` (M2, M7, M9).

## 3. Kapsama eşiği (kabul 21)

- `Makefile:23` `--cov-fail-under=70` → `90`; `spec.md:81` (§9) ve `AGENTS.md:60` (`make test` satırı) aynı değişiklikte güncellendi. Ölçüm: %92,54 satır, %92,46 dal (`--cov-branch` yalnızca ölçüm, Makefile'a eklenmedi). Gerekçe `spec.md` §9'da.
- Kırmızı kanıt: eşik geçici 99 iken `make test` çıkış 2, "FAIL Required test coverage of 99% not reached. Total coverage: 92.54%"; 90'a dönünce çıkış 0. Geçici değişiklik commit'e girmedi.
- **CI kanıtı (push sonrası, 21 Aralık):**
  - Yeşil, eşik 90: koşu 50753994042 (`c39359a`; `check` logu: `Required test coverage of 90% reached. Total coverage: 92.54%`, `1054 passed`) ve koşu 50842975835 (`76608c2`; `integration`, `check`, `security` success).
  - Kırmızı, eşik 99: PR #1, dal `ci/prove-coverage-gate-red`, commit `3fe8444` (yalnızca `Makefile:23` `90` → `99`, mesajda "DO NOT MERGE"), koşu 50844625140, olay `pull_request`. `check` failure; log (satır 370, 491–494): `uv run pytest -m "not integration and not model" --cov=src/exegesis --cov-fail-under=99`, `TOTAL 1823 136 93%`, `FAIL Required test coverage of 99% not reached. Total coverage: 92.54%`, `1054 passed, 147 deselected`, `make: *** [Makefile:23: test] Error 1`. `security` ve `integration` success: tek neden eşik.
  - PR #1 merge edilmeden kapatıldı (`mergedAt: null`, kapanış 16:27:57Z), uzak dal silindi, `origin/main` `76608c2`'de kaldı, `origin/main:Makefile:23` `--cov-fail-under=90`. Yerel dal SHA `3fe8444a3b72e1f7ed881b7082480fa52c97100f` kaydedilip silindi.

## 4. E2E testleri ve piramit (kabul 22)

`tests/integration/test_e2e_ask.py`: 5 test, `integration` + `e2e` işaretli (`e2e` işareti `pyproject.toml`'a aynı commit'te kayıtlı). Gerçek uygulama, gerçek PostgreSQL (`exegesis_test`), gerçek ingest, `PgVectorSearch`, `VectorRetriever`, `PostgresPassageSource`, `CitationValidator`; yalnızca LLM (`FakeLLMProvider`) ve gömücü (`FakeEmbedder`) sahte.

Güncel sayım (`pytest --collect-only`, HEAD `851bbbc`, toplam 1201):

| Katman | Seçim | Sayı |
|---|---|---|
| birim | `not integration and not model` | **1054** |
| entegrasyon (e2e hariç) | `integration and not e2e` | **130** |
| e2e | `e2e` | **5** |
| model | `model` | 12 |

Sıra birim > entegrasyon > e2e sağlanıyor. Not: `make test-integration` 135 test koşar (130 + 5).

Kırmızı kanıtlar (e2e, her birinde bozma geri alındı, `git diff -- src` boş):
- `PostgresPassageSource` kesilmiş metin döndürünce `test_answers_with_the_snippet_read_from_the_database` düştü.
- `CitationValidator` her atfı geçerli sayınca unverified senaryosu düştü (500, `_citation` içinde `StopIteration`).

Son koşular: `uv run --env-file .env make test-integration` çıkış 0, `135 passed, 1066 deselected`; `make check` çıkış 0, `1054 passed, 147 deselected`. CI `integration` işinde e2e koştu (koşu 50753994042, `c39359a`): `collected 1201 items / 1066 deselected / 135 selected`, `tests/integration/test_e2e_ask.py .....`, `135 passed, 1066 deselected in 7.79s`.

## 5. D2 (`PassageSource` metin aramasına karşı test)

Test: `test_passage_matches_the_chunk_the_text_search_returned` (`tests/integration/test_postgres_passage_source.py`). İki kanunda üçer parça (toplam altı), parça başına tek ayırt edici sözcük; madde numaraları `9`, `10`, `11` (metin olarak `10, 11, 9` sıralanır). Metin aramasının bulduğu parça, `PostgresPassageSource` ile okununca aynı madde ve metni vermeli.

Kırmızı kanıt:
- **İlk deneme geçersizdi.** `sed` aynı `row_number() OVER (PARTITION BY kanun_no ORDER BY id)` ifadesini üç yerde birden değiştirdi (satır 393, 410, 495: iki arama ve parça kaynağı). Arama ve okuma tutarlı kaldığı için yeni test düşmedi (yalnızca mevcut `test_returns_one_passage_per_chunk_in_the_given_order`: `1 failed, 7 passed`). Kanıt sayılmadı.
- **İkinci deneme geçerli.** Yalnızca satır 495 (parça kaynağının SQL'i) `ORDER BY id` → `ORDER BY madde_no`: `3 failed, 5 passed` (`test_returns_one_passage_per_chunk_in_the_given_order`, `test_passage_matches_the_chunk_the_vector_search_returned`, `test_passage_matches_the_chunk_the_text_search_returned`). Geri alındı, `git diff --stat -- src` boş, `8 passed`.

Diff: `C:\dev\inceleme\day15-d2.diff`.

## 6. Kabul 17: Mock taraması

`grep -rnE "Mock|MagicMock|patch|assert_called|monkeypatch" tests src --include=*.py`: 160 satır, **hepsi `monkeypatch`**. `monkeypatch` çıkarılınca `Mock|MagicMock|patch|assert_called` taraması boş; `unittest.mock`, `mocker`, `pytest_mock` taraması boş; `src/` altında eşleşme yok.

`monkeypatch` çağrıları sınıflandırması (41 çağrı):
- `setenv` 22, `delenv` 5: ortam girdisi (`EXEGESIS_DATABASE_URL` test veritabanı, `GIT_CEILING_DIRECTORIES`, `PATH`, model kapısı değişkenleri, sahte anahtar değerleri).
- `chdir` 2: çalışma dizini.
- `setitem(sys.modules, ...)` 7: dış kütüphane sınırı (`huggingface_hub`, `sentence_transformers`), kendi kodumuz değil.
- `setattr` 5: `cli.connect` → gerçek `connect`'i çağıran ve bağlantının `transaction_read_only` durumunu kaydeden sarmalayıcı (iddia veritabanı durumuna, `test_eval.py:235`); `cli._local_embedder` → sahte gömücü veren fabrika (`test_ingest_embed_articles.py:222`); `cli._now` → sabit saat (`test_cli_eval.py:206, 301`); `exegesis.api.app.UI_DIRECTORY` → var olmayan dizin (`test_api_ui.py:97`).

Çağrı doğrulaması (`assert_called` ve benzeri) yok. Durum: kanıt toplandı.

## 7. Kabul 25: test adları

712 test fonksiyonu adı (665 benzersiz), toplam 1201 test vakası; liste `C:\dev\inceleme\day15-test-names.txt`. Ölçüt: ad koşulu ve beklenen davranışı söylüyor mu.

Yöntem (712'sinin tamamı tek tek okunmadı): kelime sayısı ve ilk kelime dağılımı (hepsi); ≤5 kelime ve koşul kelimesi olmayan 38 ad (hepsi okundu); ≤4 kelimeli 30 ad (hepsi okundu); öznesi isim olan 117 ad (hepsi okundu); kalanın sabit tohumlu (15) 40'lık örneği. **Yaklaşık 215 ad elle okundu; yaklaşık 500 ad yalnızca kelime sayısı dağılımıyla tarandı.**

Ölçüte uymayan **6 ad**:
- `test_returns_at_most_k` (4 dosyada): `tests/integration/test_postgres_search.py:168`, `tests/integration/test_postgres_text_search.py:87`, `tests/unit/test_fake_chunk_search.py:34`, `tests/unit/test_fake_text_search.py:41`. Koşul yok ("k'dan çok eşleşme olduğunda").
- `test_install_is_idempotent` (`tests/unit/test_uncaught.py:290`): koşul yok.
- `test_the_stylesheet_loads_nothing` (`tests/unit/test_ui_static.py:96`): "nothing" belirsiz.

(`tests/integration/conftest.py:39` `test_database_url` tarama yanlış pozitifi: fixture, test değil.) Not: `test_nothing_indexed_gives_nothing` beş dosyada aynı adla; ad yeterli ama sınıfları ayırt etmiyor. **Altı ad `76608c2`'de düzeltildi** (davranış ve assert aynı; `pytest --collect-only` öncesi/sonrası farkı yalnız altı ad, 1201 sabit; `make check` 1054 passed, `make test-integration` 135 passed):

| Dosya:satır | Eski | Yeni |
|---|---|---|
| `tests/integration/test_postgres_search.py:168` | `test_returns_at_most_k` | `test_returns_only_the_k_nearest_chunks_when_more_are_stored` |
| `tests/unit/test_fake_chunk_search.py:34` | `test_returns_at_most_k` | `test_returns_only_the_k_nearest_chunks_when_more_are_stored` |
| `tests/integration/test_postgres_text_search.py:87` | `test_returns_at_most_k` | `test_returns_only_k_matches_when_more_chunks_match` |
| `tests/unit/test_fake_text_search.py:41` | `test_returns_at_most_k` | `test_returns_only_k_matches_when_more_chunks_match` |
| `tests/unit/test_uncaught.py:290` | `test_install_is_idempotent` | `test_installing_twice_keeps_the_first_hook` |
| `tests/unit/test_ui_static.py:96` | `test_the_stylesheet_loads_nothing` | `test_the_stylesheet_has_no_import_and_no_url_reference` |

Durum: Kısmi (yaklaşık 500 ad okunmadı).

## 8. Kabul maddeleri (Gün 15)

| Kabul | Toplanan kanıt | Durum |
|---|---|---|
| 17 | §6 | **Geçti** |
| 20 | §2 (24/31 → 31/31, betik SHA-256) | **Geçti** (skor yalnız seçilen 31 mutantı kapsar) |
| 21 | §3 (yerel kırmızı/yeşil; CI yeşil 50753994042 ve 50842975835, kırmızı 50844625140, `3fe8444`, PR #1, merge edilmedi) | **Geçti** |
| 22 | §4 (1054 > 130 > 5; e2e CI'da koştu, 50753994042) | **Geçti** |
| 25 | §7 (6 ad düzeltildi, `76608c2`) | Kısmi: ~500 ad okunmadı |

## 9. Anlat testi ve kararlar (21 Aralık, Ali)

- Anlat testi "Kapsama ile mutation skoru farkı": **geçti, iki takip sorusuyla.** İlk cevapta sınırı aşan maddenin reddedileceği sanıldı, düzeltildi. Eksik kalan: mutation skoru yalnız seçilen 31 mutantı kapsar.
- LLM kararı: en fazla 5 USD tek seferlik; üretici Claude Haiku 5.5, değerlendirici Gemini Flash ücretsiz katman; anahtarlar Gün 16 sabahı.
- Yayın kararı: canlı deploy yok, `spec.md`'deki plan B (demo videosu + `docker compose up`).

## 10. Kalan ve devirler

- `spec.md` kapsamı ve kabul 12, 36, 40, yayın kararına göre Gün 18 öncesi ayrı commit'te güncellenecek; **bugün yapılmadı**.
- Gün 16 sabahı: anahtarlar, gerçek LLM adaptörü (Gemini anahtarının adı `AGENTS.md`'ye yazılır).
- Kabul 25: ~500 test adı okunmadı.
- `docs/status-ek.md` "bağımsız inceleme küçük 3" (eşik gerekçesi) kapatıldı; yeni karar satırı eklendi.
