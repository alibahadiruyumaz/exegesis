# Gün 2 devir notu (2 Aralık 2026)

## Yapılanlar
- Araç zinciri: `pyproject.toml` (`uv_build`, `src` düzeni), `uv.lock`, ruff (T20 dahil), mypy strict, pytest + kapsama
- Beş katman paketi (`ingestion`, `retrieval`, `generation`, `evaluation`, `api`) ve `GET /health` (`create_app()` fabrikası), `test_health_returns_ok`
- `Makefile` (`make check`), `tools/security/` ayrı uv projesi, CI (`.github/workflows/ci.yml`), README rozeti
- `.claude/agents/reviewer.md` (salt okunur inceleme ajanı), `AGENTS.md` "Komutlar" bölümü
- `/init` incelemesi, Docker/WSL salt okunur kontrolü

## Commit'ler
| Hash | Mesaj |
| --- | --- |
| `d77a150` | `chore: add uv project skeleton` |
| `beaf755` | `chore: add isolated security tooling project` |
| `de374dd` | `feat: add health endpoint` |
| `83a6db8` | `chore: add Makefile with check target` |
| `5106cbb` | `ci: add github actions workflow` |
| `398a81d` | `docs: add CI badge` |
| `57c6dcc` | `docs: add read-only reviewer agent` |
| `0eaebe5` | `docs: update AGENTS.md commands` |
| `b4ec487` | `docs: note dev group in AGENTS.md sync command` |
| `3223568` | `docs: make reviewer read files from disk` |
| (bu dosyanın commit'i) | `docs: close day 2` |

CI koşuları: `46839774272` (`5106cbb`), `46842059247` (`57c6dcc`), `46845502388` (`3223568`), üçü de success.

## Kabul maddeleri
| No | Durum | Kanıt |
| --- | --- | --- |
| 1 | Geçti | Yerel: `gitleaks dir --redact` sahte anahtarı yakaladı (`leaks found: 1`, exit 1; değer basılmadı; dosya silindi, hiçbir dala commit/push edilmedi). CI: `gitleaks git`, `fetch-depth: 0`, "9 commits scanned, no leaks found" (`46839774272`). Anahtar iptali alt maddesi: uygulanamadı, gerçek anahtar yok. `--staged` testi bilerek yapılmadı |
| 4 | Kısmi | Yalnızca `test_health_returns_ok` var; domain birim testleri sonraki günlerde. Kapsama %100 ama ölçülen kod yalnızca 11 ifade (Stmts, `make test` tablosu) |
| 5 | Geçti | CI'da ruff, format ve mypy adımları yeşil. Not: PR kapısı zorunlu değil, tek geliştirici, `main`'e doğrudan push |
| 11 | Geçti | CI: semgrep "Ran 151 rules on 7 files: 0 findings", pip-audit "No known vulnerabilities found". Not: `p/python` kural seti sürümlenmedi |
| 23 | Geçti | `uv.lock` ve `tools/security/uv.lock` depoda; CI `uv sync --locked` yeşil. Not: `uv_build` kilitte değil, `pyproject.toml` aralığıyla sınırlı (0.13.12 seçildi) |
| 24 | Geçti | `grep -rn "print(" src/` boş (exit 1); geçici `print` ile `make no-print` kırmızıya döndü (`T201`, exit 2); CI `make no-print` yeşil |
| 32 | Geçti | Ali'nin ekran görüntüleri: README'de rozet "CI passing"; Actions #2 (`57c6dcc`) ve #3 (`3223568`) yeşil. Repo private, rozet yetkili hesapla görünür |

`make check` kanıtı: yerelde exit 0; kasıtlı kırık test ile kırmızıya döndü, geri alındı.

## Anlat testi 1: proje ve non-goals (Gün 1 testinin Gün 2 açılışındaki ilk denemesi; yeni deneme Gün 3'te)
Gün 1 testinin (proje 3 cümle + non-goals) Gün 2 açılışında, örnek verilmeden verilen ilk denemesi; değiştirilmeden kaydedildi.

> 1. "belirli kanunlar ile ilgili soru cevap uygulaması şeklinde bir uygulamadır / bir soru eğer kanunda yoksa havada cevaplar vermez direk bu sorunun cevabı kanunda yoktur der / non goals prensibi ile çalışır"
> 2. "projen,n kapsam ve yöntemlerini keski şekilde belirlemek için var yani asıl olan neler yapılacağı değil nelerin yapılmayacağıdır zaman ve enerji israfını önler"

**Değerlendirme:** non-goals geçti. Proje anlatımı kısmen: kanun üzerinde soru-cevap ve kaynakta yoksa ret doğru; eksik: madde atfı, eval sayılarıyla kalite kanıtı, kanunların listesi (4857, 6502, 6698). Hata: "non-goals prensibi proje tanımı değil, süreç"; proje cümlelerinin içine girmez.

**Claude Code notu (Ali'nin cümlelerinden ayrı):** Bu projede kodlama ajanları da var; ajanlar sormadan özellik ekleme eğiliminde. `AGENTS.md`'deki "spec.md dışında hiçbir şey ekleme" kuralı bunu da engeller. Hukuki tavsiye gibi maddeler ise ayrıca sorumluluk riski taşıdığı için dışarıda.

Gün 3'te yeni deneme ayrıca eklenir; ikisi yan yana durur.

## Anlat testi 2: "CI'daki her adım neyi yakalar?"
Soruda örnek cevap veya ipucu verilmedi. **Ham cevap:** "hatayı" / "tam olarak bilmiyorum salladım"

**Durum: geçmedi** (Ali'nin kendi beyanı: tahmin). Test sonrası CI adımları adım adım anlatıldı. Gün 3 açılışında bakmadan tekrarlanacak.

## Kararlar ve gerekçeler
- **Güvenlik araçları ayrı proje:** semgrep `opentelemetry-api~=1.37` ister, fastapi `>=1.44` (PyPI `requires_dist`'ten doğrulandı); tek kilitte çözülemez. Ana lock 1.45.3, `tools/security` lock'u 1.37.0.
- **`httpx2`:** Starlette `TestClient` `httpx` kullanımını kullanımdan kaldırdı. Paket genç (ilk yayın 2026-05-11), yayıncı Pydantic Services Inc.; Ali PyPI ve GitHub sayfalarını kendisi kontrol etti.
- **gitleaks binary + SHA256 (action yok):** `gitleaks-action` özel lisanslı (v2.0.0'dan beri); binary MIT, yerelle CI aynı sürüm (8.30.1).
- **pip-audit hash'li kip:** `uv export` (hash'li) + `--disable-pip` (`--no-deps` yok) temiz çalıştı; CI bunu kullanıyor.
- **Satır sonları:** `autocrlf=true`, indeks LF, `.gitattributes` yok, gerekirse Gün 17'de değerlendirilecek.

## Notlar ve sınırlar
- `uv_build` `uv.lock`'ta değil; yalnızca `pyproject.toml`'daki aralıkla sınırlı.
- `certifi` ana kilitten çıktı (`httpx2` `truststore` kullanıyor); HTTPS doğrulaması Gün 11'de (LLM istemcisi) netleşecek.
- `httpx2-jsfetch`: yazar Hood Chatham; Ali'nin kontrolüne göre `pydantic/httpx2 #1119` ile Emscripten için kullanılıyor; PyPI kaydında kaynak adresi yok; yalnızca emscripten, kurulmuyor. **Doğrulanamadı**, "temiz" değil.
- pip-audit zafiyet testi (`requests==2.19.1`, exit 1) yalnızca `--no-hashes` kipinde gösterildi; hash'li kipte yalnızca temiz çalışma kanıtı var.
- `tools/security`'de `--no-install-package semgrep` yalnızca semgrep'in kendisini atlıyor, geçişli bağımlılıkları (84 paket) kuruluyor; CI'da tam ortam kullanılıyor.
- gitleaks sürümü ve SHA256 güncellenirken `ci.yml`'de birlikte değiştirilecek.
- CI güvenlik kapılarının kırmızı yolu CI'da denenmedi; semgrep yerelde de kırmızıya döndürülmedi; Gün 13 güvenlik turunda denenecek.
- Windows kurulum: `winget install --id ezwinports.make --exact --source winget` (4.4.1) ve `winget install --id Gitleaks.Gitleaks --exact --source winget` (8.30.1, CI ile aynı sürüm); kurulumdan sonra yeni terminal. CI'daki `make` sürümü doğrulanmadı (yerelde GNU Make 4.4.1).
- README Status bölümü eskidi, Gün 19'da düzeltilecek (kabul 10 de orada).

## Anlat testleri: Gün 3 açılışı, yeni deneme (3 Aralık 2026)
Örnek cevap ve ipucu verilmedi; cevaplar değiştirilmeden kaydedildi.

```text
exegesis projesi
bir soru cevap platformudur 50 sorululuk örnek eğitim veri seti ile 3 kanun hakkında soruları atıflarla beraber cevaplayan bir platformdur eğer bu 3 kanunda ilgili bir soru sorulmamışsa ilgili uyarı verilip kulanıcıya kanunda olmadığı belirtilir 

non goals projenin amaçları çizgilieri çizen çizgidir yani projenin yapması gerekeleri değil de asıl olarak yapmaması gerekenleri esas alır 

* ruff (lint)     özensiz kod (kullanılmayan, tanımsız)
* format kontrolü biçim bozuk 
* mypy   ekrana print bırakılmış
* pytest  davranış bozuldu
* gitleaks  sır sızmış
* semgrep   güvensiz kod yazılmış
* pip-audit  güvensiz paket kurulmuş
```

**Değerlendirme (Claude Code):**
- Test 1, kısmi: soru-cevap, atıf, 3 kanun ve ret doğru. Hata: 50 soruluk set eğitim verisi değil, kaliteyi ölçen altın settir (model eğitmek non-goal). Eksik: kanun numaraları, kalitenin eval sayılarıyla kanıtlanması. Non-goals tanımı doğru, "neden var" kısmı (kapsam şişmesini önlemek) eksik.
- Test 2, 7 adımın 6'sı doğru. Yanlış: mypy tip hatalarını yakalar (ör. `str` beklenen yere `int`); `print`'i ruff'ın T20 kuralı (`make no-print`) yakalar. İnce ayar: pytest kapsama eşiğini de denetler; pip-audit bağımlılıklarda bilinen zafiyetleri arar.

## Reviewer ajanı
- Reddetme testi (`tool_uses: 0`): ret prompt'a dayanıyor, araç kısıtının zorlanması kanıtlanmadı. Aracın bildirdiği liste: `(Tools: Read, Grep, Glob)`; dosyada `tools: Read, Grep, Glob`. `/agents` arayüzü kaldırılmış. **Araç kısıtı zorlaması çalışma anında ölçülmedi, Gün 5 öncesi tekrar bakılacak.**
- Ajan varlık iddialarında yanılabiliyor (`src/exegesis/api/app.py` var olduğu halde "yalnızca `__init__.py` var" dedi; bir satır atfı da yanlıştı).
- Bayat bağlam: ilk çağrıda ajan oturum başındaki eski `AGENTS.md` kopyasına dayandı; bu istemle (diskten oku denmişti) ajan diskten okudu, tek çalıştırmada gözlendi (`tool_uses: 1`).

## `/init`
+17 satır önerdi, reddedildi: durum cümleleri bayatlar, "httpx geri eklenmez" kaynaksız türetilmiş kural, komutlar `AGENTS.md`'ye ait; yeni dosya çıkmadı; tek test komutu ileride `AGENTS.md`'ye eklenebilir. `git restore` sonrası `CLAUDE.md` 895 bayt (CRLF), LF'de 884, hash aynı (`78b468b`); `grep -c` CR sayımı güvenilir değil, kanıt `ls-files --eol` ve `tr`.

## Docker/WSL (ham çıktı satırları)
```text
$ docker version
Client: Docker Engine - Community
 Version:           29.10.1
 ...
 Context:           desktop-linux
failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine; check if the path is correct and if the daemon is running: open //./pipe/dockerDesktopLinuxEngine: The system cannot find the file specified.

$ wsl -l -v
  NAME              STATE           VERSION
* docker-desktop    Stopped         2
```
Gün 4 öncesi Docker Desktop açılıp `docker version` Server bölümü doğrulanacak; `.dockerignore` build kontrolü o zaman.

## Açık işler
`STATUS.md` "Açık işler" bölümüyle aynı.

## Gün 3 açılış prompt'u
```text
Önce iki anlat testini bakmadan tekrar edeceğim: (1) projeyi 3 cümleyle ve non-goals'un neden olduğunu, (2) CI'daki her adımın neyi yakaladığını anlatacağım. Bana sor ve ben yanıtlamadan yanıtı söyleme; örnek cevap veya ipucu verme.
Sonra STATUS.md, docs/handoff/day-02.md, ROADMAP.md ve spec.md'yi oku, durumu 5 satırda özetle ve Gün 3'ü plan modunda çıkar.
Her dosya değişikliğini uygulamadan önce göster, onayım olmadan commit atma.
```
