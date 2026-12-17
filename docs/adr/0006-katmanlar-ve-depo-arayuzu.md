# ADR-0006: Katmanlar ve parça deposu arayüzü

Durum: Accepted
Tarih: 5 Aralık 2026

## Bağlam
Ingest, parçaları PostgreSQL'e yazar (`spec.md` FR-1, FR-2). Kabul 42, iç katmanların dış çerçevelere bağımlı olmamasını ve bunun bir mimari kural aracıyla doğrulanmasını; kabul 43, arayüzün altyapı yerine iç katmanda tanımlanmasını ister. `AGENTS.md`: bağımlılık yönü içe doğrudur, SQL her zaman parametrelidir, istemciye stack trace sızmaz.

## Karar

### Katmanlar
- Sıra (üstten alta): `cli | api`, `infrastructure`, `evaluation`, `generation`, `retrieval`, `ingestion`. Üst katman alttakini import edebilir, tersi yasaktır.
- `cli` ve `api` aynı katmanda bağımsız kardeştir (composition root): birbirini import etmez. Somut depoyu (`PostgresChunkStore`) yalnızca `cli.py` kurar.
- `infrastructure` (PostgreSQL adaptörü) `ingestion`'ın port ve modellerini kullanır; `ingestion` `infrastructure`'ı bilmez.

### Port ve adaptör
- Port: `ChunkStore` (`typing.Protocol`, `ingestion/ports.py`); metotlar `stored_hashes`, `replace_law`, `update_law_metadata`; dönüş verisi `StoredHashes`; hata türü `StorageError` (aynı dosyada).
- Adaptör: `PostgresChunkStore` (`infrastructure/postgres.py`), psycopg 3. Bağlantı autocommit; yazan metotlar kendi `conn.transaction()` bloğundadır, hata olursa o kanunun eski parçaları ve `laws` satırı değişmeden kalır.
- Şema `infrastructure/schema.sql`'dedir ve her çalıştırmada uygulanır (`CREATE ... IF NOT EXISTS`). `chunks` tekilliği `UNIQUE NULLS NOT DISTINCT (kanun_no, madde_no, fikra_no)`; `embedding vector(1024)` Gün 8'e kadar (B ile) NULL.
- Kanun düzeyindeki metaveri (`kanun_adi`, `resmi_gazete_tarihi`, `kaynak_tarihi`) yalnızca `laws` tablosunda tutulur; parça satırında kopyası yoktur, okurken `kanun_no` üzerinden JOIN ile gelir.
- Tüm sorgular sabit SQL + ayrı değer demetiyle çalışır (`%s`); ruff `S608` açıktır.

### Sürücü hatalarının sarılması
- psycopg hataları `infrastructure/postgres.py` içinde `StorageError`'a (`ingestion/ports.py`) çevrilir: sabit metin + sürücü hata sınıfının adı + varsa SQLSTATE; sunucunun hata metni taşınmaz. Özgün hata `from None` ile bastırılır, çevirme transaction bloğunun dışındadır.
- Gerekçe: libpq'nun bağlantı hata metni bağlantı dizesini, parola dahil, içerebiliyordu; bu durum kırmızı/yeşil testle gösterildi (`tests/unit/test_postgres_connect.py`). `test_storage_error_hides_server_text_when_query_fails` sorgu hatasında sunucu metninin mesaja girmediğini gerçek PostgreSQL'de doğrular.
- `cli.py` psycopg import etmez; depo hatası olarak yalnızca `StorageError`'ı yakalar ve onu `ingestion/ports.py`'den alır. (11 Aralık 2026'da güncellendi: çıkış kodu 4)
- (7 Aralık, reviewer bulgu 5) `StorageError` `infrastructure/postgres.py`'den `ingestion/ports.py`'ye taşındı. Gerekçe: depo hatası port sözleşmesinin parçasıdır; port'u uygulayan her adaptör aynı hatayı fırlatır ve hatayı yakalayan katman altyapıya bağımlı olmaz. Yön: dış katman (`infrastructure`) iç katmanı (`ingestion`) import eder; bağımlılık içe doğru. Alternatif (sınıfı altyapıda bırakıp bu kararı yazmak) reddedildi: `ChunkStore`'un hata sözleşmesi port dosyasında görünmezdi.

### CLI çıkış kodları (`exegesis ingest` ve `exegesis eval`)
- 0: başarı.
- 1: `ingest`: manifest, metin veya ayrıştırma hatası (`SourceError`, `ParseError`). `eval`: altın set okunamadı (`GoldSetError`, `OSError`), ölçülecek soru yok (`EvalError`) veya rapor yazılamadı (`ReportError`).
- 2: kullanım hatası veya `EXEGESIS_DATABASE_URL` tanımsız/boş.
- 3: veritabanı hatası (`StorageError`).
- 4: gömme hatası (`EmbeddingError`); `ingest`'te yalnızca `--chunking fixed`. (11 Aralık 2026'da güncellendi: çıkış kodu 4)
- 5: yalnızca `eval`: indeks aranamıyor (`RetrievalError`). (11 Aralık 2026'da güncellendi: `eval` ve çıkış kodu 5)
- Uygulama hataları (1, 3, 4, 5 ve URL eksikliği) stderr'e `error: ...` biçiminde tek log satırı olarak yazılır, traceback basılmaz (`cli.py`). (11 Aralık 2026'da güncellendi: çıkış kodu 4)
- Alt komut eksik veya hatalıysa argparse kendi kullanım mesajını basar ve 2 ile çıkar.

### Idempotency
- `laws` her kanun için `text_sha256` (normalize metnin hash'i) ve `chunk_set_hash` (sıralı parçaların `madde_no`, `fikra_no`, `bolum`, `metin_hash` dörtlülerinden hesaplanan SHA-256) tutar.
- İkisi de kayıtlı değerle aynıysa parçalara dokunulmaz; biri farklıysa o kanunun parçaları tek transaction'da silinip yeniden yazılır (`written`).
- Parçalar aynıysa `kanun_adi`, `resmi_gazete_tarihi`, `kaynak_tarihi`, `chunk_char_limit` `IS DISTINCT FROM` korumalı `UPDATE` ile eşitlenir: satır değiştiyse `metadata_updated`, değişmediyse `skipped`.
- Sürüm numarası yerine çıktı hash'i: parser, parçalayıcı veya eşik değişikliği elle sürüm artırmadan yakalanır. Bedeli, atlanacak kanunun da ayrıştırılıp parçalanmasıdır.
- Parça eşiği 1500 karakterdir (geçici; Gün 8'de değerlendirilecek).

### Mimari kural denetimi (import-linter 2.17)
- `pyproject.toml` `[tool.importlinter]`, `include_external_packages = true`.
- "Layers point inward" (`layers`): `containers = ["exegesis"]`, yukarıdaki sıra, `exhaustive = true` (`exegesis`'in her doğrudan alt modülü veya paketi listede olmalı).
- "Core does not import frameworks or drivers" (`forbidden`): `ingestion`, `retrieval`, `generation`, `evaluation` → `psycopg`, `fastapi`, `uvicorn` yasak; dolaylı zincir de yasaktır (`allow_indirect_imports` varsayılanı).
  - Ek (16 Aralık 2026): `7f15272` ile `anthropic` ve `openai` eklendi. `de55b3a` (9 Aralık 2026) ile eklenmiş olan `sentence_transformers`, `torch`, `transformers` ve `huggingface_hub` de listededir; güncel liste `pyproject.toml` `forbidden_modules`'tedir.
- `make arch` (`lint-imports --no-cache`), `make check`'in ve CI `check` işinin adımıdır.
- Mutasyon kanıtı (4 Aralık, scratchpad'deki ayrı klonda):
  - M1, `ingestion/service.py`'ye `import psycopg`: yasak sözleşmesi BROKEN (`exegesis.ingestion.service -> psycopg`), katman KEPT, exit 1.
  - M2, aynı dosyaya `import exegesis.infrastructure.postgres`: iki sözleşme de BROKEN (katman ihlali ve dolaylı psycopg zinciri), exit 1.
  - M3, `src/exegesis/stray.py`: katman sözleşmesi BROKEN ("not listed as layers: exegesis.stray"), exit 1.
  - Her mutasyon geri alındıktan sonra 2 kept, exit 0. CI #9'da (`6c3ab20`) "Contracts: 2 kept, 0 broken."

### Parçalama kuralları (ADR-0001'i daraltır)
- `fikra_no` "(n) " önekinden türetilir; atlayan numaralar korunur, `(2) ila (5)` aralığında ilk sayı alınır, aynı maddede yinelenen önek `ParseError`'dır.
- Hiç önek olmayan maddede 1 tabanlı sıra kullanılır; ancak baştaki öğe yalnızca işaret satırıysa (`Değişik`, `Ek`, `Mülga`, `İptal`) sıraya katılmaz, sonraki öğeyle birlikte fıkra 1 olur. Tek öğeli işaret maddesi (ör. mülga madde) tek parça kalır. Ortadaki işaret satırı kendi numarasını tutar.

### Test dublörleri (ek, 7 Aralık 2026; bağımsız inceleme bulgu 2)
- Kendi port'larımız (`ChunkStore`) için bellek içi fake serbesttir: port'u gerçekten uygulayan, durumu tutan bir sınıf; test, çağrı sırasını değil sonuç durumunu doğrular.
- Mock (çağrı kaydı ve doğrulaması) yalnızca LLM sağlayıcı sınırında kullanılır (`AGENTS.md` "Test kuralları").
- `tests/unit/test_ingest_service.py:27`'deki `cast(ChunkStore, object())` fake veya mock değildir: depoya hiç dokunulmadığını doğrulayan bir nöbetçidir (herhangi bir erişim `AttributeError` ile testi düşürür), bu yüzden kurala aykırı değildir.
- `ingest_law`'un üç karar dalı (`written`, `metadata_updated`, `skipped`) Gün 6'ya kadar yalnızca entegrasyon testlerinde çalışıyordu; fake ile birim testleri Gün 6'da yazıldı (`1b6a936`, `tests/unit/test_ingest_service.py`).

### Sabit parçaların depolanması ve başlık konusu (ek, 9 Aralık 2026)
- Karar: Sabit boy parçalar (A yapılandırması, baseline) `chunks` tablosuna yazılmaz; ayrı bir `chunks_fixed` tablosuna yazılır. `chunks` tablosuna, onun `UNIQUE NULLS NOT DISTINCT (kanun_no, madde_no, fikra_no)` kısıtına ve ingest'in idempotency koduna dokunulmaz. Tablo `CREATE TABLE IF NOT EXISTS` ile eklenir; göç aracı gerekmez. Sütunlar, pencere parametreleri ve atlama anahtarı uygulama değişikliğinde `schema.sql` ile birlikte belirlenir.
- Gerekçe: Sabit boy bir parça birden çok maddeye değebilir (`RetrievedChunk.articles`; `docs/eval/gold-set.md` "Bilinen yanlılık"). `madde_no` ve `fikra_no` tek değerli sütunlardır ve bu yapıya sığmaz.
- Reddedilen alternatif: `chunks.parcalama` sütunu (`'madde'`, `'sabit'`). Bu seçenek `ALTER TABLE` göçü, sabit parçada `madde_no`/`fikra_no` için NULL ve ek bir `sira` sütunu, tekillik kısıtının stratejiye göre kısmi indekslere bölünmesi ve atlama durumunun `(kanun_no, parcalama)` anahtarına taşınması demektir; mevcut ingest kodunu ve entegrasyon testlerini etkiler. Kazancı (A ve B/C için tek tablo) küçüktür, çünkü iki yapılandırma için zaten ayrı retriever sorgusu gerekir.
- Bedel: İki tablo ve iki retriever sorgusu.
- Başlık: Madde başlığının embedding girdisine eklenmesi Gün 7'den Gün 8'e alındı ve B (madde bazlı + vektör) ile birlikte, başlıksız ve başlıklı, dev sette ölçülür. Gerekçe: konu bölünen madde bazlı parçalarla ilgilidir; A'ya başlık eklemek baseline'ın tanımını değiştirir ve A ile B'nin tek değişkende (parçalama) ayrılmasını bozar. Başlık eklenirse `Article`'a başlık alanı eklenir ve `metin_hash` tanımı yeniden ele alınır (ADR-0001).

### Sabit parça şeması (ek, 11 Aralık 2026)
Satır numaraları `0ac35e0` içeriğine göredir (`infrastructure/schema.sql`).
- `chunks_fixed` (36-47): `kanun_no` → `laws`, `ON DELETE CASCADE` (38); `sira`, `baslangic`, `bitis`, `metin`, `metin_hash`, `madde_nolar` `NOT NULL` (39-44); `embedding vector(1024)` NULL kabul eder (45); `chunks_fixed_key` `UNIQUE (kanun_no, sira)` (46).
- `chunks_fixed_sets` (51-61): kanun başına bir satır; sütunlar `kanun_no` (birincil anahtar, `laws`'a `ON DELETE CASCADE`), `chunk_set_hash`, `chunk_size`, `chunk_overlap`, `embedding_model`, `embedding_revision`, `ingested_at` (52-58). `embedding_model` ve `embedding_revision` NULL kabul eder; `chunks_fixed_sets_identity` `CHECK ((embedding_model IS NULL) = (embedding_revision IS NULL))` (59-60): ikisi birlikte dolu ya da birlikte boştur.
- Gömmenin ve kimliğin dolu olması şemada zorunlu değildir, uygulama zorlar: `EmbeddedChunk` boyutu ve sonlu değeri denetler; `PostgresFixedChunkStore` iki kimlik alanı da boşsa yazmayı reddeder (`postgres.py` 209-212), yarım kimliği `CHECK` reddeder.
- Atlama anahtarı (`ingest_fixed_law`, `StoredFixedState` eşitliği): `chunk_set_hash`, `size` (sütun `chunk_size`), `overlap` (sütun `chunk_overlap`), `embedding_model`, `embedding_revision`.
- Sınır: M5 (boş `madde_nolar` yerine NULL yazan mutant) iki katmanla korunur (`NOT NULL` + test); test tek başına kanıtlanmadı.
- Sınır: `test_replace_for_a_law_that_was_never_stored_fails_with_storage_error` mutasyonla sınanmadı; okuma hatası kolları (`stored_hashes`, `stored_fixed_state`) test edilmiyor.

### Vektör araması (ek, 11 Aralık 2026)
Satır numaraları `7d1a0dc` içeriğine göredir.
- Ayrım: `VectorRetriever` (`retrieval/vector.py:9`) soruyu gömer ve kuralları uygular; `FixedChunkSearch` (`retrieval/ports.py:35`) depo portudur; SQL yalnızca `PgVectorSearch`'tedir (`infrastructure/postgres.py:267`). Böylece kurallar veritabanı olmadan test edilir; port bellek içi fake ile PostgreSQL'e aynı sözleşmeyi uygular (`tests/search_contract.py`).
- `RetrievedChunk` yeni alanları: `kanun_no`, `sira`, `score` (`retrieval/ports.py:29-32`). `score` kosinüs benzerliğidir, `1 - (embedding <=> soru)` (`postgres.py:259`); gömmesiz parça aranmaz (`postgres.py:261`).
- Eşitlik bozma tek kuraldır: skor azalan, sonra `kanun_no`, sonra `sira` (`retrieval/ports.py:48`, `postgres.py:262`).
- `RetrievalError` (`retrieval/ports.py:14`): (a) indekste parça yoksa (`vector.py:33`); (b) parçası olan kanunların kimlik kümesi yalnızca gömücünün kimliği değilse (`vector.py:35`): başka model, başka revizyon, tek bir kanunun farklı olması veya kimliksiz kanun. İki durumda da soru gömülmez. `k < 1` `ValueError`'dır (`vector.py:23`).
- `exegesis eval` `RetrievalError` için 5 ile çıkar (`cli.py`, `4159331`).

### Eval komutu notları (ek, 11 Aralık 2026)
- Salt okunur bağlantı ayarı kod hatasına karşı korumadır, güvenlik sınırı değildir.
- Rapordaki yanlılık notu config'e göre değişmeli (`article`/`hybrid` eklenince).
- Ölçülecek dev sorusu yoksa komut veritabanına bağlandıktan sonra 1 ile çıkar; veritabanına da ulaşılamıyorsa 3 döner.
- Dosya yolları hata mesajlarında görünür.

### Madde gömmeleri ve B ölçümü (ek, 14 Aralık 2026)
Bu ek, yukarıda Gün 8'e bırakılan konuları ve eskiyen ifadeleri günceller; çelişen yerde bu ek geçerlidir.
- Başlık: Madde başlığının embedding girdisine eklenmesi ertelendi; Gün 8'de başlıklı varyant ölçülmedi. B'nin gömme girdisi yalnızca `chunk.metin`'dir. Gerekçe: (a) A'nın girdisinde de başlık eklemesi yoktur, böylece A ile B arasında bilerek değiştirilen parçalama kalır; (b) başlıklı varyant `Article`'a başlık alanı, `metin_hash` tanımının yeniden ele alınması (ADR-0001), gömme kimliğine girdi biçimi sürümü (ADR-0002) ve ayrı bir yeniden gömme koşusu ister; bunlar Gün 8 planında yoktu. Ne zaman: Gün 10 iyileştirme turu (`ROADMAP.md`), yalnızca dev sette.
- Port adı: `FixedChunkSearch`, `ChunkSearch` olarak yeniden adlandırıldı (`retrieval/ports.py`, `63fbb6f`); port iki indekste de kullanılır. `PgVectorSearch` indeksi `ChunkIndex` (`FIXED`, `ARTICLE`) ile seçer; her değer sabit SQL'dir, tablo adı sorguya biçimlendirilmez.
- `chunks_sets` tablosu: gömülen madde parça kümesinin kaydı, kanun başına bir satır: `kanun_no` (birincil anahtar, `laws`'a `ON DELETE CASCADE`), `chunk_set_hash`, `embedding_model`, `embedding_revision` (üçü `NOT NULL`), `ingested_at`. Vektörler `chunks.embedding`'dedir. Kanun, kayıt (hash, model, revizyon) eşleşiyor ve gömmesiz parçası yoksa atlanır.
- Çıkış kodu 4: `ingest`'te artık `--chunking fixed` ve `--embed-articles` için geçerlidir.
- 1500 karakter eşiği: Gün 8'de değerlendirilmedi. Eşiğin retrieval'a etkisi ve 1500'ü aşan parçaların sonuçlara etkisi ölçülmedi; eşik geçici olarak 1500'de kalır, fıkra altında bölme yoktur. Gün 4 sayımı 10 uzun parçadır; Gün 8'de yeniden sayılmadı. Ne zaman: Gün 10 iyileştirme turu, yalnızca dev sette.
- Port ve adaptör ("Port ve adaptör" bölümüne ek): `ArticleEmbeddingStore` (`ingestion/ports.py`; `stored_embedding_state`, `write_embeddings`) ve `PostgresArticleEmbeddingStore` (`infrastructure/postgres.py`). `write_embeddings` kendi transaction'ındadır; kanunun toplam parça sayısı verilen parça sayısına eşit değilse de `StorageError` verip geri alır.
- `chunks.embedding`: artık "Gün 8'e kadar NULL" değildir; `--embed-articles` verilmedikçe NULL'dır, parçalar yeniden yazılınca yeniden NULL olur.
- Ret koşulu ("Vektör araması"na ek): `article` indeksinde gömmesiz parçası olan veya `chunks_sets` kaydı olmayan kanunun kimliği `None`'dır; kısmen gömülü indeks `RetrievalError` ile reddedilir.
- Yanlılık notu: `article` için ayrı not yazıldı (`evaluation/report.py`); `hybrid` eklenince onun notu yazılacak.
- Transaction sayısı: kanun başına en çok üç ayrı transaction vardır (madde parçaları, madde gömmeleri, sabit parçalar). Bir adım düşerse öncekiler yazılmış kalır; yeniden çalıştırmak güvenlidir.
- Bilinen sınır: `chunks_sets` tablosu olmayan bir veritabanında (Gün 8 şemasıyla hiç `ingest` koşmamış) `eval --config article`, beklenen 5 yerine 3 ile çıkar (`UndefinedTable`); `eval` salt okunurdur ve şema uygulamaz. Kod okumasına dayanır, koşulmadı. Çözüm: `ingest --embed-articles`.

## Alternatif
- ORM (ör. SQLAlchemy): iki tablo ve birkaç sabit sorgu için bir soyutlama katmanı ve bağımlılık daha getirir; parametreli psycopg sorguları kabul 33'ü zaten karşılar.
- Port'suz doğrudan psycopg (`ingestion` içinden): kabul 42-43'ü ihlal eder ve ingest servisini veritabanı olmadan test edilemez yapar.
- import-linter yerine yalnızca kod incelemesi: kabul 42 bir mimari kural aracı ister; inceleme ihlali her değişiklikte otomatik ve tekrarlanabilir biçimde yakalamaz.

## Sonuçlar
- Bugün boş geçen kurallar: `evaluation`, `generation`, `retrieval` boş paket olduğu için katman ve yasak sözleşmeleri onlar için şimdilik bir şey denetlemez. (11 Aralık 2026'da güncellendi: `evaluation` (`gold_set.py`, `metrics.py`, `retrieval_eval.py`) ve `retrieval` (`ports.py`, `vector.py`) artık boş değil; `generation` hâlâ boş.) `src`'de uvicorn import'u yok; dış yasak modül ancak bir modül onu import ettiğinde grafiğe girdiği için uvicorn kuralı da şimdilik boş geçer.
  - Ek (16 Aralık 2026): `generation` artık boş değil; katman ve yasak sözleşmeleri onu da denetliyor. `src`'de `anthropic` ve `openai` import'u yoktur; `import anthropic` mutasyonunda sözleşme BROKEN oldu (`docs/handoff/day-11.md`, "Blok A").
- Entegrasyon testleri `make check`'e dahil değildir; CI'da ayrı `integration` işinde, pgvector servis konteynerine (compose ile aynı digest, parolasız `trust`, yalnızca o geçici konteynerde) karşı çalışır; ortamda yalnızca `EXEGESIS_TEST_DATABASE_URL` tanımlıdır. CI #10'da 12 passed.
- Python: kök ve `tools/security` `.python-version` ile 3.12'ye sabittir; CI'da üç iş de CPython 3.12.16 kullanır (#12, `2442f1e`). Öncesinde CI, runner'daki sistem Python'unu (3.14.4) kullanıyordu.
- Çok kanunlu ingest tek transaction değildir: her kanun kendi transaction'ındadır. Bir kanunda hata olursa (çıkış 1, 3 veya 4) önceki kanunlar yazılmış kalır, sonrakiler denenmez (`cli.py` `_ingest`). Yeniden çalıştırmak güvenlidir: değişmemiş kanunlar `skipped` döner. (11 Aralık 2026'da güncellendi: çıkış kodu 4)
- "Traceback basılmaz" yalnızca `cli.py`'deki `except` bloklarının yakaladığı türler için geçerlidir: `ingest`'te `SourceError`, `ParseError`, `StorageError`, `EmbeddingError`; `eval`'de `GoldSetError`, `OSError`, `EvalError`, `ReportError`, `StorageError`, `EmbeddingError`, `RetrievalError`; bunların dışındaki beklenmeyen bir hata 17 Aralık 2026'dan itibaren `sys.excepthook` ile loglanır (aşağıdaki ek). Genel çözüm kabul 41 ile ele alınıyor. (11 Aralık 2026'da güncellendi: çıkış kodu 4, `eval`)
- Sözleşmeler yalnızca `exegesis` paketini denetler, `tests/` kapsam dışıdır.
- Yeni bir alt paket veya modül eklendiğinde `exhaustive` gereği katman listesine eklenmesi gerekir; aksi halde `make arch` kırmızıdır.
- Parçayı kanun metaverisiyle birlikte okuyan bir sorgu henüz yok (retrieval, `ROADMAP.md` Hafta 2); JOIN'in testi o sorguyla birlikte yazılacak.
- Bilinen sınır: 4857'de önek olmadığından bentlerden sonra gelen kapanış satırı ayrı öğe olur ve sırayı kaydırabilir (Gün 4 betik sezgisiyle 10 madde; elle doğrulanmadı). Kaynakta doğru numarayı veren işaret yok; düzeltilmez, atıf madde düzeyinde doğru kalır.
- Bölünen parçalarda madde başlığı ve numarası parça metninde yoktur; `Article` başlık tutmaz (`parser.py` `drop_heading`). Başlığın embedding girdisine eklenmesi Gün 8'de, B ile birlikte dev sette ölçülerek karara bağlanacak (bkz. "Sabit parçaların depolanması ve başlık konusu").
- 1500 karakteri aşan 10 parça var (tek fıkra uzun; 4857: 3, 6502: 5, 6698: 2; en uzun 6502 md. 3 fıkra 1, 3043 karakter). Fıkra altında bölme yok; Gün 8'de değerlendirilecek.
- Açık konu (Gün 7, karara bağlandı): sabit boy (A) ve madde bazlı (B/C) parçalar aynı tabloda tutulacaksa `chunks.parcalama` sütunu (`'madde'`, `'sabit'`), sabit parçada `madde_no`/`fikra_no` NULL ve `sira` sütunu, stratejiye göre kısmi tekillik indeksleri, atlama durumunun `(kanun_no, parcalama)` anahtarına taşınması gerekir. Bu bir şema göçüdür; alternatifi ayrı `chunks_fixed` tablosu. Karar verildi: ayrı `chunks_fixed` tablosu (bkz. "Sabit parçaların depolanması ve başlık konusu").

### Gün 10 iyileştirme turu: başlığın gömme girdisine eklenmesi (ek, 15 Aralık 2026, Reddedildi)
Bu ek, "Madde gömmeleri ve B ölçümü" ekindeki ertelenen başlık konusunu Gün 10'da ele alır. Durum: reddedildi, geri alındı (`84464e8` → `ecc5307`). Tasarım ve ön kayıtlı kabul ölçütü aşağıda olduğu gibi bırakıldı; ölçüm sonucu en sonda "Sonuç" başlığıyla yazılıdır.

**Aday ve gerekçe.** Aday, teşhisten önce bu ADR'de kayıtlıydı (yukarıdaki ek, "Başlık" maddesi: "Ne zaman: Gün 10 iyileştirme turu, yalnızca dev sette"). Teşhis adayı seçmedi, yalnızca elenecek olanı gösterdi. Genel gerekçe: bölünen maddelerde madde başlığı parça metninde yoktur (`parser.py` `drop_heading`), konu bilgisi gömmeye girmez. Kural tüm parçalara aynı uygulanır; bölünmüş, uzun ve normal ayrımı yoktur. Elenen aday: 1500 karakter eşiği. Beklenen maddesi 1500 karakterden uzun bir parçada olan tek dev sorusu q008'dir ve B bu soruda zaten Recall 1.00 almıştır; ölçülecek bir şey yoktur, eşik değişmez.

**Teşhis özeti.** Altın set 50 soru, dev ölçümü 24 soru (`gold_set_sha256` `2c92…f0e3`, commit `efdff2f`). Kategori, beklenen maddenin B'deki (`chunks`) parça yapısından türetilir: uzun parça (en uzun parça >1500 karakter) 1 soru, bölünmüş (madde birden çok parça) 8 soru, normal 15 soru. Kategori başına ortalama Recall@5 (A / B / C): uzun parça 0.0000 / 1.0000 / 1.0000; bölünmüş 0.8125 / 0.5625 / 0.4375; normal 0.8667 / 0.9333 / 0.7333.
Sınırlar:
- Bölünmüş kategoride n=8; bu sayıda ortalama farkları kararsızdır.
- Kategori ile başarı arasındaki ilişki nedensellik göstermez. Kategori B'nin parça yapısından türetildiği için B'nin kategori ortalamaları ölçütten bağımsız değildir.
- q020 kapsam dışıdır: tek parça, 406 karakter, normal kategoride ve üç yapılandırmada da Recall 0.00. Başlığın hedeflediği durum (bölünmüş parçada başlık eksikliği) bu soruda geçerli değildir.
- A'nın kategorisi farklı tablodan gelir: kategoriler `chunks` (B) tablosundan çıkarıldı, A `chunks_fixed` üzerinde çalışır; A'nın kategori ortalaması B ile karşılaştırılamaz.

**Kabul ölçütü (ölçümden önce yazıldı).** "Önce" ölçümü: `eval/reports/article-dev-20261215T083120Z-efdff2f.json` (B: Recall@5 0.8125, MRR@5 0.6333). Değişiklik kabul edilir yalnızca şu koşulların hepsi sağlanırsa:
- B'nin dev Recall@5 değeri 0.8125 veya üstü, MRR@5 değeri 0.6333 (0.63333…) veya üstü olacak (düşmeyecek).
- En az 2 dev sorusunda Recall 0'dan 1'e çıkacak.
- Rapora 24 soruluk önce/sonra delta tablosu konur: soru, beklenen madde, önceki ve sonraki ilk sıra, önceki ve sonraki Recall@5, fark.
- Kötüleşen her soru (Recall düşen veya ilk sırası geriye giden) ayrıca listelenir; her biri için gözlem yazılır (hangi parça öne geçti). Soruya özel düzeltme yapılmaz.
- Cevaplanamaz 6 soru için A, B ve C'nin ilk 5 parçasının maddeleri önce ve sonra kaydedilir. Bu "getirilen maddeler"dir, ret doğruluğu değildir; retrieval'ın ret eşiği yoktur, ret mantığı Gün 11'dedir.
- A'nın girdisi değişmez (sabit parçalar, `chunks_fixed`); yine de aynı komutla yeniden ölçülür. C'nin vektör kolu `chunks.embedding`'i kullanır, bu yüzden C de değişir ve raporlanır; C kabul ölçütü değildir.
- Karar yalnızca dev metriklerine dayanır; test split'ine bakılmaz.

**Geri alma koşulu.** Recall veya MRR düşerse ya da Recall'u 0'dan 1'e çıkan soru 2'den azsa değişiklik geri alınır; bazı soruların iyileşmiş olması bunu değiştirmez. Yol: değişikliğin commit'ine `git revert`, ardından `exegesis ingest --embed-articles` (parçalar yeniden yazılır, ~235 sn, 14 Aralık ölçümü 234,6 sn).

**Tasarım (en küçük).**
- Yalnızca gömme girdisi değişir: başlık varsa `başlık + "\n" + metin`, yoksa `metin`. Saklanan `chunks.metin`, atıf ve tam metin araması (C'nin FTS kolu) değişmez.
- `Article` ve `Chunk`'a `baslik: str | None` alanı eklenir. `metin_hash` tanımı değişmez (ADR-0001: "Madde etiketi, başlık ve bölüm dahil değildir"); başlık yalnızca `chunk_set_hash` satırına girer. Gerekçe: `metin_hash` metin bütünlüğünün özeti olarak kalır; başlık değişimini madde düzeyinde `metin_hash` kaçırır (ADR-0001), kanun düzeyindeki kayıt ise `chunk_set_hash` ile yakalanır.
- Etkilenen dosyalar: `src/exegesis/ingestion/models.py`, `parser.py`, `chunker.py`, `service.py` ve ilgili birim testleri.
- Alternatifler: (2) `StoredEmbeddingState`'e ve `chunks_sets` tablosuna açık bir "gömme girdi biçimi" alanı: ADR-0002'deki nota tam uyar, ama şema göçü ve `ports.py`, `postgres.py`, `schema.sql` ile entegrasyon testleri gerektirir. (3) Başlığı `chunks` tablosunda ayrı sütun olarak saklayıp oradan gömmek: şema ve depo değişikliği ister. İkisi bu turun kapsamını aşar.

**Sınır.** Gömme girdi biçimi sürümü ayrı bir alan değildir; `chunk_set_hash` içinde örtük kalır (ADR-0002'deki "girdi biçimi sürümü eklenir" notuna hafif karşılık). Girdi biçimi kodda değişir ama `baslik` değişmezse hash aynı kalır; böyle bir değişiklikte yeniden gömme otomatik tetiklenmez ve elle yapılmalıdır.

**Risk.** Başlık sezgisi (en çok 120 karakter, cümle sonu noktalaması yok; ADR-0001) hatalı bir satırı başlık sayabilir. Bu yüzden ayrıştırılan başlıkların listesi (kanun_no, madde_no, baslik) yeniden gömmeden önce Ali tarafından gözle doğrulanır; doğrulanmadan `ingest --embed-articles` çalıştırılmaz.

**q028 / q003 notu.** Dev sorusu q028 ve test sorusu q003 aynı maddeyi (6502 md. 11) bekler. Başlık değişikliği bütün madde gömmelerini yeniden hesaplar; q003'ün retrieval'ı da dolaylı etkilenir. Test split'i Gün 16'ya kadar ölçülmez (`spec.md:69`), bu yüzden etki bu turda gözlenmez ve karara girmez.

**Sonuç (15 Aralık 2026): reddedildi, geri alındı.** Değişiklik `84464e8` ile uygulandı, ölçüldü ve ön kayıtlı geri alma kuralı tetiklendiği için `ecc5307` ile geri alındı. Ölçüm: commit `84464e8`, `dirty: false`, `gold_set_sha256` `2c92…f0e3`, dev, k=5, 24 ölçülen, 6 cevaplanamaz, 0 taslak. Raporlar: `eval/reports/{fixed,article,hybrid}-dev-<zaman>-84464e8.{json,md}` (`59225d7`).

B (`article`), dev, önce → sonra:

| ölçüt | önce | sonra |
| --- | --- | --- |
| Recall@5 | 0.8125 | 0.8125 |
| MRR@5 | 0.6333 | 0.5986 |
| Recall 0 → 1 olan soru | – | 1 (q026) |
| Recall düşen soru | – | 1 (q008) |
| ilk sırası geriye giden soru | – | q005, q009, q016, q030 |

Ölçüt eşlemesi (yukarıdaki "Kabul ölçütü" maddeleri):
- Recall@5 ≥ 0.8125: geçti (eşitlik).
- MRR@5 ≥ 0.6333: kaldı (0.6333 → 0.5986).
- En az 2 dev sorusunda Recall 0 → 1: kaldı (yalnızca q026).
- Geri alma kuralı ("Recall veya MRR düşerse ya da Recall'u 0'dan 1'e çıkan soru 2'den azsa"): tetiklendi.

Gözlemler (hipotezdir, nedensellik kanıtı değildir; soruya özel çözüm yoktur):
- q008 (6502/48), 1537 karakterlik uzun parça, B'de 3. sıradan ilk 5'in dışına düştü. Başlık eklemenin uzun parçanın gömmesini değiştirmiş olması olasıdır; neden test edilmedi.
- q009 (6502/15) ilk sırası 4 → 5 oldu. 6502 m.11 ve m.15 aynı başlığı ("Tüketicinin seçimlik hakları") taşıyor; başlığın bu iki maddeyi birbirine yaklaştırmış olması olasıdır; tek soru kanıt değildir.
- q028 (6502/11, 6502/8) değişmedi (Recall 0.00 → 0.00).

C (`hybrid`, kabul ölçütü değil): Recall@5 0.6458 → 0.6458, MRR@5 0.4646 → 0.4472.

Cevaplanamaz 6 (getirilen maddeler, ret doğruluğu değil): ilk 5 madde listesi B'de 6/6 soruda, C'de 4/6 soruda, A'da 0/6 soruda değişti. Bu yalnızca getirilen madde değişimidir; retrieval'ın ret eşiği yoktur, ret mantığı Gün 11'dedir. "Önce" kaydı `docs/handoff/day-10.md` "Cevaplanamaz 6: önce kaydı" bölümündedir.

Geri alma doğrulaması: `ingest --embed-articles` sonrası `laws.chunk_set_hash` 3/3 kanunda başlık öncesi değerlere döndü. Geri alma sonrası `article` raporu (`article-dev-20261215T091640Z-ecc5307.{json,md}`, `5cabf48`) başlık öncesi rapor (`article-dev-20261215T083120Z-efdff2f.json`) ile 24 soruda birebir aynı (Recall@5, MRR@5 ve her sorunun `retrieved` listesi).

Kapanış: Gün 10 iyileştirme turunda başka aday denenmedi. 1500 karakter eşiği elendi (yukarıda). C'ye özgü stopword/özel sözlük ADR-0002:243 ile yasaktır; C'nin sabitleri (`rrf_k`, derinlik, `ts_rank_cd`, ağırlık, OR) ADR-0002:267'ye göre değişmez. Aynı 24 dev sorusunda ikinci bir tur dev sete aşırı uyum riskini artırır.

Sınırlama:
- Kabul ölçütleri B'nin mevcut sayıları bilinerek yazılmıştı (ölçüt eşikleri B'nin ölçülmüş değerleridir).
- Test seti ölçülmedi.
- q028 (dev) ve q003 (test) aynı maddeyi (6502 m.11) bekler; bu değişikliğin q003 üzerindeki etkisi ölçülmedi.
- n=24 küçüktür; tek sorunun yönü sonucu belirler.

## Ek: yakalanmayan hatalar (17 Aralık 2026)
- `cli.main` ilk iş `install_excepthook()` çağırır (`src/exegesis/uncaught.py`). Yakalanmayan hata stderr'e tek satır olarak yazılır: `uncaught error: A <- B | A @ <dosya:satır in işlev > ...> | B @ <...>` (önce tür zinciri, sonra her halkanın maskelenmiş çerçeveleri). İstisna mesajı ve kaynak satırı yazılmaz; yığın satırları `exegesis.masking` ile maskelenir. Satır hazır metindir, `exc_info` verilmez: CLI'ın `%(message)s` biçimlendiricisi `exc_info`'yu mesajıyla birlikte basardı.
- Satır en çok `MAX_MASKED_LENGTH` (2048) karakterdir: JSON log işleyicisi daha uzun mesajın tamamını `[message omitted: too long]` ile değiştirir ve hata türü kaybolurdu (derin yığın, 40 çerçeve, neden zinciri). Tür zinciri her zaman başta ve tamdır. Sığmayan çerçeveler bütün olarak elenir, en dıştakiler önce (hatanın yükseldiği en içteki çerçeveler kalır) ve elenen sayı yazılır (`... 26 omitted`); çerçeve ortadan kesilmez. Tür zinciri tek başına sığmazsa (500 zincirli halka) halkalar bütün olarak atlanır: ilk, `... N omitted`, son. Çerçeve metni tek başına 2048'i aşarsa `masking` onu zaten bütün olarak yerinden eder. Mutasyonla sınanır (M9, M10, M11).
- Çıkış kodu yorumlayıcının 1'idir; kanca `sys.exit` çağırmaz. Belgeli 1 artık "manifest/metin/ayrıştırma hatası" ile "beklenmeyen hata"yı birlikte taşır; ayrı kod (ör. 6) için `main()` içinde `except Exception` gerekirdi, seçilmedi.
- Kanca düşerse (maskeleme hatası gibi) Python asıl traceback'i mesajıyla basardı; bu yüzden kancanın tamamı `try/except BaseException` içindedir ve yedek yol yalnızca `sys.stderr.write("uncaught error: <tür>")` yapar, `logging`'e güvenmez; yedek yazım da düşerse hata yutulur.
- `KeyboardInterrupt` önceki kancaya devredilir. Kapsam dışı: thread hataları (`threading.excepthook`, süreci bitirmez), asyncio "Task exception was never retrieved" (mesaj `repr(istisna)` içerir, yalnızca desen maskesinden geçer), `ExceptionGroup` alt istisnaları, `main()` öncesi hatalar.
- Katman: `uncaught` ve `masking` en alt iki katmandır (`cli | api` ikisini de kullanabilir). Taşıma commit'i: `c740710`.
