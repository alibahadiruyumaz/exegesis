# ADR-0001: Madde bazlı parçalama

Durum: Accepted
Tarih: 3 Aralık 2026

## Bağlam
Her cevap madde atfı taşımak zorundadır (`spec.md` FR-4, FR-5). Kaynak, mevzuat.gov.tr'den elle indirilen `.doc` dosyalarının LibreOffice ile UTF-8 düz metne çevrilmiş halidir.

## Karar
- Her madde bir parçadır; uzun maddeler fıkra bazında alt parçalara bölünür (`spec.md` FR-2; bölme Gün 4'te uygulandı, ADR-0006).
- Madde anahtarı türü taşır: `5`, `5/A`, `Ek 1`, `Geçici 1`. Yinelenen anahtar hatadır.
- Fıkra numarası ayrı alan değildir. FR-2'deki `fikra_no` Gün 4'te `paragraphs`'tan şöyle türetilir: baştaki "(n) " önekinden alınır; öneksiz öğeler (bent, bentlerden sonraki kapanış satırı) önceki numaralı fıkraya aittir; hiç önek taşımayan maddelerde (ör. 4857 md. 92) 1 tabanlı sıra kullanılır. Baştaki öğe önek taşımıyor ama sonrakiler taşıyorsa ilk öğe 1. fıkra sayılır. Sıra kuralı ADR-0006 ile daraltıldı (baştaki işaret satırı sıraya katılmaz).
- `(Değişik: ...)`, `(Ek: ...)`, `(Mülga: ...)` işaretleri metinde kalır: resmî birleştirilmiş metne sadakat; mülga hüküm boş kalmaz.
- Normalizasyon: Unicode NFC, LF satır sonu, ardışık boşluk ve sekme tek boşluk; harf büyüklüğü değiştirilmez.
- `metin_hash`: normalize edilmiş fıkraların `"\n"` ile birleşiminin UTF-8 SHA-256 özeti. Madde etiketi, başlık ve bölüm dahil değildir.
- Madde metninden sonra gelen cetvel, liste ve değişiklik tabloları ayrıştırılmaz. Kullanıcı etkisi: sistem bu bölümlerdeki bilgiye dayanarak cevap veremez (6698 kadro cetveli; 6502 sonundaki, 77. maddeyle ilgili para cezası tutarları tablosu; üç kanunda değişikliklerin yürürlük tarihleri). 6502 md. 77: ayrıştırılmayan bölümdeki tutar tablosu, bu maddedeki idari para cezalarının 1/1/2026'dan itibaren uygulanacak miktarlarını verir. Tablonun ilk 8 veri satırının hiçbiri madde metnindeki tutarla eşit değildir: 4 satır farklı (ör. fıkra 2: metinde 200, tabloda 3.922 TL), 4 satır tek bir metin tutarıyla eşleştirilemedi. Tablo yıl bazlıdır (kaynak 2026 yılını belirtir); sonraki yıl için yeni tablo beklenir.

## Alternatif
Sabit boy parçalama (eval'deki A yapılandırması, baseline; `ROADMAP.md` Gün 7). Madde bazlı bölmenin kazancı Gün 8'de ölçülecek; bu ADR bir kazanç iddia etmez.

## Kaynak metne ilişkin kararlar
- Üç kanunda 4 yerde (4857 md. 92 ×2, 6502 md. 48, 6698 md. 21) LibreOffice dönüştürmesi, tekrarlanan dipnot atfını 'Error: Reference source not found' metnine çevirmiş. Resmî kaynakta bu yerde yalnızca dipnot numarası var. Metin silinir, numara geri yazılmaz; silinen sayı 4857: 2, 6502: 1, 6698: 1; diğer dipnot rakamları metinde kalır.
- 4857 md. 116–118 kaynakta başlıksız yönlendirme notudur ("... ile ilgili olup yerine işlenmiştir."). Silinmez, parça olarak kalır; retrieval etkisi Gün 4+/eval'de ölçülecek.

## Sonuçlar
- Başlık değişimini kanun düzeyindeki `text_sha256` yakalar ve o kanun baştan ingest edilir; madde düzeyinde `metin_hash` ile atlama başlık değişimini kaçırır.
- Gün 8'de başlık embedding'e katılırsa `Article`'a başlık alanı eklenir ve `metin_hash` tanımı yeniden ele alınır (ADR-0006).
- Ek ve Geçici maddeler son bölümü devralır; devralınan bölüm adı biçimseldir.
- Dipnot rakamlarının metinde kalması embedding, tam metin araması ve hash'te gürültüdür.
- Ayrıştırıcı kaynağın biçimine bağlıdır: başlık ayıklama (en çok 120 karakterlik, noktalamasız satır) ve metin sonu kalıbı tahmine dayanır; yeni indirmede satır muhasebesi yeniden yapılmalıdır.
- Kapandı (Gün 4): etiket satırında yalnızca `(Ek: ...)` işareti olan maddelerde işaret ayrı fıkra sayılır; sıra, resmî fıkra numarasından bir kayar. → Çözüm: ADR-0006 parçalama kuralları.
- Kapandı (Gün 4): FR-2'deki `kaynak_tarihi`. İndirilen metin birleştirilmiş güncel sürümdür; `Article.resmi_gazete_tarihi` ilk yayım tarihidir ve metnin güncelliğini göstermez. Hangi tarihin `kaynak_tarihi` olacağı Gün 4'te `spec.md` ile netleştirilir. `data/sources.json` iki tarihi (`resmi_gazete_tarihi`, `indirme_tarihi`) ayrı tutar. → Çözüm: `kaynak_tarihi` = `indirme_tarihi` (`spec.md` FR-2, `8d1acca`).
- Kapandı (Gün 4): bentlerden sonra gelen kapanış satırı (ör. "idari para cezası uygulanır.") ayrı bir `paragraphs` öğesi olur (6502 md. 77'de resmî fıkra (2) üçüncü sıradadır). `fikra_no` bu yüzden sıradan değil, "(n) " önekinden türetilir; kural Gün 4'te testle sabitlenir. → Çözüm: `fikra_no` önekten türetilir (`a3f155a`); önek taşımayan 4857 maddelerindeki sınır ADR-0006'da.
- Kapandı (Gün 6, 8 Aralık): 6502 md. 77 tutar tablosu için seçenek A: tablo dışarıda kalır. Reddedilen seçenek B: tablonun ayrı bir "Tablo 77" parçası olarak alınması; atıf biçimi ve yıllık güncelleme ayrıca tasarlanmak zorundaydı. Ayrıca tablo madde olmadığı için spec.md FR-2'nin değişmesini gerektirirdi ve Gün 6 kapsamını büyütürdü. Sınır: tutar sorusunda beklenen davranış `refused`'dır, ama bu garanti değildir. Md. 77 metni tutar içerdiği için getirilen parça `spec.md` FR-6'daki iki ret koşulunu (eşik altı, modelin "kaynakta yok" demesi) tetiklemeyebilir ve sistem güncel olmayan tutarı söyleyebilir. Tutar sorusu dev sette cevaplanamaz olarak yer alır; sınır `README.md`'de yazılıdır.

## Süreç notu
Fixture biçimi maskeli inceleme çıktısından okunarak değil, gerçek satıra karşı evet/hayır kalıp yoklamasıyla belirlenir (6698 cetvel hatasının nedeni maskeli çıktının yanlış okunmasıydı).

## Baseline A: sabit boy parçalama (ek, 9 Aralık 2026)
Eval'deki A yapılandırmasının (sabit boy parçalama + vektör, `spec.md` bölüm 8) tanımı. Kod: `src/exegesis/ingestion/fixed_chunker.py` (`c1f3703`). Yukarıdaki madde bazlı karara dokunmaz; yalnızca karşılaştırma noktasını sabitler.
- Parametreler: `size` = 1000 karakter, `overlap` = 200 karakter (`FIXED_CHUNK_SIZE`, `FIXED_CHUNK_OVERLAP`). Geçicidir; Gün 10'a kadar ayarlanmaz.
- Girdi metni: bir kanunun her maddesinin fıkra blokları `"\n"` ile, maddeler de madde sırasıyla `"\n"` ile birleştirilir. Başlık ve madde numarası eklenmez; A ile B arasındaki tek fark parçalama olsun diye (ADR-0006 eki).
- Pencere sonu: pencere içinde, pencereyi `overlap`'ten uzun bırakan son boşluk karakteri (`"\n"` dahil). Böyle bir boşluk yoksa (pencereden uzun, bölünmez bir kelime) `size`'da sert kesme yapılır.
- Sonraki başlangıç: `end - overlap`'ten sonraki ilk kelime başı. Bu yüzden örtüşme en çok 200 karakterdir; kelime başına hizalama nedeniyle en uzun kelime kadar eksik olabilir. Tam 200 karakter bırakmak parçanın ilk kelimesini keserdi. Sert kesmeden sonra başlangıç kelime ortasında kalabilir.
- Madde eşlemesi: her parça, metin aralığı yarı açık `[start, end)` ile örtüşen maddeleri belge sırasıyla listeler: `a_start < end and a_end > start`. Maddeler arasındaki `"\n"` hiçbir maddeye ait değildir. Boş metinli madde hiçbir parçada listelenmez.
- Tip: `FixedChunk.articles`, `RetrievedChunk.articles` ile aynı tiptedir (`tuple[tuple[int, str], ...]`, `(kanun_no, madde_no)`).
- İlerleme denetimi: `_windows` içindeki `assert following > start` her pencerenin öncekinden sonra başlamasını denetler; amacı sonsuz döngüyü ve sınırsız bellek büyümesini önlemektir. `python -O` ile assert devre dışı kalır; ilerlemeyi testler de sınar (`test_every_chunk_starts_and_ends_after_the_previous_one`).
- Bilinen sınır: birleşik metin boş metinli bir maddeyle başlarsa ilk parça `"\n"` ile başlayabilir; ilk pencerenin başlangıcı 0'dır, baştaki boşluk atlanmaz.
- Bilinen yanlılık: iki etki A'nın madde düzeyindeki Recall'ını şişirir. (1) Bir parça birden çok maddeye değebilir (`docs/eval/gold-set.md`, "Bilinen yanlılık"). (2) Örtüşme bölgesine düşen bir maddenin son kelimeleri bile maddeyi sonraki parçanın `articles` listesine ekler; madde iki parçada görünür. Eşik konmadı, çünkü eşik bir ayar olurdu. Sonuçlar yorumlanırken bu belirtilecek.
