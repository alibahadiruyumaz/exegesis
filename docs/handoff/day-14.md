- Gün 14 kapandı (18 Aralık): kabul 3, 19, 34 Geçti; 13 için aşağıdaki not. Anlat testi "XSS nedir": geçti (18 Aralık, Ali). Commit 5, 6 ve sonrası kapanışta push edilmemişti; sonradan push edildi (aşağıdaki "CI" bölümü).
- Bilinen sınırlar: arayüzdeki reason (hasOwn), Retry-After sınırı ve disclaimer denetimi pytest ile korunmuyor (sunucu tarafı reason mutasyonla kanıtlı); StaticFiles Windows'ta <>"|?*: içeren yola 500 verir, %00 yola 404 (Windows 11'de gözlendi), Linux gözlenmedi; 500 yükü log'a maskesiz düşer; testler make typecheck dışında.

## Kabul 34: tarayıcı doğrulaması (18 Aralık)

Araç: `tests/smoke_ui_app.py`. **Elle doğrulama aracı, test değil.** Model sahtedir, sayfada `[SAHTE SAĞLAYICI]` etiketi görünür.

### 1) Tarayıcılar

- Claude masaüstü uygulamasının gömülü Chromium'u (tarayıcı aracıyla sürüldü). UA: `Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Claude/19.28495.1 Chrome/156.0.8078.129 Safari/537.36 MSIX`
- Ali'nin Firefox 162.0.1'i.
- Safari denenmedi.

### 2) 16 vaka, `textContent` hali, gömülü Chromium

Yöntem: her vakada sayfa yeniden yüklendi, `window.alert` yakalayıcısı kuruldu, vaka adı soru kutusuna yazıldı, "Sor" düğmesine `click()` verildi, `<details>` açıldı. Gerçek kullanıcı tıklaması değil, betik.

Hepsinde `alerts` 0, `scripts` 1, `#result` içinde `img` 0 (`imgsInDocument` 0).

| Vaka | Ekranda görünen |
|---|---|
| `normal` | cevap, atıf, snippet, uyarı, istek kimliği |
| `script` | `<script>alert(1)</script>` cevapta, madde numarasında ve snippet'te düz metin |
| `img-onerror` | `<img src=x onerror=alert(1)>` aynı üç alanda düz metin |
| `quotes-amp` | `"'><&amp;&lt;b&gt;` harfi harfine |
| `s11` | sahte JSON cevap düz metin |
| `reason-proto`, `reason-constructor`, `reason-tostring` | "Sunucuya ulaşılamadı veya beklenmeyen bir yanıt alındı." (`refusal` sınıfında); kelime ekranda yok |
| `reason-no-source` | "Kaynaklarda bu sorunun cevabı yok, bu yüzden cevap verilmedi." |
| `disclaimer-empty` | genel hata metni, "Hata kodu: smoke-1"; cevap gösterilmedi |
| `disclaimer-markup` | `<script>alert(1)</script>` uyarı satırında düz metin |
| `retry-after-99999` | "Çok fazla istek. Biraz sonra tekrar deneyin." (sayı yok) |
| `retry-after-30` | "Çok fazla istek. 30 saniye sonra tekrar deneyin." |
| `request-id-markup` | "Hata kodu: `<img src=x onerror=alert(1)>`" düz metin |
| `wrong-type` | genel hata metni, "Hata kodu: smoke-1" |
| `html-content-type` | genel hata metni |

Ek olarak gerçek yığın (vaka adı olmayan soru): cevap ve snippet `<img …>` düz metin, aynı sayılar.

Hazır yanıtlı 16 vaka sunucunun ara katmanlarından geçmez, yalnızca arayüzü sınar. Konsolda görülen satırlar 429 ve 500 vakalarının "Failed to load resource" kayıtlarıdır (aracın son okuması; aracın notu satırları 'önceki sayfa yüklemesinden' diye işaretledi; ilk yükleme sırasında dinleyici açık değildi).

**Sınır:** `alert` yakalayıcısının pozitif kontrolü bu tarayıcıda alınmadı. "alerts 0" tek başına kanıt sayılmamalı, `img` sayısı ve `outerHTML` kayıtları ondan bağımsızdır.

### 3) `innerHTML` deneyi (commit edilmedi)

`app.js` içindeki `el()` geçici olarak `textContent` yerine `innerHTML` kullandı.

- `test_ui_static.py`: **2 failed, 24 passed** (`test_the_script_has_no_html_or_code_sink[innerHTML]`, `test_text_is_written_in_one_place_inside_el`).
- Geri alınınca: **26 passed**.
- `app.js` SHA-256 önce ve sonra aynı: `6CE34B2E33EC5A456A86187BBED515DB5B5E68255D9FF43887A1D94879F02633`; `git diff --quiet` çıkış 0.

### 4) Firefox 162.0.1, iki kol

**Ali'nin gözlemi (Firefox 162.0.1, normal pencere, uzantılar açık)**

"CSP'li kolda, img-onerror içeren HTML sayfaya ulaşmasına rağmen tarayıcının CSP politikası nedeniyle JavaScript'in çalıştırılmadığını ve ihlal uyarısı oluştuğunu gördüm; CSP'siz kolda ise aynı HTML içeriğinin herhangi bir CSP engeli olmadan çalıştığını gözlemledim."

Ali: CSP'siz kolda alert penceresi açıldı, içinde 1 yazıyordu

Gözlem özet düzeyinde; ekran ayrıntıları (simge sayısı, pencere metni, konsol satırlarının tam metni) satırda yok.

### 5) Uzantılar

Ali'nin Firefox'unda normal pencerede Dark Reader, DeepL ve WOT açıktı. Konsoldaki `fonts.gstatic.com` `font-src` satırları büyük olasılıkla uzantı kaynaklı (doğrulanmadı). `src/exegesis/api/static/` içinde `url(`, `@import`, `@font-face` ve dış adres araması boş: `git grep -nE 'url\(|@import|@font-face|gstatic|googleapis|https?://' -- src/exegesis/api/static` çıkış 1 (eşleşme yok).

### 6) Yapılmadı

- İlk sayfa yüklemesinin konsolu.
- İki kolun Claude Code tarayıcısında koşulması.

### 7) Tarayıcı doğrulamasından sonraki değişiklik

O1 sonrası app.js SHA-256 ca7fed1e…f950; etiket sabit metni değişti, tarayıcı doğrulaması yeniden koşulmadı (commit `c9cfcc2`). Yukarıdaki `6CE34B2E…` değeri `innerHTML` deneyinin yapıldığı sürüme aittir.

## Kabul 19: Geçti

Kriter (`docs/kabul-kriterleri.md:39`):

```
| 19 | AI ile kod geliştirmede spec.md'deki her gereksinimin karşılığı olan test veya dosya eşleşme tablosu var mı? | Temiz Mimari & Kod Yapısı | Spesifikasyon ile test/kod dosya eşleşme tablosunun varlığı ve güncelliği gözle denetlenir (Evet/Hayır). | Önemli | Her proje | AI Kod Kontrolü (1 listede geçti) |
```

Komutlar (Git Bash, repo kökü):

```bash
awk '/^## 12\./{f=1} /^## 13\./{f=0} f && /^\| FR-[0-9]+ \|/{t++; split($0,c,"|"); if (c[3]~/[^ ]/ && c[4]~/[^ ]/ && c[5]~/[^ ]/) d++} END{print "fr_rows="t" filled="d}' spec.md

awk '/^## 12\./{f=1} /^## 13\./{f=0} f' spec.md | grep -oE '`[A-Za-z0-9_/]+\.(py|js|html|css)`' | tr -d '`' | sort -u | { n=0; m=0; while read -r p; do n=$((n+1)); [ -e "$p" ] || [ -e "src/exegesis/$p" ] || { echo "MISSING $p"; m=$((m+1)); }; done; echo "paths=$n missing=$m"; }
```

Çıktı:

```
fr_rows=10 filled=10
paths=87 missing=0
```

Sınır: yol taraması yalnızca §12'de ters tırnak içindeki `.py`, `.js`, `.html` ve `.css` yollarını kapsar. Testlerin gereksinimi sınadığını göstermez.

## Commit'ler

| Commit | İçerik |
|---|---|
| `044c274` | tek sayfa arayüz |
| `dee0dbd` | arayüzün API'den sunulması |
| `78b50d9` | path traversal testleri |
| `8ea56e0` | nosniff ve CSP |
| `208b06b` | düşmanca yük testleri |
| `52a8faf` | elle doğrulama aracı |
| `12eabca` | ADR-0008 ve izlenebilirlik (commit 6) |
| `c9cfcc2` | O1: alıntı etiketi |
| `ecdc9f8` | O2 ve D1: test güçlendirme |

## Reviewer düzeltmeleri

- **O1** (`c9cfcc2`): etiket "Getirilen metinden alıntı (ilk 300 karakter)"; test sayıyı `SNIPPET_LIMIT`'e bağlar. Kırmızı: `1 failed, 26 passed`; yeşil: `27 passed`; 300 -> 301 mutasyonu: `1 failed, 26 passed`.
- **O2** (`ecdc9f8`): deny-list'e `setHTMLUnsafe`, `setHTML\b`, `parseHTMLUnsafe`. Kırmızı: `3 failed, 27 passed`. Üç desen ayrı ayrı silindi; her birinde yalnızca kendi örneği kırmızı: `1 failed, 31 passed`.
- **D1** (`ecdc9f8`): eski testler `setdefault` mutasyonunda `28 passed` verdi (boşluk). Güçlendirme sonrası `nosniff` ve CSP mutasyonlarının her biri kendi testini kırdı: `1 failed, 28 passed`. Geri alınınca `git diff` boş, `62 passed`.
- O3 ve D2-D7 düzeltilmedi; `STATUS.md` açık işlerinde.

## Son `make check` (`ecdc9f8` içeriği)

```
Required test coverage of 70% reached. Total coverage: 92.54%
==================== 984 passed, 141 deselected in 17.28s =====================
exit=0
```

Test sayısı: 976 -> 977 (O1) -> 984 (O2, D1).

## Kabul 34: Geçti

Komut (Git Bash, `ecdc9f8`):

```
git grep -nE 'dangerouslySetInnerHTML|innerHTML|outerHTML|insertAdjacentHTML|document\.write|\beval\(|Function\(' -- src/exegesis/api/static; echo "exit=$?"
exit=1
```

Testler: `test_the_script_has_no_html_or_code_sink`, `test_text_is_written_in_one_place_inside_el` (`test_ui_static.py`); `test_the_ui_gets_the_csp`, `test_the_csp_allows_no_inline_code_and_no_eval`, `test_every_response_carries_nosniff` (`test_api_security_headers.py`); `test_hostile_text_in_every_text_field_comes_back_unchanged`, `test_the_script_tag_stands_in_the_body_letter_for_letter` (`test_api_hostile_payloads.py`); `test_rejects_a_question_outside_1_to_1000_characters` (`test_api_ask.py`).

Sınırlar: kanıtlar sahte sağlayıcıyla; Chromium'da `alert` pozitif kontrolü yok, Firefox'ta CSP'siz kolda alert gözlendi (Ali); Safari denenmedi; tarayıcı doğrulaması O1'den sonra yeniden koşulmadı.

## Kabul 3: Geçti

Gün 14'te yeni paket yok: `git diff --stat a170b8b..ecdc9f8 -- pyproject.toml uv.lock tools` boş. Paket kaydı kontrolü Gün 13'te yapıldı (`docs/handoff/day-13.md` bölüm 5); yeniden koşulmadı.

## Kabul 13

Alt ajan incelemesi yapıldı (kapsam: Gün 14 arayüz dosyaları), taze oturum incelemesi Gün 20'de, rapor taze oturumun yerine geçmez. Sonuç: kritik 0, yüksek 0, orta 3, düşük 7. Ham rapor aşağıda.

## CI

`208b06b` koşu 50250470150 success (18 Aralık, Ali verdi). `52a8faf`, `12eabca` ve sonraki commit'ler o tarihte push edilmemişti.

CI (21 Aralık, Ali): `bb0c87b` koşu 50314152339 (#89) success, check/security/integration yeşil; `52a8faf`, `12eabca`, `c9cfcc2`, `ecdc9f8`, `bb0c87b` push edildi (`gh run list`: koşu `2026-12-18T14:20:29Z`).

## Bilinen sınırlar

ADR-0008 "Bilinen sınırlar" bölümü; ek olarak testler `make typecheck` dışındadır.

## Ham reviewer raporu

## İnceleme sonucu: `a170b8b..HEAD`, Gün 14 arayüz kapsamı

Salt okunur inceledim; hiçbir kod, test veya tarayıcı çalıştırmadım. Aşağıdaki "kırılır" ve "geçer" ifadelerinin hepsi okuyarak çıkarımdır. Kök: `C:\dev\exegesis`.

**Kritik:** yok.
**Yüksek:** yok. Okuduğum `app.js` içinde sunucu verisini HTML veya koda çeviren bir yol bulmadım.

### Orta

**O1. Alıntı etiketi, gösterilen metni yanlış tarif edebiliyor.**
- Yer: `src\exegesis\api\static\app.js:78`
- Kanıt: `"Madde metninden alıntı (ilk 300 karakter)"`. Snippet ise `generation\service.py:79-80` içinde `text[:SNIPPET_LIMIT]` ile getirilen ilk parçanın başından kesiliyor. 1500 karakteri aşan maddeler fıkra parçalarına bölünüyor (`ingestion\chunker.py:26-35`). Getirilen parça 3. fıkraysa kullanıcı 3. fıkranın başını "maddenin ilk 300 karakteri" olarak okur.
- ADR-0008 sınırı doğru yazıyor ("getirilen parçanın ilk 300 karakteri"); arayüz metni bununla çelişiyor. İlgili: FR-9.
- Ek not: "300" elle yazılmış ve `SNIPPET_LIMIT` ile bağlayan test yok.

**O2. Sink deny-list'inde güncel HTML sink'leri eksik.**
- Yer: `tests\unit\test_ui_static.py:14-37`
- Kanıt: listede `setHTMLUnsafe`, `setHTML` ve `parseHTMLUnsafe` yok. `app.js`'e `output.setHTMLUnsafe(body.answer)` eklense hiçbir desen eşleşmez. `textContent` sayısı ve tek `fetch` testleri de etkilenmez.
- CSP satır içi betiği yine engeller, ama işaretleme sayfaya girer. İlgili: kabul 34.
- Dosya başlığı listenin kanıt olmadığını söylüyor; bu yine de somut bir boşluk.

**O3. Smoke aracı, CRLF'li bir checkout'ta sayfayı sunamaz.**
- Yer: `tests\smoke_ui_app.py:190-192`
- Kanıt: `("<body>\n", ...)` ve `if html.count(old) != 1: raise RuntimeError(...)`. `_page` dosya baytlarını olduğu gibi decode ediyor (satır 245).
- `.gitattributes` yalnızca `eval/gold_set.jsonl` için `eol=lf` veriyor. STATUS.md `core.autocrlf=true` olduğunu yazıyor. Yeni bir Windows checkout'unda `index.html` `<body>\r\n` olur, sayım 0 çıkar ve `GET /ui/` hata verir.
- Şu anki çalışma kopyasında `static/` altında CR bulmadım, bu yüzden bugün görünmez. Elle doğrulamanın tekrarlanabilirliğini etkiler.

### Düşük

**D1. "Replaced" testi, iddia ettiği davranışı korumuyor.**
- Yer: `tests\unit\test_api_security_headers.py:55-57` ve `163-166`
- Kanıt: `/preset` zaten `"nosniff"` gönderiyor. `security_headers.py:37` `headers.setdefault(...)` olarak değiştirilse de sonuç `["nosniff"]` olur ve test geçer. Farklı bir ön değer gerekir. CSP için "ön değer ezilir" durumu hiç test edilmiyor.

**D2. Yeni mesaj gönderilirken eski cevap ekranda kalıyor; `fetch` için zaman aşımı yok.**
- Yer: `app.js:112-122` ve `98-102`
- Kanıt: submit işleyicisi yalnızca `button.disabled = true` yapıyor, `output` temizlenmiyor. Metin kutusu da düzenlenebilir kalıyor. Yavaş bir model çağrısında kullanıcı eski cevabı yeni sorunun cevabı sanabilir. İstek hiç dönmezse düğme kapalı kalır.
- ADR yalnızca yükleme göstergesi olmadığını sınır olarak yazıyor.

**D3. `/ui` statik yolu Windows'ta kimliksiz 500 üretiyor ve test 500'ü her platformda kabul ediyor.**
- Yer: `src\exegesis\api\app.py:71-75` ve `tests\unit\test_api_hostile_payloads.py:286`
- Kanıt: `assert response.status_code in (404, 500)`. Starlette `staticfiles.py:126-131` yalnızca `ENAMETOOLONG` hatasını 404'e çeviriyor, diğer `OSError`'ları yeniden fırlatıyor.
- `/ui` hız sınırı dışında olduğundan her istek bir ERROR yığını loglar. Linux'ta bir regresyon 500 döndürse test yine geçer.
- ADR-0008 bunu bilinen sınır olarak kaydediyor.

**D4. Arayüz davranışını (JS) hiçbir test korumuyor.**
- Yer: `app.js:35-37`, `43-50`, `61-66`
- Kanıt: `test_ui_static.py` yalnızca metin araması yapıyor. `Object.hasOwn` denetimi `table[key] || GENERIC_TEXT` yapılsa, `disclaimer !== ""` koşulu veya `MAX_RETRY_SECONDS` sınırı silinse testler geçer.
- Bilinen sınır olarak kayıtlı; yeni bağımlılık önermiyorum.

**D5. HTML "satır içi kod yok" testi dar.**
- Yer: `tests\unit\test_ui_static.py:62-69`
- Kanıt: satır içi `<style>` bloğu hiç aranmıyor. Desenler büyük/küçük harfe duyarlı (`<SCRIPT>`, `ONCLICK=` geçer). `\son\w+` deseni `<img/onerror=` yazımını kaçırır. CSP ikinci katman olarak bunların çalışmasını engeller.

**D6. CSP yol eşlemesi, yönlendirmenin kullandığı kuraldan farklı.**
- Yer: `src\exegesis\api\security_headers.py:30`
- Kanıt: `removeprefix(root_path)` sınır `/` aramıyor. Starlette `get_route_path` (`_utils.py:143-152`) arıyor. `root_path="/u"` ve `path="/ui/"` olursa arayüz sunulur ama CSP eklenmez.
- Yalnızca alışılmadık bir yanlış yapılandırmada görülür. Aynı kalıp `rate_limit.py:68`'de de var.

**D7. Yorum, gerçek kapsamdan geniş.**
- Yer: `src\exegesis\api\app.py:57`
- Kanıt: "every response gets the headers". Starlette'in en dıştaki `ServerErrorMiddleware` 500'ü bu başlıkları almaz; ADR-0008 bunu sınır olarak yazıyor.

### Okuyarak doğrulananlar
- Sunucudan gelen metin yalnızca `el()` içindeki `textContent` ile (`app.js:27`) veya `el()` düğümleri eklenerek DOM'a giriyor.
- Form `method="post"`; betik ve stil ayrı dosyada; `fetch("../ask")` göreli.
- Middleware sırası, 413, 429 ve `UnhandledErrorMiddleware` 500'ünün güvenlik başlığı katmanından geçmesini sağlıyor.
- Kurulu Starlette (`uv.lock`: 1.10.0) `lookup_path`, `/` veya `\` ile başlayan yolları reddediyor ve `commonpath` denetimi yapıyor. Dizin kaçışı bulmadım.
- İncelenen üretim kodunda `print`, SQL veya gizli değer görmedim. `.env` okumadım.
- `.gitignore` `.env`, `docs/context/` ve `BASLANGIC.md`'yi listeliyor.

### Doğrulanamadı, çalıştırma gerekir
- `make check` ve ilgili testlerin geçtiği.
- O2 ve D1'deki mutasyonların gerçekten yeşil kaldığı.
- O3: CRLF'li kopyada smoke aracının hata verdiği.
- CSP'nin tarayıcıda uygulanışı, `/ui` yönlendirmesi ve arayüz davranışı.
- Windows 500 davranışı ve Linux karşılığı.
- Statik dosyaların paketlenmiş wheel içine girdiği.

Bu inceleme ROADMAP gün 5/10/20'deki taze oturum bağımsız incelemesinin yerine geçmez.
