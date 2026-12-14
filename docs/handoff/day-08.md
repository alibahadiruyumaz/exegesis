# Gün 8: B (madde bazlı parça + vektör)

Durum: kapandı (14 Aralık 2026). 0.–5. adımlar ve kapanış tamam; kabul 56 ve 13 geçti.

## Yapılan
- 0. adım: `FixedChunkSearch` → `ChunkSearch` yeniden adlandırması, `63fbb6f` (`refactor:`, 7 dosya, push edildi). `make check`: 401 passed, 75 deselected, exit 0. `make test-integration` koşulmadı.
- Günün commit'leri (`git log --oneline 63fbb6f~1..HEAD`, yeniden eskiye; kapanış belgelerinin commit'i hariç):
  - `034bde7` chore: update stale comments on article embeddings and the chunk limit
  - `5e4f94f` test: assert that fixed chunking writes no article embeddings
  - `ebdccad` docs: add the day 8 fixed and article eval reports
  - `70658a5` feat: add eval --config article
  - `3cdea69` feat: add article chunk search
  - `28388cd` test: add the day 8 gold questions
  - `73ccf31` feat: embed article chunks with ingest --embed-articles
  - `14aceb8` feat: add the article embedding port and service
  - `63fbb6f` refactor: rename FixedChunkSearch to ChunkSearch

## Onaylı plan (12 Aralık 2026)
- `exegesis ingest --embed-articles`: madde parçalarını gömer; yeni tablo `chunks_sets` (`kanun_no`, `chunk_set_hash`, `embedding_model`, `embedding_revision`, `ingested_at`). Atlama: kayıt eşleşmeli ve kanunda gömmesiz parça olmamalı. Gömme girdisi yalnızca `chunk.metin`.
- `ingestion/ports.py`: `EmbeddedArticleChunk`, `StoredEmbeddingState`, `ArticleEmbeddingStore` (`stored_embedding_state`, `write_embeddings`); `ingestion/service.py`: `ingest_article_embeddings`.
- Arama: `PgVectorSearch(conn, index: ChunkIndex = ChunkIndex.FIXED)`; enum sabit SQL çifti seçer, tablo adı parametre olmaz. `sira` = kanun içinde `id` sırası. Gömmesiz parçası olan kanunun kimliği `None` (eval 5 ile çıkar).
- Eval: `--config {fixed,article}`, `retriever="vector/chunks"`, yanlılık notu config'e göre.
- Adımlar: 1 port ve servis; 2 depo ve CLI; 3 madde araması; 4 `eval --config article`; 5 gerçek koşu (ayrı izin; en az 4 GiB boş bellek, tek model süreci) ve kapanış.
- Mutant adayları: E57–E72; aşağıdaki 1. şartın mutantı ayrıca.

## Mutant numaraları (plan tablosu)
| Adım | No | Mutant |
| --- | --- | --- |
| 1 | E57 | revizyon yok sayılır |
| 1 | E58 | hash yok sayılır |
| 1 | E59 | atlamadan önce gömülür |
| 1 | E60 | sayı denetimi silinir (vektör sayısı) |
| 2 | E61 | `=` ile `fikra_no` |
| 2 | E62 | satır sayısı denetimi yok |
| 2 | E63 | NULL koşulu yok |
| 2 | E64 | transaction yok |
| 2 | E65 | bayrak yok sayılır |
| 3 | E66 | `IS NOT NULL` yok |
| 3 | E67 | eşitlikte `kanun_no` yok |
| 3 | E68 | `PARTITION BY` yok |
| 3 | E69 | yarım indekste kimlik döner |
| 4 | E70 | yanlış indeks |
| 4 | E71 | yanlış `retriever` |
| 4 | E72 | her config'e aynı not |

1. adım sonuçları (14 Aralık 2026): E57–E60, 4/4 öldü. E57 ve E58 assert ile; E59 `FailingEmbedder`'ın `EmbeddingError`'ı ile; E60 (ilk koşuda K8) assert'e ulaşmadan `zip(strict=True)`'in `ValueError`'ı ile, yani o testin assert'i kanıtlanmadı. Ek fake mutantları: K1 (parça sayısı denetimi, 1. şart) ve tekrar denetimi assert ile öldü; K2–K7 ilk koşuda öldü. Ham çıktı: `C:\dev\inceleme\mutation-output-day08-step1.txt` ve `...-step1-E57-E60.txt`. 1. şartın PostgreSQL mutantı 2. adımda.

Plandan sapma (Ali onayladı, 14 Aralık): `ingest_article_embeddings` imzasında `ingest_law`'daki gibi varsayılanlı `chunk_char_limit` parametresi var; planda yoktu.

2. adım sonuçları (14 Aralık 2026): `PostgresArticleEmbeddingStore`, `chunks_sets` tablosu ve `exegesis ingest --embed-articles`; `article_store_contract`'ın sekiz kontrolü PostgreSQL'de de koşuyor; AGENTS.md "Komutlar" güncellendi. `make check`: 424 passed, 93 deselected, exit 0 (kapsama %90,27). `make test-integration`: 81 passed, 436 deselected, exit 0. Gerçek model koşulmadı.
- Mutantlar E61–E65: 5/5 öldü; 1. şartın mutantı (Ş1, toplam parça sayısı denetimi) `DID NOT RAISE` ile, ek tekrar denetimi mutantı (Ek1) aynı şekilde öldü. E61 depo testlerinde çoğunlukla `StorageError` ile (assert'e ulaşmadan), CLI testlerinde assert ile düştü; E62 `DID NOT RAISE`, E63–E65 assert.
- Onayda eklenen senaryo testi (A `--embed-articles` → B → A → `--embed-articles`): E63 bu testte tek başına koşuldu, `assert (3, 0) == (3, 3)` ile düştü; kaynak geri alındı, test geçti.
- Ham çıktı: `C:\dev\inceleme\mutation-output-day08-step2.txt` ve `...-step2-E63.txt`.

3. adım sonuçları (14 Aralık 2026): `PgVectorSearch(conn, index: ChunkIndex = ChunkIndex.FIXED)`; arama sözleşmesi fake'te ve PostgreSQL'de iki indekste koşuyor (çok maddeli/maddesiz eşleme yalnızca fake ve sabit indekste; tek maddeli eşleme kontrolü eklendi); ret mesajı `--embed-articles`'ı da anıyor. `make check`: 427 passed, 105 deselected, exit 0 (kapsama %90,18). `make test-integration`: 93 passed, 439 deselected, exit 0. Gerçek model koşulmadı.
- Mutantlar E66–E69: 4/4 öldü. E66 assert'e ulaşmadan (`ValueError`, skor NULL) düştü; iki değişiklikli E66b aynı testin assert'ini kanıtladı. E67–E69 assert ile. Ham çıktı: `C:\dev\inceleme\mutation-output-day08-step3.txt`.

4. adım sonuçları (14 Aralık 2026): `exegesis eval --config {fixed,article}`, `retriever="vector/chunks"`, yanlılık notu config'e göre; AGENTS.md "Komutlar" güncellendi. `make check`: 430 passed, 107 deselected, exit 0 (kapsama %90,21). `make test-integration`: 95 passed, 442 deselected, exit 0. Gerçek model koşulmadı, `eval/gold_set.jsonl` değişmedi.
- Mutantlar E70–E72: 3/3 assert ile öldü. E70 yalnızca entegrasyon testlerinde (iki yön de), E71 ve E72 yalnızca birim testlerinde ölür. Ham çıktı: `C:\dev\inceleme\mutation-output-day08-step4.txt`.

## 5. adım: gerçek koşu (14 Aralık 2026)
Ali sonuçları kabul etti (14 Aralık). Ayar, parçalama ve retrieval kodu değiştirilmedi. Test seti ölçülmedi.

Ön kontrol: izlenen dosyada değişiklik yok; `exegesis-db-1` `healthy`; boş bellek 5,83 GiB; başka Python süreci yok. Altın set 35 soru (21 dev, 14 test).

### Komutlar
Hepsi `uv run --env-file .env exegesis …`.

| Komut | Özet çıktı | Çıkış | Süre |
| --- | --- | --- | --- |
| `ingest --embed-articles` | madde parçaları `skipped`, gömmeler `written`, `total laws=3 articles=268 chunks=624` | 0 | 234,6 sn |
| `eval --config fixed` | `recall@5=0.7941 mrr@5=0.6176 measured=17` | 0 | 14,9 sn |
| `eval --config article` | `recall@5=0.8235 mrr@5=0.5706 measured=17` | 0 | 14,2 sn |

### DB: madde bazlı parçalar

| Kanun | Parça | NULL gömme | Boyut |
| --- | --- | --- | --- |
| 4857 | 291 | 0 | 1024 |
| 6502 | 249 | 0 | 1024 |
| 6698 | 84 | 0 | 1024 |
| Toplam | 624 | 0 | 1024 |

`chunks_sets`: üç kanunda model `BAAI/bge-m3`, revizyon `5617a9f61b028005a4858fdac845db406aefb181`.

### Raporlar

| Alan | A (`fixed`) | B (`article`) |
| --- | --- | --- |
| dosya (`eval/reports/`, `.json` ve `.md`) | `fixed-dev-20261214T083717Z-70658a5` | `article-dev-20261214T083731Z-70658a5` |
| `split` / `k` | dev / 5 | dev / 5 |
| `retriever` | `vector/chunks_fixed` | `vector/chunks` |
| `recall_at_5` | 0.7941 | 0.8235 |
| `mrr_at_5` | 0.6176 | 0.5706 |
| ölçülen / cevaplanamaz / taslak | 17 / 4 / 0 | 17 / 4 / 0 |
| `embedding_model` | `BAAI/bge-m3` | aynı |
| `embedding_revision` | `5617a9f61b028005a4858fdac845db406aefb181` | aynı |
| `created_at` | `2026-12-14T08:37:17Z` | `2026-12-14T08:37:31Z` |
| `commit` | `70658a558a92ea87e3c709640575352e0610229f` | aynı |
| `dirty` | `false` | `false` |
| `gold_set_sha256` | `59acfeea93009f879d0d0218c345da973d0ffbcdaf0ccc16545bf19e68be371f` | aynı |

### A ile B'nin ayrışan dev soruları
Kaynak: `ab_diff.py`, repo dışında (oturumun scratchpad klasörü) geçici bir betik; kalıcı değil. İki indekste yalnızca dev sorularını salt okunur arar; ortalamaları iki raporla aynı çıktı. Raporlarda soru bazında sonuç yoktur.

"Ayrışan": sorunun Recall veya RR değeri farklı. İlk 5 soldan sağa sıralı; `+` bir parçanın birden fazla maddeye değdiğini, `*` beklenen maddeyi içeren parçayı gösterir. `kanun:` öneki olmayan numara beklenen maddenin kanunundadır.

| Soru, beklenen | A: R / RR, ilk 5 | B: R / RR, ilk 5 |
| --- | --- | --- |
| q005, 4857:53 | 1 / 0,50: 56 · 53+54* · Ek 2+Ek 3+Geçici 1 · 52+53* · 27+28+29 | 1 / 1: 53* · 56 · 55 · 56 · 27 |
| q006, 4857:34 | 1 / 0,25: 25+26 · 20+21 · 24+25 · 32+33+34+35* · 24+25 | 1 / 0,33: 21 · 24 · 34* · Geçici 10 · 21 |
| q008, 6502:48 | 0 / 0: 11 · 15 · 9+10 · 47 · 11+12+13 | 1 / 0,33: 45 · 47/A · 48* · 47 · 10 |
| q009, 6502:15 | 1 / 1: 15* · 14+15* · 11 · 11 · 77 | 1 / 0,25: 11 · 11 · 11 · 15* · 4857:41 |
| q011, 6698:13 | 1 / 1: 13+14+15* · 12+13* · 6502:45+46+47 · 6502:44+45 · 4857:92+93 | 1 / 0,33: 6502:45 · 4857:32 · 13* · 14 · 4857:46 |
| q016, 4857:22 | 1 / 0,25: 31+32 · 5+6 · 101+102 · 22+23* · 28+29 | 1 / 1: 22* · 41 · 100 · 17 · 112 |
| q018, 6502:54 | 0 / 0: 77 · 76+77 · 77 · 77 · 4857:101+102 | 1 / 1: 54* · 4 · 77 · 11 · 4857:102 |
| q019, 6502:6 | 1 / 1: 5+6* · 8+9+10 · 7+8 · 10+11 · 11 | 1 / 0,25: 11 · 80 · 4857:32 · 6* · 8 |
| q026, 4857:24 | 1 / 1: 24+25* · 23+24* · 25 · 25+26+27 · 22+23 | 0 / 0: 25 · 41 · 22 · 25 · 17 |
| q027, 4857:63 | 1 / 0,25: 40+41 · 41 · 41+42 · 63+64* · 71 | 1 / 0,20: 14 · 41 · 41 · 41 · 63* |
| q028, 6502:8 ve 6502:11 | 0,5 / 0,25: 77 · 6698:18 · 73/A+74 · 10+11* · 11* | 0 / 0: 4857:41 · 6698:18 · 4857:41 · 4857:17 · 4857:17 |

Aynı sonuç veren 6 soru: q001, q004, q017, q029, q030 (R=1, RR=1) ve q020 (R=0, RR=0).

### Yorum
- B'nin Recall@5 farkı net yarım soru (+0,029): q008 ve q018 kazanıldı, q026 tamamen, q028 yarım kaybedildi.
- RR'de B 5 soruda, A 6 soruda önde.
- n=17 ile bu farklar bir üstünlük iddiasına yetmez.
- MRR düşüşünün nedeni sınanmadı. Gözlem: B'de aynı maddenin parçaları ilk 5'te birkaç yer tutabiliyor (q009'da 11, q027'de 41 üçer kez); bunun neden olduğu doğrulanmadı.

## Onay şartları
1. `write_embeddings`, kanunun DB'deki toplam `chunks` sayısı parça sayısına eşit değilse de `StorageError` verip geri alır; önce test ve mutant.
2. `--chunking fixed` ve `--embed-articles` bağımsız çalışır (madde parçaları, madde gömmeleri, sabit parçalar; tek gömücü; bir adım düşerse öncekiler yazılmış kalır); test 2. adımda.
3. Başlıklı varyantın ertelenmesi gerekçesiyle ADR-0006 ekine yazılır; `ChunkSearch` yeni adı da orada anılır. Aynı eke ayrıca yazılacak (14 Aralık): (a) `chunks_sets` tablosu; (b) çıkış kodu 4 artık `--embed-articles`'ı da kapsıyor (ADR-0006 "CLI çıkış kodları" satırı bugün yalnızca `--chunking fixed` diyor).
4. 10 yeni soru (Ali yazar ve doğrular) ilk B koşusundan önce `eval/gold_set.jsonl`'ye girer; A ve B aynı `gold_set_sha256` ile koşulur; yetişmezse koşmadan önce Ali'ye sorulur.
5. Gün kapanışından önce bağımsız `reviewer` ajanı diff'i inceler (kabul 13).
- 5. adım: A ve B aynı çalışma kopyasından, aynı `gold_set_sha256` ile koşulacak.

## Reviewer (onay şartı 5, kabul 13; 14 Aralık 2026)
Salt okunur `reviewer` ajanı `63fbb6f..ebdccad` farkını `spec.md`, `AGENTS.md`, ADR-0006, `docs/kabul-kriterleri.md` ve beş onay şartına göre inceledi. Komut çalıştırmadı; `.env` okumadı, dosya değiştirmedi (ajanın beyanı).

Sonuç: bloklayıcı bulgu yok, 2 önemli, 5 küçük. Şart 1, 2 (test boşluğuyla), 4 karşılandı; şart 3 inceleme anında karşılanmamıştı (ek sonradan yazıldı, reviewer görmedi); şart 5 bu inceleme.

| No | Önem | Bulgu | Durum |
| --- | --- | --- | --- |
| Ö1 | önemli | Yalnızca `--chunking fixed` koşusunun madde gömmesi yazmadığını sınayan test yok (`tests/integration/test_ingest_fixed.py:90-142`, `cli.py:305`). Mutantın hayatta kaldığı okumaya dayanır, koşulmadı. | kapandı: `test_fixed_chunking_also_writes_article_chunks` gömülü madde parçası 0 ve `chunks_sets` boş assert ediyor; E73 assert ile öldü |
| Ö2 | önemli | `spec.md` izlenebilirlik tablosu FR-1 (satır 99) ve FR-8 (satır 106) eski; yeni testler tabloda yok (kabul 19). | kapandı: FR-1 yeni testlerle güncellendi (Tamam), FR-8 güncellendi (Kısmi) |
| K1 | küçük | ADR-0006'da eskiyen satırlar: 17-18, 19, 34, 44, 72, 85, 88, 93, 106, 112, 113. | kapandı: ADR-0006 14 Aralık eki (17-18, 19, 88, 93, 106 dahil) |
| K2 | küçük | `schema.sql:19` yorumu "Day 7" diyor. | kapandı: `schema.sql:19` ve `chunker.py:11` yorumları düzeltildi |
| K3 | küçük | Gün 8 sonrası hiç `ingest` koşmamış veritabanında `eval --config article` 5 yerine 3 döner (`chunks_sets` yok). | not edildi: ADR-0006 eki, bilinen sınır (koşulmadı) |
| K4 | küçük | `article` yanlılık notundaki "uzun madde birden çok yer tutabilir" bilgisi `docs/eval/gold-set.md` "Bilinen yanlılık"ta ve A raporunun notunda yok; yalnızca B raporunda var (14 Aralık'ta iki `.md` raporunda arandı). | kapandı: cümle `docs/eval/gold-set.md` "Bilinen yanlılık"a eklendi |
| K5 | küçük | A/B soru bazlı tablo repo dışı `ab_diff.py`'den; repodan yeniden üretilemez. | kabul edilen sınır |

Reviewer'ın doğrulayamadıklarından sonradan bakılanlar (14 Aralık): `63fbb6f`..`ebdccad` CI koşuları `success` (`ebdccad`: koşu 49246903440, check, security, integration); `eval/gold_set.jsonl` SHA-256'sı diskte ve `HEAD`'de raporlardaki `59acfeea…` ile aynı.

Kabul 13: **geçti** (bağımsız inceleme yapıldı; iki önemli bulgu kapandı, küçükler yukarıdaki gibi işlendi). Düzeltmeler `reviewer` ajanına yeniden inceletilmedi.
Kabul 56: geçti (`eval/reports/fixed-dev-20261214T083717Z-70658a5.json`, `eval/reports/article-dev-20261214T083731Z-70658a5.json`).

## E73 (Ö1)
Mutant: `cli.py` `_ingest` döngüsünde `if embed_articles:` → `if embed_articles or chunking == CHUNKING_FIXED:`. `test_fixed_chunking_also_writes_article_chunks` `assert (3,) == (0,)` ile düştü (çıkış 1); mutant geri alınınca geçti (çıkış 0). `chunks_sets` assert'ine sıra gelmedi, yani o assert bu mutantla ayrıca kanıtlanmadı. Ham çıktı: `C:\dev\inceleme\mutation-output-day08-E73.txt`.

Kapanış içeriğinde `make check`: 430 passed, 107 deselected, exit 0 (kapsama %90,21). `make test-integration`: 95 passed, 442 deselected, exit 0. Test sayısı değişmedi; assert'ler mevcut teste eklendi.

## Kabul edilen sınır
Eval raporlarında soru bazlı sonuç yok. "A ile B'nin ayrışan dev soruları" tablosu repo dışındaki geçici `ab_diff.py` betiğinden gelir ve repodan yeniden üretilemez (K5).

## Anlat testi
"Parçalama retrieval'ı nasıl etkiler": iki düzeltme turu ve ipucuyla geçti. Cevaplar:

Parça: 1500 karakterin altındaki bir madde tek parça olarak kaydedilir. 1500 karakteri aşan maddeler fıkralara bölünür. Bentler ise bağlı oldukları fıkrayla aynı parçada kalır. Bu nedenle 268 kanun maddesinden 624 parça oluşmuştur.

Recall/MRR: q009, A ve B'nin Recall değerleri aynı olduğu için Recall ortalamasını etkilemez; ancak B'nin RR değeri daha düşük olduğundan B'nin MRR ortalamasını aşağı çeker. q018 ise A'da bulunmayan doğru sonucu B'de bulduğu için B'nin hem Recall hem MRR ortalamasını yükseltir.

Neden B daha iyi denemez: A ve B'yi değiştirmeden, birbirinden bağımsız ve temsil gücü yüksek yeni dev sorularının sayısını artırarak farkın rastlantısal olup olmadığını daha iyi değerlendirebiliriz.

## Sıradaki
Gün 9: C (hibrit). 1500 eşiği ve başlıklı varyant Gün 10'a kaldı (ADR-0006, 14 Aralık eki).
