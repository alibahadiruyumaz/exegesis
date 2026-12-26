# ADR-0004: Değerlendirici model ayrımı

Durum: Accepted
Tarih: 26 Aralık 2026

## Bağlam
`spec.md` bölüm 8 faithfulness'ı (cevaptaki iddiaların getirilen parçalarda desteklenen payı) bir LLM değerlendiriciyle ölçer (kabul 57) ve değerlendiricinin üretici modelden farklı olmasını ister: bir model kendi çıktısını yüksek puanlamaya eğilimlidir. Bütçe tek seferliktir (5 USD kredi ve 1 USD vergi; workspace sınırı 4 USD).

## Karar
- Üretici: `claude-haiku-5-5` (Anthropic; `max_tokens` 4096, `effort` low, uyarlanabilir düşünme).
- Değerlendirici (hakem): `gemini-3.5-flash-lite` (Google, ücretsiz katman; `thinking_level` LOW, `max_output_tokens` 8192).
- Hakeme soru, getirilen parçalar ve model cevabı gider. Referans cevap ve atıf listesi gitmez; atıf doğruluğu ayrı metriktir.
- Model seçimi, istem ve ayarlar testten önce `eval/frozen.json` ile donduruldu.
- Değerlendirici model kotaya göre seçildi (22 Aralık, AI Studio: `flash-lite` günde 500 istek, `3.8-flash` günde 20). Bedeli: daha küçük bir model.

## Alternatifler
- Aynı sağlayıcının modeli: ek anahtar ve adaptör gerekmezdi; öz değerlendirme yanlılığı riski yüzünden elendi.
- `gemini-3.8-flash`: ön kayıtta yedekti (hakem kontrolü istem değişikliğinden sonra da kalırsa). Kontrol 2. turda geçtiği için kullanılmadı.

## Veri kullanımı
Ücretsiz katmanda girdiler ürün geliştirmede kullanılır ve insanlar okuyabilir. Bu bilgi Gemini API Ek Koşulları'nın 7 Ekim 2025 arşiv sürümüne dayanır (https://ai.google.dev/gemini-api/terms-archive/terms_10_07_25); sonraki sürümler kontrol edilmedi. Aynı koşullara göre AEA, İsviçre ve Birleşik Krallık'taki kullanıcılar için ücretli katmanın veri hükümleri geçerlidir. Gönderilen: kamuya açık kanun metni, altın set soruları ve model cevapları. Kişisel veri yoktur. Kullanıcı verisi işleyen bir ortamda bu katman kullanılmamalıdır.

## Sonuçlar
Kaynak: `eval/reports/`. Test tek sefer ölçüldü (commit `45ebd5e`; 16 cevaplanabilir, 4 cevaplanamaz). Dev sütunu son hakem istemiyledir (24 cevaplanabilir, 6 cevaplanamaz).

| Cevap ölçütü (B) | Dev | Test |
| --- | --- | --- |
| Doğru ret | 5/6 | 4/4 |
| Yanlış ret | 3/24 | 0/16 |
| Atıf doğruluğu (toplam) | 19/27 | 13/22 |
| Atıf doğruluğu (soru ortalaması) | 0.7619 | 0.6771 |
| Faithfulness (soru ortalaması) | 0.9621 | 0.9458 |
| Faithfulness (iddia) | 82/87 | 69/75 |
| Değerlendirilen cevap | 22 | 16 |
| Tahmini üretim maliyeti (USD) | 0.0169 | 0.0129 |

| Retrieval, test | Recall@5 | MRR@5 |
| --- | --- | --- |
| A (sabit parça, vektör) | 0.8750 | 0.6687 |
| B (madde, vektör) | 0.9375 | 0.7656 |
| C (madde, hibrit) | 0.6250 | 0.5469 |

Ürünün varsayılan retriever'ı B olarak kalır (ADR-0002). Testten sonra eşik, istem ve retriever ayarlanmadı.

Hakem kontrolü (yalnız dev, `docs/eval/day-16-on-kayit.md`): 1. turda sahte iddia 5/5, kör etiket uyumu 6/10 (eşik 8/10), kaldı. İddia tanımı değiştirildi (ön kayıt Ek 2). 2. turda sahte iddia 5/5, ilk 10'da uyum 10/10, ek 10'da 8/10. Ön kayda göre faithfulness "doğrulanmış" sayılır; aşağıdaki sınırlarla okunur.

## Bilinen sınırlar
1. Hakem kontrolü 1. turda kaldı (kör uyum 6/10); geçmesi için iddia tanımı değişti.
2. 2. turda ilk 10 bağımsız doğrulama değildir (tanım o cevaplar görüldükten sonra yazıldı); ek 10'da uyum 8/10, tam eşiktedir.
3. 20 kör etiketin hepsi "var": uyum yalnız hakemin yanlış yere "yok" demesini ölçer. Kör etiketlerin tamamını hukukçu olmayan tek kişi (Ali) verdi; ikinci etiketleyici ve etiketleyiciler arası uyum ölçümü yok.
4. 12 hukuki cümle (doğrudan sonuç cümleleri dahil) iddia listesine girmedi. Faithfulness yalnız listelenen iddiaları kapsar; sahte iddia testi atlanan cümleyi yakalayamaz.
5. Tanım, cevabın kendi sınırını anlatan cümleleri dışarıda bırakır, ama q013, q030 ve q040'ta bu tür cümleler ("Parçalarda … belirtilmemiştir / bulunmamaktadır / yer almamaktadır") iddia sayıldı ve desteklenmiş işaretlendi (dev, 2. tur `judgements.jsonl`).
6. Hakem kontrolü yalnız dev cevaplarında yapıldı, test cevaplarında tekrarlanmadı.
7. 0,46 ret eşiği dev ve testte hiç tetiklenmedi; tüm retler `no_source`. Eşik tek bir dev sorusunun skoruna dayanıyor.
8. Atıf doğruluğu testte 13/22'dir; beklenen maddelerde olmayan diğer 9 atıf incelenmedi.
9. C (hibrit) testte B'den belirgin düşüktür. n küçüktür: cevaplanabilir 16 soruda bir soru 6,25 puan, cevaplanamaz 4 soruda 25 puandır.
10. Test tek koşudur. Üretim deterministik değildir; koşular arası değişkenlik ölçülmedi.
