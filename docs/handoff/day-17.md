# Gün 17 devir notu (kapandı, 27 Aralık 2026)

Prod Docker: API'nin prod giriş noktası, süre sınırı, image, compose ve image taraması. Çalışma 26-27 Aralık'ta yapıldı. "Kanıt dosyası" denen loglar repo dışındadır (`C:\dev\inceleme\`).

## 1. Commit'ler ve CI

Commit 1-6 push edildi. CI'da dört iş var: `check`, `security`, `integration`, `image`; `image` işi commit 6 ile eklendi.

| # | Commit | Konu | CI koşusu |
| --- | --- | --- | --- |
| 1 | `d74e1dea374395546d6815a2f24b59c22609bb2d` | `feat: bound the total time of POST /ask` | ayrı koşu yok, commit 2 ile push edildi |
| 2 | `41d42492908b6f6a6ff6a14de3f337cd0b580013` | `feat: add the production API entry point` | 51993073395 success (3 iş) |
| 3 | `8c39a5662c20388674eab13d3db7b37a9116905a` | `chore: use CPU torch wheels on Linux` | 51994531054 success (3 iş) |
| 4 | `e0207e4a20f26a783c5fd70afc9941ea96e5aa75` | `chore: add the production Dockerfile` | ayrı koşu yok, commit 5 ile push edildi |
| 5 | `90cbb07c531d8eceac9d490ee7b8178c5b8ac60c` | `chore: run the api and ingest with docker compose` | 51999570144 success (3 iş) |
| 6 | `73e244886330bedf6cb1edae363a6fc43be31d5c` | `chore: scan the image with Trivy in CI` | 52093789992 success (4 iş) |
| 7 | bu commit | `docs: close day 17` | push'tan sonra |

Koşu 52093789992'nin sayıları: `check` 1318 passed, kapsama %93,95; `integration` 141 passed; `security` gitleaks 271 commit "no leaks found", semgrep 151 kural, 55 dosya, 0 bulgu, pip-audit "No known vulnerabilities found" (`torch (2.15.0)` denetlendi).

## 2. Kabul maddeleri

| Kabul | Sonuç | Kanıt |
| --- | --- | --- |
| 41 (log, sıfır olmayan çıkış, yeniden başlatma) | Geçti | `api/main.py` `install_excepthook()` çağırır; `test_a_model_that_cannot_load_ends_the_process_with_one_log_line`. Boş model klasörüyle container: deneme başına tek `uncaught error: EmbeddingError` satırı, traceback ve mesaj yok, Docker yeniden başlattı (`RestartCount` 1, 13 sn; `day17-bos-model.log`). `compose.yaml` `restart: unless-stopped` |
| 45 (non-root) | Geçti | `Dockerfile:45` `USER appuser`; çalışan `exegesis-api-1` içinde `docker exec`: `whoami` `appuser`, `id -u` `10001` (27 Aralık); CI "Image runs as a non-root user" adımı success |
| 46 (sabit etiket) | Geçti | `Dockerfile:6,10,27` ve `compose.yaml:26`: her dış image `etiket@sha256:…`, `latest` yok. `exegesis:0.1.0` yerelde kurulan kendi image'ımızdır, digest'i yoktur |
| 47 (multi-stage) | Geçti | `Dockerfile:6,27` iki `FROM`, `:35` `COPY --from=builder`; son image'da `uv`, `gcc`, `cc` yok (`command -v`, 27 Aralık) |
| 48 (kaynak limiti ve restart) | Geçti | `docker inspect` (27 Aralık): api `4294967296 4000000000 unless-stopped`, db `536870912 1000000000 unless-stopped`, ikisinde `OOMKilled` false. `ingest` 4 GiB / 4 CPU; tek seferlik iş olduğu için restart politikası yok |
| 49 (image taraması) | Geçti (aşağıdaki Trivy sınırlarıyla) | CI `image` işi (koşu 52093789992): `Total: 53 (HIGH: 53, CRITICAL: 0)`; "Fail on CRITICAL vulnerabilities that have a fix" success; "Fail on secrets" success |

CI "No private files in the image" adımı da success: iş, build'den önce yerleştirdiği sahte `.env`, `src/exegesis/.env`, `BASLANGIC.md`, `data/raw/canary`, `docs/context/canary` dosyalarını image'da bulmadı; pozitif kontrol (`exegesis/api/static/index.html`) bulundu. Adımın kırmızıya dönebildiği yerelde görüldü: image'a `src/exegesis/.env` sızdırılınca çıkış 1 (`canary-day17\red-result.txt`).

## 3. ROADMAP Gün 17 hedefi (`ROADMAP.md:45`)

| Hedef | Kanıt |
| --- | --- |
| Multi-stage | kabul 47 |
| Non-root | kabul 45 |
| Sabit etiket | kabul 46 |
| Kaynak limiti | kabul 48 |
| Image taraması | kabul 49 |
| Anlat testi "Multi-stage build neden" | geçti (26 Aralık, Ali; iki ek soruyla) |

Gün 16 anlat testi ("Faithfulness, değerlendirici yanlılığı, n sınırı") 26 Aralık'ta dosyasız tekrarlandı: geçti; bir düzeltme turu (varyans ile yanlılık farkı) ve iki ek soruyla.

Hedefte olmayan ama Gün 17'ye devredilen işler: prod giriş noktası, `/ask` toplam süre sınırı (30 sn, 504; en çok 4 eşzamanlı soru, 503), `proxy_headers=False` zorlaması, `excepthook`'un API'ye bağlanması, 0,46 eşiği. Karar ve sınırlar: ADR-0007 madde 6-8, ADR-0003.

Plandan sapmalar: uv 0.13.10 yerine 0.13.12; bellek sınırının dayanağı `anon` yerine `memory.peak` (bölüm 4); gizli anahtar kapısı CRITICAL yanında HIGH'ı da kapsar (Trivy özel anahtarları HIGH sayar).

## 4. Ölçümler

- Image: 454 MB sıkıştırılmış; Linux `.venv` 1462 MiB. CI `image` işi 3 dk 35 sn.
- Bellek (`memory.peak`, tek ölçüm): api 2014 MiB (× 1,25 = 2518), ingest 2242 MiB (× 1,25 = 2803), sınır 4096; db 75 MiB (× 1,25 = 94), sınır 512.
- Plandaki `anon` + swap (api 780, ingest 773, db 10 MiB) dayanak değil: `anon`, dosyadan okunan (mmap) model ağırlıklarını ve db'nin paylaşılan belleğini saymaz.
- Duman testi (26 Aralık, izole ağ, sahte anahtar): `/health` ve `/ui/` 200, 1001 karakter 422, 4 eşzamanlı `/ask` 503, her biri için `llm call failed: type=APIConnectionError`; healthy 22 sn; `docker stop` 2,2 sn, çıkış 0.
- `ingest` container'da varsayılan komutuyla (`--embed-articles`) `exegesis_test`'e: çıkış 0, 280 sn, 624 parça, gömmesiz 0.
- Gerçek soru (Ali, `/ui/`, 26 Aralık, tek soru): "Bir yılda toplam kaç saatten fazla fazla çalışma yaptırılamaz?" Cevap 270 saat, atıf 4857 madde 41; logda `POST /ask 200`, `request_id` `e05d923d-0822-49c4-8063-626d3fc1d986`.
- Mutasyon: commit 1'de 9/9, commit 2'de 10/10 mutant yakalandı (`day17-commit1-mutation.txt`, `day17-commit2-mutation.txt`; yalnız seçilen mutantlar).
- Trivy yerelde (27 Aralık, 0.77.0) CI ile aynı: CRITICAL 0, HIGH 53 (16 farklı CVE).

## 5. Bilinen sınırlar

- `/ask` gerçek modelle tek soruyla denendi; ret ve "doğrulanamadı" yolları gerçek modelle `/ask` üzerinden denenmedi.
- Uzun süren gerçek cevaplar eşzamanlı ölçülmedi: duman testindeki 4 istekte LLM'e ulaşılamadı, istekler kısa sürdü.
- `docker compose up` temiz makinede tek başına yetmez: model (~2,2 GB) ve kanun metinleri image'da değildir, elle indirilir (`spec.md` bölüm 5 "sıfırdan çalışır" tam karşılanmıyor).
- Trivy: 53 HIGH bulgunun hepsi taban image'daki Debian paketlerindedir ve düzeltmesi yoktur; kapı bunları geçirir, rapor adımı listeler.
- Trivy, Python yorumlayıcısının kendisini görmez (taban image onu kaynaktan derler, paket listesinde yok).
- Trivy zafiyet veritabanı her CI koşusunda güncel iner: kod değişmeden yeni bir CRITICAL yüzünden CI kırmızıya dönebilir.
- `create_host_path: false` bu makinede (Docker Desktop 4.101.0, Compose v5.8.1) etkili olmadı: `EXEGESIS_MODEL_DIR` boşken boş `model-dir-not-set` klasörü oluştu ve api yeniden başlamaya girdi.
- Docker port eşlemesi arkasında istemciler tek adres görünüp hız sınırını paylaşabilir. Planda duman testinde gözlenmesi vardı; kaydı yok.
- `src/` ve `uv.lock` değiştiği için `eval/frozen.json` mevcut kodla uyuşmaz. Test sonuçları `45ebd5e`'ye aittir; test zaten yeniden koşulmaz.
- Model yüklenirken kütüphanenin yazdığı `Loading weights` ilerleme satırı JSON değildir (açık iş).
- Cevap "Parçalara göre" diye başlıyor, iç terim kullanıcıya sızıyor (açık iş). İstem dondurulduğu için v1.0'da değişmeyecek; değişirse dev setinde yeniden ölçüm gerekir.

## 6. Devirler

- Gün 18, ayrı commit: yayın plan B (demo videosu + `docker compose up`, canlı deploy yok) için `spec.md` kapsamı ve kabul 12, 36, 40.
- Gün 18: compose için model indirme servisi.
- Gün 18: arayüz işi, demo videosundan önce, 2-3 saat sınırıyla.
- Gün 18: demo videosu.
- Gün 18: hız sınırında tutulan IP sayısının sınırı (ADR-0007 açık soru 2).
- Gün 19: README kurulum adımında `EXEGESIS_MODEL_DIR` zorunlu olarak anlatılacak.
- ADR-0007 `Accepted` (Ali, 27 Aralık).
