# Gün 9: C (madde bazlı parça + hibrit)

Durum: kapandı (14 Aralık 2026). 0.–7. adımlar ve soru bazlı rapor adımı bitti; kabul 28 ve 56 geçti.

## Anlat testi
"FTS ve vektör farkı, RRF": geçti (14 Aralık, iki düzeltme turu ve ipucuyla).

## Biten adımlar
| Adım | İçerik | Commit |
| --- | --- | --- |
| 0 | ADR-0002 hibrit eki (`Proposed`), koddan ve ölçümden önce | `49c72db` |
| 5 | 10 soru (q036–q045, `day-09`), q003/q028 notu; 2. adımın önüne alındı | `d52642c` |
| 1 | RRF saf fonksiyonu (`retrieval/fusion.py`), `RetrievedChunk.score` docstring'i | `c08028e` |
| 1 | ADR-0002: ulaşılamayan eşitlik adımı notu | `4142937` |
| 2 | `TextSearch` portu, bellek içi fake, ortak sözleşme, `PostgresTextSearch` | `628627b` |
| 3 | `HybridRetriever` (`retrieval/hybrid.py`): her listeden 20 aday, `rrf_k`=60, hata yutulmaz | `b6d850c` |
| 4 | `eval --config hybrid`, retriever adı `hybrid/chunks(rrf_k=60,depth=20)`, C'nin yanlılık notu, `AGENTS.md`, `spec.md` FR-3 ve FR-8 | `4d83c86` |
| Soru bazlı | JSON raporunda `questions`: ölçülen her dev sorusu için kimlik, Recall@5, RR@5, ilk 5 parçanın maddeleri (sıra korunur); test sorusu girmez, Markdown değişmedi | `75dfa66` |
| 6 | Gerçek koşu: A, B, C dev ölçümü (ayrı izinle), ardından salt okunur teşhis | `4d80e3d` (raporlar) |
| 7 | Kapanış dokümanları: ADR-0002 `Accepted`, bu not, `STATUS.md`, `spec.md` FR-3 ve FR-8 | bu notun commit'i |

CI (`gh run list`, 14 Aralık 2026): #46 `213aba9`, #47 `5f81fea`, #48 `dcc6cba`, #49 `766e507`, #50 `4fd6f21`, #51 `0dd6a76`, #52 `4d80e3d`, hepsi success. `75dfa66` için ayrı koşu listede yok; `0dd6a76` onu kapsar.

`make test-model` bugün koşulmadı.

`make check` (`4d80e3d` içeriği): 477 passed, 134 deselected, exit 0. `make test-integration` (`75dfa66` içeriği; sonrasında kod değişmedi): 122 passed, exit 0.

## 6. adım: gerçek koşu
Ön kontrol: `git status -sb` temiz, `HEAD` = `origin/main` = `0dd6a76`; `exegesis-db-1` healthy; boş bellek 5,01 GiB; python süreci yok; `chunks` 624, `chunks_fixed` 356, NULL gömme 0 (salt okunur sayım).

| Config | Çıkış | Süre | Recall@5 | MRR@5 | Rapor (`eval/reports/`) |
| --- | --- | --- | --- | --- | --- |
| `fixed` (A) | 0 | 38,8 sn | 0.7955 | 0.6288 | `fixed-dev-20261214T152844Z-0dd6a76.{json,md}` |
| `article` (B) | 0 | 16,3 sn | 0.7955 | 0.6227 | `article-dev-20261214T153216Z-0dd6a76.{json,md}` |
| `hybrid` (C) | 0 | 18,0 sn | 0.6136 | 0.4386 | `hybrid-dev-20261214T153238Z-0dd6a76.{json,md}` |

Üçünde de commit `0dd6a76`, `dirty: false`, `gold_set_sha256` `b63dcd93…`, ölçülen 22, cevaplanamaz 5, taslak 0. Ayar yapılmadı, yeniden koşulmadı, test seti ölçülmedi.

Teşhis (22/22 uyum, dört sorunun sıraları ve yorum sınırları): ADR-0002 "Hibrit arama sonucu" eki. Betik `C:\dev\inceleme\diag_day09_hybrid.py`, çıktı `C:\dev\inceleme\diag-day09-hybrid-output.txt` (repo dışı); çıkış 0, 34,2 sn, salt okunur bağlantı. Altın set yükleyicisi dosyanın tamamını ayrıştırdı; betik test sorularını eledi, aramadı ve basmadı.

## Kabul kanıtı
- Kabul 28: **geçti**. `docs/adr/` altında `0001-madde-bazli-parcalama.md`, `0002-hibrit-arama-ve-embedding-modeli.md`, `0006-katmanlar-ve-depo-arayuzu.md`; üçünde de `Durum: Accepted`.
- Kabul 56: **geçti**. Yukarıdaki üç raporda `recall_at_5` ve `mrr_at_5`.

## Gün 10 adayları (yalnız liste, uygulanmadı)
Önceden kayıtlı:
- Başlığın gömme girdisine eklenmesi (ADR-0006, 14 Aralık eki).
- 1500 karakter eşiği ve uzun parçalar (ADR-0006).
- Altın set 50 soruya tamamlanır ve dondurulur; A/B/C dev sette yeniden ölçülür (`ROADMAP.md`).
- Ürünün varsayılan retriever'ının seçilmesi (ADR-0002).

Teşhisten çıkan incelemeler. ADR-0002 sabitlerin değişmeyeceğini ve C için stopword listesi eklenmediğini söyler; bunlardan biri denenecekse önce yeni bir karar gerekir:
- Çok parçada geçen köklerin (`bir`, `iş`, `kişisel`) FTS listesine etkisi.
- Türkçe kökleme tutarsızlığı (`izin`/`izni`, `para`/`par`).
- Soru dili ile kanun dili arasındaki kelime farkı.

## Sabitler (ölçümden önce sabitlendi, ADR-0002)
- `rrf_k` = 60, aday derinliği = 20 (her listeden), `ts_rank_cd` normalizasyonu = 1, liste ağırlıkları eşit, FTS terimleri OR.
- Eşitlik (yalnız birleşim): vektör listesindeki sıra (listede olmayan en sona), sonra `kanun_no`, `sira`.
- Dev sonuçlarına göre ayar yapılmaz. Test seti Gün 16'ya kadar ölçülmez.

## Altın set
- 45 soru: dev 27 (22 cevaplanabilir, 5 cevaplanamaz), test 18 (14 + 4). Hepsi `verified`.
- `gold_set_sha256`: `b63dcd93835e0b016c731dfc86aac715435c532c7c80f37138d50161e2009a37`.
- Gün 8 raporları eski sete aittir (`59acfeea…`); A ve B bu setle yeniden koşuldu (6. adım).

## Ali'nin onay şartları (14 Aralık 2026)
1. Eşitlik bozma yalnız RRF birleşiminde önce vektör sırası; ADR-0002'de gerekçesiyle; test ve E78 bunu hedefler. **Yapıldı.**
2. Altın set commit'i 2. adımdan önce; sorular gelmeden FTS koduna başlanmaz. **Yapıldı.**
3. q003 (test) / q028 (dev) notu `docs/eval/gold-set.md`'de, `split` değişmez. **Yapıldı.**
4. `hybrid` yanlılık notu aynı maddenin birden çok parçasını anar. **Yapıldı.**
5. `RetrievedChunk.score` docstring'i FTS ve RRF'yi kapsar. **Yapıldı.**
6. Soru bazlı sonuç JSON raporuna: gerçek koşudan önce, ayrı adım ve commit, testleriyle. **Yapıldı.**
7. `STATUS.md`'ye CI #46 satırı, Ali GitHub'dan teyit ettikten sonra yazılır. **Yapıldı.**
8. Commit: Conventional Commits konu, boş satır, `Co-Authored-By`. Push yok.
9. Plan modunda Docker başlatmak gibi durum değiştiren işlerden önce onay istenir.

Ayrıca: her adımın sonunda durulur; `git status --short`, tam diff ve `make check` özeti verilir; commit onaydan sonra.

## Mutantlar
Kural: Mutant ancak çıktıda gerçek FAILED satırı varsa VE düşme nedeni mutantın amaçlamadığı bir hata değilse (NameError, ImportError, SyntaxError, TypeError vb. sayımı 0) öldü sayılır; betik sys.executable kullanır ve geri alınan kaynakta testlerin geçtiğini gösterir. (Gün 9'da iki olayda sahte 'öldü' görüldü.)

1. adım (14 Aralık), ham çıktı `C:\dev\inceleme\mutation-output-day09-step1.txt`:

| No | Mutant | Sonuç |
| --- | --- | --- |
| E74 | sıra 0'dan başlar | öldü (5 test) |
| E75 | `rrf_k` yok sayılır | öldü (`test_uses_the_given_rrf_constant`) |
| E77 | skorlar toplanmaz, en büyüğü alınır | öldü (2 test) |
| E78 | vektör sırasıyla eşitlik bozma yok | öldü (3 test) |
| Ek1 | `kanun_no`, `sira` adımı yok | yaşadı, eşdeğer (ulaşılamaz) |

2. adım (14 Aralık), ham çıktı `C:\dev\inceleme\mutation-output-day09-step2.txt` (kırmızı koşu: `red-day09-step2.txt`, 8 birim ve 21 entegrasyon testi `NotImplementedError` ile):

| No | Mutant | Sonuç |
| --- | --- | --- |
| E80 | OR yerine AND | öldü (8 test) |
| E81 | `turkish` yerine `simple` | öldü (2 test) |
| E82 | `sira` filtreden sonra numaralanır | öldü (3 test) |
| E83 | FTS sırası artan | öldü (3 test) |
| E84 | `@@` koşulu yok | öldü (11 test) |
| E85 | uzunluk normalizasyonu yok | öldü (`test_ranks_the_shorter_of_two_equal_matches_first`) |
| Ek2 | eşitlikte `kanun_no, sira` yok | öldü (`test_orders_more_ties_than_k_by_law_then_position`) |

- Ek2 ilk koşuda yaşadı; 40 eşit skorlu parça ve `k=3` testi eklendi. Testin mutantı yakalaması PostgreSQL'in top-k sıralamasına dayanır; doğru sorgunun sonucu buna bağlı değildir.
- Ek2'nin ara koşusundaki "öldü" sahteydi (testte eksik import, `NameError`); import eklenip bütün mutantlar yeniden koşuldu. Son çıktıda `NameError`, `ImportError`, `SyntaxError`, `TypeError`, `ProgrammingError`: 0.

3. adım (14 Aralık), ham çıktı `C:\dev\inceleme\mutation-output-day09-step3.txt` (kırmızı koşu: `red-day09-step3.txt`, 12 birim testi iskelet yüzünden başarısız):

| No | Mutant | Sonuç |
| --- | --- | --- |
| E76 | FTS listesi birleşime girmez | öldü (4 test) |
| E79 | iki aramada da derinlik yerine `k` | öldü (4 test) |
| E79a | yalnız vektör aramasında derinlik yerine `k` | öldü (4 test) |
| E79b | yalnız metin aramasında derinlik yerine `k` | öldü (2 test) |
| Ek3 | metin araması hatası yutulur, yalnız vektöre düşülür | öldü (`test_passes_a_text_search_error_through_without_vector_only_results`) |

- İlk mutant koşusu E76'dan sonra betiğin yazdırma hatasıyla (`UnicodeEncodeError`, cp1254) durdu; UTF-8 ile beş mutant baştan koşuldu. Son çıktıda `NameError`, `ImportError`, `SyntaxError`, `TypeError`, `AttributeError`: 0.

4. adım (14 Aralık), ham çıktı `C:\dev\inceleme\mutation-output-day09-step4.txt`, betik `mutate_day09_step4.py` (kırmızı koşu: `red-day09-step4.txt`, iskelet üzerinde 8 birim ve 5 entegrasyon testi düştü: `NotImplementedError` 9, `KeyError` 4):

| No | Mutant | Sonuç |
| --- | --- | --- |
| E86 | `hybrid` config'i yalnız vektör kullanır | öldü (2 test: birim ve entegrasyon) |
| E87 | `hybrid` `article` notunu yazar | öldü (2 test) |
| E87b | `hybrid` `fixed` notunu yazar | öldü (2 test) |
| Ek4 | `eval` yazılabilir bağlanır | öldü (`test_hybrid_eval_reads_through_a_read_only_connection`) |

- İlk koşu geçersizdi: betik `python` adıyla pytest'i olmayan sistem Python'ını çağırdı ve dört mutantı da "öldü" yazdı; geri alınan kaynakta da çıkış 1 görüldü. `sys.executable` ve `FAILED` satırı koşuluyla baştan koşuldu; geri alınan kaynakta 67 passed. Son çıktıda mutantların hata adı sayımı (`NameError`, `ImportError`, `SyntaxError`, `TypeError`, `AttributeError`, `ProgrammingError`, `ValueError`, `KeyError`, `NotImplementedError`): 0.

Soru bazlı adım (14 Aralık), ham çıktı `C:\dev\inceleme\mutation-output-day09-questions.txt`, betik `mutate_day09_questions.py` (kırmızı koşu: `red-day09-questions.txt`, 9 test `questions` alanı olmadığı için düştü):

| No | Mutant | Sonuç |
| --- | --- | --- |
| E88 | test sorusu da listelenir | öldü (`test_report_json_never_carries_a_test_question_even_when_that_split_is_measured`) |
| E89 | ilk `k` yerine bütün parçalar listelenir | öldü (`test_report_json_lists_no_more_than_k_chunks_of_a_question`) |
| E90 | parça sırası ters | öldü (3 test) |
| E91 | maddesiz parça atılır | öldü (1 test) |
| E92 | parçanın yalnız ilk maddesi yazılır | öldü (1 test) |
| E93 | Recall ile RR yer değiştirir | öldü (3 test) |
| E94 | soru değerleri 4 haneye yuvarlanır | öldü (2 test) |
| E95 | ölçülmeyen dev soruları 0 ile listelenir | öldü (`test_report_json_lists_measured_questions_only`) |
| E96 | soru sırası ters | öldü (5 test) |
| E97 | rapordaki Recall soru değerlerinin ortalaması değil (medyan) | öldü (7 test) |
| E98 | rapordaki MRR soru değerlerinin ortalaması değil (medyan) | öldü (8 test) |
| E99 | rapor soru sonuçlarını atar | öldü (8 test) |

- E99'un ilk koşusu geçersizdi: bir test boş listeyi açarken `assert` yerine `ValueError` ile düşüyordu. Test `assert` ile düşecek hale getirildi ve 12 mutant baştan koşuldu. Son çıktıda `NameError`, `ImportError`, `SyntaxError`, `TypeError`, `AttributeError`: 0; geri alınan kaynakta 76 passed.
- Sınır: test seti de ölçülürse `questions` yalnız dev sorularını içerir; ortalaması rapordaki Recall@5 ve MRR@5'e eşit olmaz. Bugünkü CLI yalnız dev ölçer.

## Bulgu: Türkçe kökleyici (`turkish` yapılandırması)
- `plainto_tsquery('turkish', …)` ile: `izin` → `iz`, `izni` → `izni`, `izinler` → `izin`. Üç biçim birbiriyle eşleşmez. `işçi`, `işçinin`, `işçiler`, `işçilerin` → `işçi`.
- `ne`, `mi`, `bir` durak kelime sayılmıyor; OR aramada alakasız parçaları listeye sokabilir.
- `e-posta` → `'e-pos'`, `'e'`, `'pos'`; OR aramada `e` ve `pos` tek başına eşleşir (`e` bent harfleriyle de eşleşebilir; bu son kısım ölçülmedi). Dev sorularında `<->` yok (27'de 0).
- Ölçümden önce ayar yapılmadı (ADR-0002). C sonuçları yorumlanırken ve anlat testinde kullanılacak.

## Açık konular
- Ürünün varsayılan retriever'ı seçilmedi (ADR-0002).
- Docker Desktop ve `exegesis-db-1` plan sırasında başlatıldı ve açık bırakıldı.
