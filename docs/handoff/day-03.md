# Gün 3 devir notu (3 Aralık 2026)

Ham cevaplar 28 Aralık 2026'da özetlendi.

## ROADMAP Gün 3 hedefleri
| Hedef | Durum |
| --- | --- |
| 3 kanun | Tamam: 4857, 6502, 6698 mevzuat.gov.tr'den elle indirildi (`.doc`), LibreOffice ile UTF-8 metne çevrildi; `data/raw/` Git dışında, kayıt `data/sources.json` |
| Kullanım koşulu kontrolü | Kısmi: FSEK md. 31 okundu; sitenin "Gizlilik, Kullanım ve Telif Hakları" bildirimi bulunamadı; `spec.md` açık soru 1 açık |
| Madde ayrıştırıcı + fixture testleri | Tamam: `src/exegesis/ingestion/` (`models`, `normalize`, `source`, `parser`); 28 test, `make check` exit 0 |
| ADR-0001 | Yazıldı, durum `Accepted` (`docs/adr/0001-madde-bazli-parcalama.md`) |

## Commit'ler
| Hash | Mesaj |
| --- | --- |
| `6b2a4bc` | `docs: record day 3 recall tests` |
| `258c8db` | `test: register integration marker and rename health test` |
| `287d54b` | `feat: add article parser` |
| `174b069` | `chore: add data source manifest` |
| `4cd4aaf` | `docs: use official Turkish law names in README` |
| `028f3be` | `docs: add ADR-0001 on article-based chunking` |
| (bu dosyanın commit'i) | `docs: close day 3` |

## Kabul maddeleri
| No | Durum | Kanıt |
| --- | --- | --- |
| 17 | Geçti | Ölçüt: `verify(mock)` yerine `assertEquals` ile durum doğrulama. `grep -rnE "mock\|patch\|verify" tests/` sonuç yok (exit 1); testler `assert ==` ile dönen değeri doğrular |
| 22 | Kısmi | Ölçüt: türler klasör veya etiketle sayılır, birim > entegrasyon > E2E. `pytest --collect-only -q`: 28; `-m "not integration"`: 28; `-m integration`: 0 (exit 5); E2E 0. Klasöre göre `tests/unit/` 27, `tests/` kökü 1 (`test_health.py`, sınıflandırılmadı). Entegrasyon > E2E sağlanmıyor (0 = 0); `integration` işareti kayıtlı (`--strict-markers`), hiçbir teste uygulanmadı |
| 25 | Geçti | Ölçüt: `should_do_x_when_y` biçiminde ad. `pytest --collect-only -q` ad listesi: 28 testin 28'i `test_<davranış>_when_<koşul>` kalıbında |
| 28 | Geçti | Ölçüt: `docs/adr/NNNN-baslik.md` ve Status alanı (Proposed / Accepted / Superseded). `ls docs/adr`: `0001-madde-bazli-parcalama.md`; `grep -n "^Durum"`: `3:Durum: Accepted` (alan adı Türkçe; `AGENTS.md` satır 20: "durum alanıyla: Proposed / Accepted / Superseded") |

## Kaynak ve kullanım koşulu
- Kaynak sayfa: `https://www.mevzuat.gov.tr/mevzuat?MevzuatNo={no}&MevzuatTur=1&MevzuatTertip=5`.
- FSEK (5846) md. 31: resmen yayımlanan veya ilan olunan kanun, Cumhurbaşkanlığı kararnamesi, yönetmelik, tebliğ, genelge ve kazai kararların çoğaltılması, yayılması, işlenmesi veya bunlardan faydalanma serbesttir (Ali, mevzuat.gov.tr'deki 5846 sayılı kanun metninden okudu).
- mevzuat.gov.tr alt bilgisi "Tüm Hakları Saklıdır" der ve bir "Gizlilik, Kullanım ve Telif Hakları" bildirimine atıf yapar; bildirimin metni bulunamadı.
- Ham metin bugün repoya girmedi. Repoya ve image'a konup konmayacağı Gün 17'den önce karara bağlanacak.

## Elle kontroller
**(a) Resmî sayfaya karşı (Ali)**
- Dönüştürme artığı yerlerindeki resmî dipnot numaraları: 4857 md. 92 ×2 = 28; 6698 md. 21 = 5; 6502 md. 48 (7) = 13. Kaynakta yalnızca numara var; numara geri yazılmadı.
- 4857 md. 116–118: kaynakta başlıksız yönlendirme notu.

**(b) İndirilen `.doc` ve `.txt` dosyalarına karşı (Ali)**
- Ayrıştırıcının attığı başlık satırları.
- Son madde numaraları: 4857 normal 122, Ek 3, Geçici 12; 6502 normal 88, Geçici 3; 6698 normal 33, Geçici 3.
- 6502 harfli maddeler: 47/A, 57/A, 73/A, 77/A.
- 6502 md. 48 (7) artığının `.doc` dosyasında da bulunması.

**(c) Betik ölçümü, elle doğrulanmadı**
- Türkçe kanun adları: dosya başlıklarına karşı (`equals_candidate=True`), resmî sayfaya karşı değil.
- Toplam madde sayıları: 4857: 137, 6502: 95, 6698: 36.
- 6502 md. 77 tutar tablosunun resmî sayfada da bulunup bulunmadığı.

## Bulunan ve düzeltilen
- 6698 cetvel başlığı `(Romen rakamı) SAYILI CETVEL` biçimindeydi; ilk kalıp `(rakam)` aradığı için cetvel md. 33'e karıştı. Kalıp düzeltildi, fixture ve küçük harfli "sayılı" koruma testi eklendi; mutasyonla (büyük/küçük harf duyarsız kalıp) iki test kırmızıya döndü.
- LibreOffice artığı `Error: Reference source not found` 4 yerde; `normalize_text` içinde, boşluk daraltmadan önce silinir.
- `test_keeps_redirect_note_when_article_has_no_heading` mutasyonda (`)` çıkarılmış `_SENTENCE_END`) yeşil kaldı; adı gerçek davranışa göre değiştirildi ve `)` kuralını sınayan ayrı bir test eklendi (mevcut kodda yeşil, mutasyonda kırmızı).

## Süreç notu
Fixture biçimi maskeli inceleme çıktısından okunarak değil, gerçek satıra karşı evet/hayır kalıp yoklamasıyla belirlenir (6698 cetvel hatasının nedeni maskeli çıktının yanlış okunmasıydı).

Dipnot rakamlarının metinde kaldığı çıkarımının dayandığı maskeli sayaç satırları:
```text
4857: glued-digit candidates=35 bracket/trailing (n)=0
6502: glued-digit candidates=87 bracket/trailing (n)=20
6698: glued-digit candidates=17 bracket/trailing (n)=12
4857: markers={} glued_prev_char={';': 1, '.': 23, ')': 4, 'word': 8} special={}
6502: markers={} glued_prev_char={'.': 17, ')': 3, ';': 1, ',': 1, 'word': 2} special={}
6698: markers={} glued_prev_char={'word': 1, '.': 14, ')': 2} special={}
```

## Açık konular
- Karma maddeler ve `fikra_no`: kapanış satırları ve yalnızca `(Ek: ...)` taşıyan etiket satırları ayrı öğe olur; `fikra_no` "(n) " önekinden türetilecek (ADR-0001), Gün 4'te testle sabitlenecek.
- 4857 md. 116–118: başlıksız yönlendirme notları parça olarak kalıyor; retrieval etkisi Gün 4+/eval'de ölçülecek.
- 6502 md. 77 tutar tablosu: seçenek A (dışarıda, tutar soruları `refused`) veya B (ayrı "Tablo 77" parçası); karar verilmedi.
- README'deki İngilizce kanun adları için resmî kaynak bulunamadı; README satır 15 Türkçe resmî adlarla güncellendi, İngilizce açıklamalar "unofficial" olarak işaretlendi.
- `spec.md` açık soru 1 (kullanım koşulu) açık.
- Gün 4: `tests/test_health.py` `tests/unit/` dışında; test türü (birim/entegrasyon) belirlenip klasöre veya işarete göre yerleştirilecek (kabul 22).

## Anlat testi (kapanış)
Sorular: madde bazlı bölme neden; veri sürümü neden hash; mypy neyi yakalar; altın set nedir. Örnek cevap ve ipucu verilmedi.

**Sonuç (ilk deneme, mentor değerlendirmesi: 1 eksik, 2 yanlış, 3 eksik, 4 yanlış):**
- Madde bazlı bölme neden: eksik (atfın kesinleşmesi ve maddenin yarıda kesilmemesi söylenmedi); ikinci denemede geçti (`day-04.md` "Anlat testleri").
- Veri sürümü neden hash: yanlış (hash şifreleme sanıldı); ikinci denemede ipucuyla geçti (`day-04.md` "Anlat testleri").
- mypy neyi yakalar: eksik (yalnız tür hataları denildi, ayrıntı verilmedi).
- Altın set nedir: yanlış (model eğitme verisi sanıldı; kaliteyi ölçen settir); 8 Aralık'taki tekrarda geçti, eksiği `day-06.md` "Anlat testi" bölümünde.
