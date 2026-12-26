# AGENTS.md: Exegesis çalışma kuralları

Bu dosya, repo üzerinde çalışan her kodlama ajanı için kuraldır. Ali bu projeyi AI desteğiyle geliştiriyor ve her detayı anlamak istiyor; hız değil, anlaşılır ve doğrulanabilir iş hedeftir.

## Proje özeti
Exegesis (çalışma adı), Türkçe mevzuat metinleri (4857 İş Kanunu, 6502 Tüketicinin Korunması, 6698 KVKK) üzerinde soru-cevap sistemidir. Her cevap madde atfı taşır; kaynakta olmayan soruda sistem cevap vermeyi reddeder. Kalite, altın set üzerindeki eval sayılarıyla kanıtlanır. Ayrıntı: `spec.md`.

## Önce oku
1. `STATUS.md` (şu anki durum, otomatik yüklenir)
2. `ROADMAP.md` (bugünün günü)
3. `spec.md` (kapsam, gereksinimler, non-goals)
4. `docs/kabul-kriterleri.md` (58 madde, kapsam etiketleri spec.md'de)

## Süreç kuralları
- Önce plan, sonra kod. Plan onaylanmadan dosya yazma.
- `spec.md` kapsamı dışında hiçbir şey ekleme. Fikrin varsa öner, uygulama.
- Her değişiklikten sonra ilgili testi ve `make check`'i çalıştır. Çalıştırmadığın bir şeyi "çalışıyor" diye raporlama.
- Test geçmiyorsa hatayı bastırma (`except: pass`, test silme, assert gevşetme yok). Kök nedeni bul.
- Yeni bağımlılık eklemeden önce paketin gerçekten var olduğunu ve neden gerektiğini doğrula, Ali'ye sor.
- Mimari kararları `docs/adr/` altında ADR olarak kaydet (durum alanıyla: Proposed / Accepted / Superseded).
- Commit mesajı anlamlı olsun (Conventional Commits: `feat:`, `fix:`, `test:`, `docs:`, `chore:`, `revert:`). Tek commit tek amaç.
- Ali açıklamayı anlamadıysa kodu ilerletme, önce açıkla.

## Kod kuralları
- Python 3.12+, tip ipuçları zorunlu, `ruff` ve `mypy` temiz olmalı.
- Kod, değişken adları, commit ve README İngilizce; `spec.md`, ADR ve açıklamalar Türkçe.
- Katmanlar: `ingestion`, `retrieval`, `generation`, `evaluation`, `infrastructure` (PostgreSQL adaptörü), `cli` ve `api`. İç katmanlar dış katmana bağımlı olmaz (bağımlılık yönü içe doğru). LLM sağlayıcısı bir arayüzün arkasındadır.
- Bir fonksiyon/sınıf tek sorumluluk taşır. Ham `print` yok, `logging` kullan.
- Hatalar merkezi hata yönetiminden geçer, istemciye stack trace sızmaz.
- SQL sorguları her zaman parametrelidir (string birleştirme yok).

## Test kuralları
- Piramit: birim testler en çok, entegrasyon orta, uçtan uca en az.
- Mock yalnızca dış sınırda (LLM sağlayıcısı) kullan; kendi kodunu mock'layıp test ettiğini sanma.
- Kendi port'larımız (ör. `ChunkStore`) için bellek içi fake kullanılabilir: port'u gerçekten uygulayan sınıf; test sonuç durumunu doğrular, çağrı kaydı tutulmaz (ADR-0006).
- LLM çağrısı CI'da yapılmaz. Eval, ayrı ve elle tetiklenen iş akışıdır.
- Test adları davranışı anlatır (`test_refuses_when_no_article_retrieved`).

## Güvenlik kuralları
- Gizli anahtar, parola veya `.env` içeriğini asla commit etme ve asla sohbete/prompta yapıştırma.
- LLM anahtarı yalnızca `EXEGESIS_LLM_API_KEY` adıyla `.env` dosyasındadır. Sistem ortamına `ANTHROPIC_API_KEY` koyma (Claude Code abonelik yerine API ücreti keser).
- Değerlendirici (Gemini) anahtarı yalnızca `EXEGESIS_JUDGE_API_KEY` adıyla `.env` dosyasındadır; `GEMINI_API_KEY` ve `GOOGLE_API_KEY` okunmaz.
- Kullanıcı girdisi sistem talimatından ayrı tutulur, uzunluk sınırı ve rate limit uygulanır, çıktılar arayüzde kaçışlanır.
- Loglarda kişisel veri ve anahtar maskelenir.
- Ortam değişkenlerine yalnızca ad bakılır (`Get-ChildItem Env: | Select-Object -ExpandProperty Name`); değerler asla yazdırılmaz, `env`, `printenv` veya değer gösteren `grep` çalıştırılmaz.

## Yapılmayacaklar (non-goals)
Agent/MCP, mobil istemci, hesap/giriş sistemi, hukuki tavsiye, içtihat, çok dilli destek. Ayrıntı: `spec.md` bölüm 3.

## Komutlar
Komutlar repo kökünde çalışır. `Makefile` yalnızca `uv run` komutlarını çağırır.

- `uv sync --locked`: bağımlılıkları `uv.lock`'tan kurar, `dev` grubu dahil (kilit `pyproject.toml` ile uyumsuzsa hata verir).
- `uv sync --locked --group embedding`: bge-m3 adaptörü için `sentence-transformers`, `transformers` ve `torch` kurar (Windows cp312 ~227 MB; CPU torch; `.venv` ~941 MB). `make check` ve CI bu grubu kurmaz. Dikkat: düz `uv sync` (grup bayrağı olmadan) kurulu `embedding` paketlerini kaldırır (29 paket, `--dry-run` ile doğrulandı); gruba ihtiyaç varsa her zaman `--group embedding` ekle. `uv run` ve `make` grubu kaldırmaz. Linux'ta torch, PyTorch'un CPU dizininden gelir (`pyproject.toml` `[tool.uv.sources]`): CUDA paketi yoktur; prod image'ındaki `.venv` 1462 MiB (`du -sm`, 26 Aralık 2026; `dev` grubu yok, `.pyc` dosyaları dahil).
- `make check`: aşağıdaki altı hedefi sırayla çalıştırır, ilk hatada durur.
  - `make lint`: `ruff check .`
  - `make no-print`: `ruff check --select T20 src` (`print` yasağı)
  - `make format-check`: `ruff format --check .`
  - `make typecheck`: `mypy` (strict)
  - `make arch`: `lint-imports --no-cache` (katman sözleşmeleri, `pyproject.toml` `[tool.importlinter]`; `exegesis`'in her doğrudan alt modülü veya paketi bir katman olarak listelenmeli; önbellek klasörü yazmaz)
  - `make test`: `pytest -m "not integration and not model" --cov=src/exegesis --cov-fail-under=90` (entegrasyon ve model testleri hariç; veritabanı ve model gerekmez)
- `make test-integration`: `pytest -m integration --tb=short --cov=src/exegesis --cov-report=term-missing` (kapsama raporu eksik satırlarla basılır; eşik yok, kapı değildir); `e2e` işaretli testler (`tests/integration/test_e2e_ask.py`: gerçek uygulama ve gerçek PostgreSQL, yalnızca LLM ve embedder sahte) hem `integration` hem `e2e` işaretlidir, bu hedefle ve CI `integration` işinde koşar; ayrı seçmek için `pytest -m e2e`; gerçek PostgreSQL test veritabanı ister, `make check`'e dahil değildir. Yerelde `uv run --env-file .env make test-integration`. Yalnızca `EXEGESIS_TEST_DATABASE_URL` kullanılır; değişken yoksa, URL'de host veya port yoksa (tanımlıysa `EXEGESIS_DATABASE_URL` için de; libpq'nun `PGHOST`/`PGPORT` varsayılanlarına bırakılmaz), veritabanı adı `_test` ile bitmiyorsa veya `EXEGESIS_DATABASE_URL` ile aynı host, port ve veritabanını gösteriyorsa testler atlanmaz, hata ile düşer. Her test tabloları boşaltır (TRUNCATE). CI'da ayrı işte (`integration`) çalışır: pgvector servis konteyneri, parolasız (trust) ve yalnızca bu geçici konteynerde; ortamda yalnızca `EXEGESIS_TEST_DATABASE_URL` tanımlıdır.
- `make test-model`: `pytest -m model --tb=short`; gerçek bge-m3'ü yükler (`tests/model/` ve `tests/unit/test_embedder.py` içindeki `bge-m3` parametreleri). `embedding` grubu (`uv sync --locked --group embedding`) ve 10 dosyalık yerel model önbelleği ister; tepe bellek ~2,5 GiB (ölçüm: 2,51 GiB, ADR-0002), yükleme ~9–33 sn. Grup veya model yoksa testler atlanmaz, hata ile düşer. `make check` ve CI çalıştırmaz. Aynı anda iki model süreci çalıştırma.
- `python -m exegesis.api.main`: HTTP API'yi ve `/ui/`'yi başlatır (port 8000; yerelde `uv run --env-file .env python -m exegesis.api.main`). `EXEGESIS_DATABASE_URL`, `EXEGESIS_LLM_API_KEY`, `embedding` grubu ve yerel model ister; önceden `exegesis ingest --embed-articles` gerekir. **`/ask`'e gelen her soru gerçek API çağrısı yapabilir.** `EXEGESIS_API_HOST` varsayılanı `127.0.0.1`. Çıkış kodları: 2 eksik ayar; 1 model yüklenemedi (tek satır log).
- `exegesis ingest`: `data/sources.json` ve `data/raw/`'daki metinleri ayrıştırır, parçalar ve `EXEGESIS_DATABASE_URL`'deki veritabanına yazar (yerelde `uv run --env-file .env exegesis ingest`; `--manifest` ve `--raw-dir` çalışma dizinine görelidir). Çıkış kodları: 0 başarı; 1 manifest, metin veya ayrıştırma hatası; 2 kullanım hatası veya `EXEGESIS_DATABASE_URL` yok/boş; 3 veritabanı hatası; 4 gömme (embedding) hatası. Her kanun ayrı transaction'da yazılır; 1, 3 veya 4 ile çıkışta önceki kanunlar yazılmış kalabilir, komutu yeniden çalıştırmak güvenlidir. Bu hata türleri dışındaki beklenmeyen hatalar `sys.excepthook` ile (`src/exegesis/uncaught.py`, `cli.main` kurar) tek satır olarak loglanır: istisna türleri ve maskelenmiş yığın satırları, mesaj ve kaynak satırı yok; satır en çok 2048 karakter, sığmayan çerçeveler bütün olarak elenir ve sayılır; çıkış kodu yorumlayıcının 1'idir (`KeyboardInterrupt` hariç, o orijinal kancaya gider). Thread ve `main()` öncesi hatalar kapsanmaz (ADR-0006 eki).
  - `--chunking {article,fixed}` (varsayılan `article`): `article` yalnızca madde bazlı parçaları yazar; `fixed` = madde bazlı parçalar + sabit boyutlu parçalar (`chunks_fixed`, `chunks_fixed_sets`) ve bunların bge-m3 gömmeleri. `fixed`, `embedding` grubunu ve yerel model önbelleğini ister (model yükleme ~9–33 sn ek, ADR-0002). Her kanunda önce madde bazlı yol yazılır (`laws` satırı sabit tabloların yabancı anahtarıdır), sonra sabit yol, ayrı transaction'larda. Gömme, sabit yolun veritabanı yazımından önce yapılır. Sabit yol 3 veya 4 ile düşerse o kanunun madde bazlı yazımı (ve `--embed-articles` verildiyse madde gömmeleri) kalır; yeniden çalıştırmak güvenlidir (her iki yol da değişmediyse atlanır; sabit yolda gömme modeli ve revizyonu da karşılaştırılır ve atlanan kanunda model yüklenmez). Metin iki kez okunur ve ayrıştırılır (bilinçli tolerans). `fixed`'te mevcut `total laws=...` satırına ek olarak `total fixed_chunks=N` satırı basılır.
  - `--embed-articles` (varsayılan kapalı): madde bazlı parçaları bge-m3 ile gömer (`chunks.embedding`) ve kayıt tablosuna (`chunks_sets`) parça kümesi hash'i ile model ve revizyonu yazar. Gömme girdisi yalnızca parça metnidir. `embedding` grubunu ve yerel model önbelleğini ister. Kayıt eşleşiyor ve kanunda gömmesiz parça yoksa kanun atlanır, model yüklenmez. `--chunking`'den bağımsızdır; ikisi birlikte verilirse sıra kanun başına madde parçaları, madde gömmeleri, sabit parçalardır, tek gömücü kullanılır ve her adım ayrı transaction'dır: bir adım düşerse öncekiler yazılmış kalır, yeniden çalıştırmak güvenlidir.
- `exegesis eval --config {fixed,article,hybrid}`: altın setin dev sorularında (test seti için aşağıdaki "Test seti" maddesi) aramayı ölçer (`fixed`: sabit parçalarda vektör araması, `chunks_fixed`; `article`: madde bazlı parçalarda vektör araması, `chunks`; `hybrid`: aynı madde bazlı parçalarda vektör + tam metin araması, RRF ile birleştirilir, `rrf_k`=60, her listeden 20 aday, ADR-0002; k=5, Recall@5 ve MRR@5) ve `eval/reports/` altına JSON ile Markdown rapor yazar (yerelde `uv run --env-file .env exegesis eval --config fixed`, `--config article` veya `--config hybrid`; `--gold-set` ve `--out-dir` çalışma dizinine görelidir). Veritabanına salt okunur bağlanır. `article` ve `hybrid` önceden `exegesis ingest --embed-articles` ister. `embedding` grubunu ve yerel model önbelleğini ister. Çıkış kodları: 0 rapor yazıldı; 1 altın set okunamadı, ölçülecek soru yok veya rapor yazılamadı; 2 kullanım hatası veya `EXEGESIS_DATABASE_URL` yok/boş; 3 veritabanı hatası; 4 gömme (embedding) hatası; 5 index aranamıyor (boş veya başka model/revizyonla kurulmuş; `article` ve `hybrid`'de bir kanunda gömmesiz parça olması da buna girer; `hybrid` bu durumda yalnız tam metin aramasına düşmez). Ölçülecek soru yoksa çıkış 1 veritabanı bağlantısından sonradır (veritabanına ulaşılamıyorsa 3 döner). Rapordaki yanlılık notu config'e göre değişir. JSON rapordaki `top_score` sorunun en yüksek arama skorudur (yalnız cevaplanabilir dev soruları listelenir; cevaplanamazların skoru yazılmaz, test raporunda soru listesi yoktur).
- `exegesis eval --config article --answers --min-top-score X`: dev sorularının tamamını (cevaplanamazlar dahil) Claude'a sorar, `eval/runs/article-dev-<zaman>-<commit>/` altına `manifest.json` ve `answers.jsonl` yazar (soru biter bitmez bir satır; parça metni değil kimliği ve SHA-256'sı). **Gerçek API çağrısı yapar; her koşu Ali'nin onayını ister.** `--min-top-score` zorunludur, varsayılanı yoktur. `--resume <klasör>` (eşik yine verilir) yalnız `error` durumundaki soruyu yeniden dener; soru başına en çok 3 deneme. Manifest veya `HEAD:src` uyuşmazsa reddeder. Tahmini maliyet klasör başına 0,50 USD'ye ulaşınca durur (yalnız bildirilen token'dan; asıl tavan workspace sınırıdır). `EXEGESIS_LLM_API_KEY`, `EXEGESIS_DATABASE_URL`, `embedding` grubu ve yerel model ister.
- `exegesis judge --run <klasör>`: `answered` cevapları Gemini'ye değerlendirtir (`judgements.jsonl`; klasör başına en çok 30 çağrı, soru başına 3) ve `eval/reports/answers-*.{json,md}` yazar. Parçaları veritabanından okur; metin hash'i tutmazsa durur. Test koşusunu `--confirm-test` olmadan, başka değerlendirici modeli, ayarı veya istemiyle yazılmış `judgements.jsonl`'i reddeder (yeniden değerlendirme: `manifest.json` + `answers.jsonl` yeni klasöre kopyalanır). `EXEGESIS_JUDGE_API_KEY` ve `EXEGESIS_DATABASE_URL` ister; embedding modeli yüklemez.
- Test seti (varsayılan split `dev`; `--split {dev,test}`): **Ali "koş" demeden gerçek depoda `--split test` veya `--confirm-test` çalıştırılmaz.** `exegesis freeze --min-top-score X` `eval/frozen.json`'ı yazar (LLM çağrısı yok; veritabanı ve temiz ağaç ister; üzerine yazmaz); dosya commit'lenince `exegesis eval --config {fixed,article,hybrid} --split test --confirm-test`, `exegesis eval --config article --answers --split test --confirm-test --min-top-score X` ve `exegesis judge --run <klasör> --confirm-test` çalışır. Ağaç temiz değilse, `frozen.json` yok veya mevcut durumla uyuşmuyorsa (hata ilk farklı alanı adlandırır), o config için test raporu varsa, bir test koşu klasörü varken `--resume` verilmediyse veya `tam` bir test cevap raporu varsa çıkış 1; `--split test` ile `--confirm-test` birlikte verilmediyse veya `--out-dir` / `--runs-dir` varsayılandan farklıysa çıkış 2. `freeze` çıkış kodları: 0 yazıldı; 1 ağaç, altın set, `uv.lock` veya var olan dosya; 2 kullanım; 3 veritabanı (parça kümesi eksik veya bayat olması dahil).
- İki komut da `eval/runs/` ve `eval/reports/` dışında herhangi bir değişiklik (izlenmeyen dosya dahil) varsa çalışmaz. `eval/runs/` git'te izlenir; commit öncesi `gitleaks`. Çıkış kodları: 0 tamam; 1 altın set, koşu klasörü, ağaç veya rapor sorunu; 2 kullanım hatası, `EXEGESIS_DATABASE_URL` veya model anahtarı yok; 3 veritabanı; 4 gömme; 5 index aranamıyor; 6 eksik koşu (model hatası, kota, çağrı veya maliyet sınırı). `--resume` ingest değişikliğini yakalamaz; `judge`'daki hash denetimi yakalar. Arka arkaya 3 sağlayıcı hatasında (`LLMError`; sağlayıcı reddi ve okunamayan cevap sayılmaz, başarılı çağrı sayacı sıfırlar) iki komut da döngüyü `provider_fault` ile durdurup çıkış 6 verir ve sonradan `--resume` veya `judge` kaldığı yerden devam eder.
- Güvenlik taramaları (gitleaks, semgrep, pip-audit) `make check`'e dahil değildir, CI'da çalışır (`.github/workflows/ci.yml`). Yerelde elle çalıştırılır: semgrep ve pip-audit `tools/security/` projesiyle, gitleaks ayrıca kurulan ikili dosyayla.
- Komut eklenir veya değişirse bu bölüm aynı değişiklikte güncellenir.

## Kapanış
Gün sonunda `STATUS.md` ve `docs/handoff/day-NN.md` güncellenir; bugün kapanan kabul maddeleri kanıtıyla yazılır.
