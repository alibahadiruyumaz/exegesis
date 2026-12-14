# Gün 9: C (madde bazlı parça + hibrit)

Durum: açık (14 Aralık 2026). 0.–5. adımlar ve soru bazlı rapor adımı bitti; 6., 7. adımlar duruyor.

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

`dcc6cba`'ya kadar push edildi; CI #48, `dcc6cba`: success (mentor sohbetinden GitHub API ile bakıldı). CI #49, `766e507`: success (mentor sohbetinden GitHub API ile bakıldı). CI #50, `4fd6f21`: success (mentor sohbetinden bakıldı). `75dfa66` henüz push edilmedi.

`make test-model` bugün koşulmadı.

`make check` (`75dfa66` içeriği): 477 passed, 134 deselected, exit 0. `make test-integration` (aynı içerik): 122 passed, exit 0. Gerçek modelle eval koşulmadı.

## Sabitler (ölçümden önce sabitlendi, ADR-0002)
- `rrf_k` = 60, aday derinliği = 20 (her listeden), `ts_rank_cd` normalizasyonu = 1, liste ağırlıkları eşit, FTS terimleri OR.
- Eşitlik (yalnız birleşim): vektör listesindeki sıra (listede olmayan en sona), sonra `kanun_no`, `sira`.
- Dev sonuçlarına göre ayar yapılmaz. Test seti Gün 16'ya kadar ölçülmez.

## Altın set
- 45 soru: dev 27 (22 cevaplanabilir, 5 cevaplanamaz), test 18 (14 + 4). Hepsi `verified`.
- `gold_set_sha256`: `b63dcd93835e0b016c731dfc86aac715435c532c7c80f37138d50161e2009a37`.
- Gün 8 raporları eski sete aittir (`59acfeea…`); A ve B yeniden koşulacak.

## Kalan adımlar
Yeni port ve adaptör tasarımı onaylı plandadır; plan yalnızca sohbetteydi, gerekli kısmı buradadır.

**6. Gerçek koşu** (ayrı izin)
- A, B, C temiz çalışma ağacından, aynı `gold_set_sha256` ile, tek model süreciyle. C kötü çıkarsa ayar yapılmaz.
- Ön kontrol (Gün 8'deki gibi): `exegesis-db-1` `healthy`, en az 4 GiB boş bellek, başka model süreci yok.

**7. Kapanış**
- ADR-0002 `Accepted` (C sayılarıyla), `STATUS.md`, bu not, anlat testi "FTS ve vektör farkı, RRF".
- Kabul 28 ve 56 bu gün için henüz işaretlenmedi.

## Ali'nin onay şartları (14 Aralık 2026)
1. Eşitlik bozma yalnız RRF birleşiminde önce vektör sırası; ADR-0002'de gerekçesiyle; test ve E78 bunu hedefler. **Yapıldı.**
2. Altın set commit'i 2. adımdan önce; sorular gelmeden FTS koduna başlanmaz. **Yapıldı.**
3. q003 (test) / q028 (dev) notu `docs/eval/gold-set.md`'de, `split` değişmez. **Yapıldı.**
4. `hybrid` yanlılık notu aynı maddenin birden çok parçasını anar. **Yapıldı.**
5. `RetrievedChunk.score` docstring'i FTS ve RRF'yi kapsar. **Yapıldı.**
6. Soru bazlı sonuç JSON raporuna: gerçek koşudan önce, ayrı adım ve commit, testleriyle. **Yapıldı.**
7. `STATUS.md`'ye CI #46 satırı, Ali GitHub'dan teyit ettikten sonra yazılır. **Bekliyor.**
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
- CI teyidi: `213aba9` için CI #46'nın yeşil olduğu Ali'nin bildirimidir; `STATUS.md` satırı GitHub teyidini bekliyor.
- Docker Desktop ve `exegesis-db-1` plan sırasında başlatıldı ve açık bırakıldı.
