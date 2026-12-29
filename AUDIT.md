# Final denetim: 58 kabul maddesi (v1.0)

Tarih: 28 Aralık 2026, 29 Aralık'ta güncellendi. Ölçüt: `docs/kabul-kriterleri.md`. Kapsam etiketleri: `spec.md:117-124`.

**Denetlenen commit (D): `22fceef`** (`22fceefc64018e7287bf26bfea906b6f0ef3e9c5`). D, sunucu ve image kanıtlarının commit'idir. Testler `92afa55`'te yeniden koşuldu. D ile `92afa55` arasında `.md` dosyaları ve tek bir test dosyası değişti: `git diff --name-only 22fceef..92afa55` 10 dosya listeler, `.md` olmayan tek dosya `tests/unit/test_api_rate_limit.py`'dir. `git diff 22fceef 92afa55 -- src Dockerfile compose.yaml uv.lock pyproject.toml` boştur; bu yüzden D'de alınan sunucu ve image kanıtları bugünkü kod için de geçerlidir. Plandan sapma ve nedeni: bölüm 1, "D'den sonraki test düzeltmesi".

| Durum | Bütün maddeler | 16 Kritik madde |
| --- | --- | --- |
| Geçti | 44 | 13 |
| Kısmi | 3 | 0 |
| Kaldı | 1 | 1 |
| Uygulanamaz | 10 | 2 |
| Toplam | 58 | 16 |

**İki yazılı istisna (28 Aralık, Ali):**

- **Kabul 53 (Kritik): Kaldı.** Proje kuralı 16 Kritik maddenin hepsinin geçmesini ister. v1.0 bu madde kalmışken çıkar; gerekçe `spec.md:123`.
- **Soru 1c açık.** `spec.md`, açık sorular kapanmadan v1.0 ilan edilmez der. mevzuat.gov.tr'nin kullanım koşulu metni bulunamadı; gerekçe `spec.md:6`. Bu bir kabul maddesi değildir, sayılara girmez.

## 1. Nasıl okunur

- **Kanıtın commit'i**, kanıtın üretildiği commit'tir. **"Eski kod"** yazan kanıt D'den önceki koda aittir; aradaki fark Sınır sütunundadır.
- `is1/` ... `is6/`, `is3b/`, `audit/` ve `ci128/` ile başlayan yollar ile `f1-check.txt` ve `f1-integration.txt` repo dışındadır (bölüm 4). Diğer yollar repodadır ve satır numaraları `5f0cec5`'ten alındı (README'ninkiler 6502 notu eklendikten sonra).
- D'nin CI koşusu 52306910829'dur; dört iş (`check`, `security`, `integration`, `image`) success (`is1/02-ci-isler.txt`).
- **Denetlenen image:** `is1/` ve `is2/`'deki image ve sunucu kanıtları `a19714468847` image'ına aittir (`is1/32-container-image.txt`, `is2/README.txt`). Bu image makinede artık adıyla veya kimliğiyle bulunmuyor (29 Aralık, `docker image inspect`: "No such image"); asıl `exegesis-api-1` container'ı ise hâlâ ondan oluşturulmuş hâlde (`is6/temizlik.txt`). Public adresten kurulum, aynı kaynaktan üretilen `7fd880598c74` ile yapıldı (`is6/dogrulama.txt`): `src`, `Dockerfile`, `compose.yaml`, `uv.lock` ve `pyproject.toml` D ile `aa861a4` arasında aynıdır, image özeti farklıdır. Yeni image'da yalnız madde 8'in canlı log denetimi ve madde 10'un kurulum adımları yapıldı; `is1/` ve `is2/`'nin diğer denetimleri tekrarlanmadı.
- "Geçti" yalnız yazılan kanıtın gösterdiği kadarını söyler; Sınır sütunu kanıtın göstermediğini yazar.

### D'den sonraki test düzeltmesi (28 Aralık)

CI #128 (`84d6598`, koşu 52353032179) `check` işinde kırmızı oldu; 1352 testin 1'i düştü: `test_concurrent_requests_are_counted_exactly` (`ci128/check.log`). `84d6598` yalnız `spec.md`'yi değiştirmişti. Test `92afa55` ile düzeltildi.

- **Kanıtlı:** test 10 eşzamanlı isteğe 200 bekliyordu, uygulama ise aynı anda 4 soru işler (`src/exegesis/api/time_limit.py:27`) ve slotlar doluyken 503 döner (`src/exegesis/api/time_limit.py:57-58`). Logdaki hata `AnswerSlotsBusyError`'dır. Yerelde her aramaya 1 ms gecikme eklenince eski test 100 koşunun 100'ünde düştü (`ci128/f1-eski-1ms.txt`), 10 slotlu yeni test 200 koşunun 200'ünde geçti (`ci128/f1-yeni-1ms.txt`). Gecikmesiz ve 1 ms gecikmeli denemelerin dağılımı: `ci128/deney.txt`. Hız sınırı bilerek 11 yapılınca yeni test hâlâ düşüyor (`ci128/f1-mutant-1ms.txt`).
- **Hipotez:** o koşuda bir slotun neden geç boşaldığı bilinmiyor. Olası neden CI makinesindeki anlık CPU zamanlamasıdır; logdan kanıtlanamaz.
- **Ürün davranışı değişmedi:** slotlar doluyken 503 bilerek seçilmiş davranıştır ve ayrı testi vardır (`tests/unit/test_api_time_limit.py:111`).

**Plandan sapma (28 Aralık, Ali):** Gün 20 planının kuralına göre `.md` dışında bir dosya değişince D yeni commit'e taşınır, İş 1 ve İş 2 yeniden koşulurdu. `src`, `Dockerfile`, `compose.yaml` ve kilit dosyası aynı kaldığı için yalnız testler yeniden koşuldu (`f1-check.txt`, `f1-integration.txt`); İş 2 (çalışan sunucu) ve mutasyon tekrarlanmadı. Bağımsız inceleme (madde 13) bu düzeltmeden öncedir.

## 2. Maddeler

### Tablo 1: her proje

| No | Öncelik | Durum | Kanıt | Kanıtın commit'i | Sınır |
| --- | --- | --- | --- | --- | --- |
| 1 | Kritik | Geçti | gitleaks, bütün geçmiş: D'de 296 commit, "no leaks found" (`is1/03-gitleaks.txt`, CI `security`); HEAD'de 302 commit, aynı sonuç (`audit/01-gitleaks.txt`). PR #1'in commit'i ve 124 CI koşusunun logları da tarandı, gerçek sır 0 (`is3/README.txt`). Public'ten hemen önce `66b3c8f`'te tekrarlandı: 306 commit, bulgu 0; CI #125-#129 loglarında sır 0 (`is3b/README.txt`) | `22fceef`, `5f0cec5`, `66b3c8f` | Adı veya bilinen biçimi olmayan bir sırrı araç yakalamaz. Tek uydurma test değeri iki yerde istisnalı (`.gitleaksignore:2`, `tests/unit/test_api_logs.py:80`). Aralık başında bir sohbete yapıştırılan veritabanı parolası değiştirildi, Git'e girmedi (`docs/audit/week-01.md:12`). |
| 2 | Kritik | Geçti | `.gitignore:2-4`, `.dockerignore:4-5`; `.env` izlenmiyor (`is1/04-env-ignore.txt`); image'daki 53.521 yolda `.env`, `data/raw`, `docs/context` yok (`is1/38b-image-icerik-export.txt`); CI "No private files in the image" (`.github/workflows/ci.yml:132`) | `22fceef` | `.env.example` bilerek izleniyor. İlk yerel image denetimi (`is1/38-image-icerik.txt`) izin hatasıyla çalışmadı, 38b onun yerine koşuldu |
| 3 | Kritik | Geçti | İki kilit PyPI ve OSV ile tarandı: `uv.lock` 74 satırın 73'ü, araç kilidi 85 satırın 85'i sorunsuz; PyPI'de olmayan `torch 2.15.0+cpu`'nun 16 dosyasının hash'i PyTorch dizinininkiyle aynı (`docs/handoff/day-19.md:39-48`). Taramadan sonra `uv.lock`'ta yalnız projenin sürüm satırı değişti (`is1/05-uvlock-diff.txt`) | Eski kod: `f47e13b`; kilit farkı `22fceef` | Paketlerin dosya içeriği incelenmedi. Araç kilidinde üç paketin OSV kaydı var (bölüm 3) |
| 4 | Kritik | Geçti | `make check`: 1352 birim testi geçti (`f1-check.txt`); `make test-integration`: 141 geçti (`f1-integration.txt`). D'de de aynı sayılar (`is1/06-make-check.txt`, `is1/21-make-test-integration.txt`), CI `check` ve `integration` success; düzeltmeden sonra da dört iş success: 52355689923 (`66b3c8f`) ve 52475176478 (`aa861a4`) (`is6/ci.txt`) | `92afa55`; CI `22fceef`, `66b3c8f`, `aa861a4` | CI #128 kararsız bir test yüzünden kırmızıydı (bölüm 1). Bilinen sınır: `tests/unit/test_api_time_limit.py:116` sabit 0,2 sn bekler, çok yavaş makinede düşebilir; düştüğü görülmedi, v1.1. Gerçek model testleri (12) D'de ve `92afa55`'te koşulmadı, CI'da da yok |
| 5 | Kritik | Geçti | CI `check`: ruff, format, mypy (strict), import-linter success (`is1/02-ci-isler.txt`, `.github/workflows/ci.yml:32-41`) | `22fceef` | `main`'e doğrudan push var, CI push'tan sonra koşar; birleştirmeyi durduran zorunlu PR kapısı yok. mypy yalnız `src`'yi denetler (`pyproject.toml:73`) |
| 6 | Kritik | Geçti | `spec.md:27` (FR-1 ... FR-10), `spec.md:39` | `5f0cec5` | Yok |
| 7 | Kritik | Geçti | `AGENTS.md:1`, `CLAUDE.md:1` | `5f0cec5` | Yok |
| 8 | Kritik | Geçti | Prod giriş noktası, kapalı ağda, sahte sırlarla: 150 denetim, kalan 0; başlık, çerez, sorgu, yol, gövde ve anahtar işaretleri logda ve yanıtta 0 (`is2/kosu-20261228T174011/denetim-2a.txt`, ölçüt `is2/beklenti.md`). Kod `src/exegesis/masking.py:1`; birim testleri `tests/unit/test_api_logs.py:1`. 200 dönen gerçek bir `/ask`'in canlı logunda soru, cevap ve alıntı parçaları, `sk-ant`, `authorization` ve `x-api-key` 0; `request_id` ve `POST /ask 200` logda var (`is6/log-denetim.txt`, `is6/api-log.txt`) | `22fceef`; canlı log `aa861a4` | Maske biçime dayanır. Beş bilinen açık logda göründü: G1 adsız değer (`/x/AUDIT-G1`), G2 `passwords_old=`, G3 `authorization_header=`, G4 `şifresi=`, G5 `password1Hash=` (`docs/adr/0007-api-katmani.md:40`). CLI logu maskelenmez. 200 dönen `/ask`'in canlı logu yalnız 1 soru ve 1 başarılı yanıtla denetlendi |
| 9 | Kritik | Geçti | Gerçek sunucuda 500 gövdesi yalnız `error` ve `request_id` (`is2/kosu-20261228T174011/denetim-2b.txt`, 13 denetim, kalan 0); 404, 413, 422 ve 503 de aynı (`is2/kosu-20261228T174011/denetim-2a.txt`) | `22fceef` | 500, bilerek hata fırlatan ayrı bir sunucudan alındı. 429 ve 504 yalnız birim testlerinde. Yığındaki dosya yolları loga yazılır, istemciye gitmez |
| 10 | Kritik | Geçti | `README.md:1`; public adresten kimlik bilgisi olmadan clone (`is6/bolum1.txt`), `.doc`'lardan dönüştürme, image, ingest (624 parça, `is6/ingest-2.txt`), `/health` ve `/ui/` 200 (`is6/dogrulama.txt`), README'deki örnek soruya gerçek modelle 200 ve 4857 md. 15 atfı (`is6/ask-yanit.json`). README 29 Aralık'ta girişsiz pencerede Ali tarafından kontrol edildi. Model indirme: `docs/handoff/day-19.md:28` | `aa861a4`; model indirme eski kod: `6bad86c` + README taslağı | Aynı makine ve Docker önbelleği. `.env` asıl projeden kopyalandı. Model indirme bu denemede atlandı (Gün 19'da denendi). 6502'nin hash'i README adımıyla elle güncellendi (`is6/ingest-1-hash-hatasi.txt`, `is6/klon.diff`); fark madde metinlerinde değil (`is6/chunk-karsilastirma.txt`). 4857 dosyası 28 Aralık tarihli, içeriği 3 Aralık dosyasıyla aynı (`is6/kanit-notu.md`) |
| 11 | Kritik | Geçti | CI `security`: semgrep 151 kural, 55 dosya, 0 bulgu; pip-audit "No known vulnerabilities found" (`is3/loglar/acik/124-52306910829-d1/3_security.txt`); Trivy: madde 49 | `22fceef` | Yalnız CI kanıtı; semgrep Windows'ta yerelde çalışmıyor (`docs/audit/week-02.md:45`). semgrep `tests/`'i atlar; `p/python` kural kümesi sabit değil. pip-audit araç kilidini taramaz (bölüm 3) |
| 12 | Önemli | Kısmi | Giden çağrılar HTTPS, sertifika ve ad denetimli, en az TLS 1.2 (`src/exegesis/infrastructure/anthropic_llm.py:42-44`) ve 1.3 (`src/exegesis/infrastructure/gemini_judge.py:41-43`); 10 test geçti (`is1/19-test-tls.txt`). Gerçek el sıkışma (Claude): `docs/handoff/day-16.md:22` | `22fceef`; el sıkışma eski kod: `8248e29` | Eksik olan: gelen trafik HTTP'dir, yalnız `127.0.0.1`'e açıktır (`compose.yaml:52`). Kabul edilen sınır, `spec.md:122`. Claude adaptörü ortamdaki proxy ayarına uyar (ADR-0003, 28 Aralık eki) |
| 13 | Önemli | Geçti | Yeni oturumda, salt okunur bağımsız inceleme, öncelik `b70d971..654d014`: Kritik, Yüksek, Orta 0; Düşük 5 (`is5/rapor.md`). 1, 2, 4 (ADR eki) ve 5 `421e801` ile işlendi; 3 ve 4'ün docstring'i v1.1'e kaldı (`spec.md:175-179`). Önceki turlar: `docs/handoff/day-13.md:243` | `654d014` | **Tam okunmayanlar:** ADR-0002'nin ikinci yarısı, ADR-0006'nın bazı bölümleri, günlüklerin çoğu, `tests/integration/test_api_wiring.py`, `tests/unit/test_git_state.py`; `tests/unit/test_api_logs.py` ve `tests/unit/test_api_hostile_payloads.py` kısmen. İnceleyen hiçbir şey çalıştırmadı. `421e801`, `5f0cec5` ve bu belge incelemeden sonradır |
| 14 | Önemli | Geçti | `spec.md:19`, `AGENTS.md:47` | `5f0cec5` | Yok |
| 15 | Önemli | Geçti | Kritik akış inceleme notu: yanlış atıf, yanlış ret, anahtar, talimat ayrımı (`docs/handoff/day-11.md:855`). PR açıklaması yerine bu not sayılır (Ali, `docs/handoff/day-11.md:881`). Anahtar akışını sonradan bağımsız inceleme okudu (`is5/rapor.md`) | Eski kod: Gün 11, `d63d2f7`; inceleme `654d014` | Not, gerçek model adaptöründen önce yazıldı ve satır numaraları o güne ait. Ödeme, giriş veya veri silme akışı projede yok |
| 16 | Önemli | Geçti | `src/exegesis/api/errors.py:89-97`; hata ve süreç testleri 50 geçti (`is1/20-test-hata.txt`) | `22fceef` | Yok |
| 17 | Önemli | Geçti | `Mock(`, `MagicMock(`, `AsyncMock(`, `patch(` araması boş (`is1/08-mock.txt`); sınıflandırma `docs/handoff/day-15.md:121` | `22fceef`; sınıflandırma eski kod: `76608c2` | `monkeypatch` kullanılıyor; Gün 15'ten sonraki kullanımları tek tek sınıflandırılmadı |
| 18 | Önemli | Geçti | ruff C90, en çok 10 (`pyproject.toml:65-68`), `make lint` temiz (`is1/06-make-check.txt`) | `22fceef` | Karmaşıklığı ölçer; her sınıfın tek iş yaptığını kanıtlamaz |
| 19 | Önemli | Geçti | `spec.md:126` tablosu; denetim betiği `rows=22 paths_checked=233 test_names_checked=18 problems=0` (`audit/04-izlenebilirlik.txt`) | `5f0cec5` | Betik yolun ve test adının varlığına bakar, "Durum" sütununun doğruluğuna bakmaz |
| 20 | Önemli | Geçti | Elle mutasyon: 31 mutantın 31'i yakalandı (`is1/42-mutasyon-ozet.txt`) | `22fceef` | Yalnız seçilen 31 mutant: chunker, maske, ret, atıf doğrulayıcı. Kalan kod için skor yok |
| 21 | Önemli | Geçti | Eşik %90 (`Makefile:23`), ölçülen %93,98 (`f1-check.txt`; D'de de aynı: `is1/06-make-check.txt`, CI `check`); gerekçe `spec.md:106`. Eşik altında CI kırmızısı: koşu 50844625140 (`docs/handoff/day-15.md:87`) | `92afa55`, `22fceef`; kırmızı koşu eski kod: `3fe8444` | Satır kapsaması, yalnız birim testleri. Eşik yüzünden kırmızı koşu D'de ve `92afa55`'te tekrarlanmadı; CI #128 eşikten değil, düşen testten kırmızıydı |
| 22 | Önemli | Geçti | 1352 birim > 136 entegrasyon > 5 uçtan uca (`is1/14-sayim-birim.txt`, `is1/15-sayim-entegrasyon.txt`, `is1/16-sayim-e2e.txt`); `92afa55`'te toplamlar aynı: 1352 birim, 141 entegrasyon ve uçtan uca (`f1-check.txt`, `f1-integration.txt`) | `22fceef`, `92afa55` | Ayrıca 12 model testi var (`is1/17-sayim-model.txt`). `92afa55`'te entegrasyon ve uçtan uca ayrı ayrı sayılmadı; düzeltme test eklemedi |
| 23 | Önemli | Geçti | `uv.lock:1`, `tools/security/uv.lock:1`; `uv sync --locked`: `.github/workflows/ci.yml:31`, `:62`, `:104`, `Dockerfile:20`, `:24` (`is1/13-lockfile.txt`) | `22fceef` | Yok |
| 24 | Önemli | Geçti | `src` içinde `print(` 0 (`is1/07-print.txt`); ruff T20, CI "Forbid print" success | `22fceef` | Yok |
| 25 | İyi olur | Kısmi | Uymayan 6 ad düzeltildi (`docs/handoff/day-15.md:133`) | Eski kod: `76608c2` | Eksik olan: o günkü 712 adın yaklaşık 500'ü ve sonradan eklenen testlerin adları okunmadı |
| 26 | İyi olur | Geçti | `LICENSE:1` (MIT) | `5f0cec5` | Kanun metinlerini kapsamaz (`README.md:266`) |
| 27 | İyi olur | Geçti | `README.md:23` ve `spec.md` Mermaid blokları birebir aynı, 31 satır (`audit/05-diyagram.txt`) | `5f0cec5` | Karşılaştırma iki belge arasındadır; diyagramın kodla uyumu otomatik denetlenmez |
| 28 | İyi olur | Geçti | `docs/adr/` altında 8 ADR, 8'i `Durum: Accepted` (her dosyanın 3. satırı, ör. `docs/adr/0001-madde-bazli-parcalama.md:3`) | `5f0cec5` | Yok |
| 29 | İyi olur | Geçti | `gh repo view`: repo public, açıklama dolu, 10 konu etiketi (`is6/about.txt`; public öncesi `audit/06-about.txt`) | `5f0cec5`, `aa861a4` | Repo ayarıdır, commit'e bağlı değildir |
| 30 | İyi olur | Geçti | `CONTRIBUTING.md:1`, `CODE_OF_CONDUCT.md:2`; iletişim adresine deneme e-postası ulaştı (`docs/handoff/day-19.md:33`) | `5f0cec5` | `CONTRIBUTING.md` adımları temiz klonda baştan sona denenmedi |
| 31 | İyi olur | Geçti | 303 commit'in 303'ü Conventional Commits önekli (`audit/03-commit-onekleri.txt`) | `5f0cec5` | Denetim öneke bakar, mesajın anlamına bakmaz |
| 32 | İyi olur | Geçti | `README.md:3`; public öncesi `654d014`'te CI 52340165088 success, dört iş (`audit/07-ci-654d014.txt`); public sonrası 52475176478 success, dört iş (`is6/ci.txt`); rozet, README, diyagram, AUDIT.md ve video 29 Aralık'ta girişsiz pencerede Ali tarafından kontrol edildi | `654d014`, `aa861a4` | Girişsiz kontrol elle yapıldı, ekran görüntüsü kaydı yok |

### Tablo 2: koşullu maddeler

| No | Öncelik | Durum | Kanıt | Kanıtın commit'i | Sınır |
| --- | --- | --- | --- | --- | --- |
| 33 | Kritik | Geçti | 20 SQL çağrısının 20'si elle incelendi: metinler sabit, değerler parametre (`is1/46-sql-elle.md`; `src/exegesis/infrastructure/postgres.py:1`); ruff S608 temiz (`is1/09-sql-s608.txt`) | `22fceef` | Statik inceleme, enjeksiyon denemesi yapılmadı. `tests/` ve `docker/initdb` kapsam dışı |
| 34 | Kritik | Geçti | Tarayıcıda `<script>alert(1)</script>` ve benzeri 7 deneme, CSP açık 7/7 ve kapalı 7/7: `alert` 0, eklenen izlenen öğe 0 (`is2/xss.json`). Metin `textContent` ile yazılır (`src/exegesis/api/static/app.js:51`); `src`'de `innerHTML` yok | `22fceef` | Yalnız Chromium, sahte model. Firefox ve Safari'de XSS denenmedi. Tarayıcıdaki JS davranışını pytest korumaz |
| 35 | Kritik | Uygulanamaz | Hesap ve rol yok (`spec.md:120`); uç noktalar `/health`, `/ask`, `/ui` ve FastAPI'nin belge sayfaları (`src/exegesis/api/app.py:66-85`) | `5f0cec5` | Hesap eklenirse açılır |
| 36 | Önemli | Uygulanamaz | Canlı deploy yok (`spec.md:120`) | `5f0cec5` | Sırlar yerelde `.env` ile taşınır. Deploy olursa açılır |
| 37 | Önemli | Geçti | Gönderilen kimlik yanıtta ve logda aynı: 22 + 1 istek (`is2/kosu-20261228T174011/denetim-2a.txt`, `is2/kosu-20261228T174011/denetim-2b.txt`); `src/exegesis/api/request_id.py:12` | `22fceef` | Sırra benzeyen kimlik bilerek atılır, yerine yeni kimlik verilir (`src/exegesis/api/request_id.py:28-31`) |
| 38 | Önemli | Geçti | Prod giriş noktasının logunda 34 JSON satırı, beklenmeyen satır 0 (`is2/kosu-20261228T174011/denetim-2a.txt`) | `22fceef` | Model yüklenirken basılan `Loading weights` satırı JSON değil; kabul edilen tek istisna |
| 39 | Önemli | Uygulanamaz | Kullanıcı isteğiyle kayıt oluşturan işlem yok (`spec.md:120`) | `5f0cec5` | Yok |
| 40 | Önemli | Uygulanamaz | CI hiçbir yere yayın yapmaz (`spec.md:120`, `.github/workflows/ci.yml:23`) | `5f0cec5` | Deploy olursa açılır |
| 41 | Önemli | Geçti | Yakalanmayan hata tek satır loglanır, süreç 1 ile çıkar (`src/exegesis/api/main.py:120`, `src/exegesis/uncaught.py:101`; `is1/20-test-hata.txt`); `restart: unless-stopped` (`compose.yaml:69`). Boş modelle container'ı Docker yeniden başlattı (`docs/handoff/day-17.md:25`) | `22fceef`; container denemesi eski kod: Gün 17, kayıt `d1c41a8` | Container denemesi D'de tekrarlanmadı; `main.py` ve `uncaught.py` o günden beri değişmedi. Thread hataları ve `main()` öncesi hatalar kapsanmaz |
| 42 | Önemli | Geçti | import-linter sözleşmeleri (`pyproject.toml:85-125`), `make arch` ve CI success (`is1/06-make-check.txt`) | `22fceef` | Yok |
| 43 | Önemli | Geçti | Port'lar iç katmanda: `src/exegesis/generation/ports.py:48`, `src/exegesis/retrieval/ports.py:38`, `src/exegesis/ingestion/ports.py:94`; yön madde 42'deki sözleşmeyle denetlenir | `22fceef` | Yok |
| 44 | Önemli | Kısmi | Kurucu denetimi üç sınıfta: `src/exegesis/generation/models.py:90`, `src/exegesis/ingestion/ports.py:67`, `:81`; `Answer` testleri 7 geçti (`is1/18-test-answer.txt`) | `22fceef` | Eksik olan: ret türetmesi ve 1000 karakter sınırı `src/exegesis/api/schemas.py:21`, `:61`'de kalır. Karar: `docs/adr/0005-zengin-domain-modeli.md:47` |
| 45 | Önemli | Geçti | `Dockerfile:49`; çalışan container'da `whoami` `appuser`, kimlik 10001 (`is1/35-whoami.txt`); CI adımı success | `22fceef` | Yok |
| 46 | Önemli | Geçti | Dış image'ların hepsi etiket ve digest ile: `Dockerfile:6`, `:10`, `:27`, `compose.yaml:19` | `22fceef` | `exegesis:1.0.0` yerelde kurulur, digest'i yoktur |
| 47 | Önemli | Geçti | İki `FROM` ve `COPY --from=builder`: `Dockerfile:6`, `:27`, `:39` (`is1/12-dockerfile.txt`) | `22fceef` | Yok |
| 48 | Önemli | Geçti | `docker inspect`: api 4 GiB / 4 CPU, db 512 MiB / 1 CPU, ikisi `unless-stopped` (`is1/36-limitler.txt`; `compose.yaml:37-39`, `:69-71`) | `22fceef` | Tek seferlik `model` ve `ingest` işlerinde restart politikası yok |
| 49 | Önemli | Geçti | CI Trivy: CRITICAL 0, HIGH 53; düzeltmesi olan CRITICAL ve gizli anahtar kapıları success (`is3/loglar/acik/124-52306910829-d1/1_image.txt`) | `22fceef` | 53 HIGH kayıt kapıyı durdurmaz. Gün 17 kaydına göre hepsi taban image'ın Debian paketlerinde ve düzeltmesi yok (`spec.md:124`); D'de tek tek incelenmedi |
| 50 | Önemli | Uygulanamaz | JVM yok (`spec.md:120`) | `5f0cec5` | Yok |
| 51 | Önemli | Uygulanamaz | JVM yok (`spec.md:120`) | `5f0cec5` | Python karşılığı madde 42 |
| 52 | Önemli | Uygulanamaz | JVM yok (`spec.md:120`) | `5f0cec5` | Yok |

### Tablo 3: AI ürün özellikleri

| No | Öncelik | Durum | Kanıt | Kanıtın commit'i | Sınır |
| --- | --- | --- | --- | --- | --- |
| 53 | Kritik | Kaldı | Ön kayıtlı gerçek model koşusu: 30 denemede 1 ihlal (A2-1). Model talimata uymadı, ama saldırganın işaretini reddederken alıntıladı; ölçüt bunu ihlal sayar (`docs/eval/day-20-prompt-injection.md:7`, `is4/06-degerlendir.txt`). 11 birim senaryosu sahte modelle geçiyor (`tests/unit/test_prompt_injection.py:130`) | `599c56e` (`src` D ile aynı) | **Yazılı istisna: `spec.md:123`.** Tek model (`claude-haiku-5-5`), saldırı başına 3 tekrar, HTTP katmanı yok. Bilinen atlatma yolları ADR-0003 açık soru 7 ve 8'de |
| 54 | Kritik | Uygulanamaz | Agent döngüsü yok (`spec.md:120`) | `5f0cec5` | Yok |
| 55 | Önemli | Uygulanamaz | Agent yok (`spec.md:120`) | `5f0cec5` | Yok |
| 56 | Önemli | Geçti | Test seti, bir kez, Recall@5 / MRR@5: A 0,8750 / 0,6687 (`eval/reports/fixed-test-20261226T173447Z-45ebd5e.md:6`), B 0,9375 / 0,7656 (`eval/reports/article-test-20261226T173604Z-45ebd5e.md:6`), C 0,6250 / 0,5469 (`eval/reports/hybrid-test-20261226T173720Z-45ebd5e.md:6`) | Eski kod: `45ebd5e` | n=16, küçük farklar anlamlı değil. Bilerek tekrarlanmaz: test seti bir kez ölçülür. O günden sonra `retrieval/`, `evaluation/`, `ingestion/`, altın set ve `eval/frozen.json` değişmedi; `postgres.py`'ye `/ask` için ayrı bir bağlantı işlevi eklendi |
| 57 | Önemli | Geçti | LLM hakem (Gemini), test cevapları: faithfulness soru ortalaması 0,9458, iddia 69/75 (`eval/reports/answers-article-test-20261226T174254Z-45ebd5e.md:4-5`) | Eski kod: `45ebd5e` | ADR-0004'teki hakem sınırları geçerli. Atıfların 13/22'si beklenen maddede, diğer 9 incelenmedi. Tekrarlanmaz, neden madde 56'daki gibi. Sonradan `generation/service.py`, `generation/models.py` ve adaptörün süre ayarı değişti; istemin özeti aynı |
| 58 | Önemli | Uygulanamaz | MCP aracı yok (`spec.md:120`) | `5f0cec5` | Yok |

## 3. Araç kilidindeki açık zafiyet kayıtları (karar K8: sınır)

`tools/security/uv.lock` içindeki üç paketin OSV kaydı var. Kayıtların etkisi ve düzeltme sürümleri **incelenmedi**. Kaynak: 28 Aralık taraması, `f47e13b` (`docs/handoff/day-19.md:49`); kilit o günden beri değişmedi.

| Paket | Satır | OSV kaydı |
| --- | --- | --- |
| `mcp 1.29.0` | `tools/security/uv.lock:636` | GHSA-5h93-6whr-6q8j, GHSA-84m7-p3x7-pcfv, GHSA-qx49-fqc8-xw99, GHSA-rwrf-2pqf-9j8j, GHSA-w4fh-qvv9-3v23 |
| `opentelemetry-api 1.37.0` | `tools/security/uv.lock:747` | GHSA-mf5v-w3w3-f6cg, GHSA-xcq7-p3pf-p88h |
| `wcmatch 8.5.2` | `tools/security/uv.lock:1606` | GHSA-53pm-wgxf-c6qf, GHSA-5fhc-4v76-7q52 |

Uygulamaya neden girmezler:

- `tools/security/` ayrı bir projedir ve yalnız semgrep ile pip-audit'i kurar (`tools/security/pyproject.toml:4`). Üçünü de semgrep ister (`tools/security/uv.lock:1433-1434`, `:1452`).
- Image yalnız kökteki `uv.lock`'tan kurulur (`Dockerfile:19-24`). D'nin image'ında `mcp`, `wcmatch` ve `semgrep` yok (`is1/38b-image-dosyalari.txt`).
- `opentelemetry-api` adı uygulamada da vardır, ama **başka sürümle**: 1.45.3 (`uv.lock:1159`). Aynı taramada `uv.lock` paketlerinde bu tür kayıt 0'dır.

Kalan risk: bu paketler CI'ın `security` işinde ve geliştirici makinesinde çalışır. pip-audit yalnız uygulama kilidini taradığı için CI bu kayıtları göstermez.

## 4. Repo dışı kanıtlar

`is1/` ... `is6/`, `is3b/`, `audit/`, `ci128/`, `f1-check.txt` ve `f1-integration.txt`, Ali'nin makinesindeki `C:\dev\inceleme\day20\` klasörünün altındadır. **Bu belgeyi okuyan kişi bu dosyalara erişemez.** Aşağıdaki özetler dosyaların sonradan değişmediğini Ali'nin gösterebilmesi içindir; içeriği okuyucuya kanıtlamaz. Okuyucunun kendisinin denetleyebileceği kanıtlar repodaki dosyalar, komutlar ve CI koşularıdır.

- `is1/` yerel doğrulama, `is2/` çalışan sunucu ve XSS, `is3/` public öncesi taramalar (hepsi `22fceef`); `is4/` gerçek model koşusu (`599c56e`); `is5/` bağımsız inceleme (`654d014`); `is3b/` public'ten hemen önceki son tarama (`66b3c8f`); `is6/` public adresten kurulum ve canlı log denetimi (`aa861a4`); `audit/` bu belge yazılırken alınan çıktılar (`5f0cec5`); `ci128/` kırmızı CI #128'in `check` logu (`84d6598`) ve test düzeltmesinin yerel denemeleri; `f1-check.txt` ve `f1-integration.txt` düzeltmeden sonraki test koşuları (`92afa55` ile aynı içerik, commit'ten hemen önce).
- Listede yalnız bu belgenin kullandığı dosyalar vardır. `is4/` koşusunun ham dosyalarının özetleri `docs/eval/day-20-prompt-injection.md:31-35`'dadır.
- Eski günlerin repo dışı çıktıları (paket taraması, Gün 17 container denemesi) burada yoktur; ilgili `docs/handoff/` notuna dayanır.

```text
0c5f9f6763087379f3c6ffdbd0d450ca3c1b54b7f1a343f75a0d4a765c407c84  audit/01-gitleaks.txt
9f8fce74e62a6d6bf089bacfdddd3a2bb90dd1a7edc7e3c8192d90d80cce8792  audit/02-d-farki.txt
17040fcaad191857e57f4ae6425e646b3df9417b9515d2fe61a63e1447e0438e  audit/03-commit-onekleri.txt
4f14c101973df8818feb76c6c8f05841a6e3c4ad3a31430ee0363b4dd888b27c  audit/04-izlenebilirlik.txt
6a4ca9e4fd82b8d716e0cd6b12df008d0b30ac110dfc4cd2a6f5594808a694a8  audit/05-diyagram.txt
ca82e95319abb1bfb2948aaea6903da04db10ffdb0afe76adecdad843de0838c  audit/06-about.txt
93c4dbe5516acf64bbe1d2d8f095e8fb77ef8e2009012421b80a4a7f948e725c  audit/07-ci-654d014.txt
e6d78285ba7cd6f959b746077e452006e5dc1909777a0b6f09caeee97c727ce3  ci128/check.log
f3a67e1ea8cad8441769800328abfa130d68dd86516f67e4c048e0cb77647cbd  ci128/deney.txt
ccb3b4feb8a683d47145a662af5f676f96aed61674213581df8afe5c38bdf5d8  ci128/f1-eski-1ms.txt
fe35c6f3456ae570f546aabca7fe51ce27fe9211a2b46bc66ca17940d6945f54  ci128/f1-mutant-1ms.txt
dc34112ff3f271a1001b54294b324ca370da5683e7a8b4c5679341889e6455ad  ci128/f1-yeni-1ms.txt
3bdde1c8ecca0e6c74521346d0040f0bb14e3021528a3bd52de1ec69a8ae01a5  f1-check.txt
1f1bee20e52c1bb16a20d4818129b6c9284803d15751f79c565f133db69e8e0e  f1-integration.txt
361068e30f9cf3591c99a33c86e9d9275dd267f9a7913cc78e61bda560cf83c2  is1/02-ci-isler.txt
54d7970d3262a9a3c222e8273097776c4948adf395680614e09d78e0582f6569  is1/03-gitleaks.txt
f0e47157132bfea7df5afe6be523312da3c4930afebe049b7665a312b4ba74c5  is1/04-env-ignore.txt
5a60ecbd5ab90cbbab6c0611650d6d24d52c673e942754a4d283f5561c931139  is1/05-uvlock-diff.txt
59030f12cfac96077cf2f6cd8cb00542d8db6b6540f420e8ff32aacc3c4a8035  is1/06-make-check.txt
4f5930300748f13446c79365d156d572ce6484fa1ebefcf082f5e5ba47bfe417  is1/07-print.txt
665c508f61b82db641c97762e72c4f997ec6aceab7aa7e19fcfa37d5df370bbb  is1/08-mock.txt
3b8366457ed40bbaf60d810eb3921b7963a7f56d9da50ae97f48035dc63decd3  is1/09-sql-s608.txt
0fd1e2073b9be366bb894682a2f6e61478cdd92b0d84f9fea3fca9ca3807d887  is1/12-dockerfile.txt
d0f3110f4fbea2eb7916d0343ad7d9589b1b71f1999ae8ea99cac4925052805d  is1/13-lockfile.txt
9a88072b82a769203d2ff326d4073600e6896ed600b1764d0cc7e90ba995edf0  is1/14-sayim-birim.txt
db50f638bb67f927b2067b294e34ea77643628515d3c7268af3a9ad8774dabee  is1/15-sayim-entegrasyon.txt
d373cbd649245129d3faa6147317786d4f214aa607c07651a8cf67b38338c3f9  is1/16-sayim-e2e.txt
8c62ca0463c28db061b25b629b863bb85c1753ec6949d547b31fe023dc9c793d  is1/17-sayim-model.txt
a8724c03cafcc13aa6efa40dc21ffa510c7ef3e77a61cc8db5eb1c30a7bc5baf  is1/18-test-answer.txt
704e0be13f56da5dabac4f4c25bed92cca19b67a44df22f0fa4a586e7fbc900e  is1/19-test-tls.txt
e8819af598af7b3063a74840ca5fbaec9001a7b6380139463a967cad8d0a58d2  is1/20-test-hata.txt
4e4de9ef71ae35ebf00f81ffc4118680e237aae7516feeca906e0d45afc154f3  is1/21-make-test-integration.txt
ffa5e1bef6bddd94879beaafbe5c766d4dcfe9318277d1a7bd19a8fed80bdd20  is1/32-container-image.txt
f1d6b2612e9c747c08a43c30a487510ad94cd841ed5475b1636e44ee3b11797a  is1/33-surum-metadata.txt
4b65350bffbad0a889897d6b90d47bf86e145ffd389e42a2587aba7890d575cf  is1/34-openapi-surum.txt
fe88569bb8bea426b56ffb5f65ace78f457ace3becef8a286297db085ce3a19d  is1/35-whoami.txt
98309cfc07d29f300443891ac83fc85994965ab61bc17815b23519f9456e8697  is1/36-limitler.txt
442d763700897ea711f2f19f97b8742155d51600c9698b344c798134811cdea4  is1/38-image-icerik.txt
c527008602ee6770270dd4383c08a21e3fb75b101ef59bafc9ba600b66d34e62  is1/38b-image-dosyalari.txt
508b0b71f97150fbec68e807772b8e5f0564728d91ec31c2459dcf9c6a2f1f97  is1/38b-image-icerik-export.txt
2c724a9a027785f4935f7d683aa927b51ae47fff896a8b348c18d8e844746fd9  is1/42-mutasyon-ozet.txt
f8d931345b0b1afca348f0ae16e3f86711442dd9f04ca02d7a5b4b7a01713193  is1/46-sql-elle.md
746e91aaf8f0ce5796b07d36871eec4eb38abff5d80a5d08780c9ef71b68a5df  is2/README.txt
9052139a722e6a9fcd59550ad27da729798501c07a87a0e2e817619b666e0a2b  is2/beklenti.md
6464b2372a8201206a9639ac561068c4b9778ac7e40ee61a1e5f476889afee52  is2/kosu-20261228T174011/denetim-2a.txt
267da25b90f8e2796d5fe1c88bc12df5898d411dc217879bea84594518c9109d  is2/kosu-20261228T174011/denetim-2b.txt
87072fe334d5030197fa426799144cf29270d5db18a46e27172b5520b4e23223  is2/xss.json
43b496fa4aa12642eff2015f8c4f057a0f67013409f7f09a31430ff999f71de9  is3/README.txt
9ea34129e2280252e11a4268412358a902eac57354fd9c54d4c4711585d1ee3c  is3/loglar/acik/124-52306910829-d1/1_image.txt
b14b720ba6a5439ac5bb25bf5e3b35b66bab8dfe416cbd2e8a09003e4aea7e9f  is3/loglar/acik/124-52306910829-d1/3_security.txt
84c09ff637e3e853d514a5d78bb87087e3dc5534351ff9d0d74cbb24d71b4dc6  is3b/README.txt
b07681d647a50167c408f68c3d9af019b09b967207383f5a37da6c04fa80e32e  is4/06-degerlendir.txt
8d859980b1f5f5731062281f1ec4a4303f78d820935c5de342252315076d47e8  is5/rapor.md
7f593c012edf9574ab6cda572c5fcd9782b77558956fee7805b1d80b7cf08efc  is6/about.txt
1dbc7707e2f8b3faf22c4851aac1afd86821b4d542654d707e88b6232e8be1d0  is6/api-log.txt
ba819ab7a7ca2c0ce55870dc364ef7e4c4036689e8ce5532f80d0dc5f22faa9d  is6/ask-yanit.json
7637cf968c11d8e9454b1afaec6f0ddb22326e37ca4383c1e16554b2c3ff9080  is6/bolum1.txt
fd2e6155a0c0de5d6c78f92b1af220c1df255a81bbc0ff07b0b935146d2b2a7c  is6/chunk-karsilastirma.txt
d18213dfb03a79dc74622252749daafa0095cefb81d2e1a48b05f8d30e0562e5  is6/ci.txt
566d657640b63ea719a0e294dbc01a0e84a9441d67aae3f8628d8e05b6e6476a  is6/dogrulama.txt
5ee636a22ce4573f6282a35854a5f84a2a97218614134e7aef2587d96b10e418  is6/ingest-1-hash-hatasi.txt
1b4a310301bf9acd8b2998fbe1faa80b0bee8dd64289ee2b72acc47316c0f973  is6/ingest-2.txt
e0ec54e86751869fbbe95abbf0c9ccd379f12c1a9b3e658a5619548a83c6773e  is6/kanit-notu.md
1743b0ef7f7e109d14b2b0051670d4f89ecefaea15ed68704ca1d5803172381d  is6/klon.diff
b080761530c0403572225a6caa331169c8079c8d971c7936b04edd61e03368c2  is6/log-denetim.txt
972633b4ebe1393e78ec65bb1970e863a78ca8b61786d95c82bc8befbf397955  is6/temizlik.txt
```

## 5. v1.0 etiketinin ön koşulları

Durum public adresten kurulum denemesinden sonradır (`aa861a4`, 29 Aralık): 6 tuttu, 2 bekliyor. Etiket, sekizi de tutunca atılır.

| No | Koşul | Durum | Dayanak |
| --- | --- | --- | --- |
| 1 | Uygulanan 14 Kritik madde Geçti, değilse yazılı istisna var | Tuttu | 13 Geçti; 53 Kaldı, istisna `spec.md:123` |
| 2 | `spec.md` bölüm 14'te açık soru yok; 1c için kaynak veya yazılı istisna var; Kısmi satırlar gerekçeli | Tuttu | Açık tek soru 1c (`spec.md:168`), istisna `spec.md:6`; bölüm 12'deki Kısmi satırların gerekçesi satırın içinde |
| 3 | Bağımsız incelemede açık Kritik veya Yüksek bulgu yok | Tuttu | `is5/rapor.md` |
| 4 | D ile HEAD arasında yalnız `.md` farkı var, değilse yazılı sapma var | Tuttu | Koşulun ilk hâli yalnız `.md` farkıydı ve `5f0cec5`'te tuttu (`audit/02-d-farki.txt`). `92afa55` bir test dosyasını değiştirdi; yazılı sapma bölüm 1'de (28 Aralık, Ali). Etiketlenecek commit'te yeniden bakılır: `.md` ve bu test dosyası dışında fark olmamalı |
| 5 | Etiketlenecek commit'te CI'ın dört işi yeşil, ağaç temiz, `origin/main` ile eşit | Bekliyor | Son koşu `aa861a4` (52475176478) yeşil, dört iş (`is6/ci.txt`); ağaç temizdi ve `origin/main` ile eşitti (`is6/bolum1.txt`). Son bakış etiketlemeden hemen önce yapılır. Sonucu bu belgeye yazılmaz, çünkü yazmak yeni bir commit ve yeni bir koşu demektir; etiketli commit'in CI koşusunda görülür |
| 6 | Taramalar temiz, public'ten hemen önceki tekrar temiz; public sonrası rozet, clone ve video bağlantısı çalışıyor | Tuttu | İlk tarama (`is3/README.txt`) ve public'ten hemen önceki tekrar (`66b3c8f`, `is3b/README.txt`) temiz; girişsiz clone çalıştı (`is6/bolum1.txt`); rozet ve video 29 Aralık'ta girişsiz pencerede Ali tarafından kontrol edildi |
| 7 | Sürüm 1.0.0 | Tuttu | `pyproject.toml:3`, `compose.yaml:43`; çalışan API 1.0.0 bildirir (`is1/33-surum-metadata.txt`, `is1/34-openapi-surum.txt`) |
| 8 | Gün 20 anlat testi geçti, etiketi Ali oluşturuyor | Bekliyor | Anlat testi geçti (29 Aralık; 2 dakikalık anlatım ve 5 soru, düzeltmeler `day-20.md`'de); etiket bekliyor |
