# Gün 2 devir notu (2 Aralık 2026)

Ham cevaplar 28 Aralık 2026'da özetlendi.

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
Gün 1 testinin (proje 3 cümle + non-goals) Gün 2 açılışında, örnek verilmeden verilen ilk denemesi.

**Sonuç:** non-goals geçti, proje anlatımı kısmi; eksik kalan: madde atfı, kalitenin eval sayılarıyla kanıtlanması ve kanunların listesi (4857, 6502, 6698); non-goals yanlışlıkla proje tanımına katıldı.

**Claude Code notu (Ali'nin cümlelerinden ayrı):** Bu projede kodlama ajanları da var; ajanlar sormadan özellik ekleme eğiliminde. `AGENTS.md`'deki "spec.md dışında hiçbir şey ekleme" kuralı bunu da engeller. Hukuki tavsiye gibi maddeler ise ayrıca sorumluluk riski taşıdığı için dışarıda.

Gün 3'te yeni deneme ayrıca eklenir; ikisi yan yana durur.

## Anlat testi 2: "CI'daki her adım neyi yakalar?"
**Sonuç: geçmedi** (örnek cevap veya ipucu verilmedi; Ali'nin kendi beyanı: tahmin); eksik kalan: adımların tek tek neyi yakaladığı, test sonrası anlatıldı ve Gün 3 açılışında bakmadan tekrarlanacak.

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
Örnek cevap ve ipucu verilmedi.

- Test 1 (proje ve non-goals), ikinci deneme: kısmi; altın set yanlışlıkla eğitim verisi sanıldı, eksik kalan: kanun numaraları, kalitenin eval sayılarıyla kanıtlanması ve non-goals'un neden var olduğu (kapsam şişmesini önlemek).
- Test 2 (CI adımları), ikinci deneme: 7 adımın 6'sı doğru; yanlış olan mypy (tip hatalarını yakalar, `print`'i ruff'ın T20 kuralı yakalar), eksik kalan: pytest'in kapsama eşiğini de denetlemesi ve pip-audit'in bilinen zafiyetleri araması.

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
