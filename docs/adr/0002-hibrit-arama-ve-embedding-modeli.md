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
