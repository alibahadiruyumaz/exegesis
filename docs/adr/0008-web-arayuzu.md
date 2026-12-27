# ADR-0008: Web arayüzü ve güvenlik başlıkları

Durum: Accepted
Tarih: 18 Aralık 2026 (yeni arayüzle güncellendi: 27 Aralık 2026)

## Bağlam
`spec.md` FR-9 tek sayfalık bir arayüz ve kaçışlanmış çıktı ister; kabul 34 XSS'e açık ham HTML ekleme yöntemlerinin kullanılmamasını ister. Cevap, madde numarası ve alıntı güvenilmeyen metindir (model ve kaynak metni).

## Karar
1. Arayüz API uygulamasından `/ui/` altında `StaticFiles` ile sunulur; yalnızca `AnswerService` verildiğinde eklenir.
2. Derleme adımı ve dış bağımlılık olmayan düz HTML/CSS/JS: bir betik, bir stil dosyası, bir simge ve dört font dosyası (Besley, Archivo; OFL 1.1, lisans metinleri `fonts/` altında), hepsi aynı kökenden.
3. Sunucu metni sayfaya yalnızca metin olarak yazılır: görünen metin `textContent` ile, tek yerde (`el()`). Tek istisna madde numarasıdır; ekran okuyucu için `ariaLabel`'a da yazılır. Bu bir öznitelik değeridir, HTML olarak yorumlanmaz.
4. `/ui` altındaki her yanıt CSP taşır: `default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; font-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'`. `/docs` CSP almaz, çünkü betiğini ve stilini CDN'den (`cdn.jsdelivr.net`, FastAPI varsayılanı) yükler.
5. Uygulamanın ürettiği her HTTP yanıtı `X-Content-Type-Options: nosniff` taşır. İki başlığı kullanıcı ara katmanlarının en dışındaki saf ASGI `SecurityHeadersMiddleware` yazar; 413, 429 ve ara katmanlarda üretilen 500 de taşır.

## Reddedilen alternatifler
- `innerHTML` + sanitizer: güvenlik sanitizer'ın doğruluğuna bağlanır ve yeni bağımlılık gerekir. Arayüzün biçimli HTML göstermesine ihtiyaç yok.
- Arayüz çerçevesi veya CDN'den kütüphane: tek form ve bir sonuç alanı için derleme zinciri ya da dış köken gerekir; CSP gevşer, tedarik zinciri yüzeyi büyür.

## Savunma derinliği
- Birinci katman `textContent`'tir.
- `tests/unit/test_ui_static.py` yasak desen listesidir (deny-list): listede olmayan bir sink'i veya dolaylı yazımı yakalamaz. Güvenlik kanıtı sayılmaz, gerilemeye karşı uyarıdır.
- İkinci katman CSP'dir: ham HTML sayfaya girse de satır içi kodun çalışmasını engeller. HTML'in eklenmesini engellemez.
- Tarayıcı davranışı elle doğrulandı (`tests/smoke_ui_app.py`, `docs/handoff/day-14.md`).

## Bilinen sınırlar
- `/ui` -> `/ui/` yönlendirmesi: TLS'i sonlandıran bir proxy arkasında, `--no-proxy-headers` ile (ADR-0007 §6) uygulama isteği `http` görür; `Location` başlığının `http` olması beklenir. Proxy ile denenmedi (Gün 17-18).
- Arayüzdeki üç denetim pytest ile korunmuyor: `reason` için `hasOwn`, `Retry-After` sınırı, uyarı (disclaimer) denetimi.
- Windows'ta `StaticFiles`, `<>"|?*:` içeren yola 500, `%00` içeren yola 404 verir (Windows 11'de gözlendi, Linux gözlenmedi). 500 yükü log'a maskesiz düşer.
- Starlette'in en dıştaki `ServerErrorMiddleware`'inin ürettiği 500 (kullanıcı ara katmanlarından biri hata verirse) bu iki başlığı taşımaz.
- Panel madde metninin tamamını değil, getirilen parçanın ilk 300 karakterini gösterir (`SNIPPET_LIMIT`).
- `.woff2` türünü Python tanımaz; fontlar `application/octet-stream` olarak sunulur (image'da ölçüldü). `nosniff`'e rağmen Chromium tabanlı tarayıcıda yüklendiler (27 Aralık, image'dan sunularak da).
- "Resmî metni aç" bağlantıları `mevzuat.gov.tr` adreslerine sabittir (27 Aralık'ta üçü de doğru kanunu açtı); site adresini değiştirirse bağlantı bozulur, otomatik denetim yok.
- Firefox'ta 27 Aralık'ta sahte modelle elle denendi; Safari, gerçek telefon ve gerçek model denenmedi.

## Sonuçlar
- Arayüz için ayrı sunucu, CORS ve derleme adımı yok.
- Satır içi betik veya stil ya da dış kökenden font veya görsel eklemek CSP değişikliği ve bu kararın güncellenmesini gerektirir.
