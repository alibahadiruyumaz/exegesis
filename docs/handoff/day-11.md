# Gün 11: üretim modülü (sahte sağlayıcıyla)

Durum: kapandı (16 Aralık 2026). Bu not ilk iş grubunun, Blok A, B ve C'nin kanıtlarını ve kritik akış inceleme notunu taşır.

## Mutasyon kanıtları
Kaynak: bu oturumun araç çıktıları, aynen kopyalandı. Kayıtlı sınır: kopyalanan çıktılardaki oturumun geçici klasörünün mutlak yolu `<scratchpad>` ile değiştirildi, başka değişiklik yok. Kayıtlı sınır: adım 4 ve adım 6 mutasyon koşuları `Select-Object -Last N` ile süzülerek alındı, süzülen öncesindeki satırlar saklanmadı. Betik repo dışına, `C:\dev\inceleme\mutate_gold_set.py` olarak kopyalandı (SHA-256 `A22A3269C0E1101C6F16AA85CAADC9A9D8020624B780B553AA0657E71824D4A2`, `Get-FileHash` ile doğrulandı). Koşular betiğin oturumun geçici klasöründeki aynı kopyasıyla yapıldı; mutasyon kopyaları (`baseline_copy.jsonl`, `trailing_space.jsonl`, `crlf.jsonl`) orada kaldı, saklanmadı.

### Adım 3: altın set hash ve satır sonu kilidi (`3216872`)
Betik `mutate_gold_set.py`: repo dosyasını yalnızca okur; scratchpad'de üç kopya yazar (`baseline_copy`, `trailing_space` = sonuna bir boşluk, `crlf` = `\n` yerine `\r\n`) ve testteki iki yardımcıyı (`assert_lf_line_endings`, `assert_frozen_sha256`) bu kopyalarda çağırır.

Komut (ikinci koşu; `<scratchpad>` oturumun geçici klasörüdür, betik sonradan `C:\dev\inceleme\` altına aynı içerikle kopyalandı):
```
uv run python -I <scratchpad>\mutate_gold_set.py C:\dev\exegesis\eval\gold_set.jsonl <scratchpad> C:\dev\exegesis\tests\unit
```

Betiğin SHA-256'sı (ikinci koşuda kullanılan sürüm): `A22A3269C0E1101C6F16AA85CAADC9A9D8020624B780B553AA0657E71824D4A2`.

**İlk koşu: betik hatası, sayılmaz.** Betiğin ilk sürümü (SHA-256 `299256DFD593895F64F71A21D15A10B6D37CA87A68CEE82B94B3B78AB9EC5FEB`) hash yardımcısının boş mesajlı `AssertionError`'ında `IndexError` verdi (`str(error).splitlines()[0]` boş listeye bakıyordu). Düzeltme betikte yapıldı, testte değil. İlk sürüm düzeltmeyle üzerine yazıldı, saklanmadı. İlk koşunun ham çıktısı:
```
299256DFD593895F64F71A21D15A10B6D37CA87A68CEE82B94B3B78AB9EC5FEB
baseline_copy: assert_lf_line_endings: PASS
baseline_copy: assert_frozen_sha256: PASS
trailing_space: assert_lf_line_endings: PASS
Traceback (most recent call last):
  File "<scratchpad>\mutate_gold_set.py", line 26, in <module>
    helper(path)
  File "C:\dev\exegesis\tests\unit\test_gold_set.py", line 236, in assert_frozen_sha256
    assert file_sha256(path) == FROZEN_SHA256
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
AssertionError

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "<scratchpad>\mutate_gold_set.py", line 29, in <module>
    print(f"{name}: {helper.__name__}: FAIL ({str(error).splitlines()[0][:90]})")
                                              ~~~~~~~~~~~~~~~~~~~~~~~^^^
IndexError: list index out of range
--- repo file after mutations:
2C9225594EA2A3171B089C14CB5970706F879436862A3E763ABF98C3C219F0E3
--- pytest green on real file:
........................................                                 [100%]
40 passed in 0.54s
```

**İkinci koşu: sayılan kanıt.**
```
script sha256:
A22A3269C0E1101C6F16AA85CAADC9A9D8020624B780B553AA0657E71824D4A2
--- command: uv run python -I <scratchpad>\mutate_gold_set.py C:\dev\exegesis\eval\gold_set.jsonl <scratchpad> C:\dev\exegesis\tests\unit
baseline_copy: assert_lf_line_endings: PASS
baseline_copy: assert_frozen_sha256: PASS
trailing_space: assert_lf_line_endings: PASS
trailing_space: assert_frozen_sha256: FAIL (AssertionError)
crlf: assert_lf_line_endings: FAIL (<scratchpad>\crlf.jsonl)
crlf: assert_frozen_sha256: FAIL (AssertionError)
--- Get-FileHash repo file:
2C9225594EA2A3171B089C14CB5970706F879436862A3E763ABF98C3C219F0E3
--- pytest on the real file:
..                                                                       [100%]
2 passed, 38 deselected in 0.05s
```
Repo dosyası mutasyon boyunca değişmedi (`Get-FileHash` `2C92…F0E3`). `git ls-files --eol eval/gold_set.jsonl` (`fb6f7a1` sonrası): `i/lf    w/lf    attr/text eol=lf`; `git check-attr eol text -- eval/gold_set.jsonl`: `eol: lf` ve `text: set`.

### Adım 4: kimlik testi (`055195e`)
Mutasyon: `src/exegesis/evaluation/retrieval_eval.py` içinde `QuestionResult(item.id,` yerine `QuestionResult(measured[0].id,`. Değişiklik bayt düzeyinde geri yazıldı.
```
=== green with the edit
............                                                             [100%]
12 passed in 0.07s
=== mutant: item.id -> measured[0].id
warning: in the working copy of 'src/exegesis/evaluation/retrieval_eval.py', LF will be replaced by CRLF the next time Git touches it
 src/exegesis/evaluation/retrieval_eval.py | 2 +-
 1 file changed, 1 insertion(+), 1 deletion(-)
E           questions: (QuestionResult(id='q001', recall_at_5=1.0, reciprocal_rank_at_5=1.0, retrieved=(((4857, '17'),),)), QuestionResult(id='q001', recall_at_5=0.5, reciprocal_rank_at_5=0.5, retrieved=(((6698, '5'),), ((4857, '18'),)))) != (QuestionResult(id='q001', recall_at_5=1.0, reciprocal_rank_at_5=1.0, retrieved=(((4857, '17'),),)), QuestionResult(id='q002', recall_at_5=0.5, reciprocal_rank_at_5=0.5, retrieved=(((6698, '5'),), ((4857, '18'),))))...
E         
E         ...Full output truncated, use '-vv' to show

tests\unit\test_retrieval_eval.py:72: AssertionError
=========================== short test summary info ===========================
FAILED tests/unit/test_retrieval_eval.py::test_averages_the_metrics_over_questions
1 failed, 11 passed in 0.22s
=== reverted
 M tests/unit/test_retrieval_eval.py
............                                                             [100%]
12 passed in 0.06s
```
Geri alma sonrası `git diff --stat -- src` boş döndü (çıktıda satır yok).

### Adım 5: yorum (`fb9506d`)
Yalnızca yorum satırı; mutasyon yok. Doğrulama: ham diff ve `make check` (`479 passed, 134 deselected`, çıkış 0).

### Adım 6: hybrid ön kontrolü (`901456e`)
Önce test yazıldı, ön kontrol yokken koşuldu (kırmızı), sonra ön kontrol eklendi.
```
        embedder: Embedder,
    ) -> RetrievalReport:
        retriever: Retriever = VectorRetriever(search, embedder)
        if config == CONFIG_HYBRID:
            if text_search is None:
>               raise ValueError("the hybrid config needs a text search")
E               ValueError: the hybrid config needs a text search

src\exegesis\cli.py:229: ValueError
=========================== short test summary info ===========================
FAILED tests/unit/test_cli_eval.py::test_hybrid_config_without_text_search_exits_2
1 failed, 25 deselected in 0.73s
```
Ön kontrolle ve mutasyonla (mutasyon: `elif args.config == CONFIG_HYBRID and text_search is None:` bloğunun üç satırı kaldırıldı, bayt düzeyinde geri yazıldı):
```
=== green with the precheck
..........................                                               [100%]
26 passed in 1.90s
=== mutant: elif block removed
E               ValueError: the hybrid config needs a text search

src\exegesis\cli.py:229: ValueError
=========================== short test summary info ===========================
FAILED tests/unit/test_cli_eval.py::test_hybrid_config_without_text_search_exits_2
1 failed, 25 passed in 2.07s
=== reverted
..........................                                               [100%]
26 passed in 1.66s
```
Gerçek CLI yolu (`search is None`): `elif`, `if search is None:` dalının kardeşidir, bu yüzden çalışmaz; `_evaluate` `PostgresTextSearch(conn)`'i kendisi kurar (`cli.py:189`). Bu, kodun okunmasından çıkarıldı; gerçek veritabanıyla ayrıca koşulmadı.

## `make check` (her adım, borusuz)
| adım | commit | son pytest satırı | çıkış |
| --- | --- | --- | --- |
| 1 | `dd46ca8` | `477 passed, 134 deselected in 10.47s` | 0 (aynı çağrıda `exit=0`) |
| 2 | `fb6f7a1` | `477 passed, 134 deselected in 8.05s` | `Select-Object` borusundan sonra okundu; yalnızca pytest satırı kanıttır |
| 3 | `3216872` | `479 passed, 134 deselected in 7.95s` | `479 passed` borusuz koşudan; `exit=0` ayrı bir `make check *> $null; "exit=$LASTEXITCODE"` koşusundan (iki ayrı koşu, aynı test sayısı) |
| 4 | `055195e` | `479 passed, 134 deselected in 7.80s` | 0 |
| 5 | `fb9506d` | `479 passed, 134 deselected in 7.99s` | 0 |
| 6 | `901456e` | `480 passed, 134 deselected in 7.85s` | 0 |
| 7 | `4486df6` | `480 passed, 134 deselected in 7.68s` | 0 (yalnızca `STATUS.md` değişti) |
| 8 | `6b24520` | `487 passed, 134 deselected in 7.97s` | 0 (aynı çağrıda `exit=0`); ilk koşu `ruff format --check` ile kırmızıydı (exit 2), biçim düzeltilip yeniden koşuldu (ayrıntı "Blok A") |
| 9 | `7f15272` | `487 passed, 134 deselected in 7.98s` | 0 (aynı çağrıda `exit=0`) |
| 10 | `7a59317` | `507 passed, 134 deselected in 8.07s` | 0 (aynı çağrıda `exit=0`) |

Kayıtlı sınır: araç her çağrıda yeni PowerShell süreci açtığı için `$LASTEXITCODE` çağrılar arasında taşınmaz; çıkış kodu yalnızca aynı çağrıda `make check; "exit=$LASTEXITCODE"` ile okunabilir. Adım 3'te ayrı çağrıdaki `$LASTEXITCODE` boş döndü, kanıt sayılmadı.

## Blok A: üretim modülünün temeli (commit 1-3, 15 Aralık 2026)
Kaynak: bu oturumun araç çıktıları, aynen kopyalandı. Çıktılarda oturumun geçici klasörünün yolu geçmedi, maskeleme gerekmedi. Kayıtlı sınır: aşağıdaki mutasyon koşuları `Select-Object -Last N` veya `Select-String 'FAILED|passed|failed'` ile süzülerek alındı; süzülen öncesindeki satırlar saklanmadı. Mutasyonlar bayt düzeyinde uygulandı, her koşudan sonra dosya yedekten geri yazıldı ve `Get-FileHash` ile özgün hash'e eşitliği doğrulandı (`hash equal: True`).

### Commit 1: portlar ve sahte sağlayıcılar (`6b24520`)
`models.py` yalnızca `Passage` içerir; `Answer`, `Citation`, `Outcome` ve `disclaimer.py` onları kullanan commit'e (6) bırakıldı (planın "commit 1" satırından bilinçli sapma: kullanılmayan kod commit'e girmesin).

Mutasyon: `tests/fake_llm_provider.py` içinde `raise LLMError("the fake provider has no reply left")` yerine `return ""`.
```
=== green
.......                                                                  [100%]
7 passed in 0.05s
=== mutant: raise -> return empty string
             ^^^^^^^^^^^^^^^^^^^^^^^
E       Failed: DID NOT RAISE LLMError

tests\unit\test_fake_llm_provider.py:27: Failed
=========================== short test summary info ===========================
FAILED tests/unit/test_fake_llm_provider.py::test_raises_llm_error_when_no_reply_is_left
FAILED tests/unit/test_fake_llm_provider.py::test_raises_llm_error_when_it_was_given_no_replies
2 failed, 1 passed in 0.20s
=== reverted, hash equal: True
...                                                                      [100%]
3 passed in 0.03s
```
İlk `make check` koşusu kırmızıydı (exit 2). Hata `tests\unit\test_fake_passage_source.py` satır sarmasında `ruff format --check`; kök neden yeni dosyanın biçimlendirilmemiş olmasıydı, dosya biçimlendirildi, bastırma yok. Ham çıktı:
```
uv run ruff format --check .
unformatted: File would be reformatted
  --> tests\unit\test_fake_passage_source.py:21:47
   |
20 | def test_returns_one_passage_per_chunk_in_the_given_order() -> None:
   -     source: PassageSource = FakePassageSource(
   -         {(4857, 0): "first text", (6698, 3): "second text"}
   -     )
21 +     source: PassageSource = FakePassageSource({(4857, 0): "first text", (6698, 3): "second text"})
   |

1 file would be reformatted, 130 files already formatted
make : make: *** [Makefile:12: format-check] Error 1
exit=2
```
İkinci koşu:
```
TOTAL                                        1214    119    90%
Required test coverage of 70% reached. Total coverage: 90.20%
===================== 487 passed, 134 deselected in 7.97s =====================
exit=0
```

### Commit 2: çekirdekte LLM SDK yasağı (`7f15272`)
`pyproject.toml` `forbidden_modules` listesine `anthropic` ve `openai` eklendi. Mutasyonlar `src/exegesis/generation/ports.py` içinde `from collections.abc import Sequence` satırından sonra bir satır ekledi.
```
=== green with the edit

Analyzed 56 files, 134 dependencies.
------------------------------------

Layers point inward KEPT
Core does not import frameworks or drivers KEPT

Contracts: 2 kept, 0 broken.
=== mutant: import anthropic


----------------
Broken contracts
----------------

Core does not import frameworks or drivers
------------------------------------------

exegesis.generation is not allowed to import anthropic:

-   exegesis.generation.ports -> anthropic (l.8)


reverted, hash equal: True
=== mutant: evaluation import


----------------
Broken contracts
----------------

Layers point inward
-------------------

exegesis.generation is not allowed to import exegesis.evaluation:

- exegesis.generation.ports -> exegesis.evaluation.gold_set (l.8)


reverted, hash equal: True
=== green after revert

Analyzed 56 files, 134 dependencies.
------------------------------------

Layers point inward KEPT
Core does not import frameworks or drivers KEPT

Contracts: 2 kept, 0 broken.
```
`make check`: `1214 119 90%`, `487 passed, 134 deselected in 7.98s`, `exit=0`.

### Commit 3: katı atıf doğrulayıcı (`7a59317`)
Test önce yazıldı ve kırmızıydı (kod yokken):
```
tests\unit\test_generation_citation_validator.py:5: in <module>
    from exegesis.generation.citations import CitationValidator
E   ModuleNotFoundError: No module named 'exegesis.generation.citations'
=========================== short test summary info ===========================
ERROR tests/unit/test_generation_citation_validator.py
!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
1 error in 0.26s
```
Kodla: `20 passed in 0.05s`. Mutasyonlar:
```
=== mutant M1 drop kanun_no from the match
FAILED tests/unit/test_generation_citation_validator.py::test_rejects_article_number_from_another_law
1 failed, 19 passed in 0.05s
reverted, hash equal: True
=== mutant M2 read only the first article of a passage
FAILED tests/unit/test_generation_citation_validator.py::test_matches_every_article_a_chunk_spans
1 failed, 19 passed in 0.06s
reverted, hash equal: True
=== mutant M3 empty citation counts as ok
FAILED tests/unit/test_generation_citation_validator.py::test_rejects_answer_with_no_citation
1 failed, 19 passed in 0.05s
reverted, hash equal: True
=== mutant M4 one miss among matches is tolerated
FAILED tests/unit/test_generation_citation_validator.py::test_reports_only_the_unmatched_articles_when_some_match
1 failed, 19 passed in 0.05s
reverted, hash equal: True
=== mutant M5 no dedupe of repeated citations
FAILED tests/unit/test_generation_citation_validator.py::test_counts_repeated_citation_of_one_article_once
FAILED tests/unit/test_generation_citation_validator.py::test_reports_a_repeated_unmatched_citation_once
2 failed, 18 passed in 0.05s
reverted, hash equal: True
=== mutant M6 letter case ignored
FAILED tests/unit/test_generation_citation_validator.py::test_does_not_match_a_form_that_is_not_canonical[ge\xe7ici 1]
FAILED tests/unit/test_generation_citation_validator.py::test_does_not_match_a_form_that_is_not_canonical[5/a]
2 failed, 18 passed in 0.05s
reverted, hash equal: True
=== mutant M7 Ek/Gecici prefix dropped
FAILED tests/unit/test_generation_citation_validator.py::test_ek_article_does_not_match_plain_article_of_same_number
FAILED tests/unit/test_generation_citation_validator.py::test_gecici_article_does_not_match_plain_article_of_same_number
FAILED tests/unit/test_generation_citation_validator.py::test_does_not_match_a_form_that_is_not_canonical[ge\xe7ici 1]
FAILED tests/unit/test_generation_citation_validator.py::test_does_not_match_a_form_that_is_not_canonical[Ge\xe7ici madde 1]
FAILED tests/unit/test_generation_citation_validator.py::test_does_not_match_a_form_that_is_not_canonical[ 5]
5 failed, 15 passed in 0.06s
reverted, hash equal: True
=== mutant M8 match on law number only
FAILED tests/unit/test_generation_citation_validator.py::test_ek_article_does_not_match_plain_article_of_same_number
FAILED tests/unit/test_generation_citation_validator.py::test_gecici_article_does_not_match_plain_article_of_same_number
FAILED tests/unit/test_generation_citation_validator.py::test_lettered_article_does_not_match_its_plain_number
FAILED tests/unit/test_generation_citation_validator.py::test_does_not_match_a_form_that_is_not_canonical[ge\xe7ici 1]
FAILED tests/unit/test_generation_citation_validator.py::test_does_not_match_a_form_that_is_not_canonical[Ge\xe7ici madde 1]
FAILED tests/unit/test_generation_citation_validator.py::test_does_not_match_a_form_that_is_not_canonical[05]
FAILED tests/unit/test_generation_citation_validator.py::test_does_not_match_a_form_that_is_not_canonical[5/a]
FAILED tests/unit/test_generation_citation_validator.py::test_does_not_match_a_form_that_is_not_canonical[ 5]
FAILED tests/unit/test_generation_citation_validator.py::test_does_not_match_a_form_that_is_not_canonical[26+27]
FAILED tests/unit/test_generation_citation_validator.py::test_rejects_article_that_was_not_retrieved
FAILED tests/unit/test_generation_citation_validator.py::test_reports_only_the_unmatched_articles_when_some_match
FAILED tests/unit/test_generation_citation_validator.py::test_reports_a_repeated_unmatched_citation_once
12 failed, 8 passed in 0.06s
reverted, hash equal: True
=== green after all reverts
20 passed in 0.05s
```
Mutasyon tanımları (kod değişikliği): M1 `found = (article.kanun_no, article.madde_no) in retrieved` yerine `found = article.madde_no in {number for _, number in retrieved}`; M2 `for article in passage.articles}` yerine `for article in passage.articles[:1]}`; M3 `ok` özelliği `return not self.unmatched`; M4 `ok` özelliği `return bool(self.matched)`; M5 `for article in dict.fromkeys(cited):` yerine `for article in cited:`; M6 eşleşme `madde_no.casefold()` ile; M7 eşleşme `madde_no.split()[-1]` ile; M8 `found = article.kanun_no in {k for k, _ in retrieved}`.
`make check`: `1236 119 90%`, `507 passed, 134 deselected in 8.07s`, `exit=0`.

### Kayıtlı sınırlar (Blok A)
1. Commit 2'de "yasak satırları olmasaydı mutasyon yeşil kalırdı" kontrol koşusu yapılmadı: mutasyonlar yalnızca yasak satırları varken koşuldu.
2. `forbidden_modules` listesi yalnızca `anthropic` ve `openai` adlarını kapsar; başka bir SDK (örneğin `google.generativeai`) import edilirse bu kural yakalamaz. Adaptör eklenirken liste güncellenir (ADR-0003 açık sorusu).
3. M8 geniş mutasyondur (12 test kırıldı); tek bir testi hedeflemez, kanıt değeri M1-M7'den düşüktür.
4. Planda olmayan bir test eklendi: `test_reports_only_the_unmatched_articles_when_some_match` (M4'ü yakalayan tek test; `ok`'un "hiçbir kaçak yok" kuralını sabitler).
5. Doğrulayıcı yalnızca madde etiketini ve getirilmiş olmayı denetler; atıfın parça içeriğiyle uyumu denetlenmez.

## Blok B: ret mantığı ve istek/cevap (commit 4-6, 15 Aralık 2026)
Kaynak: bu oturumun araç çıktıları, aynen kopyalandı. Çıktılarda oturumun geçici klasörünün yolu geçmedi, maskeleme gerekmedi.

### Commit 4: ret politikası (`7cda0a8`)
`src/exegesis/generation/refusal.py`: `RefusalPolicy(min_top_score: float)` (frozen, slots, varsayılan yok), `should_refuse(chunks)`: boşsa `True`, `max(skor) < min_top_score` ise `True`. Skorun yönü (yüksek = iyi): `ports.py:35`, `postgres.py:370` ve `:390` (`1 - (embedding <=> ...)`), `postgres.py:407` (`ts_rank_cd`), `fusion.py:32` (RRF toplamı); ham mesafe döndüren yol yok.

Test önce yazıldı ve kırmızıydı (kod yokken):
```
tests\unit\test_generation_refusal.py:3: in <module>
    from exegesis.generation.refusal import RefusalPolicy
E   ModuleNotFoundError: No module named 'exegesis.generation.refusal'
=========================== short test summary info ===========================
ERROR tests/unit/test_generation_refusal.py
!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
1 error in 0.24s
```
Kodla (yeşil):
```
....                                                                     [100%]
4 passed in 0.03s
```

Mutasyonlar bayt düzeyinde uygulandı (Latin-1 bayt değişimi), her koşudan sonra dosya yedekten ham baytlarla geri yazıldı. Orijinal `refusal.py` SHA-256: `3A7FED21CC9B4C926757BB40B660433524414F036FC9D417146A9BDE10002CAA`. Tablo commit sonrası yeniden koşudan (ham FAILED ve özet satırları):

| Mutasyon | Mutant SHA-256 | FAILED satırları | Özet |
| --- | --- | --- | --- |
| M1 `<` → `<=` | `AE6A66D65A3061900EA470CAB9E7028F0CBBF7D9B94D3A57F78FFABD6FE9605A` | `FAILED tests/unit/test_generation_refusal.py::test_does_not_refuse_when_top_score_equals_threshold` | `1 failed, 3 passed in 0.19s` |
| M2 `<` → `>` | `5019667922BCBBDC995DB88A2D2A8295AF85F86FC86D8EC165DC0B1D6C2EE370` | `FAILED tests/unit/test_generation_refusal.py::test_refuses_when_top_score_is_below_threshold`<br>`FAILED tests/unit/test_generation_refusal.py::test_uses_best_score_not_first_chunk` | `2 failed, 2 passed in 0.19s` |
| M3 `max(chunk.score for chunk in chunks)` → `chunks[0].score` | `F253DF11982621203328062E8DF45E6F4430A02E4B4308A5093DA06A6ADB4921` | `FAILED tests/unit/test_generation_refusal.py::test_uses_best_score_not_first_chunk` | `1 failed, 3 passed in 0.19s` |
| M4 `if not chunks: return True` kaldırıldı | `391ADCD90E375EB8DC308C7F8457FCB63751DAF29CE551D8B2DA7526B7C0B9DC` | `FAILED tests/unit/test_generation_refusal.py::test_refuses_when_nothing_was_retrieved` | `1 failed, 3 passed in 0.19s` |

M4'ün hata türü commit öncesi ilk koşudan (yeniden koşuda `E` satırları süzgeçle atıldı):
```
E       ValueError: max() iterable argument is empty
FAILED tests/unit/test_generation_refusal.py::test_refuses_when_nothing_was_retrieved
1 failed, 3 passed in 0.19s
```
Geri alma: dört mutasyondan sonra da geri yazılan dosyanın SHA-256'sı `3A7FED21CC9B4C926757BB40B660433524414F036FC9D417146A9BDE10002CAA` (`equal: True`, dördünde de). Geri alma sonrası yeşil: `4 passed in 0.03s`. Commit sonrası `git status --short`: yalnızca `?? docs/handoff/day-11.md`.

`make check` (commit öncesi, aynı çağrıda çıkış kodu):
```
TOTAL                                        1246    119    90%
Required test coverage of 70% reached. Total coverage: 90.45%
===================== 511 passed, 134 deselected in 8.37s =====================
exit=0
```
`lint-imports --no-cache`:
```
Analyzed 58 files, 139 dependencies.
------------------------------------

Layers point inward KEPT
Core does not import frameworks or drivers KEPT

Contracts: 2 kept, 0 broken.
exit=0
```

### Kayıtlı sınırlar (Blok B, commit 4)
1. Mutasyon yeniden koşusunda (commit sonrası) yalnızca `FAILED` ve özet satırları süzülerek alındı; `E` satırları ve geri kalan çıktı saklanmadı. M4'ün `ValueError` satırı bu yüzden ilk koşudan alındı.
2. Eşik retriever'a bağlıdır ve ölçülmedi: kosinüs benzerliği, `ts_rank_cd` ve RRF toplamı farklı ölçeklerdedir; `RefusalPolicy` zorunlu parametre alır, varsayılan yok. Eşik seçimi ve ölçüm yöntemi FR-6 ve ADR-0003 açık sorusudur (commit 7a).

### Commit 5: istek ve cevap ayrıştırma (`0459bf4`)
`feat: build the model request and parse its reply`. Dosyalar: `src/exegesis/generation/prompt.py` (`SYSTEM_INSTRUCTION`, `ALLOWED_LABELS_HEADING`, `build_request`), `src/exegesis/generation/parse.py` (`ReplyParseError`, `ParsedReply`, `parse_model_reply`), `tests/unit/test_generation_prompt.py`, `tests/unit/test_generation_parse.py`. Yeni bağımlılık yok.

**Kırmızı** (üretim kodu yokken; `Test-Path` iki modül için `False`; o anki test dosyalarıyla, 17 test):
```
E   ModuleNotFoundError: No module named 'exegesis.generation.prompt'
E   ModuleNotFoundError: No module named 'exegesis.generation.parse'
============================== 2 errors in 0.28s ==============================
exit=2
```

**Yeşil** (kod yazıldıktan sonra, 17 test; sonra `test_rejects_a_citation_that_is_not_well_formed` (3 parametre) eklenince 20 test):
```
============================== 17 passed in 0.07s ==============================
pytest exit=0
20 passed in 0.06s
```

**Mutasyonlar** (bayt düzeyi; her koşudan önce yedek, sonra yedekten ham baytlarla geri yazıldı; geri yazım sonrası hash eşit ve koşu yeşil; yol `<scratchpad>` ile maskeli). M1-M4 17 testle, M5 20 testle koşuldu. Çıkış kodu mutantlı koşuda 1.

| # | Mutasyon | Dosya SHA-256 (önce = geri yazım sonrası) | Mutasyonlu SHA-256 | Sonuç |
|---|---|---|---|---|
| M1 | `system=SYSTEM_INSTRUCTION,` → `system=SYSTEM_INSTRUCTION + question,` | `prompt.py` `DAB04B59F9431A6560312FE1AC544449B8F7CF54C23A06A1749DB4FD6A377805`, eşit | `19E0A8CA62030ED18D7A586907E3707E98C8B8490D2ED353C5634381E52EB464` | `2 failed, 15 passed` |
| M2 | `no_source = _require(data, "no_source")` → `no_source = data.get("no_source", False)` | `parse.py` `1CF253FCB7F2036DC7860FB5F2C73DB7264CAE936A9854BF86071E1654A15714`, eşit | `5569451F75553293725A74BF9DFA5AA4F3592C674222E69BC979A6C1535C20DF` | `1 failed, 16 passed` |
| M3 | `for article in passage.articles)` → `for article in ())` | `prompt.py` `DAB04B59…377805`, eşit | `F6F94C7B1BD9906A8872B19372722712503D81D2EE36CCF048F27CA27933B7F2` | `1 failed, 16 passed` |
| M4 | `if not isinstance(no_source, bool):` → `if False:` | `parse.py` `1CF253FC…A15714`, eşit | `E1AE5773292F9D6064136101092B02C1C063DAB7986231EFD868F15D3996A456` | `1 failed, 16 passed` |
| M5 | `isinstance(kanun_no, bool) or ` kaldırıldı | `parse.py` `172DE4BF8D33CD57B7E43670F0D35053165D830817C4EF5AA857A0EBD7256DF1`, eşit | `6FCF5EF19A78DB495CCE39D072E76A5D9947FA5C16938D9E5B3F41B04ADB2189` | `1 failed, 19 passed` |

Ham çıktılar (`E` ve `FAILED` ve özet satırları):
```
M1
E   assert 'Sen Türk mev...süresi nedir?' == 'Sen Türk mev...ource": bool}'
E     
E     Skipping 499 identical leading characters in diff, use -v to show
E     - rce": bool}
E     + rce": bool}Kıdem tazminatı için asgari çalışma süresi nedir?
E   assert 'Sen Türk mev...süresi nedir?' == 'Sen Türk mev...şka bir soru?'
E     
E     Skipping 500 identical leading characters in diff, use -v to show
E     - ce": bool}Başka bir soru?
E     + ce": bool}Kıdem tazminatı için asgari çalışma süresi nedir?
FAILED tests/unit/test_generation_prompt.py::test_question_never_appears_in_system_instruction
FAILED tests/unit/test_generation_prompt.py::test_system_instruction_does_not_change_with_the_input
2 failed, 15 passed in 0.22s

M2
E   Failed: DID NOT RAISE ReplyParseError
FAILED tests/unit/test_generation_parse.py::test_rejects_a_reply_with_a_missing_field[no_source]
1 failed, 16 passed in 0.21s

M3
E   AssertionError: assert '5/A' in '\n'
FAILED tests/unit/test_generation_prompt.py::test_allowed_label_list_carries_the_canonical_labels_of_every_passage
1 failed, 16 passed in 0.22s

M4
E   Failed: DID NOT RAISE ReplyParseError
FAILED tests/unit/test_generation_parse.py::test_rejects_no_source_that_is_a_string
1 failed, 16 passed in 0.22s

M5
    if not isinstance(kanun_no, int):
E   Failed: DID NOT RAISE ReplyParseError
FAILED tests/unit/test_generation_parse.py::test_rejects_a_citation_that_is_not_well_formed[citations1]
1 failed, 19 passed in 0.22s
```
Geri yazım sonrası her mutasyonda: `17 passed` (M1-M4) ve `20 passed` (M5), çıkış 0. Çalıştırma sorunları: M2 ilk denemede PowerShell 5.1 çift tırnakları yuttuğu için uygulanamadı (`expected exactly one occurrence, found 0`, dosya değişmedi, hash eşit, yeşil koşu geçersiz); `\"` kaçışıyla yeniden koşuldu, yukarıdaki sonuç o koşunundur. M5 ilk iki denemede betik yolu (UTF-8 BOM'suz `.ps1` içinde `ı`) ve boş argüman (PowerShell 5.1 boş yerel argümanı düşürür; `'""'` kullanıldı) yüzünden uygulanamadı, dosya değişmedi (hash `172DE4BF…56DF1` aynı); üçüncü koşu geçerlidir.

**`make check`:** son satırlar `Required test coverage of 70% reached. Total coverage: 90.82%`, `531 passed, 134 deselected in 8.19s`, `make check exit=0`. İlk `make check` (17 testle) `E501` ile kırmızıydı (`parse.py` docstring satırı 100 karakteri aşıyordu; bastırılmadı, docstring yeniden akıtıldı).

**`lint-imports --no-cache`:** `Layers point inward KEPT`, `Core does not import frameworks or drivers KEPT`, `Contracts: 2 kept, 0 broken.`, `lint-imports exit=0`.

**Kabul 17:** `Select-String -Path tests/unit/test_generation_*.py,tests/unit/test_fake_llm_provider.py -Pattern "Mock|MagicMock|assert_called|mocker"` çıktısı boş (eşleşme 0); `(Get-ChildItem tests/unit/test_generation_*.py).Count` = 4.

**Nihai dosya SHA-256 (commit `0459bf4`):** `parse.py` `172DE4BF8D33CD57B7E43670F0D35053165D830817C4EF5AA857A0EBD7256DF1`; `prompt.py` `DAB04B59F9431A6560312FE1AC544449B8F7CF54C23A06A1749DB4FD6A377805`; `test_generation_parse.py` `3E6DDA4F38A14FE1374C0E55F1E5A0CA2FFA6A169ACEF98793128C8BBFE1B9C6`; `test_generation_prompt.py` `83337AD1DC0DBA97A483982A5ABB9CE6CD56EE8832A2F7916B6AA5914140BFB8`.

**Kayıtlı sınırlar (commit 5):**
1. M1-M4, `parse.py` docstring'i yeniden akıtılmadan önce koşuldu (`parse.py` o zamanki SHA-256 `1CF253FC…A15714`, nihai `172DE4BF…56DF1`); yalnızca docstring değişti, mutasyon satırlarına dokunulmadı. M5 nihai `parse.py` ile koşuldu.
   **Yeniden koşu (16 Aralık, HEAD `0459bf4`):** M2 ve M4 nihai `parse.py` (`172DE4BF…56DF1`) üzerinde, 20 testle (`test_generation_parse.py` ve `test_generation_prompt.py`) yeniden koşuldu; ikisi de kırmızı, geri yazım sonrası hash eşit ve `20 passed`. Mutasyonlar yukarıdaki tabloyla aynı bayt değişimidir; oturumun geçici klasöründeki `mutate_parse.py` ile uygulandı (betik saklanmadı). M1 ve M3 yeniden koşulmadı; `prompt.py` hash'i (`DAB04B59…377805`) o koşudakiyle aynıdır, test sayısı o koşuda 17 idi. Komut: `uv run python -I <scratchpad>\mutate_parse.py`. Ham çıktı:
   ```
   === M2 before=172DE4BF8D33CD57B7E43670F0D35053165D830817C4EF5AA857A0EBD7256DF1 mutant=9C0850FB4A254CACAD3CD0E4AFED66985402A4EC378E9BD4E65635138A2BE34C
   ......F.............                                                     [100%]
   ================================== FAILURES ===================================
   ____________ test_rejects_a_reply_with_a_missing_field[no_source] _____________

   missing = 'no_source'

       @pytest.mark.parametrize("missing", ["answer", "citations", "no_source"])
       def test_rejects_a_reply_with_a_missing_field(missing: str) -> None:
           fields = json.loads(_reply())
           del fields[missing]
       
   >       with pytest.raises(ReplyParseError):
                ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
   E       Failed: DID NOT RAISE ReplyParseError

   tests\unit\test_generation_parse.py:51: Failed
   =========================== short test summary info ===========================
   FAILED tests/unit/test_generation_parse.py::test_rejects_a_reply_with_a_missing_field[no_source]
   1 failed, 19 passed in 0.21s
   exit=1
   === M2 restored=172DE4BF8D33CD57B7E43670F0D35053165D830817C4EF5AA857A0EBD7256DF1 hash equal: True
   ....................                                                     [100%]
   20 passed in 0.09s
   exit=0
   === M4 before=172DE4BF8D33CD57B7E43670F0D35053165D830817C4EF5AA857A0EBD7256DF1 mutant=67F873E53D806AB8FCEC3F435679F03CB644900F14AE86B2C0B5658B5209E133
   .......F............                                                     [100%]
   ================================== FAILURES ===================================
   ___________________ test_rejects_no_source_that_is_a_string ___________________

       def test_rejects_no_source_that_is_a_string() -> None:
   >       with pytest.raises(ReplyParseError):
                ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
   E       Failed: DID NOT RAISE ReplyParseError

   tests\unit\test_generation_parse.py:56: Failed
   =========================== short test summary info ===========================
   FAILED tests/unit/test_generation_parse.py::test_rejects_no_source_that_is_a_string
   1 failed, 19 passed in 0.21s
   exit=1
   === M4 restored=172DE4BF8D33CD57B7E43670F0D35053165D830817C4EF5AA857A0EBD7256DF1 hash equal: True
   ....................                                                     [100%]
   20 passed in 0.07s
   exit=0
   ```
2. Başlık enjeksiyonu: soru metni `ALLOWED_LABELS_HEADING` dizesini taşırsa sahte bir etiket listesi yazabilir. Doğrulayıcı katı olduğu için (yalnızca getirilen parçaların kanonik etiketleri eşleşir) sahte etiket eşleşmez; bu bir test olarak yazılmadı.
3. `no_source` zorunlu: plan "`no_source` varsayılanını çevir" mutasyonuyla bir varsayılan ima ediyordu; `parse_model_reply` üç alanı da zorunlu tutar, `no_source` eksikse `ReplyParseError`. Sapma Ali tarafından onaylandı ve `parse_model_reply` docstring'inde yazılı. Sonucu: eksik `no_source` ayrıştırma hatasıdır; akışta bir yeniden üretim, sonra `UNVERIFIED`.
4. Etiket biçimi (`- kanun_no=4857, madde_no=5/A`, `ALLOWED_LABELS_HEADING` altında) ve `SYSTEM_INSTRUCTION` metni Ali tarafından onaylandı. Etiketlerin yalnızca başlık sonrası listede aranması kararı da onaylı.

### Commit 6: cevap servisi (`e6ce2dc`)
`feat: answer a question with one regeneration on invalid citations`. Dosyalar: `src/exegesis/generation/models.py` (`Outcome`, `RefusalReason`, `Citation`, `Answer`), `disclaimer.py`, `service.py` (`AnswerService`, `SNIPPET_LIMIT = 300`), `tests/fake_retriever.py`, `tests/unit/test_fake_retriever.py`, `tests/unit/test_generation_service.py`. Yeni bağımlılık yok. Çıktılarda kullanıcı ev dizini `<home>`, oturumun geçici klasörü `<scratchpad>` ile maskelenir.

**Kırmızı 1** (sahte ve üretim kodu yokken):
```
=================================== ERRORS ====================================
_____________ ERROR collecting tests/unit/test_fake_retriever.py ______________
ImportError while importing test module 'C:\dev\exegesis\tests\unit\test_fake_retriever.py'.
Hint: make sure your test modules/packages have valid Python names.
Traceback:
<home>\AppData\Local\Programs\Python\Python312\Lib\importlib\__init__.py:90: in import_module
    return _bootstrap._gcd_import(name[level:], package, level)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
tests\unit\test_fake_retriever.py:1: in <module>
    from fake_retriever import FakeRetriever
E   ModuleNotFoundError: No module named 'fake_retriever'
___________ ERROR collecting tests/unit/test_generation_service.py ____________
ImportError while importing test module 'C:\dev\exegesis\tests\unit\test_generation_service.py'.
Hint: make sure your test modules/packages have valid Python names.
Traceback:
<home>\AppData\Local\Programs\Python\Python312\Lib\importlib\__init__.py:90: in import_module
    return _bootstrap._gcd_import(name[level:], package, level)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
tests\unit\test_generation_service.py:7: in <module>
    from fake_retriever import FakeRetriever
E   ModuleNotFoundError: No module named 'fake_retriever'
=========================== short test summary info ===========================
ERROR tests/unit/test_fake_retriever.py
ERROR tests/unit/test_generation_service.py
!!!!!!!!!!!!!!!!!!! Interrupted: 2 errors during collection !!!!!!!!!!!!!!!!!!!
2 errors in 0.32s
exit=2
fake_retriever.py exists: False
service.py exists: False
```
**Kırmızı 2** (sahte yazıldı, üretim kodu yok):
```
..                                                                       [100%]
2 passed in 0.03s
exit=0

=================================== ERRORS ====================================
___________ ERROR collecting tests/unit/test_generation_service.py ____________
ImportError while importing test module 'C:\dev\exegesis\tests\unit\test_generation_service.py'.
Hint: make sure your test modules/packages have valid Python names.
Traceback:
<home>\AppData\Local\Programs\Python\Python312\Lib\importlib\__init__.py:90: in import_module
    return _bootstrap._gcd_import(name[level:], package, level)
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
tests\unit\test_generation_service.py:9: in <module>
    from exegesis.generation.disclaimer import DISCLAIMER
E   ModuleNotFoundError: No module named 'exegesis.generation.disclaimer'
=========================== short test summary info ===========================
ERROR tests/unit/test_generation_service.py
!!!!!!!!!!!!!!!!!!! Interrupted: 1 error during collection !!!!!!!!!!!!!!!!!!!!
1 error in 0.24s
exit=2
```
**Yeşil** (kod yazıldıktan sonra; aynı çağrıda ruff, format ve mypy):
```
..................                                                       [100%]
18 passed in 0.08s
exit=0
I001 [*] Import block is un-sorted or un-formatted
 --> tests\unit\test_fake_retriever.py:1:1
  |
1 | / from fake_retriever import FakeRetriever
2 | |
3 | | from exegesis.retrieval.ports import Retriever, RetrievedChunk
  | |______________________________________________________________^
help: Organize imports
  |
2 |
  - from exegesis.retrieval.ports import Retriever, RetrievedChunk
3 + from exegesis.retrieval.ports import RetrievedChunk, Retriever
4 |
  |

Found 1 error.
[*] 1 fixable with `--fix`.
exit=1
144 files already formatted
exit=0
Success: no issues found in 37 source files
exit=0
```
`ruff` import sırası hatası düzeltildi (yalnızca iki adın sırası); mutasyonlar ve `make check` düzeltmeden sonra koşuldu.

**Mutasyonlar** (bayt düzeyi; her mutantta `count == 1` denetimi; önce, mutant ve geri yazım hash'i `Get-FileHash`; koşulan testler `test_generation_service.py` ve `test_fake_retriever.py`, 18 test). Betik `mutate_service.py`, SHA-256 `98D1DF9387BC5DD6E183E84DFE7AB15E423BF49559A16E718B16EB1BF4DAF8BA`, oturumun geçici klasöründe; repoya veya kalıcı bir klasöre kopyalanmadı. Aşağıdaki blok betiğin çıktı dosyasının (SHA-256 `A7A1F1F111FD3FB769A2D1E053B619FE9AD302023547F80CECC1BFDCAC3FD224`) tamamıdır, programla kopyalandı. Kayıtlı sınır: betik pytest çıktısından yalnızca `E`, `FAILED`, `ERROR`, özet ve `exit` satırlarını tutar; traceback'in kalan satırları koşu sırasında atıldı ve saklanmadı.
```
=== M1 range(2) -> range(3)
before=9CA5B160F054765DA12F83DB2B2DC45A5D1654FA190B44AA49A89FE9E69F8E2E
mutant=C483B77C4830F8278A86C6D0CE09B14596913CD0B36660144FDDFFAB9752E13A
E           exegesis.generation.ports.LLMError: the fake provider has no reply left
E       AssertionError: assert <Outcome.ANSWERED: 'answered'> is <Outcome.UNVERIFIED: 'unverified'>
E        +  where <Outcome.ANSWERED: 'answered'> = Answer(outcome=<Outcome.ANSWERED: 'answered'>, text='Cevap.', citations=(Citation(kanun_no=4857, madde_no='17', snippet='Madde 17 metni'),), refusal_reason=None, disclaimer='Bu cevap bilgilendirme amaçlıdır, hukuki tavsiye değildir.').outcome
E        +  and   <Outcome.UNVERIFIED: 'unverified'> = Outcome.UNVERIFIED
E           exegesis.generation.ports.LLMError: the fake provider has no reply left
E           exegesis.generation.ports.LLMError: the fake provider has no reply left
FAILED tests/unit/test_generation_service.py::test_every_outcome_carries_the_disclaimer[replies2-unverified]
FAILED tests/unit/test_generation_service.py::test_returns_unverified_after_two_invalid_replies
FAILED tests/unit/test_generation_service.py::test_unverified_answer_carries_no_model_text
FAILED tests/unit/test_generation_service.py::test_blank_answer_is_not_accepted
4 failed, 14 passed in 0.24s
exit=1
restored=9CA5B160F054765DA12F83DB2B2DC45A5D1654FA190B44AA49A89FE9E69F8E2E hash equal: True
18 passed in 0.08s
exit=0
=== M2 range(2) -> range(1)
before=9CA5B160F054765DA12F83DB2B2DC45A5D1654FA190B44AA49A89FE9E69F8E2E
mutant=2042CE85F11563F69B989BBC0EAF185CB4427572EB3491439F6E2F382EA05AEC
E       AssertionError: assert <Outcome.UNVERIFIED: 'unverified'> is <Outcome.ANSWERED: 'answered'>
E        +  where <Outcome.UNVERIFIED: 'unverified'> = Answer(outcome=<Outcome.UNVERIFIED: 'unverified'>, text='', citations=(), refusal_reason=None, disclaimer='Bu cevap bilgilendirme amaçlıdır, hukuki tavsiye değildir.').outcome
E        +  and   <Outcome.ANSWERED: 'answered'> = Outcome.ANSWERED
E       AssertionError: assert <Outcome.UNVERIFIED: 'unverified'> is <Outcome.ANSWERED: 'answered'>
E        +  where <Outcome.UNVERIFIED: 'unverified'> = Answer(outcome=<Outcome.UNVERIFIED: 'unverified'>, text='', citations=(), refusal_reason=None, disclaimer='Bu cevap bilgilendirme amaçlıdır, hukuki tavsiye değildir.').outcome
E        +  and   <Outcome.ANSWERED: 'answered'> = Outcome.ANSWERED
E       AssertionError: assert <Outcome.UNVERIFIED: 'unverified'> is <Outcome.ANSWERED: 'answered'>
E        +  where <Outcome.UNVERIFIED: 'unverified'> = Answer(outcome=<Outcome.UNVERIFIED: 'unverified'>, text='', citations=(), refusal_reason=None, disclaimer='Bu cevap bilgilendirme amaçlıdır, hukuki tavsiye değildir.').outcome
E        +  and   <Outcome.ANSWERED: 'answered'> = Outcome.ANSWERED
FAILED tests/unit/test_generation_service.py::test_regenerates_once_after_an_invalid_citation
FAILED tests/unit/test_generation_service.py::test_retries_a_reply_that_does_not_follow_the_contract
FAILED tests/unit/test_generation_service.py::test_blank_answer_is_not_accepted
3 failed, 15 passed in 0.24s
exit=1
restored=9CA5B160F054765DA12F83DB2B2DC45A5D1654FA190B44AA49A89FE9E69F8E2E hash equal: True
18 passed in 0.08s
exit=0
=== M3 no_source branch removed
before=9CA5B160F054765DA12F83DB2B2DC45A5D1654FA190B44AA49A89FE9E69F8E2E
mutant=41E4C9446BD681ED48837D07195719A4256EBB28752A2E61301C833DB4012092
E           exegesis.generation.ports.LLMError: the fake provider has no reply left
E       AssertionError: assert <Outcome.ANSWERED: 'answered'> is <Outcome.REFUSED: 'refused'>
E        +  where <Outcome.ANSWERED: 'answered'> = Answer(outcome=<Outcome.ANSWERED: 'answered'>, text='Cevap.', citations=(Citation(kanun_no=4857, madde_no='17', snippet='Madde 17 metni'),), refusal_reason=None, disclaimer='Bu cevap bilgilendirme amaçlıdır, hukuki tavsiye değildir.').outcome
E        +  and   <Outcome.REFUSED: 'refused'> = Outcome.REFUSED
E           exegesis.generation.ports.LLMError: the fake provider has no reply left
FAILED tests/unit/test_generation_service.py::test_refuses_when_model_reports_no_source
FAILED tests/unit/test_generation_service.py::test_drops_citations_when_model_reports_no_source
FAILED tests/unit/test_generation_service.py::test_every_outcome_carries_the_disclaimer[replies1-refused]
3 failed, 15 passed in 0.22s
exit=1
restored=9CA5B160F054765DA12F83DB2B2DC45A5D1654FA190B44AA49A89FE9E69F8E2E hash equal: True
18 passed in 0.08s
exit=0
=== M4 snippet from the model text
before=9CA5B160F054765DA12F83DB2B2DC45A5D1654FA190B44AA49A89FE9E69F8E2E
mutant=9C5E1E69D8D3C0969A1BD2DC7F425DA36FFECC7E2B79CA5D6EBC1AED82B11729
E       AssertionError: assert (Citation(kan...et='Cevap.'),) == (Citation(kan...e 17 metni'),)
E         
E         At index 0 diff: Citation(kanun_no=4857, madde_no='17', snippet='Cevap.') != Citation(kanun_no=4857, madde_no='17', snippet='Madde 17 metni')
E         Use -v to get more diff
E       AssertionError: assert ['Modelin kendi metni.'] == ['Madde 17 metni']
E         
E         At index 0 diff: 'Modelin kendi metni.' != 'Madde 17 metni'
E         Use -v to get more diff
E       AssertionError: assert (Citation(kan...et='Cevap.'),) == (Citation(kan...de 5 metni'),)
E         
E         At index 0 diff: Citation(kanun_no=6698, madde_no='5', snippet='Cevap.') != Citation(kanun_no=6698, madde_no='5', snippet='Madde 5 metni')
E         Use -v to get more diff
E       AssertionError: assert ['Cevap.'] == ['aaaaaaaaaaa...aaaaaaaaaaaa']
E         
E         At index 0 diff: 'Cevap.' != 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'
E         Use -v to get more diff
FAILED tests/unit/test_generation_service.py::test_regenerates_once_after_an_invalid_citation
FAILED tests/unit/test_generation_service.py::test_snippet_comes_from_the_retrieved_passage
FAILED tests/unit/test_generation_service.py::test_snippet_comes_from_the_passage_that_carries_the_cited_article
FAILED tests/unit/test_generation_service.py::test_snippet_is_cut_at_the_limit
4 failed, 14 passed in 0.26s
exit=1
restored=9CA5B160F054765DA12F83DB2B2DC45A5D1654FA190B44AA49A89FE9E69F8E2E hash equal: True
18 passed in 0.11s
exit=0
=== M5 threshold branch removed
before=9CA5B160F054765DA12F83DB2B2DC45A5D1654FA190B44AA49A89FE9E69F8E2E
mutant=92FFBE0D80A658558C1D48316B4C0E16DD3F6704775818DD94C38CA7013C1E06
E           exegesis.generation.ports.LLMError: the fake provider has no reply left
FAILED tests/unit/test_generation_service.py::test_refuses_without_calling_the_model_when_retrieval_is_below_threshold
1 failed, 17 passed in 0.23s
exit=1
restored=9CA5B160F054765DA12F83DB2B2DC45A5D1654FA190B44AA49A89FE9E69F8E2E hash equal: True
18 passed in 0.08s
exit=0
=== M6 disclaimer empty
before=9CA5B160F054765DA12F83DB2B2DC45A5D1654FA190B44AA49A89FE9E69F8E2E
mutant=E412DFCC09E9F5F7EB3FDDDF1A9E58D3E427B0C34B2F160199B7D8A140B9726C
E       AssertionError: assert '' == 'Bu cevap bil...iye değildir.'
E         
E         - Bu cevap bilgilendirme amaçlıdır, hukuki tavsiye değildir.
E       AssertionError: assert '' == 'Bu cevap bil...iye değildir.'
E         
E         - Bu cevap bilgilendirme amaçlıdır, hukuki tavsiye değildir.
E       AssertionError: assert '' == 'Bu cevap bil...iye değildir.'
E         
E         - Bu cevap bilgilendirme amaçlıdır, hukuki tavsiye değildir.
FAILED tests/unit/test_generation_service.py::test_every_outcome_carries_the_disclaimer[replies0-answered]
FAILED tests/unit/test_generation_service.py::test_every_outcome_carries_the_disclaimer[replies1-refused]
FAILED tests/unit/test_generation_service.py::test_every_outcome_carries_the_disclaimer[replies2-unverified]
3 failed, 15 passed in 0.25s
exit=1
restored=9CA5B160F054765DA12F83DB2B2DC45A5D1654FA190B44AA49A89FE9E69F8E2E hash equal: True
18 passed in 0.08s
exit=0
=== M7 UNVERIFIED returns model text
before=9CA5B160F054765DA12F83DB2B2DC45A5D1654FA190B44AA49A89FE9E69F8E2E
mutant=D8ED0C4FF005D33D12AEDF5C10794E59B470C977CB2F2486B6A7AE70181B9A5A
E       AssertionError: assert 'Uydurma cevap.' == ''
E         
E         + Uydurma cevap.
FAILED tests/unit/test_generation_service.py::test_unverified_answer_carries_no_model_text
1 failed, 17 passed in 0.20s
exit=1
restored=9CA5B160F054765DA12F83DB2B2DC45A5D1654FA190B44AA49A89FE9E69F8E2E hash equal: True
18 passed in 0.08s
exit=0
=== M8 snippet always from passages[0]
before=9CA5B160F054765DA12F83DB2B2DC45A5D1654FA190B44AA49A89FE9E69F8E2E
mutant=D22394A3B766F6DA2BCE83F187D597E81FFB896FC50046977A2D8DECAD5716BD
E       AssertionError: assert (Citation(kan...e 17 metni'),) == (Citation(kan...de 5 metni'),)
E         
E         At index 0 diff: Citation(kanun_no=6698, madde_no='5', snippet='Madde 17 metni') != Citation(kanun_no=6698, madde_no='5', snippet='Madde 5 metni')
E         Use -v to get more diff
FAILED tests/unit/test_generation_service.py::test_snippet_comes_from_the_passage_that_carries_the_cited_article
1 failed, 17 passed in 0.21s
exit=1
restored=9CA5B160F054765DA12F83DB2B2DC45A5D1654FA190B44AA49A89FE9E69F8E2E hash equal: True
18 passed in 0.08s
exit=0
=== M9 LLMError swallowed
before=9CA5B160F054765DA12F83DB2B2DC45A5D1654FA190B44AA49A89FE9E69F8E2E
mutant=23E73B187BC748F7ECF047BFD69366367D9DCFF3DA8F75C96B350CD277C990A2
E       Failed: DID NOT RAISE LLMError
FAILED tests/unit/test_generation_service.py::test_model_failure_is_not_turned_into_an_answer
1 failed, 17 passed in 0.21s
exit=1
restored=9CA5B160F054765DA12F83DB2B2DC45A5D1654FA190B44AA49A89FE9E69F8E2E hash equal: True
18 passed in 0.08s
exit=0
=== M10 ReplyParseError not caught
before=9CA5B160F054765DA12F83DB2B2DC45A5D1654FA190B44AA49A89FE9E69F8E2E
mutant=AEDDF5F8E81C644E2D241191B023B940F10D950BF3B945794F2EDC6E23E5CC47
E           json.decoder.JSONDecodeError: Expecting value: line 1 column 1 (char 0)
E           exegesis.generation.parse.ReplyParseError: reply is not valid JSON
FAILED tests/unit/test_generation_service.py::test_retries_a_reply_that_does_not_follow_the_contract
1 failed, 17 passed in 0.26s
exit=1
restored=9CA5B160F054765DA12F83DB2B2DC45A5D1654FA190B44AA49A89FE9E69F8E2E hash equal: True
18 passed in 0.08s
exit=0
=== M11 snippet not cut
before=9CA5B160F054765DA12F83DB2B2DC45A5D1654FA190B44AA49A89FE9E69F8E2E
mutant=C5D76122A3F52A9A5BDC45D455262016354E78830FBE61CF9474909DC6B750BB
E       AssertionError: assert ['aaaaaaaaaaa...bbbbbbbbbbbb'] == ['aaaaaaaaaaa...aaaaaaaaaaaa']
E         
E         At index 0 diff: 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaabbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb' != 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa...
E         
E         ...Full output truncated, use '-vv' to show
FAILED tests/unit/test_generation_service.py::test_snippet_is_cut_at_the_limit
1 failed, 17 passed in 0.21s
exit=1
restored=9CA5B160F054765DA12F83DB2B2DC45A5D1654FA190B44AA49A89FE9E69F8E2E hash equal: True
18 passed in 0.08s
exit=0
=== M12 LookupError turned into REFUSED
before=9CA5B160F054765DA12F83DB2B2DC45A5D1654FA190B44AA49A89FE9E69F8E2E
mutant=FAF1BFEB899A84E7F6E6E4008DBF8EA125C8A2E385D93F194AAAB8E3DBCAEF39
E       Failed: DID NOT RAISE LookupError
FAILED tests/unit/test_generation_service.py::test_unknown_chunk_is_not_turned_into_a_refusal
1 failed, 17 passed in 0.22s
exit=1
restored=9CA5B160F054765DA12F83DB2B2DC45A5D1654FA190B44AA49A89FE9E69F8E2E hash equal: True
18 passed in 0.08s
exit=0
=== M13 blank answer check removed
before=9CA5B160F054765DA12F83DB2B2DC45A5D1654FA190B44AA49A89FE9E69F8E2E
mutant=4974631B66C95F503C17866871A0D6F5F27474E3D9E22C326497641DC04AE58E
E       AssertionError: assert ' \n ' == 'Cevap.'
E         
E         Strings contain only whitespace, escaping them using repr()
E         - 'Cevap.'
E         + ' \n '
FAILED tests/unit/test_generation_service.py::test_blank_answer_is_not_accepted
1 failed, 17 passed in 0.20s
exit=1
restored=9CA5B160F054765DA12F83DB2B2DC45A5D1654FA190B44AA49A89FE9E69F8E2E hash equal: True
18 passed in 0.08s
exit=0
```
Çıktı dosyasında görünmeyen son satırlar (aynı çağrıdan):
```
script exit=0
final=9CA5B160F054765DA12F83DB2B2DC45A5D1654FA190B44AA49A89FE9E69F8E2E
```

**`make check`** (aynı çağrıda çıkış kodu; `Select-Object -Last 14` ile süzüldü, burada son üç satır ve çıkış kodu):
```
TOTAL                                        1363    119    91%
Required test coverage of 70% reached. Total coverage: 91.27%
==================== 549 passed, 134 deselected in 11.96s =====================
exit=0
```
**`lint-imports --no-cache`** (logo satırları alınmadı):
```
Analyzed 62 files, 155 dependencies.
------------------------------------

Layers point inward KEPT
Core does not import frameworks or drivers KEPT

Contracts: 2 kept, 0 broken.
exit=0
```
**Kabul 17:** `Select-String -Path tests/unit/test_generation_*.py,tests/unit/test_fake_llm_provider.py,tests/unit/test_fake_retriever.py,tests/fake_retriever.py -Pattern "Mock|MagicMock|assert_called|mocker"` çıktısı boş:
```
matches=0
test_generation files=5
```
**Nihai dosya SHA-256** (commit `e6ce2dc` sonrası çalışma kopyası, `Get-FileHash`):
```
9AACC1DC1AC1A93F6B4EDDEC236F7E5CAAEC200ADAB4217E1AE8871CC67C77F1  src/exegesis/generation/models.py
149326F8AE9CDDD1C7EB60B054335E27F636B42262326AD886E1E706669BEC6C  src/exegesis/generation/disclaimer.py
9CA5B160F054765DA12F83DB2B2DC45A5D1654FA190B44AA49A89FE9E69F8E2E  src/exegesis/generation/service.py
44B57D09C24D0413473A3FB4FA9EC8DC246458AF98E307E6A9B16A26316CECE5  tests/fake_retriever.py
5BDA0912D3A1343E427E5FA5C71E3ABDD6A7EBABF5B265CA44F21938F135A865  tests/unit/test_fake_retriever.py
C8E8A4B0FCA1F5A77F2A3DAC86607F58D1FD27470632FC15B27C021D9261CFF0  tests/unit/test_generation_service.py
```

**Kayıtlı sınırlar (commit 6):**
1. Snippet, parçanın başıdır; sabit boyutlu parçada atıf yapılan maddeyi göstermeyebilir.
2. "Yeniden denemede aynı istek gider" kuralı testle sınanamaz (sahteler çağrı kaydı tutmaz); kod okumasıyla doğrulandı: `service.py:58` `build_request` döngü dışında, `service.py:59` döngü.
3. `FakeRetriever` `k`'yı yok sayar; `AnswerService`'in `k`'yı `retrieve`'e geçirmesi sınanmaz.
4. Boş cevap kuralı (`answer.strip() == ""` ise yeniden üretim, sonra `UNVERIFIED`) plana sonradan eklendi; Ali onayladı.
5. `tests/unit/test_retrieval_eval.py` içindeki mevcut `FakeRetriever` yerine yeni sahte (`tests/fake_retriever.py`) yazıldı (Ali kararı; gerekçe: mevcut sahtede skor ve `sira` sabit).
6. M4 çağrı yerinde uygulandı (`_citation` model cevabını almaz); M9 mutantı ayrıca `LLMError` importunu ekler. Planda sıra değişikliği yok.

## Blok C: kayıtlar (16 Aralık 2026)
- 7a `830c9a6`: ADR-0003 yazıldı (`Durum: Proposed`).
- 7b `5942973`: `spec.md` §12 FR-5, FR-6, FR-7 satırları (üçü de Kısmi); FR-4 boş.
- 7c `fcdc900`: ADR-0006'ya iki tarihli alt madde (yasak modül listesi; `generation` artık boş değil); mevcut satırlar değişmedi.
- `make check` (her commit'in içeriğiyle, commit öncesi): 549 passed, 134 deselected, çıkış 0.
- CI #65 (`fcdc900`): success. `830c9a6` ve `5942973` aynı push'taydı; `gh run list --commit` ikisi için koşu göstermiyor.

## Kritik akış inceleme notu (kabul 15)
Atıflar `fcdc900` içeriğine göredir. Kabul metni "PR açıklaması" der; PR açılmadı, not burada durur.

### 1. Yanlış atıfın "doğrulandı" dönmesi
- Eşleşme kanun numarası ve madde etiketiyle birebirdir (`citations.py:14`, `:19`). Boş atıf veya tek bir kaçak geçersizdir (`models.py:46`, `service.py:69-70`); iki geçersiz cevap `UNVERIFIED` olur (`service.py:73`).
- Testler: `test_generation_citation_validator.py:66`, `:73`, `:80`, `:88`; `test_generation_service.py:114`.
- Mutasyonlar: "Blok A, M1, M3, M4"; "Blok B commit 6, M7".
- Bulgu: doğrulayıcıya yalnızca `reply.citations` gider (`service.py:69`); `reply.answer` denetlenmeden döner (`service.py:72`). Cevap metni getirilmemiş bir maddeyi anabilir ve sonuç yine `ANSWERED` olur. Düzeltilmedi (ADR-0003 açık soru 7).
- Atıfın madde içeriğiyle uyumu da denetlenmez.

### 2. Yanlış ret / yanlış cevap
- `LOW_RETRIEVAL`: sonuç boş veya en iyi skor eşik altında; model çağrılmaz (`refusal.py:23-25`, `service.py:55-56`).
- `NO_SOURCE`: model "kaynakta yok" der (`service.py:65-66`). Boş cevap bir kez tekrarlanır (`service.py:67-68`).
- Testler: `test_generation_refusal.py:11`, `:15`, `:19`, `:23`; `test_generation_service.py:55`, `:65`.
- Mutasyonlar: "Blok B commit 4, M1–M4"; "Blok B commit 6, M3, M5, M13".
- Eşik seçilmedi ve ölçülmedi (`refusal.py:16-17`). Geçerli atıflı ama içeriği yanlış bir cevap geçer.

### 3. Anahtar yönetimi
- Gün 11'de `generation` anahtar okumaz: `Select-String -Path src/exegesis/generation/*.py -Pattern "environ|getenv|API_KEY|\.env"` çıktısı boş.
- Gerçek adaptör yazılmadı; anahtarın okunması ve maskelenmesi henüz incelenmedi.

### 4. Talimat / girdi ayrımı
- `system` sabit metindir (`prompt.py:8-16`, `:38`); soru, parçalar ve etiketler yalnızca `user` alanındadır (`:36`, `:39`).
- Testler: `test_generation_prompt.py:20`, `:27`. Mutasyon: "Blok B commit 5, M1".
- Sınır: "talimatları uygulama" cümlesi (`prompt.py:13`) garanti değildir. Soru metnine sahte etiket başlığı yazılması test edilmedi ("Blok B", commit 5 kayıtlı sınır 2).

Kabul 15: karşılandı: PR yerine `day-11.md` (Ali kararı).

## Kabul 17 ve 28 kanıtı
16 Aralık 2026, `fcdc900`. Komutlar ve ham çıktıları:

Kabul 17, komut 1:
```
Select-String -Path tests/unit/test_generation_*.py,tests/unit/test_fake_llm_provider.py,tests/unit/test_fake_retriever.py,tests/fake_retriever.py -Pattern "Mock|MagicMock|assert_called|mocker"
```
Çıktı (boş):
```
```
Kabul 17, komut 2:
```
(Get-ChildItem tests/unit/test_generation_*.py).Count
```
Çıktı:
```
5
```
Kabul 28:
```
Select-String -Path docs/adr/0003-*.md -Pattern "^Durum:"
```
Çıktı:
```
docs\adr\0003-llm-saglayici-arayuzu.md:3:Durum: Proposed
```

## Anlat testi
Konu: "Atıf doğrulayıcı neyi garanti eder, neyi etmez". Q1, Q2 ve Q3 Ali'nin kendi cümleleriyle geçti; test adları `--collect-only` ile eşleşti (20 test); satır atıfları bölüm adıyla. Sonuç: geçti (16 Aralık 2026).

Test adı kanıtı:
```
uv run pytest --collect-only -q tests/unit/test_generation_citation_validator.py
```
Çıktı:
```
tests/unit/test_generation_citation_validator.py::test_matches_article_present_in_a_retrieved_passage
tests/unit/test_generation_citation_validator.py::test_matches_ek_article_by_its_full_label
tests/unit/test_generation_citation_validator.py::test_matches_gecici_article_by_its_full_label
tests/unit/test_generation_citation_validator.py::test_matches_lettered_article_by_its_full_label
tests/unit/test_generation_citation_validator.py::test_ek_article_does_not_match_plain_article_of_same_number
tests/unit/test_generation_citation_validator.py::test_gecici_article_does_not_match_plain_article_of_same_number
tests/unit/test_generation_citation_validator.py::test_lettered_article_does_not_match_its_plain_number
tests/unit/test_generation_citation_validator.py::test_does_not_match_a_form_that_is_not_canonical[ge\xe7ici 1]
tests/unit/test_generation_citation_validator.py::test_does_not_match_a_form_that_is_not_canonical[Ge\xe7ici madde 1]
tests/unit/test_generation_citation_validator.py::test_does_not_match_a_form_that_is_not_canonical[05]
tests/unit/test_generation_citation_validator.py::test_does_not_match_a_form_that_is_not_canonical[5/a]
tests/unit/test_generation_citation_validator.py::test_does_not_match_a_form_that_is_not_canonical[ 5]
tests/unit/test_generation_citation_validator.py::test_does_not_match_a_form_that_is_not_canonical[26+27]
tests/unit/test_generation_citation_validator.py::test_rejects_article_number_from_another_law
tests/unit/test_generation_citation_validator.py::test_rejects_article_that_was_not_retrieved
tests/unit/test_generation_citation_validator.py::test_rejects_answer_with_no_citation
tests/unit/test_generation_citation_validator.py::test_reports_only_the_unmatched_articles_when_some_match
tests/unit/test_generation_citation_validator.py::test_counts_repeated_citation_of_one_article_once
tests/unit/test_generation_citation_validator.py::test_reports_a_repeated_unmatched_citation_once
tests/unit/test_generation_citation_validator.py::test_matches_every_article_a_chunk_spans

20 tests collected in 0.03s
```

## Onaylı plan (özet)
Kaynak: Ali'nin onayladığı Gün 11 planı ve düzeltmeleri. Yeni karar içermez; `/clear` sonrası plan kaybolmasın diye yazıldı. `/ask` Gün 12'nin işidir. Gerçek LLM adaptörü, `anthropic` SDK'sı, yeni bağımlılık yok; `EXEGESIS_LLM_API_KEY` ve `.env` okunmaz. Çalışma biçimi: manuel mod; her commit öncesi ham `git diff`, `git diff --stat`, `git status --short`, test ve mutasyon çıktısı, `make check` son satırı ve aynı çağrıda çıkış kodu; Ali onay vermeden `git add` ve commit yok; push yok. Her blok sonunda o bloğun mutasyon çıktıları bu dosyaya aynen yazılır (yol `<scratchpad>` ile maskelenir, kurtarılamayan yeniden üretilmez), sonra durulur.

**Ali onayları (1-6):** (1) boş atıflı cevap geçersiz; (2) `UNVERIFIED` üçüncü sonuç türü (`ANSWERED`, `REFUSED`, `UNVERIFIED`); (3) `PassageSource` portu eklenir (`RetrievedChunk` metin taşımadığı için), PostgreSQL adaptörü yazılmaz; (4) ADR-0003 `Proposed`; (5) `pyproject.toml`'a `anthropic` ve `openai` yasağı (yapıldı, `7f15272`); (6) `spec.md` §12 FR-5/6/7 satırlarının değişikliği, metni commit öncesi ham diff'te gösterilir.

**Düzeltmeler:** (1) Doğrulayıcı katıdır: yalnızca kanonik `madde_no` (`"5"`, `"5/A"`, `"Ek 1"`, `"Geçici 1"`) kesin eşleşir, tanınmayan biçim eşleşmez; `+` ayırma, fıkra çözümleme ve `all→any` satırları tablodan çıkarıldı. Prompt her parçanın kanonik etiketlerini modele izin verilen liste olarak verir. (2) Düzeltme notu yok: uyuşmazlıkta aynı istek bir kez tekrarlanır. (3) Eski commit 7 üçe bölündü (7a, 7b, 7c). (4) Anlat testi adımı commit 6'dan sonra, Ali yapar, cevap metni repoya yazılmaz (konu: "Atıf doğrulayıcı neyi garanti eder, neyi etmez").

**Akış (`AnswerService.answer`):** `retriever.retrieve` → eşik altıysa `REFUSED/LOW_RETRIEVAL` (model çağrılmaz) → `PassageSource.passages` → `build_request` → `llm.complete` → ayrıştır → `no_source` ise `REFUSED/NO_SOURCE` (atıflar atılır, yeniden üretim yok) → doğrula → uyuşmazsa aynı istek bir kez tekrarlanır → yine uyuşmazsa `UNVERIFIED`. `LLMError` yutulmaz. Ayrıştırma hatası uyuşmazlık sayılır (bir tekrar, sonra `UNVERIFIED`). `snippet` her zaman getirilen parçanın metninden kesilir (`SNIPPET_LIMIT`), modelin çıktısından değil. Model çıktı sözleşmesi: JSON `{"answer": str, "citations": [{"kanun_no": int, "madde_no": str}], "no_source": bool}`.

**Blok B (commit 4-6):**
- Commit 4 `feat: add the refusal policy`: `refusal.py` (`RefusalPolicy(min_top_score: float)`, varsayılan yok). Testler (`tests/unit/test_generation_refusal.py`): `test_refuses_when_nothing_was_retrieved`, `test_refuses_when_top_score_is_below_threshold`, `test_does_not_refuse_when_top_score_equals_threshold`, `test_uses_best_score_not_first_chunk`. Mutasyonlar: `<` → `<=`; `<` → `>`; en iyi skor yerine ilk eleman; boş liste kontrolünü kaldır.
- Commit 5 `feat: build the model request and parse its reply`: `prompt.py` (sabit `SYSTEM_INSTRUCTION`, `build_request(question, passages)`; kullanıcı kısmında soru, parçalar ve izin verilen kanonik etiket listesi), `parse.py` (`parse_model_reply`, `ReplyParseError`). Testler: `test_question_never_appears_in_system_instruction`, izin verilen etiket listesinin kanonik etiketleri taşıması, bozuk JSON, eksik alan. Mutasyonlar: soruyu `system`'e koy; `no_source` varsayılanını çevir; etiket listesini boşalt.
- Commit 6 `feat: answer a question with one regeneration on invalid citations`: `service.py`, `Answer`/`Citation`/`Outcome`/`RefusalReason` (`models.py`), `disclaimer.py`. Testler (`tests/unit/test_generation_service.py`): `test_refuses_without_calling_the_model_when_retrieval_is_below_threshold`, `test_refuses_when_model_reports_no_source`, `test_drops_citations_when_model_reports_no_source`, `test_every_outcome_carries_the_disclaimer`, yeniden üretim `[kötü, iyi]` → `ANSWERED` ve `[kötü, kötü, iyi]` → `UNVERIFIED`, snippet'in parçadan gelmesi. Mutasyonlar: `range(2)` → `range(3)`; yeniden üretimi atla; `no_source` dalını kaldır; snippet'i modelin metninden al.
- Anlat testi (Ali, commit 6'dan sonra).

**FR-6 eşik kararı:** Eşik değeri bugün seçilmez; `RefusalPolicy` zorunlu parametresi. Skor ölçekleri retriever'a göre değişir (kosinüs, `ts_rank_cd`, RRF toplamı), eşik retriever'a bağlıdır. Eşik yalnızca dev sette ölçümle seçilir; test seti Gün 16'ya kadar dokunulmaz; sayı `spec.md`'ye yazılacaksa Ali onaylar.

**Blok C (commit 7a-8):**
- 7a `docs: record the generation decision in ADR-0003`: `docs/adr/0003-llm-saglayici-arayuzu.md`, `Durum: Proposed`. Açık sorular: ret eşiği ve ölçüm yöntemi; `UNVERIFIED`'ın API'ye eşlenmesi (`refused=true` mı ayrı alan mı; FR-4 şeması değişirse Ali onayı); `PassageSource` PostgreSQL adaptörü (Gün 12 ön koşulu); değerlendirici model ayrımı ADR-0004'te; yeniden üretimin işe yarayıp yaramadığı ve katı eşleşmenin yanlış-ret oranı Gün 16 eval'inde ölçülür; adaptör eklenirken SDK yasak listesi güncellenir.
- 7b `docs: update the traceability rows for FR-5, FR-6 and FR-7`: `spec.md` §12 FR-5/6/7 satırları (FR-4 boş kalır); metin commit öncesi ham diff'te gösterilir (onay 6).
- 7c `docs: update the generation note in ADR-0006`: `docs/adr/0006-katmanlar-ve-depo-arayuzu.md:117` ("generation hâlâ boş" notu).
- 8 `docs: close day 11 in status and handoff`: bu dosya ve `STATUS.md`.

**Kabul 15, "Kritik akış inceleme notu"** (bu dosyada, gün sonunda, kod bittikten sonra, `dosya:satır` atıflı): dört akış. (1) Yanlış atıfın "doğrulandı" dönmesi: `citations.py` eşleşme satırı, red testleri, mutasyon çıktıları. (2) Yanlış ret / yanlış cevap: `refusal.py` ve `service.py` ret dalları; eşiğin ölçülmediği açıkça yazılır. (3) Anahtar yönetimi: Gün 11'de `generation` anahtar okumaz; kanıt `Select-String -Path src/exegesis/generation/*.py -Pattern "environ|getenv|API_KEY|\.env"` çıktısı boş. (4) Talimat/girdi ayrımı: `prompt.py` içinde `system` sabit metin, soru ve parçalar yalnızca `user` alanında; test `test_question_never_appears_in_system_instruction`, mutasyon soruyu `system`'e koymak. Kabul 15 metni "PR açıklaması" der; bu repoda commit'ler doğrudan push ediliyor, not bu dosyada durur, PR açılırsa aynen kopyalanır.

**Kabul 17 kanıtı** (üretim testleri yazıldıktan sonra; dosya yoksa `Select-String` yol hatası verir ve kanıt sayılmaz):
```
Select-String -Path tests/unit/test_generation_*.py,tests/unit/test_fake_llm_provider.py -Pattern "Mock|MagicMock|assert_called|mocker"
(Get-ChildItem tests/unit/test_generation_*.py).Count
```
İlk komutun çıktısı boş olmalı; ikincisi dosyaların var olduğunu gösterir.

**Kabul 28 kanıtı:** `docs/adr/0003-llm-saglayici-arayuzu.md` var ve
```
Select-String -Path docs/adr/0003-*.md -Pattern "^Durum:"
```
çıktısı `Durum: Proposed` satırını verir.

**Süre ve kesme sırası (plan):** commit 4 yaklaşık 30 dk, 5 yaklaşık 60 dk, 6 yaklaşık 75 dk, 7a-7c yaklaşık 45 dk, 8 yaklaşık 60 dk. Kesme sırası (önce alttan): ADR-0003'te alternatifler ve açık sorular kısalır; 7b ve 7c Gün 12 açılışına kalabilir. Kesilmeyecekler: ret mantığı, servis, ADR-0003 dosyası, kritik akış inceleme notu, kabul 17 ve 28 kanıtı.

## Kapanış satırları
- (a0) Gün 11 ilk iş grubu kapandı: `dd46ca8` (`spec.md` Kilit satırı), `fb6f7a1` (`.gitattributes`), `3216872` (hash ve satır sonu testleri), `055195e` (kimlik testi), `fb9506d` (yorum), `901456e` (hybrid ön kontrolü), `4486df6` (STATUS); mutasyon kanıtı yukarıda.
- (a) Blok A bitti (15 Aralık): `6b24520` (portlar ve sahte sağlayıcılar), `7f15272` (SDK yasağı), `7a59317` (katı atıf doğrulayıcı); mutasyon çıktıları ve kayıtlı sınırlar "Blok A" bölümünde. Üretim modülü planı onaylandı ("Onaylı plan (özet)").
- (b) Sıradaki: Blok B, commit 4 (`refusal.py` ve testleri, `feat: add the refusal policy`).
- (c) Blok B commit 4 bitti (`7cda0a8`); sıradaki: commit 5 (`prompt.py` ve `parse.py`).
- (d) Commit 5 bitti (`0459bf4`); sıradaki: commit 6 (`service.py`, `Answer`/`Citation`/`Outcome`/`RefusalReason`, `disclaimer.py`).
- (e) Blok B bitti (commit 6, `e6ce2dc`); sıradaki: anlat testi (Ali) ve Blok C (commit 7a-8).
- (f) Blok C bitti (`830c9a6`, `5942973`, `fcdc900`); kritik akış inceleme notu yazıldı. Anlat testi geçti; Gün 11 kapandı. Sıradaki: Gün 12.
