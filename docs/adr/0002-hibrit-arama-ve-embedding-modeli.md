# ADR-0002: Hibrit arama ve embedding modeli

Durum: Accepted
Tarih: 9 Aralık 2026 (kabul: 14 Aralık 2026)

Bu ADR'nin embedding bölümü Gün 7'de yazıldı. Hibrit arama (FTS + vektör + RRF) bölümü ve ölçüm sonucu Gün 9'da eklendi. Eklerdeki "ADR `Proposed` kalır" ifadeleri yazıldıkları günün durumudur.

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
- Sınır (11 Aralık 2026): `EmbeddingIdentity(model, revision)` girdi dönüşümünü kapsamaz; Gün 8'de embedding girdisi (başlık) değişirse kimliğe girdi biçimi sürümü eklenir.
- Sınır (11 Aralık 2026): `REVISION` ve bu dosyadaki hash birlikte değişirse `test_revision_is_the_one_recorded_in_adr_0002` yakalamaz.
- Mutasyon kanıtı: `docs/handoff/day-07.md` (gün kapanışında yazılır).

## Bağımlılık ve güvenli yükleme (ek, 9 Aralık 2026)
Adaptör (bge-m3) kodundan önce `embedding` bağımlılık grubu eklendi ve doğrulandı. Adaptör ve model indirme bu ekte yok; ADR `Proposed` kalır. Bu ek kabul 3'ün (paket kaydı doğrulaması) kaydıdır. Tüm kaynaklar 9 Aralık 2026'da okundu.

### Kilitlenen sürümler ve alt sınırlar
- `uv.lock`: `sentence-transformers 6.3.0`, `transformers 5.27.0`, `torch 2.15.0` (Windows'ta `2.15.0+cpu`, `torch.version.cuda is None`), `huggingface-hub 2.6.0`, `safetensors 0.8.0`, `tokenizers 0.23.3`, `kernels 0.19.1`. Lock'a 48 paket eklendi, silinen satır 0 (`git diff uv.lock | grep -c '^-[^-]'` → 0).
- `pyproject.toml` `[dependency-groups] embedding`: `sentence-transformers>=6.3.0`, `transformers>=5.27.0`, `torch>=2.6.0`. Grup `default-groups`'ta değildir.
- `torch>=2.6.0` zorunludur. Gerekçe: CVE-2025-32434, torch 2.5.1 ve öncesinde `torch.load(weights_only=True)` ile uzaktan komut çalıştırmaya izin verir; 2.6.0'da düzeltildi (NVD: `endExcluding 2.6.0`, CVSS 9.3 CRITICAL GitHub / 9.8 NIST; GHSA-53q9-r3pm-6pq6: `< 2.6.0`, düzeltme 2.6.0). Kaynaklar: https://services.nvd.nist.gov/rest/json/cves/2.0?cveId=CVE-2025-32434 ve https://github.com/advisories/GHSA-53q9-r3pm-6pq6.
- `transformers` 5.27.0 `requires_dist`'te torch'u saymaz (torch ayrı bir ek bağımlılık); `sentence-transformers` 6.3.0 yalnızca `torch>=2.2` ister. Çözücü 2.6 altını seçebileceği için alt sınır `pyproject.toml`'da açıkça yazılır.

### Kurulu koddaki kanıt (`.venv\Lib\site-packages`)
- `transformers/modeling_utils.py`: `:357-359` `if weights_only: check_torch_load_is_safe()`, `:365` `torch.load(..., weights_only=weights_only, ...)`, `:3965` `from_pretrained` imzasında `weights_only: bool = True`, `:4144` belgede "defaults to `True`".
- `transformers/utils/import_utils.py:1807-1813`: `check_torch_load_is_safe()` torch 2.6 altında `ValueError` verir ve CVE-2025-32434'e bağlanır. Bu denetim `weights_only=False` verilirse atlanır; bu yüzden kodumuzda `weights_only` hiç yazılmaz, varsayılan kalır.
- `sentence_transformers/base/modules/module.py:383`: tek `torch.load` çağrısı `weights_only=True`. `sentence_transformers` içinde `weights_only=False` veren satır yoktur; `transformers`'ın varsayılanını ezmez.
- `torch/serialization.py:89-91` `_default_to_weights_only` (torch 2.6+ varsayılan `True`); `:1490-1504` `TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD` değişkeni, çağıran `weights_only` vermediyse varsayılanı `False`'a çevirebilir.
- Kaynaklar (etiketli sürümler): https://raw.githubusercontent.com/pytorch/pytorch/v2.15.0/torch/serialization.py, https://raw.githubusercontent.com/huggingface/transformers/v5.27.0/src/transformers/modeling_utils.py, https://raw.githubusercontent.com/huggingface/sentence-transformers/v6.3.0/sentence_transformers/sentence_transformer/model.py (varsayılanlar: `trust_remote_code=False`, `revision=None`, `local_files_only=False`).

### Adaptörün uyacağı güvenlik koşulları
- `TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD` tanımlı ve doğru bir değerdeyse (`1`, `y`, `yes`, `true`; büyük/küçük harf fark etmez) adaptör yüklemeyi reddeder; model dosyasına dokunmaz. Birim testle sınanır (gerçek model gerekmez).
- `trust_remote_code=False`, `weights_only` verilmez, `revision` kodda sabit, `local_files_only=True`. bge-m3 `config.json` (revizyon `5617a9f`) `auto_map` içermez ve mimari `XLMRobertaModel`'dir; `trust_remote_code=False` ile yüklenebilir görünür. Gerçek yükleme sonucu adaptör adımında bu ekin sonuna eklenir.
- `HF_HUB_OFFLINE`, `huggingface_hub` içe aktarılırken bir kez okunur (`huggingface_hub` v2.6.0 `constants.py:194`: `HF_HUB_OFFLINE = _is_true(os.environ.get("HF_HUB_OFFLINE") or os.environ.get("TRANSFORMERS_OFFLINE"))`). Adaptör, tembel import'tan önce değişkeni `1` yapar ve içe aktarmadan sonra `huggingface_hub.constants.HF_HUB_OFFLINE`'in `True` olduğunu denetler; değilse kapalı hata verir (yüklemeyi reddeder, Hub'a çıkmaz).

### kernels riski (varsayılan yolda açık)
- `transformers` 5.27.0'da `from_pretrained` `use_kernels` almazsa `None` kalır, `USE_HUB_KERNELS` kapatılmamışsa (varsayılan açık) `kernels` kuruluyken `True` olur (`modeling_utils.py:4225`, `:4416-4424`; `integrations/hub_kernels.py:66-67`). `sentence-transformers` varsayılanda `use_kernels=False`'u `model_kwargs`'a yazmaz (`base/model.py:120`, `:210`, `:227-237`), yani varsayılan yükleme yolunda `kernels` etkindir.
- Hafifletici: `models/xlm_roberta/modeling_xlm_roberta.py` ve `models/roberta/modeling_roberta.py` içinde (etiketli v5.27.0) "kernel" geçen satır yok; bge-m3 için kernelize edilecek işaretli katman beklenmez. Bu bir çıkarımdır, çalıştırılarak doğrulanmadı.
- Önlem: adaptör `model_kwargs={"use_kernels": False}` verir ve yükleme öncesi `USE_HUB_KERNELS=0` ayarlar (`sentence_transformers/util/kernels.py:88` aynı değişkeni okur). Çevrimdışı yükleme testi bunu sınar.

### Paket kaydı doğrulaması (kabul 3)
- Yayıncı ve depo: PyPI JSON `info` ve `project_urls`, GitHub API depo sahipleri. `sentence-transformers`, `transformers`, `huggingface-hub`, `tokenizers`, `safetensors`, `kernels`, `hf-xet`: `huggingface` organizasyonu; `torch`: `pytorch/pytorch` (PyTorch Team, packages@pytorch.org). Diğer yeni paketler için PyPI project_urls alanları ve depo adları okundu; GitHub API ile depo sahibi yalnızca httpx2, hf-xet (xet-core), annotated-doc ve truststore için sorgulandı. İlk yükleme tarihleri 2006–2025 arasındadır.
- `httpx2` ve `httpcore2` (lock'ta zaten vardı, `dev` grubunda `httpx2>=2.17`; `huggingface-hub 2.6.0` `httpx2<3,>=2.0.0` ister): PyPI maintainer "Pydantic Services Inc."; depo `pydantic/httpx2` (2026-05-11, organizasyon). README'ye göre "HTTPX2 is a continuation of ... HTTPX" ve Pydantic yönetimi devraldı. Bu Pydantic'in kendi beyanıdır; `encode/httpx` README'sinde `httpx2` geçmediği için asıl projeden teyit bulunamadı. Kaynak: https://raw.githubusercontent.com/pydantic/httpx2/main/README.md.
- PyPI "Verified details" bölümü: `torch` ve `kernels` sayfalarında görünmedi (Ali elle baktı). Diğer paketler için otomatik okumada bölüm görünmedi ve elle bakılmadı: kontrol edilemedi.
- `pip-audit` (2.10.1, `uv export --locked --only-group embedding --no-emit-project`, 68 paket satırı): "No known vulnerabilities found", exit 0. Sınır: dışa aktarılan listenin Linux'a özgü paketleri (CUDA vb.) kapsayıp kapsamadığı (işaret/marker davranışı) doğrulanmadı; "Windows çözümü temiz" denmez, "dışa aktarılan liste temiz" denir. `ci.yml`'e `--group embedding` eklenmesi ayrı bir commit olarak önerildi (henüz yapılmadı).

### Kalan açık
- `trust_remote_code=False` ile gerçek yükleme sonucu, normun gerçek sapması, dolgu toleransı ve gömme hızı adaptör adımında eklenir.
- Düz `uv sync` kurulu `embedding` grubunu kaldırır (`--dry-run` ile doğrulandı); not `AGENTS.md` Komutlar bölümündedir.

## Model dosyaları (ek, 9 Aralık 2026)
bge-m3 dosyaları indirildi ve doğrulandı. Model henüz içe aktarılmadı; adaptör yazılmadı. ADR `Proposed` kalır.
- Kaynak ve revizyon: `BAAI/bge-m3`, `5617a9f61b028005a4858fdac845db406aefb181` (API yanıtındaki `sha` ile aynı). Lisans MIT, `gated=False`, `private=False`. Dosya listesi, boyutlar ve özetler https://huggingface.co/api/models/BAAI/bge-m3/tree/5617a9f61b028005a4858fdac845db406aefb181?recursive=true adresinden, 9 Aralık 2026'da okundu.
- İndirilen 10 dosya, toplam 2 293 315 801 bayt:

| Dosya | Bayt | Özet |
| --- | --- | --- |
| `pytorch_model.bin` | 2271145830 | SHA-256 `b5e0ce3470abf5ef3831aa1bd5553b486803e83251590ab7ff35a117cf6aad38` |
| `tokenizer.json` | 17098108 | SHA-256 `21106b6d7dab2952c1d496fb21d5dc9db75c28ed361a05f5020bbba27810dd08` |
| `sentencepiece.bpe.model` | 5069051 | SHA-256 `cfc8146abe2a0488e9e2a0c56de7952f7c11ab059eca145a0a727afce0db2865` |
| `config.json` | 687 | git blob SHA-1 `e6eda1c72da8f9dc30fdd9b69c73d35af3b7a7ad` |
| `tokenizer_config.json` | 444 | git blob SHA-1 `dc69ac559dcba2694012009aaa108c614541789a` |
| `special_tokens_map.json` | 964 | git blob SHA-1 `b1879d702821e753ffe4245048eee415d54a9385` |
| `modules.json` | 349 | git blob SHA-1 `952a9b81c0bfd99800fabf352f69c7ccd46c5e43` |
| `sentence_bert_config.json` | 54 | git blob SHA-1 `0140ba1eac83a3c9b857d64baba91969d988624b` |
| `config_sentence_transformers.json` | 123 | git blob SHA-1 `1fba91c78a6c8e17227058ab6d4d3acb5d8630a9` |
| `1_Pooling/config.json` | 191 | git blob SHA-1 `9bd85925f325e25246d94c4918dc02ab98f2a1b7` |

- Doğrulama: üç LFS dosyanın SHA-256 değeri `Get-FileHash` ile, yedi küçük dosyanın git blob SHA-1 değeri `git hash-object` ile API'deki değerlerle karşılaştırıldı; hepsi eşleşti. `snapshots/` altındaki dizin adı revizyon özetiyle aynıdır ve snapshot toplamı 2 293 315 801 bayttır. API küçük dosyalar için SHA-256 vermediği için onlarda git blob SHA-1 kullanıldı.
- İndirme komutu (konumsal dosya adları, `--include` yok, `HF_HUB_OFFLINE` tanımsız): `hf download BAAI/bge-m3 pytorch_model.bin config.json tokenizer.json tokenizer_config.json special_tokens_map.json sentencepiece.bpe.model modules.json sentence_bert_config.json config_sentence_transformers.json 1_Pooling/config.json --revision 5617a9f61b028005a4858fdac845db406aefb181`. Önce `--dry-run` ile 10 dosya ve boyutlar doğrulandı. Önlem olarak `--include` konumsal adlarla karıştırılmadı (varken konumsal adların yok sayılıp pytorch_model.bin'in atlanabileceği olasılığı doğrulanmadı).
- İndirilmeyenler: `onnx/` (ikinci ağırlık kopyası, 2 266 820 608 bayt), `colbert_linear.pt`, `sparse_linear.pt`, `imgs/`, `long.jpg`, `README.md`. Yoğun gömme için gerekmezler.
- Hedef: Hugging Face varsayılan önbelleği (`HF_HOME`, `HF_HUB_CACHE` ve `HUGGINGFACE_HUB_CACHE` tanımsız), repo dışında. Model, kullanıcı profilindeki `.cache/huggingface/hub/models--BAAI--bge-m3` altındadır.
- Sembolik bağlantı yok: Windows'ta Geliştirici Modu kapalı olduğu için `huggingface_hub` dosyaları kopya olarak tuttu ve uyarı verdi (`HF_HUB_DISABLE_SYMLINKS_WARNING` ile susturulur). Çift kopya oluşmadı: önbellek toplamı snapshot'tan yalnızca 5 107 bayt fazladır. Yükleme etkilenmez.
- Pickle notu: `pytorch_model.bin` pickle biçimlidir. Özet eşleşmesi dosyanın Hugging Face'teki dosyayla aynı olduğunu gösterir, güvenli olduğunu göstermez. Güvenlik "Bağımlılık ve güvenli yükleme" ekindeki koşullara dayanır (`torch>=2.6.0`, `weights_only` varsayılanı, `trust_remote_code=False`).

## Adaptör kararları (ek, 9 Aralık 2026)
Adaptör kodu (`infrastructure/bge_m3.py`) için kararlar ve bir kural. Ölçümler ve gerçek yükleme sonucu ayrı bir ekte gelir; ADR `Proposed` kalır.
- `TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD` kapısı, "Bağımlılık ve güvenli yükleme" ekindeki "doğru değer listesi" (`1`, `y`, `yes`, `true`) yerine tersine çevrildi: değişken tanımlıysa ve değeri (boşluk kırpılmış, küçük harf) {`0`, `false`, `no`, `n`, boş} kümesinde DEĞİLSE yükleme reddedilir. Gerekçe: torch'un hangi değerleri "doğru" saydığı sürümden sürüme değişebilir ve bu listeyi kopyalamak kapıyı torch'un listesine bağlar. Bilinmeyen bir değer de güvenli tarafta, yani reddedilir (kapalı hata). Hata mesajı değişkenin adını söyler, değerini asla yazmaz.
- `device="cpu"` sabittir. Gerekçe: `sentence_transformers` aygıtı kendisi seçer ve sırayla `cuda` (`:66`), `mps` (`:74`), `npu` (`:76`), `xpu` (`:78`), `hpu` (`:80-84`), `neuron` (`:85-88`) varsa onu kullanır, hiçbiri yoksa `cpu` döner (`util/environment.py:56-89`, `get_device_name`; kurulu sürümde). Aygıt seçimi makineye bağlı olur ve GPU çekirdekleri CPU'dan farklı kayan nokta sonuçları verebilir; bu ADR'nin ölçeceği norm sapması, dolgu toleransı ve gömme hızı yalnızca CPU için geçerli ve tekrarlanabilir olur. Kurulu torch CPU yapısıdır: `import torch; print(torch.__version__)` çıktısı `2.15.0+cpu`, `torch.version.cuda` `None` (9 Aralık 2026, yerel `.venv`).
- Yükleme ortamı denetimi: `huggingface_hub.constants.HF_HUB_OFFLINE` içe aktarma sırasında bir kez okunur (`huggingface_hub/constants.py:194`, kurulu sürümde). Adaptör bunu `1` yapar, kütüphaneyi içe aktarır ve sabitin `True` olduğunu denetler; başka bir kod kütüphaneyi daha önce içe aktardıysa yüklemeyi reddeder.
- Kural (eval ve retriever yolları): adaptörden önce hiçbir kod `huggingface_hub` içe aktarmaz; ilk `embed` çağrısı kütüphaneyi içe aktaran ilk yerdir. Aksi halde `HF_HUB_OFFLINE` sabiti `False` kalır ve adaptör yüklemeyi `EmbeddingError` ile reddeder (mesaj nedeni söyler: "huggingface_hub was imported before the adapter could set it"). Bu kural `eval` komutu ve `PgVectorRetriever` yazılırken geçerlidir; model testleri bu yüzden adaptörü ilk kullanan fikstüre bağlıdır.

## Adaptör ölçümleri (ek, 9 Aralık 2026)
Bu ek bge-m3 adaptörünün (`infrastructure/bge_m3.py`, `de55b3a`) gerçek modelle ilk ölçümlerini kaydeder. ADR `Proposed` kalır.

### Yöntem
- Ölçüm betiği repoda değildir (tek seferlik, oturumun geçici klasöründe). Betik SHA-256 ile tanımlanır: `643c7e84ba73460737400fb2b7d1eed68f08981d6c6c329aa76f63ce0003793d` (`measure_bge.py`). Betik modeli adaptörün kendisiyle yükler, yani adaptörün bütün koruma zinciri (kapı, `HF_HUB_OFFLINE=1`, `USE_HUB_KERNELS=0`, yerel dosya, sabit revizyon, `trust_remote_code=False`, `device="cpu"`) geçerlidir.
- Komut: `uv run python -I measure_bge.py --stage model --out <dizin> --min-free-ram-gib 7.0`. `HUGGINGFACE_TOKEN` yalnızca çocuk sürecin ortamından çıkarıldı.
- Veri: `data/raw/` altındaki üç kanun (özet doğrulaması geçti), `chunk_fixed` (1000/200) ile 356 sabit parça, `chunk_law` (≤1500 karakter) ile 624 madde bazlı parça, ve `dev` bölümünün 15 sorusu (yalnızca soru metni). Test bölümünden hiçbir şey okunmadı. Toplam 995 metin.
- Parametreler: hız örneği 64 sabit parça (her k. parça), batch 1/4/8/16/32, her biri 3 tekrar, medyan raporlandı, bir ısınma. Norm ölçümü batch 16 ile 995 metin üzerinde. Dolgu ölçümü 15 soru ve 15 uzun (≥900 karakter) sabit parça çifti; her metin tek başına (batch 1) ile 2'li çift ve 30 metinlik karışık liste (batch 1/8/16/32) karşılaştırıldı.
- Süre sınırları: ilk koşuda plan süresi sınırı 900 sn idi; 16 parçalık probe 2,12 parça/sn verdi, tahmin 1014 sn çıktı ve betik çıkış 2 ile durdu (hiçbir ölçüm çalışmadı, yükleme çalıştı). Sınırlar 1500/1800 sn'ye çıkarıldı (başka değişiklik yok), ikinci koşu çıkış 0 ile tamamlandı. Aşağıdaki sayılar ikinci koşudan.
- Ortam: Python 3.12.10, torch 2.15.0 (CPU, `torch.version.cuda` `None`, 6 iş parçacığı), transformers 5.27.0, sentence-transformers 6.3.0, huggingface-hub 2.6.0, numpy 2.5.5. Koşu öncesi boş RAM 7,64 GiB (`GlobalMemoryStatusEx`).

### Sonuçlar
Yükleme ve bellek:

| Ölçüm | Değer |
| --- | --- |
| Yükleme ve ilk gömme (ilk koşu, soğuk) | 33,16 sn |
| Yükleme ve ilk gömme (ikinci koşu) | 9,47 sn (fark büyük olasılıkla dosya önbelleği; doğrulanmadı) |
| Yükleme sonrası tepe çalışma kümesi | 1,855 GiB |
| Koşu sonunda tepe çalışma kümesi | 2,51 GiB |
| Modelin `max_seq_length` değeri | 8192 |
| En uzun metin (995 metin, belirteç) | 738; 8192'yi aşan yok |
| 10 dosyalık önbellekle yükleme | `IncompleteSnapshotError` çıkmadı, yükleme başarılı |

Norm, dolgu, tekrarlanabilirlik, adaptör:

| Ölçüm | Sonuç |
| --- | --- |
| Norm sapması, en büyük `\|‖v‖ − 1\|` (995 metin, float64'te hesaplandı) | 1,448e-7 (ortalama 4,41e-8); çıktı `float32`, 1024 boyut, hepsi sonlu |
| Dolgu: en büyük bileşen farkı, tek başına ile karşılaştırma | çift (batch 2): 1,19e-7; karışık 30 metin batch 1: 0; batch 8, 16 ve 32: 6,53e-7 |
| Dolgu: genel en büyük bileşen farkı | 6,53e-7 |
| 1 − cos (tek başına ile karşılaştırma), en büyük mutlak / işaretli | mutlak 1,77e-7; işaretli en büyük 1,11e-7 (batch 1'de bileşen farkı 0 iken bile sıfır değil: normlar 1'den ~1e-7 sapıyor) |
| Tekrarlanabilirlik (aynı 16 metin, 3 çağrı, batch 16) | bitsel eşit, fark 0,0 |
| Adaptör çıktısı ile doğrudan `encode` (32 metin) | fark 0,0; tüm bileşenler Python `float` |

Hız (64 sabit parça, 6 iş parçacığı, CPU; medyan, 3 tekrar):

| batch | 1 | 4 | 8 | 16 | 32 |
| --- | --- | --- | --- | --- | --- |
| Süre (sn) | 28,27 | 28,93 | 30,27 | 31,91 | 36,21 |
| Parça/sn | 2,26 | 2,21 | 2,11 | 2,01 | 1,77 |

Norm geçişinin (995 metin, batch 16) toplam süresi 330,6 sn (3,01 metin/sn; madde bazlı parçalar kısa olduğu için sabit parçalardan hızlı).

### Kararlar
- **`DEFAULT_BATCH_SIZE = 1`.** Kural ölçümden önce yazıldı: en hızlı batch; daha küçük bir batch en hızlının %20'si içindeyse en küçük olan. En hızlı batch 1'dir (CPU'da batch büyüdükçe yavaşladı).
- **`EMBEDDING_NORM_TOLERANCE = 1e-5` kalır.** Ölçülen en büyük sapma 1,45e-7, yani 1e-5'in 69 kat altı. Ancak sıkılaştırma ölçüt olarak ölçülen değere 10 kat pay bırakmayı gerektirir; 1e-6 için pay 6,9 kattır ve yetersiz sayıldı. Daha sıkı bir sınır başka bir makinede ya da torch sürümünde kırılabilir.
- **`BATCH_TOLERANCE = 6,53e-6`** (bileşen başına mutlak fark; ölçülen en büyük farkın 10 katı, taban 1e-6'nın üstünde). Bu değer henüz repoda değildir; sözleşme testleri gerçek modele parametrelenirken eklenecek. Beklenti (ölçülmedi): yanlış sıralanmış bir çıktının bileşen farkı bu toleransın çok üstündedir (yaklaşık 1e-2 mertebesi); ters sıra mutantıyla ölçülüp doğrulanacak.

### Batch kuralının sınırı
"En hızlının %20'si içindeki en küçük batch" kuralı sonuçlar birbirine yakınken (burada batch 1 ile 16 arasındaki fark %11) kendiliğinden en küçük batch'i seçer. Bu ölçüm, batch 1'in batch 4, 8 ve 16'dan anlamlı derecede hızlı olduğunu göstermez; yalnızca batch 32'nin belirgin yavaş olduğunu (%22) gösterir. Batch 1 bu yüzden kuralın sonucudur, kanıtlanmış bir üstünlük değildir.

### Sınırlar
- Tek makine, 6 CPU iş parçacığı; sayılar başka donanımda değişir. Tek koşu (iki koşunun ilki ölçüm üretmeden durdu), arka plan yükü denetlenmedi.
- Hız örneği 64 sabit parça (tümü yaklaşık 1000 karakter). Madde bazlı parçalar için ayrı hız ölçülmedi.
- Dolgu ölçümü 15 soru-parça çifti ve beş yapılandırma ile sınırlıdır; tolerans bu örneklemden türetildi.
- Norm ölçümü batch 16 ile yapıldı; varsayılan artık 1. Commit 3'teki gerçek model sözleşme testi normu batch 1 ile yeniden doğrulayacak.
- Ölçüm gömme kalitesini (Recall, MRR) ölçmez.

### `kernels` gözlemi
Koşuda `kernels` modülü `sys.modules` içindeydi (`USE_HUB_KERNELS=0` ve `use_kernels=False` iken). Ayrı bir kontrolle (`from sentence_transformers import SentenceTransformer`, ortam import'tan önce ayarlı, model açılmadan) modülün yalnızca kütüphane içe aktarmasıyla geldiği görüldü. Kod okumasıyla uyumlu: `transformers/integrations/hub_kernels.py:110-126`, `kernels` kurulu ve sürümü uygunsa içe aktarır; `USE_HUB_KERNELS` yalnızca kullanım kararını etkiler (`hub_kernels.py:67,72`). **İçe aktarma gözlendi, bir kernel'in çalıştırıldığı doğrulanmadı.**

### Bellek eşiği notu
Betiğin boş RAM eşiği 7,0 GiB idi (Görev Yöneticisi'nde ölçülen 7,5 GiB; betik 7,35 ve 7,64 GiB okudu). Ölçülen tepe çalışma kümesi 2,51 GiB olduğundan eşik temkinliydi: model ve ölçüm yaklaşık 2,5 GiB ile çalıştı.

## Model testleri ve tolerans (ek, 9 Aralık 2026)
Commit `ad51d96` (`test: run embedder contract against bge-m3`): `tests/model/test_bge_m3_model.py` (3 test), `tests/conftest.py` (`bge_m3_embedder` fikstürü), `tests/unit/test_embedder.py` içindeki 8 sözleşme testinin `fake` ve `bge-m3` parametreleri, `make test-model`. ADR `Proposed` kalır. Bu ek, "Adaptör ölçümleri" ekindeki "Kararlar" maddesinin `BATCH_TOLERANCE` satırını günceller: oradaki "henüz repoda değildir" ve ters sıra için "yaklaşık 1e-2 (ölçülmedi)" ifadeleri bu ekle geçersizdir.

### Tolerans
- Ölçüm 6,53e-7 (ham değer 6,5286e-7; 15 soru-parça çifti ve 30 metinlik karışık liste, batch 1/8/16/32; batch 1'de 0). ADR önerisi 6,53e-6 (ölçümün 10 katı). Test sabiti `BATCH_TOLERANCE = 1e-5`: ölçümün 15,3 katı, ADR önerisinin 1,53 katı. **`BATCH_TOLERANCE` 1e-5: Ali kararı, `ad51d96`.**
- Sınır: adaptörün varsayılan batch boyutu 1'dir ve orada ölçülen fark 0'dır; varsayılanla bu testler tam uyumu sınar, tolerans fiilen sınanmaz. Sabitin değerini gevşemeye karşı koruyan test yoktur. Batch 8 ile ikinci bir model yüklemesi bu commit'e alınmadı; bu bir sınırdır.
- Ters sıra: ters sıra mutantında ölçülen en büyük bileşen farkı 0,102 ve 0,118 (3 metinlik liste ve 2 metinlik çift, tek koşu). "~1e-2" beklentisi çürüdü; genel bir büyüklük iddiası yoktur.

### Koşular
- L1 (`make test-model`, çalışma ağacında): 11 passed, 26,46 sn, exit 0. Boşluk-yalnızca metinler gerçek modelde birim vektör verdi. Koşudan sonra kodda yalnızca bir yorum satırı ve `AGENTS.md` değişti.
- `make check`, `.venv`'de (embedding grubu kurulu, `.env` yüklenmeden): exit 0, 274 passed, 25 deselected (önceki 14 entegrasyon + 11 model), kapsama %95,50, "Contracts: 2 kept, 0 broken.", mypy "no issues found in 24 source files". Aynı sonuç grup olmayan ortamda (aşağıda).
- CI benzeri ortam (`ci2-venv`, embedding grubu yok): `exegesis.pth` eski bir klonu (`clone2\src`) gösteriyordu; ilk `make check` yanlış kodu sınadı (exit 2, kapsama %0) ve geçersiz sayıldı. `PYTHONPATH=<repo>\src` ile (`exegesis.__file__` doğrulandı) `make check` exit 0, 274 passed, 25 deselected.

### Mutasyon kanıtı (klonda, repoya girmez)
Klon HEAD'den açıldı, beş dosya kopyalandı, mutantlar yalnızca klonda uygulandı (`PYTHONPATH` ile klonun `src`'si; `exegesis.__file__` doğrulandı). Her mutant bir `make test-model` koşusu.

| Mutant | Sonuç |
| --- | --- |
| M1: çıktı ters sıra (`rows[::-1]`) | öldü: 2 test (`test_returns_one_vector_per_text_in_input_order[bge-m3]`, `test_vector_does_not_depend_on_other_texts_in_the_batch[bge-m3]`); fark 0,102 ve 0,118 |
| M2: `normalize_embeddings=False` | yaşadı, eşdeğer: modelde `2_Normalize` katmanı var (`modules.json`). "Norm denetimi Normalize çıkarılırsa yakalar" bir çıkarımdır, sınanmadı |
| M3: `float()` dönüşümü kaldırıldı | öldü: `test_returns_python_floats_not_numpy_scalars`; hata mesajı öğe türünü göstermiyor (`float32` yalnızca "Adaptör ölçümleri"ndeki önceki ölçümden alıntıdır) |
| M4: `revision` argümanı yok sayıldı | öldü: `test_load_fails_for_a_revision_that_is_not_cached`, `DID NOT RAISE EmbeddingError`; başka test düşmedi |
| M5: `local_files_only=False` | yaşadı, savunma derinliği (eşdeğer değil). `HF_HUB_OFFLINE=1` ayarlanıp kütüphane içe aktarıldığında `huggingface_hub.constants.HF_HUB_OFFLINE` `True` (adaptörün sırasını taklit eden ayrı süreçte); ağın M5 koşusunda gerçekten kapalı kaldığı ayrıca gözlenmedi |

### Sınırlar ve gözlemler
- `StubLoader(cached_revision=...)` taklidinin gerçek kütüphanenin çevrimdışı davranışını yansıtıp yansıtmadığı ayrıca karşılaştırılmadı. `test_cached_snapshot_is_the_pinned_revision` ve `test_load_fails_for_a_revision_that_is_not_cached` gerçek modelde geçti.
- Açıklanamayan gözlem: `lint-imports --no-cache` bash'te stdout `/dev/null` iken exit 1 verdi (traceback: `rich` eski Windows renderer, cp1254 `UnicodeEncodeError`); PowerShell `> $null` ve dosya/boru yönlendirmesinde exit 0. Kök neden bilinmiyor, araştırılmadı. `make check` içindeki `make arch` her ortamda exit 0.

## Hibrit arama (ek, 14 Aralık 2026)
Bu ek, hibrit arama (C yapılandırması) kararını **kod ve ölçümden önce** kaydeder ve "Sonuçlar" bölümündeki "Hibrit arama kararı ... henüz yoktur" satırını günceller. ADR `Proposed` kalır; C ölçüldükten sonra `Accepted` olur. Aşağıdaki değerler dev sonuçlarına göre değiştirilmez.

### Karar
- C, madde bazlı parçalar (`chunks`) üzerinde FTS ile vektör aramasını RRF ile birleştirir (`spec.md` bölüm 8, FR-3). Vektör tarafı B ile aynıdır: aynı parçalar, aynı gömmeler, aynı model. B ile C arasında değişen yalnızca arama yöntemidir.
- FTS yalnızca `chunks.metin` üzerinde, PostgreSQL'in `turkish` yapılandırmasıyla çalışır. `tsvector` sorgu anında hesaplanır; şema değişmez, indeks eklenmez.
- Soru terimleri **OR** ile bağlanır: `plainto_tsquery` çıktısındaki `&`, `|` ile değiştirilir. Soru sorguya yalnızca parametre olarak geçer. Gerekçe: `plainto_tsquery` terimleri AND ile bağlar; doğal dildeki bir sorunun bütün terimlerini birden içeren parça beklenmez (bu bir çıkarımdır, gerçek veride ölçülmedi).
- FTS sıralaması `ts_rank_cd(..., 1)`: `1`, skoru `1 + log(belge uzunluğu)` değerine böler (PostgreSQL 18 belgesi, bölüm 12.3.3, https://www.postgresql.org/docs/18/textsearch-controls.html, 14 Aralık 2026'da okundu).

| Sabit | Değer | Gerekçe |
| --- | --- | --- |
| `rrf_k` | 60 | Cormack, Clarke, Büttcher, "Reciprocal Rank Fusion outperforms Condorcet and individual Rank Learning Methods", SIGIR 2009: `k = 60` bir pilot çalışmada sabitlenmiş; yazarlar seçimin kritik olmadığını yazar (https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf, 14 Aralık 2026'da okundu) |
| Aday derinliği (her listeden) | 20 | `k=5`'in 4 katı. Ölçülmüş veya ayarlanmış bir değer değil, önceden seçilmiş bir değerdir |
| Liste ağırlıkları | eşit | Ayar parametresi eklememek için |

RRF skoru: parçanın bulunduğu her listedeki 1 tabanlı sırası `r` için `1 / (60 + r)` toplamı.

### Eşitlik bozma (yalnızca RRF birleşimi)
Sıra: RRF skoru azalan; eşitse vektör listesindeki sıra (listede olmayan parça en sona); sonra `kanun_no`; sonra `sira`.

Gerekçe: eşit RRF skoru yapısaldır (yalnız vektörde ve yalnız FTS'te aynı sırada çıkan iki parça eşittir). Kanun numarasının soruyla ilgisi yoktur; onunla bozmak küçük numaralı kanunu kayırır. Vektör araması ölçülmüş tabandır (B); eşitlikte B'nin sırasını korumak, C'nin B'den ayrılmasını FTS'in skor kattığı yerlere bırakır. Bedeli: eşitlikte FTS'e karşı bilinçli bir tercih vardır.

Bu, ADR-0006 "Vektör araması" bölümündeki `kanun_no`, `sira` kuralına yalnızca birleşim için eklenen bir ön adımdır. Tek listelerin (vektör, FTS) kendi eşitlik kuralı ADR-0006'daki gibidir.

`kanun_no`, `sira` adımına bugünkü iki listeyle ulaşılamaz (eşdeğer mutant Ek1); belirlenimcilik için kodda durur.

### Alternatif
- Skorların ağırlıklı toplamı: reddedildi. Kosinüs benzerliği ile FTS skoru farklı ölçektedir; normalleştirme ve ağırlık ayarı gerekir.
- BM25: reddedildi. PostgreSQL'de yerleşik değildir, ek eklenti (yeni bağımlılık) ister.

### FTS sınırları (14 Aralık 2026'da gözlendi)
`exegesis-db-1` (PostgreSQL 18.7, pgvector 0.8.7) üzerinde salt okunur `SELECT` ile, elle yazılmış örnek metinlerle; parçalar üzerinde arama yapılmadı.
- `turkish` yapılandırması ve `turkish_stem` sözlüğü (`stopwords = 'turkish'`) imajda vardır.
- Kök bulma tutarsız: `süre` → `sür`, `süresi` → `süres`; `hak` ve `hakkı` ayrı kök. Aynı kelimenin iki biçimi eşleşmeyebilir.
- `bir`, `kadar`, `olabilir`, `mi` atılmaz.
- Veritabanı yereli `en_US.utf8`: `lower('IŞIK')` → `işik` (doğrusu `ışık`).

Gözlem değil, belgeden: sıralama fonksiyonları genel (bütün belgelere ait) bilgi kullanmaz, yani IDF yoktur ve nadir terime fazladan ağırlık verilmez (aynı bölüm 12.3.3).

Bu sınırlar için özel sözlük veya stopword listesi eklenmez; C raporu bu haliyle ölçülür.

Yeniden üretmek için aşağıdaki SQL'i UTF-8 bir dosyaya (`fts.sql`) yazın ve Git Bash'ten çalıştırın (Windows PowerShell 5.1 boru hattı Türkçe karakterleri bozabilir):

```bash
docker exec -i -e PGOPTIONS='-c default_transaction_read_only=on' -e PGCLIENTENCODING=UTF8 \
  exegesis-db-1 psql -U exegesis -d exegesis -X -P pager=off -v ON_ERROR_STOP=1 -e < fts.sql
```

```sql
SHOW server_version;
SELECT extversion FROM pg_extension WHERE extname = 'vector';
SELECT cfgname FROM pg_ts_config WHERE cfgname = 'turkish';
SELECT dictname, dictinitoption FROM pg_ts_dict WHERE dictname = 'turkish_stem';
SELECT word, to_tsvector('turkish', word) AS lexemes
FROM unnest(ARRAY['süre', 'süresi', 'hak', 'hakkı', 'bir', 'kadar', 'olabilir', 'mi']) AS word;
SELECT datcollate, datctype FROM pg_database WHERE datname = current_database();
SELECT lower('IŞIK') AS lowered;
SELECT plainto_tsquery('turkish', 'Deneme süresi en fazla ne kadar olabilir?') AS query;
```

## Hibrit arama sonucu (ek, 14 Aralık 2026)

### Karar
Hibrit arama "Hibrit arama" ekindeki sabitlerle uygulandı ve dev sette B'nin altında ölçüldü. Ürünün varsayılan retriever'ı seçilmedi; Gün 10 dev turundan sonra seçilecek. Sabitler (`rrf_k`=60, aday derinliği 20, `ts_rank_cd` normalizasyonu 1, eşit ağırlık, OR) değişmez.

### Ölçülen
Commit `0dd6a76` (`dirty: false`), `gold_set_sha256` `b63dcd93835e0b016c731dfc86aac715435c532c7c80f37138d50161e2009a37`, dev, k=5; ölçülen 22, cevaplanamaz 5, taslak 0. Ölçümden sonra ayar yapılmadı ve koşu tekrarlanmadı. Test seti ölçülmedi.

| Yapılandırma | Recall@5 | MRR@5 | Rapor (`eval/reports/`) |
| --- | --- | --- | --- |
| A: sabit parça + vektör (`fixed`) | 0.7955 | 0.6288 | `fixed-dev-20261214T152844Z-0dd6a76.{json,md}` |
| B: madde bazlı + vektör (`article`) | 0.7955 | 0.6227 | `article-dev-20261214T153216Z-0dd6a76.{json,md}` |
| C: madde bazlı + hibrit (`hybrid`) | 0.6136 | 0.4386 | `hybrid-dev-20261214T153238Z-0dd6a76.{json,md}` |

- n=22 küçüktür. A ile B'nin Recall'ı eşittir ve MRR farkı küçüktür; üstünlük iddiası yapılmaz. 17 soruluk Gün 8 sayıları (`59acfeea…`) bu tabloyla karşılaştırılamaz.
- B'den C'ye Recall kaybı dört sorudandır; dördünde de Recall 1 → 0: q006, q009, q027, q030. C'nin Recall@5'te B'yi geçtiği soru yoktur; RR@5'te geçtiği tek soru q019'dur.

Salt okunur teşhis (aynı gün; ürünün `VectorRetriever`, `PostgresTextSearch`, `HybridRetriever` ve `reciprocal_rank_fusion` kodu, yalnız dev soruları):
- Vektör ilk 5'i B raporuyla, yeniden kurulan RRF ilk 5'i C raporuyla 22/22 soruda aynıdır. Raporlar parça kimliği tutmadığı için karşılaştırma madde düzeyindedir.
- Beklenen maddenin ilk parçasının sırası (vektör ve FTS top-20; birleşik listede bütün adaylar):

| Soru | Beklenen | Vektör | FTS | Birleşik | FTS tüm eşleşmeler içinde | FTS eşleşen parça (624 içinde) | Beklenen parçada eşleşen kök |
| --- | --- | --- | --- | --- | --- | --- | --- |
| q006 | 4857/34 | 3 | yok | 6 | 66 | 424 | `bir`, `iş` |
| q009 | 6502/15 | 4 | yok | 8 | yok | 147 | yok (vektör top-20'deki üç parçada) |
| q027 | 4857/63 | 5 | 12 | 7 | 12 | 90 | `hafta` |
| q030 | 6698/4 | 1 | yok | 11 | 160 | 328 | `kişisel` |

- C'nin ilk 5'inde hem vektör hem FTS top-20'de olan parça sayısı: q006 1, q009 1, q027 5, q030 5.
- Bazı soru kökleri hiçbir parçada geçmez (ör. q006 `maaş`, `yatmadı`, `durdur`, `atabilir`; q009 `boyaç`, `boyadı`, `salo`).

Teşhis betiği repoda değildir: `C:\dev\inceleme\diag_day09_hybrid.py` (SHA-256 `bb35f6ec3880b90695e6ea3ada7e2dff6e67d8d6d1aa9572e902f4c7beb324b9`), çıktısı `C:\dev\inceleme\diag-day09-hybrid-output.txt` (SHA-256 `44eba74bfcb12ad523e160c749a8c0dd99d40b5464e4ea759ab6fd102ce99043`).

### Hesapla çıkan
- İki listede birden olan bir parçanın skoru en az `2/(60+20) = 0.025`'tir; tek listede olanın en fazla `1/(60+1) = 0.0164`. Bu sabitlerle iki listedeki her parça, tek listedeki her parçayı geçer; vektörde 1. sıradaki parça da buna dahildir.
- q027 ve q030'da ilk 5'in tamamını iki listeli parçalar doldurur; q030'da vektörün 1. sırası bu yüzden 11. sıraya düşer.
- q006 ve q009'da beklenen parça yalnız vektör listesindedir. İki listeli bir parça ile vektörün ve FTS'in daha üst sıraları onun önüne geçer.

### Doğrulanmamış tahmin
- Çok parçada geçen kökler (`bir`, `iş`, `kişisel`) FTS listesine konu dışı parçalar sokuyor olabilir. Bu kökler çıkarılarak ölçüm yapılmadı.
- Soruların günlük dili ile kanunun dili farklı olabilir (kelime uyuşmazlığı). Beklenen madde metinleri bu gözle incelenmedi.
- q009'daki `par` kökü büyük olasılıkla "para"dan gelir; q006'daki "Paramı" `para` verir. Öyleyse aynı kelimenin biçimleri eşleşmez.

## Varsayılan retriever seçimi (ek, 15 Aralık 2026)
Bu ek, "Hibrit arama sonucu" ekindeki "ürünün varsayılan retriever'ı seçilmedi" ifadesini günceller; çelişen yerde bu ek geçerlidir.

### Karar kuralı
- Recall@5 birincil, MRR@5 ikincil ölçüttür.
- Bir fark ancak toplam Recall farkı en az 2 soru (≥0.083) ise VE MRR aynı yöne hareket ediyorsa anlamlıdır.
- Beraberlikte basit olan seçilir. Karmaşıklık sırası B < C < A (B, atıf için doğal birimdir: parça ile madde bire bir eşleşir).
- Kural yazıldığında Gün 9 (n=22) sonuçları biliniyordu.

### Uygulama
Dev, 24 ölçülen soru, `gold_set_sha256` `2c92…f0e3`. Raporlar: `f844e42` (A, B, C) ve doğrulama olarak `5cabf48` (geri alma sonrası B).

| config | Recall@5 | MRR@5 |
| --- | --- | --- |
| A (`fixed`) | 0.8125 | 0.6181 |
| B (`article`) | 0.8125 | 0.6333 |
| C (`hybrid`) | 0.6458 | 0.4646 |

- B – A: Recall farkı 0, beraberlik. Beraberlikte basit olan seçilir; B, A'dan basittir.
- B – C: Recall farkı 4 soru, MRR aynı yönde. B anlamlı biçimde üstündür.
- Karar: ürünün varsayılan retriever'ı B (`article`: madde bazlı parçalarda vektör araması).

### Gözlem (kural değil)
Kategori başına ortalama Recall@5 (A / B / C), kategoriler beklenen maddenin B'deki parça yapısından türetilmiştir:
- uzun parça (n=1): 0.00 / 1.00 / 1.00
- bölünmüş (n=8): 0.8125 / 0.5625 / 0.4375
- normal (n=15): 0.8667 / 0.9333 / 0.7333

B'nin bölünmüş maddelerdeki zayıflığı Gün 11 sonrası yeniden değerlendirilecek.

### Sınırlama
- Dev n=24; tek sorunun yönü sonucu belirler.
- Test seti Gün 16'ya kadar ölçülmedi; karar geçicidir.
- Gün 10'daki başlık denemesi reddedildi ve geri alındı (ADR-0006, "Gün 10 iyileştirme turu" eki).
