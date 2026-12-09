# ADR-0002: Hibrit arama ve embedding modeli

Durum: Proposed
Tarih: 9 Aralık 2026

Bu ADR'nin embedding bölümü Gün 7'de yazıldı. Hibrit arama (FTS + vektör + RRF) bölümü Gün 9'da eklenir ve ADR o gün `Accepted` olur.

## Bağlam
`spec.md` mimarisi embedding modeli olarak bge-m3'ü adlandırır (bölüm 6); şemadaki `embedding vector(1024)` sütunu bu modelin boyutuna göredir (ADR-0006). Hangi sağlayıcının ve hangi sürümün kullanılacağı bugüne kadar bir kararla kayda geçmedi. Baseline A (Gün 7) ve B (Gün 8) ölçümleri aynı modelle yapılacağı için karar ölçümden önce verilmelidir.

## Karar (embedding)
- Model: `BAAI/bge-m3`, yerel çalıştırılır. Dış servise veri gitmez, API anahtarı gerekmez.
- Revizyon sabittir: `5617a9f61b028005a4858fdac845db406aefb181` (Hugging Face `main`, 3 Temmuz 2024). Model her zaman bu revizyonla indirilir; revizyon değişirse yeni bir ADR veya bu ADR'ye ek gerekir. Kaynak: https://huggingface.co/BAAI/bge-m3/commits/main (9 Aralık 2026'da okundu).
- Lisans: MIT (model sayfası başlığı `License: mit`; kaynak: https://huggingface.co/BAAI/bge-m3, 9 Aralık 2026).
- Boyut ve girdi: 1024 boyutlu vektör, en çok 8192 belirteç (model sayfası, Specs tablosu). Vektörler normalize edilir; benzerlik cosine mesafesiyle (`<=>`) hesaplanır.
- Ağırlık dosyası: `pytorch_model.bin`, 2,27 GB (kaynak: https://huggingface.co/BAAI/bge-m3/tree/main). Depoda safetensors dosyası yoktur (`model.safetensors` 2 Nisan 2024'te silinmiş). Bu nedenle "yalnızca safetensors" kuralı bu model için uygulanamaz; sapma bilinçlidir ve yükleme `weights_only` kısıtıyla yapılır. Üçüncü taraf safetensors kopyaları kullanılmaz.
- Kod yükleme: `trust_remote_code=False`. Model bununla yüklenemezse bu ADR güncellenmeden `True` yapılmaz.
- Bağımlılık: `sentence-transformers` (ve dolaylı olarak `torch`) varsayılan bağımlılıklara girmez; ayrı bir opsiyonel bağımlılık grubunda (`embedding`) durur. `make check` ve CI `check` işi bu grubu kurmaz; import tembeldir (gömme fonksiyonu çağrılınca) ve çekirdek katmanlar `sentence_transformers` ile `torch` import edemez (`pyproject.toml` `forbidden` sözleşmesi).
- Gömme hızı ve disk/bellek kullanımı: Gün 7'de gerçek veri üzerinde ilk gömme sırasında ölçülecek; değer ölçülünce bu ADR'ye yazılır (`spec.md` açık soru 6).

## Alternatif
- API embedding (bir sağlayıcının uç noktası): reddedildi. Proje tek LLM anahtarı kuralını izler (`EXEGESIS_LLM_API_KEY`, `AGENTS.md` Güvenlik kuralları); yeni bir sağlayıcı yeni bir anahtar adı ve bu kuralın değişmesi demektir. Sağlayıcının vektör boyutu 1024 değilse `embedding vector(1024)` şeması ve mevcut kararlar değişir. Ücret ve bütçe kararı da açıktır (`spec.md` açık soru 3).
- Resmî olmayan safetensors kopyası: reddedildi; yayıncı doğrulanamaz.

## Sonuçlar
- Pickle biçimli ağırlık dosyası, güvenli yükleme koşuluna bağlıdır; koşul bağımlılık eklenirken doğrulanır ve burada kayda geçer.
- İlk kurulumda yaklaşık 2,3 GB indirilir; kesin boyut her indirme öncesi dosya ve kaynak ile Ali'ye söylenir, onay alınır.
- CPU'da gömme süresi bilinmiyor; ölçüm sonucuna göre ADR güncellenir.
- Hibrit arama kararı (FTS yapılandırması, RRF parametresi) bu ADR'de henüz yoktur.

## Embedder portu (ek, 9 Aralık 2026)
Model adaptöründen önce, parçaları ve soruyu gömen kodun bağlanacağı arayüz kayda geçti. Adaptör (bge-m3), bağımlılık ve model indirme bu ekte yok; ADR `Proposed` kalır.
- Yer: `Embedder` ve `EMBEDDING_DIMENSION` (1024) `ingestion/ports.py`'dedir. Katman sırasında `ingestion` en alttadır; parçaları gömen indeksleme ve soruyu gömen `retrieval` onu aşağı doğru import eder. Port `retrieval`'da olsaydı `ingestion` onu import edemezdi. Yeni bir `embedding` katmanı reddedildi: tek bir `Protocol` için katman listesini ve ADR-0006'yı değiştirmek gerekirdi.
- İmza: `embed(texts: Sequence[str]) -> list[tuple[float, ...]]`. Tek metot; bge-m3 yoğun gömmede soru ve belge için ayrı önek gerektirmez. Ayrım gerekirse adaptör adımında eklenir.
- Sözleşme: girdi sırası korunur; boş girdi boş liste; her vektör 1024 sonlu bileşen ve birim L2 normu, sapma en çok 1e-5 (float32 çıktıya pay bırakır; gerçek sapma adaptör adımında ölçülür ve gerekirse sınır sıkılaştırılır); aynı metin aynı vektör; bir metnin vektörü aynı çağrıdaki diğer metinlere bağlı değil (gerçek modelde dolgu yüzünden tolerans içinde, adaptör adımında sınanır); boş ve boşluk metni yasak değil, yine birim vektör.
- Boyut sabiti ile şema ayrışmasın diye `test_dimension_matches_the_schema_column` `schema.sql`'de `vector(1024)` kalıbını arar. `chunks_fixed` sütunu adaptör adımında ayrıca sınanır.
- Test dublörü: `tests/fake_embedder.py`, kelime torbası + özellik karması (sha256, `hash()` değil: `PYTHONHASHSEED` ile değişir). Kelime paylaşan metinler yakın çıkar; sonraki retriever testleri sıralamayı modelsiz doğrular. Port'u uygulayan bellek içi sınıftır, çağrı kaydı tutmaz (ADR-0006 "Test dublörleri").
- Sınır: `mypy` yalnızca `src`'yi denetler; fake'in port'a uyumu tip denetiminden değil testlerden gelir.
- Mutasyon kanıtı: `docs/handoff/day-07.md` (gün kapanışında yazılır).
