# Gün 1 devir notu (1 Aralık 2026)

## Yapılanlar
- Devir testi düzeltmeleri: `ROADMAP.md` (altın set ara sayıları ve dev/test dağılımı, Gün 1'e `.dockerignore`, Gün 19'a `CODE_OF_CONDUCT.md`), `STATUS.md`, `CLAUDE.md` (Git dışı klasör referansı çıkarıldı).
- Yeni dosyalar: `.gitignore`, `.dockerignore`, `.env.example`, `LICENSE` (MIT), `README.md`.
- Git yazar e-postası yalnızca bu depoda GitHub noreply adresine ayarlandı.

## Commit'ler
| Hash | Mesaj |
| --- | --- |
| `0b3d5cc` | `chore: add ignore rules and env template` |
| `16424a4` | `docs: add spec, roadmap, status and agent rules` |
| `e30eb8a` | `docs: add README skeleton and MIT license` |
| (bu dosyanın commit'i) | `docs: close day 1` |

## Kabul maddeleri
| No | Durum | Kanıt |
| --- | --- | --- |
| 2 | Geçti | `.env` girdileri: `.gitignore` satır 2-3, `.dockerignore` satır 2-3. `git check-ignore -v .env .env.local` ikisini de eşleştirdi. Diskte gerçek `.env` yok; `.dockerignore`'un build davranışı denenmedi |
| 6 | Geçti | `spec.md`: 10 fonksiyonel gereksinim (FR-1..FR-10), commit `16424a4`. Belge hâlâ v0.1 taslak |
| 7 | Geçti | `AGENTS.md` ve `CLAUDE.md` takipte (`16424a4`) |
| 14 | Geçti | `spec.md` satır 17: non-goals listesi |
| 26 | Geçti | `LICENSE` (`e30eb8a`) |
| 10 | Kısmi | `README.md` amaç ve kapsamı anlatıyor; kurulum ve kullanım adımı yok ("Not runnable yet") |

## Anlat testi
Sonuç: **tam geçmiş sayılmıyor.**
- Örnek yanıtlar Ali denemeden önce verildi.
- İlk deneme eksikti: proje anlatımında madde atfı yoktu; non-goals, kaynaklı cevap vermeyi sağlayan bir şey olarak anlaşılmıştı.
- Ek açıklamadan sonra non-goals, mobil uygulama örneğine doğru uygulandı.
- Gün 2 açılışında test bakmadan tekrarlanacak.

## spec.md gözden geçirme (`spec.md` değiştirilmedi)
| No | Açık konu | Hedef |
| --- | --- | --- |
| 1 | FR-7 her cevapta sorumluluk reddi istiyor, FR-4 çıktısında bunun alanı yok | Gün 11-12 |
| 2 | FR-5 "doğrulanamadı" durumunun API'de nasıl döneceği tanımsız | Gün 11 |
| 3 | FR-6 eşiği tanımsız. RRF skoru yalnızca sıralamaya dayandığı için tek başına alaka eşiği olamaz | Gün 11 |
| 4 | Madde 36 "ENV yerine şifreli kasa" diyor; platform secret'ları çoğunlukla ENV olarak verilir | Gün 18 |
| 5 | Bölüm 8: 40 cevaplanabilir / 10 cevaplanamaz sorunun dev/test dağılımı yazmıyor. `ROADMAP.md`'deki dağılım (dev 24+6, test 16+4) spec'e işlenmeli | Gün 6'dan önce |
| 6 | Madde 44 için ADR-0005'in günü `ROADMAP.md`'de yok | Atanacak |

`spec.md` bölüm 14'teki açık sorular da açık.

## Gün içinde bulunan ve düzeltilen
- `.env.example`'dan yorum satırı çıkarılırken satır sonu da silindi ve değişken yorumun içinde kaldı. Stage'den önce fark edilip düzeltildi.

## Açık işler ve Gün 2 riskleri
- Push: Gün 1 sonunda kullanıcı GitHub Desktop'tan yapacak; Gün 2'de CI için gerekli.
- `make` komutu PATH'te bulunamadı; `make check` için kurulum veya alternatif gerekiyor.
- `docker` komutu PATH'te var; daemon ve WSL durumu kontrol edilmedi. Gün 2 sonunda kontrol edilecek, ardından `.dockerignore` davranışı doğrulanacak.
- Kanun kaynağı ve kullanım koşulları; `README.md`'deki İngilizce kanun adlarının doğrulanması (Gün 3).
- LLM API anahtarı ve bütçe kararı.

## Gün 2 açılış prompt'u
```text
Önce anlat testini bakmadan tekrar edeceğim: projeyi 3 cümleyle ve non-goals'un neden olduğunu anlatacağım. Bana sor ve ben yanıtlamadan yanıtı söyleme.
Sonra STATUS.md, docs/handoff/day-01.md, ROADMAP.md ve spec.md'yi oku, durumu 5 satırda özetle ve Gün 2'yi plan modunda çıkar.
Her dosya değişikliğini uygulamadan önce göster, onayım olmadan commit atma.
```
