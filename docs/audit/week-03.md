# Hafta 3 denetimi: Gün 13 güvenlik turu

Tarih: 17 Aralık 2026 (Gün 13)
Denetlenen HEAD: `63d2054` (bu belgenin commit'inden önce). Push edilmemiş commit'ler olabilir; CI kanıtları aşağıda koşu numarasıyla.

Kaynak: `docs/audit/week-02.md`, `docs/handoff/day-13.md`. Kanıtı olmayan madde Geçti sayılmaz.

## (a) Kabul maddeleri

| No | Madde (kısa) | Durum | Kanıt |
|---|---|---|---|
| 1 | Git geçmişinde secret yok | Geçti | Taze koşu (17 Aralık, HEAD `63d2054`): `gitleaks git -v --redact --no-banner .` "211 commits scanned", "no leaks found", çıkış 0. `.env` geçmişi: `git log --all --diff-filter=A --name-only --format= -- .env` boş (0 satır); `git log --all --name-only --format=` içinde `.env` yolu 0 satır. Gerçek LLM anahtarı henüz yok, iptal gerekmedi |
| 3 | Paket kaydı doğrulaması | Geçti | Bölüm (b): iki kilitte 173 paket (88 + 85), tam kontrol 173, sorunlu 0, kontrol edilemeyen 0; negatif kontrol geçti |
| 11 | SAST ve bağımlılık taraması | Geçti (CI) | CI `d4cf06a` koşu 50018106031 success (gitleaks `generic-api-key` olayı kapandı, aşağıda); son kod commit'i `63d2054` koşu 50034064696 success. pip-audit artık `embedding` grubunu da kapsıyor (`0127ca9`, koşu 50029070949 success; 85/88 paket denetlendi, 3 paket denetlenmiyor, bölüm (c)). Yerel K7 (semgrep, Windows) hâlâ açık: Gün 15 |
| 36 | Secret'ların kasa/KMS ile yönetimi | Karşılanmadı | Hedef Gün 18. Gerçek durum: sır okuyan tek yer CLI'ın kompozisyon kökü (`cli.py`, `EXEGESIS_DATABASE_URL`, parola içerebilir); `generation`, `retrieval`, `api` paketleri ortamı okumaz; `EXEGESIS_LLM_API_KEY`'i okuyan kod yok (gerçek adaptör yok). `.env` ignore'da, `.env.example` izleniyor |
| 41 | Log and Die + supervisor | Kısmi | Log ve sıfır olmayan çıkış: `uncaught.py` (`63d2054`; `cli.main` kurar), `make check` art arda 10 koşu 10/10 çıkış 0 (bölüm (d) açık gözlem). Supervisor (Docker restart politikası) Gün 17 |
| 49 | Docker image taraması | Karşılanmadı | Trivy bugün çalıştırılmadı; Gün 17'de kendi Dockerfile'ımızla CI'a eklenir (sürüm ve digest doğrulaması o gün yapılır) |
| 53 | Prompt injection | Kısmi | Sanitasyon (`6444374`) ve 11 senaryo (`dedb8a0`), `dedb8a0` CI koşu 50027275230 success. Kod savunmaları kanıtlı; modelin sistem talimatını ihlal etmediği gerçek adaptör olmadan doğrulanamaz. Sınırlar: ADR-0003 açık soru 7 ve 8 |

CI #77 olayı (kabul 11): `85014fc`'deki `tests/unit/test_api_logs.py` 79. satırı (sahte değer) gitleaks `generic-api-key` kuralına takıldı. Geçmiş değiştirilmedi; `.gitleaksignore` eklendi (`d4cf06a`), koşu 50018106031 success. Kural: her push öncesi yerelde `gitleaks git -v --redact --no-banner .`.

## (b) Paket gerçeklik kontrolü (kabul 3)

Betik: `C:\dev\inceleme\day13\package_reality_check.py` (repo dışı, yalnız standart kütüphane, `python -I`), SHA-256 `eb67a21d30432ea431698ca96ee41e400498bda4b95f55beab852360b84076ef`.
Ham çıktı: `package-reality-output.txt` (SHA-256 `94abac2cecff6db6914a728c4cbca4a6091a97e3d646522f153061c46b600fe8`) ve `package-reality-raw.json` (SHA-256 `b2cca79c0172cefd213d0ab2e494ba08cfd569efa06af69fa726678ce25883c6`), aynı klasörde.

Her paket için: kaynak `pypi.org/simple`; dosya URL'leri `files.pythonhosted.org`; PyPI'de proje ve kilitli sürüm var, sürüm yanked değil; kilitteki her hash PyPI'nin o sürüm için verdiği sha256 listesinde; OSV'de `MAL-` kaydı yok. İstek hatası "kontrol edilemedi" sayılır, temiz sayılmaz.

| Kilit | Toplam | Tam kontrol | Sorunlu | Kontrol edilemeyen |
|---|---|---|---|---|
| `uv.lock` | 88 | 88 | 0 | 0 |
| `tools/security/uv.lock` | 85 | 85 | 0 | 0 |

- Toplam, kilitteki `[[package]]` sayısından (89 ve 86) projenin kendisi (`exegesis` editable, `exegesis-security-tools` virtual) çıkarılarak bulundu. İki kilitte 157 benzersiz (ad, sürüm) çifti var. Kilitteki 2050 hash'in (1238 + 812) tamamı PyPI'de eşleşti.
- PyPI'de olup kilitte olmayan dosyası olan sürüm: 26 ve 10 (bilgi; kilit PyPI'nin alt kümesi).
- Negatif kontrol: kilit kopyalarında bir hash'in 1 karakteri değiştirildi ve bir paketin sürümü PyPI'de olmayan bir değerle yazıldı (`wcmatch 8.5.2` → `8.5.99`); betik ikisini de "sorunlu" gösterdi ("kilitteki 1 hash PyPI'de yok", "PyPI'de sürüm 8.5.99 yok"). Kopyalar scratchpad'de, repo dışı; repodaki kilitlere dokunulmadı.
- Betik sınırı: hash'ler (ad, sürüm) çifti başına iki kilitte birleştirilip bir kez sorgulanır. Bozuk bir hash yakalanır ama hangi kilitten geldiği yanlış atfedilebilir (negatif kontrolde bozulan hash her iki kilidin çıktısında göründü).
- `tools/security/uv.lock`'ta OSV'nin `MAL-` dışı kayıtlı üç sürümü (bunlar semgrep/pip-audit araçlarının bağımlılıkları; uygulamaya girmez). Etki ve düzeltme sürümü incelenmedi:
  - `mcp 1.29.0`: GHSA-5h93-6whr-6q8j, GHSA-84m7-p3x7-pcfv, GHSA-qx49-fqc8-xw99, GHSA-rwrf-2pqf-9j8j, GHSA-w4fh-qvv9-3v23
  - `opentelemetry-api 1.37.0`: GHSA-mf5v-w3w3-f6cg, GHSA-xcq7-p3pf-p88h
  - `wcmatch 8.5.2`: GHSA-53pm-wgxf-c6qf
- `uv.lock`'ta `MAL-` dışı kayıtlı sürüm: 0.
- Doğrudan bağımlılıklar için PyPI'nin beyan ettiği kaynak deposu, bakımcı ve ilk yayın tarihi ham çıktıdadır. Dikkat çekenler (PyPI beyanı; GitHub'dan doğrulanmadı):
  - `httpx2` 2.17.0: ilk yayın 2026-05-11, 29 yayın; kaynak `github.com/pydantic/httpx2`; bakımcı alanı "Pydantic Services Inc.", yazar Tom Christie. Yeni bir paket.
  - `httpx2-jsfetch` 1.0: ilk yayın 2026-08-05, 2 yayın; PyPI'de kaynak deposu bağlantısı yok; yazar Hood Chatham. Yalnızca emscripten işaretiyle `httpx2`'ye bağlı, Windows ve Linux kurulumlarında yüklenmez.
  - PyPI sayfasından çıkarılan kullanıcı listesi çoğu pakette boş geldi; güvenilir sayılmadı.

## (c) pip-audit kapsamı (kabul 11)

`0127ca9` ile CI, `uv export --all-groups` çıktısını denetler; 85/88 paket denetlendi. Denetlenmeyen üç paket (`day-13.md` notuna göre):
- `httpx2-jsfetch`: yalnızca emscripten işaretiyle bağlı, hiçbir ortamda denetlenmiyor.
- `colorama` ve `tzdata`: win32 işaretli, CI'da (Linux) denetlenmiyor.

Bu üçü "denetlendi" sayılmaz. Paket kontrolü (bölüm (b)) üçünü PyPI ve OSV'de ayrıca doğruladı.

## (d) Açık işler ve devirler

| İş | Karar | Hedef |
|---|---|---|
| K7 (semgrep Windows, yerel çıkış 2) | Zaman kutusu | Gün 15 |
| `p/python` kural kümesi sabitleme | Ali kararı | Gün 15 |
| Trivy / image taraması (kabul 49) | Kendi Dockerfile'ımızla | Gün 17 |
| Supervisor, `--no-proxy-headers` zorlaması (kabul 41) | Deploy ile | Gün 17 |
| Hız sınırında IP sayısı sınırı | Ertelendi | Gün 18 |
| Kabul 36 (platform secret'ları) | Karşılanmadı | Gün 18 |
| D2 (`PassageSource` metin aramasına karşı test) | Ertelendi | Gün 15 |
| Ret eşiği, test seti, tepe bellek | Ölçüm | Gün 16 |
| Cevap metnindeki madde numaraları (ADR-0003 açık soru 7) | Belgelendi, düzeltilmedi | Gün 16 sonrası |
| `mcp`, `opentelemetry-api`, `wcmatch` OSV kayıtları (araç kilidi) | İncelenmedi | Karar bekliyor |

Açık gözlem: `63d2054` geliştirilirken bir `make check` koşusu çıkış 2 verdi; çıktısı kaydedilmediği için neden bilinmiyor, sonraki koşularda tekrarlanmadı. Tekrarlanırsa çıktı dosyaya yazılır.

## (e) Kabul edilen sınırlar

- Yığın yollarındaki kullanıcı adı: `uncaught.py` ve access logundaki yığın satırları dosya yollarını maskelemez; Windows'ta `C:\Users\<kullanıcı>\...` biçimindeki kullanıcı adı yerel ve sunucu loguna girer. Log istemciye gitmez. Yolu göreli yazmak veya kullanıcı dizinini maskelemek yapılmadı; kabul edilen sınır (ADR-0007 §3).
- Sonekli başlık adları (`authorization_header`, `authorizationHeader`, `cookiejar`) maskelenmez (ADR-0007 §3).
- Prompt injection sanitasyonu yalnızca biçimsel taklidi etkisizleştirir; birleştirici işaretler (Unicode `Mn`) başlık denetimini atlatır (ADR-0003 açık soru 8).

## (f) Bu turda çalıştırılan komutlar

| # | Komut | Özet | Çıkış |
|---|---|---|---|
| G1 | `gitleaks git -v --redact --no-banner .` | "211 commits scanned", "no leaks found" | 0 |
| G2 | `git log --all --diff-filter=A --name-only --format= -- .env`; `git log --all --name-only --format=` içinde `.env` yolu araması | ikisi de 0 satır | 0 |
| G3 | `python -I package_reality_check.py <ham.json> uv.lock tools/security/uv.lock` | bölüm (b) | 0 |
| G4 | `gh run view 50018106031`, `gh run view 50034064696` | `d4cf06a` success, `63d2054` success | 0 |
