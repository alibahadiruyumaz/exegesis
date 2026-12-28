# ADR-0005: Zengin domain modeli

Durum: Accepted
Tarih: 28 Aralık 2026

## Bağlam
Kabul 44, iş kurallarının DTO veya UI katmanına sızmamasını ve zengin domain modeli içinde kapsüllenmesini ister; ölçütü entity sınıflarında validasyon mantığı ve kurucu denetiminin varlığıdır. `spec.md` bölüm 11 bu maddeyi ADR ile karara bağlanacak olarak bırakmıştı.

Zengin domain modeli, veriyi taşıyan nesnenin kendi kurallarını da taşıdığı tasarımdır. Bu depoda domain nesneleri çoğunlukla `frozen` dataclass'tır. Kurucuda (`__post_init__`) denetim yapan iki sınıf vardır: `EmbeddedChunk` ve `EmbeddedArticleChunk` (`src/exegesis/ingestion/ports.py:56-91`).

## Karar
Şu aşamada zengin domain modeli gerekli değil; şimdilik uygulanmayacak, ihtiyaç doğarsa yeniden değerlendirilecek.

## Gerekçe
1. Exegesis'in temel karmaşıklığı nesnelerin yaşam döngüsünden çok veri akışında: mevzuatın alınması, parçalanması, aranması, cevap üretilmesi ve atıfların doğrulanması.
2. Bu işlemlerin kuralları servislerde ve bağımsız domain fonksiyonlarında açıkça ifade edilebiliyorsa her kavramı davranış taşıyan sınıflara dönüştürmek gereksiz soyutlama yaratır.
3. Zengin domain modeli; değişmezlerin, durum geçişlerinin ve iş kurallarının birden fazla yerde tekrarlandığı veya kolayca ihlal edildiği noktada değer kazanır.
4. Şimdilik tipli domain nesneleri, açık doğrulama kuralları ve küçük saf fonksiyonlar yeterli bir denge sağlar.

## Yeniden değerlendirme koşulu
Aynı iş kuralı farklı katmanlarda tekrarlanmaya başlarsa veya geçersiz domain durumlarını mevcut yapıyla engelleyemezsek zengin modele geçişi yeniden değerlendiririm.

Yorum: aşağıdaki "Karar anındaki durum" listesi başlangıç durumudur. Koşul, bu listenin ötesindeki yeni tekrarlar veya gerçekleşen bir geçersiz durum için işler.

## Karar anındaki durum
Satır numaraları `87dde06` commit'ine göredir.

**Ret kuralı üç dosyada:**
- `src/exegesis/api/schemas.py:10-15` ve `50-61`: `reason` değerleri ve eşlemesi; `refused` türetmesi (`outcome is not ANSWERED`).
- `src/exegesis/evaluation/answer_eval.py:36-38` ve `255-259`: durum sabitleri; sonucun `status` ve `refusal_reason` olarak kaydı.
- `src/exegesis/evaluation/answer_report.py:31`, `111` ve `127-130`: ret sayılan değerler ve ret oranı.

API `unverified` için `refused=true` döner, rapor bunu ret saymaz. Bu fark bilinçlidir (`spec.md` bölüm 8, "Ret doğruluğunda ayrı sayılanlar").

**Soru uzunluğunun 1000 sınırı üç yerde:**
- `src/exegesis/api/schemas.py:20-22`
- `src/exegesis/api/static/index.html:29` (`maxlength`)
- `src/exegesis/api/static/app.js:21` (hata mesajı metni)

**`Answer` değişmezi yalnız docstring'de:** "`text` ve `citations` yalnız `ANSWERED` sonucunda dolu, `refusal_reason` yalnız `REFUSED` sonucunda atanmış" kuralı `src/exegesis/generation/models.py:80-81`'de yazılıdır, kodda denetlenmez. `src` içinde `Answer`'ı yalnız `generation/service.py:94-107` üretir. Gerekçe 4'teki "açık doğrulama kuralları" `Answer` için henüz sağlanmıyor.

**Küçük koruma denetimleri:**
- `k >= 1` dört yerde: `src/exegesis/retrieval/fusion.py:23-24`, `src/exegesis/retrieval/hybrid.py:28-29`, `src/exegesis/retrieval/vector.py:26-27`, `src/exegesis/evaluation/metrics.py:32-33`.
- Sonlu vektör denetimi iki yerde: `src/exegesis/infrastructure/bge_m3.py:107`, `src/exegesis/ingestion/ports.py:90-91`.

## Sonuçlar
- Kabul 44 Kısmi kalır (`spec.md` bölüm 11).
- Açık iş: `Answer` için `__post_init__` denetimi. Ayrı bir kod işidir, bu ADR ile kod değişmez.

## Ek: `Answer` kurucu denetimi (28 Aralık 2026)
"Sonuçlar"daki açık iş kapandı. `Answer.__post_init__` (`src/exegesis/generation/models.py`) docstring'deki değişmezi denetler ve ihlalde `ValueError` verir:
- `text` veya `citations` dolu, sonuç `ANSWERED` değil;
- `refusal_reason` atanmış, sonuç `REFUSED` değil.

Hata metni sabittir, cevap metnini içermez. Testler: `tests/unit/test_answer.py`.

Docstring'in yasaklamadığı durumlar denetlenmez: `REFUSED` iken `refusal_reason` boş, `ANSWERED` iken `text` veya `citations` boş olabilir.

Yukarıdaki "Karar anındaki durum" bölümündeki "kodda denetlenmez" cümlesi karar anını anlatır. Karar değişmedi; ret kuralı ve 1000 sınırı aynı yerlerde kaldığı için kabul 44 Kısmi kalır.
