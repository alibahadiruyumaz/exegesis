# Gün 16 ön kayıt: cevap eval'i kuralları

Durum: ön kayıt (22 Aralık 2026). Ölçümden önce yazıldı: bu belgenin commit'inden önce dev cevap eval'i koşulmadı (`eval/runs/` yok). Test sorularıyla retrieval ölçümü veya cevap eval'i yapıldığına dair rapor yoktur: git geçmişinde `eval/reports/` altına girmiş 26 dosyanın hepsi `dev` kısmına aittir ve hiçbirinde test sorusu kimliği geçmez. Sonuç görüldükten sonra bu kurallar değiştirilmez.

## 1. Ret eşiği
- Kaynak: temiz ağaçta `exegesis eval --config article` (B, k=5) JSON raporu.
- Eşik = 24 cevaplanabilir dev sorusunun `top_score` değerlerinin en küçüğü, 0,01'e aşağı yuvarlanır. Sonradan değişmez.
- Sonucu: dev'de cevaplanabilir sorularda `low_retrieval` kaynaklı yanlış ret tanım gereği 0'dır. Bu bir başarı ölçüsü olarak okunmaz.

## 2. Ret ve diğer metrikler
- Doğru ret: cevaplanamaz soruda `low_retrieval` veya `no_source`.
- Yanlış ret: cevaplanabilir soruda `low_retrieval` veya `no_source`.
- `unverified` ret sayılmaz; iki grupta da paydada kalır, ayrı yazılır.
- `provider_refusal` ret sayılmaz (ne doğru ret ne yanlış ret), paydada kalır; sayısı iki ret oranının hemen yanında yazılır.
- `error` olan soru paydada kalır, iki ret payına da girmez; rapor "eksik" olur.
- Faithfulness: asıl ölçü soru bazında ortalama; iddia oranı ek bilgi. Boş iddia listesi ortalamaya girmez, sayısı yazılır. Değerlendirilemeyen cevap varsa rapor "eksik".
- Atıf doğruluğu: `answered` cevaplanabilir sorularda atıfların beklenen maddelerde olan payı.

## 3. Hakem kontrolü (dondurmadan önce)
- `answered` dev cevabı 10'dan azsa hakem kontrolü uygulanamadı sayılır ve faithfulness "doğrulanmamış" raporlanır.
- Sahte iddia: tam 5 dev cevabının kopyasına birer sahte iddia eklenir; en az 4'ü yakalanmalı. Yakalama = eklenen iddia için `supported: false`.
- Türler (her birinden en az bir): değiştirilmiş süre veya sayı; ters çevrilmiş koşul; yanlış maddeye bağlanan hüküm. Yanlış madde atfı cevap **metnine** yazılır, çünkü hakeme atıf listesi gitmez.
- Kör etiket: Ali tam 10 dev cevabını, getirilen parçaları görerek ve hakem kararlarını görmeden "bütün iddialar kaynakta var / yok" diye etiketler; en az 8'i uyuşmalı. Hakem karşılığı: desteklenen = toplam ise "var". Sonuç 2×2 tabloyla yazılır.
- Seçim: `answered` cevaplar soru kimliği sırasıyla; ilk 5'i sahte iddia, ilk 10'u kör etiket için.
- Sıra: sahte iddialar ve 10 kör etiket commit'lenmeden dev hakem koşusu (ne asıl ne sahte kopya) yapılmaz.
- Örneğe giren bir cevap 3 denemenin hiçbirinde model yanıtı alamazsa hakem kontrolü "uygulanamadı" sayılır.
- Sahte iddialı cevapta hakem parse hatası veya boş iddia listesi verirse "yakalanmadı"; kör etiket örneğinde verirse "uyuşmadı" sayılır. Modelin ilk yanıtı geçerlidir; sonraki deneme bu sonucu değiştirmez.
- Bilinen sınır: etiketlerin çoğu "var" ise hep "var" diyen bir hakem de 8/10'u geçebilir; bu yüzden iki ölçüt birlikte aranır.

## 4. Başarısızlıkta sıra
1. Hakem istemi bir kez değiştirilir; yeni sahte iddialarla tekrar.
2. Yine geçmezse `gemini-3.8-flash`: aynı ölçüt, yeni sahte iddialar, değiştirilmiş istem, ikinci istem değişikliği yok; kör etiketler yeniden kullanılır.
3. O da geçmezse test onunla koşulur, faithfulness "doğrulanmamış" raporlanır.

Model değişirse dev değerlendirmesi baştan yapılır; iki modelin puanları aynı tabloda birleştirilmez. Model yalnız dondurmadan önce değişir.

## 5. Yeniden deneme sınırları
- `--resume` soru başına en fazla 2 kez (ilk koşu hariç) ve yalnız `error` sorusunu yeniden dener. Sonra soru `error` kalır. `unverified`, ret ve `provider_refusal` yeniden denenmez.
- Hakem: soru başına en çok 3 deneme (ilk deneme dahil), koşu klasörü başına başarısızlar dahil en çok 30 çağrı. Bir deneme içinde 429 ve 5xx için en çok 3 istek; 60 sn'yi aşan bekleme veya biten günlük kota koşuyu durdurur.
- 30 cevabın hepsi `answered` olursa yeniden denemeye çağrı kalmaz; değerlendirilemeyenler olursa rapor "eksik" olur.

## 6. Test sonrası
- Test sonucu varsayılan retriever'ı değiştirmez (B kalır); B geride kalırsa ADR-0002'ye not düşülür. Testten sonra eşik, istem ve retriever ayarlanmaz.

## Ek (26 Aralık, hakem koşusundan önce)
- Yakalandı: yanlış unsuru taşıyan en az bir iddia var ve bunların HEPSİ `supported: false`.
- Unsur iddia listesinde yoksa veya onu taşıyan iddialardan biri `supported: true` ise yakalanmadı. Asıl cümlelerin `false` işaretlenmesi yakalama sayılmaz.

## Ek 2 (26 Aralık, 1. hakem turundan sonra)
- 1. tur kaldı: sahte iddia 5/5, kör etiket uyumu 6/10 (eşik 8/10). Bölüm 4 adım 1 uygulanıyor.
- Yeni iddia tanımı: Yalnız hukuk hakkındaki önermeler iddiadır; uzmana başvurma önerisi, kullanıcıdan kendi durumunu değerlendirmesini isteyen cümleler ve cevabın kendi sınırını veya atıf yöntemini anlatan cümleler iddia değildir.
- Etiketler ve ölçütler aynı kalır.
- İlk 10 cevaptaki 2. tur uyumu bağımsız doğrulama değildir: tanım o cevaplar görüldükten sonra yazıldı.
- Ek örnek: `answered` cevapların kimlik sırasıyla 11-20'si, hakem koşulmadan etiketlenip commit'lenir. Faithfulness'ın "doğrulanmış" sayılması için sahte iddia >= 4/5, ilk 10 >= 8/10 VE ek 10 >= 8/10 gerekir. Yalnız ek 10 kalırsa model değiştirilmez, faithfulness "doğrulanmamış" raporlanır.
