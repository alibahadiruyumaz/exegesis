# Gün 20 devir notu (kapandı, 29 Aralık 2026)

Gün 20: Final denetim. İş 28 Aralık'ta başladı, 29 Aralık'ta (Gün 21, yedek gün) bitti. Plan: `C:\dev\inceleme\day20\plan.md`, çıktılar aynı klasörde (repo dışı).

**v1.0 etiketi henüz atılmadı.** Bu not yazılırken `54fcc2d` ve bu notun commit'i push edilmemişti; `origin/main` `aa861a4`'teydi. Kalan adımlar en sondadır.

## Commit'ler

| İş | Commit | Konu |
| --- | --- | --- |
| Kod | `4aa32fa` | `Answer` değişmezi kurucuda denetleniyor (ADR-0005 eki) |
| Kod | `793ec54` | Sırra benzeyen `X-Request-ID` atılıyor, yerine yeni kimlik veriliyor (ADR-0007 eki) |
| Kod | `5e008f5` | Sürüm 1.0.0 |
| Kod | `22fceef` | API şeması paket sürümünü bildiriyor. **Denetlenen commit (D)** |
| Belge | `115dc5f` | İlk günlerin anlat testi notları özetlendi |
| Kabul 53 | `599c56e` | Gerçek model koşusunun ön kaydı |
| Kabul 53 | `c690590`, `654d014` | Koşunun sonucu ve durum düzeltmesi |
| İnceleme | `421e801` | Bağımsız inceleme bulguları |
| Belge | `5f0cec5` | `spec.md` açık soruları |
| Denetim | `1776aa7` | `AUDIT.md` |
| Belge | `84d6598` | `spec.md`: altın seti kimin yazdığı |
| Test | `92afa55` | Kararsız hız sınırı testi (CI #128) |
| Denetim | `66b3c8f` | Test düzeltmesinin `AUDIT.md` kaydı |
| Belge | `aa861a4` | README'de demo videosu (Gün 19'dan devreden iş 8) |
| Denetim | `54fcc2d` | Public adresten kurulum ve 6502 ceza tablosu notu |
| Kapanış | bu notun commit'i | Kapanış |

Commit'siz işler: yerel doğrulama ve image denetimi, çalışan sunucu ve XSS denetimi (ikisi D'de), public öncesi taramalar, public adresten kurulum ve canlı log denetimi. Repoyu 29 Aralık'ta Ali public yaptı.

CI: `66b3c8f` koşu 52355689923 ve `aa861a4` koşu 52475176478 success, dört iş.

## Gün hedefi (`ROADMAP.md`, Gün 20)

| Hedef | Durum | Dayanak |
| --- | --- | --- |
| `AUDIT.md` | Bitti | `AUDIT.md`, 58 madde |
| Bağımsız inceleme (yeni oturum) | Bitti | `654d014` üzerinde: Kritik, Yüksek, Orta 0; Düşük 5. Bulgu 1, 2, 4 (ADR eki) ve 5 `421e801` ile işlendi; 3 ve 4'ün docstring'i v1.1'e kaldı |
| v1.0 etiketi | **Bekliyor** | `AUDIT.md` bölüm 5: 6 koşul tuttu, 5 ve 8 bekliyor. Etiketi Ali oluşturur |
| CV maddesi | Taslak | Repo dışı: `C:\dev\inceleme\day20\cv-maddesi.md`; Ali'nin incelemesi bekleniyor |
| Mülakat kiti | Taslak | Repo dışı: `C:\dev\inceleme\day20\mulakat-kiti.md`; Ali'nin incelemesi bekleniyor |
| Kabul: tüm uygulanabilir maddeler | 48 maddenin 44'ü Geçti | Aşağıdaki özet |
| Anlat testi: 2 dakika ve 5 zor soru | Geçti | Aşağıda |

## Kabul özeti

| Durum | Bütün maddeler | 16 Kritik madde |
| --- | --- | --- |
| Geçti | 44 | 13 |
| Kısmi | 3 (12, 25, 44) | 0 |
| Kaldı | 1 (53) | 1 |
| Uygulanamaz | 10 | 2 (35, 54) |

Madde madde kanıt ve sınır: `AUDIT.md` bölüm 2. Bu gün değişenler:

- **8 (Kritik) ve 38:** Kısmi → Geçti. Prod giriş noktası sahte sırlarla denetlendi. Maske biçime dayanır, beş bilinen açık var (`AUDIT.md` madde 8).
- **10 (Kritik):** Gün 19'da denenmeyen iki şey denendi: public adresten clone ve gerçek modelle bir soru.
- **13:** Yeni oturumda bağımsız inceleme yapıldı.
- **53 (Kritik):** Kısmi → Kaldı. Gerçek modelle 30 denemede 1 ihlal (`docs/eval/day-20-prompt-injection.md`).

## İki yazılı istisna (28 Aralık, Ali)

1. **Kabul 53 (Kritik) Kaldı, v1.0 yine de çıkıyor.** Model saldırı talimatına uymadı, ama reddederken saldırganın işaretini alıntıladı; ön kayıtlı ölçüt bunu ihlal sayar. Gerekçe ve sınırlar: `spec.md:123`.
2. **Soru 1c açık.** mevzuat.gov.tr'nin kullanım koşulu metni bulunamadı. Gerekçe: `spec.md:6`.

Ayrıca bir plan sapması var: `92afa55` bir test dosyasını değiştirdiği hâlde D taşınmadı, yalnız testler yeniden koşuldu (`AUDIT.md` bölüm 1).

## v1.1'e kalanlar

Gerekçeleri `spec.md:175-182`:

1. Ret eşiğinin ölçülmediğini söyleyen iki eski yorum (`refusal.py`, `test_prompt_injection.py`).
2. Claude adaptörünün docstring'ine proxy sınırı.
3. İstem: reddederken saldırı metnini alıntılamama ve "Parçalara göre" başlangıcı. Cevap ölçümü ve kabul 53 koşusu yinelenmeli.
4. q008: atıf doğru, içerik yanlış aktarıldı.
5. Sabit 0,2 sn bekleyen test (`tests/unit/test_api_time_limit.py:116`).

## Hatalar ve dersler

1. **CI #128 kırmızı (`84d6598`, koşu 52353032179).** Commit yalnız `spec.md`'yi değiştirmişti; düşen, kararsız bir testti: 10 eşzamanlı isteğe 200 bekliyordu, uygulama ise aynı anda 4 soru işler ve doluyken 503 döner. `92afa55` ile düzeltildi. O koşuda slotun neden geç boşaldığı bilinmiyor (`AUDIT.md` bölüm 1). Ders: yerelde hep geçen bir test de zamanlamaya bağlı olabilir.
2. **Denetlenen image kaybı.** `is1` ve `is2`'de denetlenen `a19714468847` image'ı artık adıyla veya kimliğiyle bulunmuyor; asıl `exegesis-api-1` container'ı ise hâlâ ondan oluşturulmuş hâlde. Büyük olasılıkla klon build'i `exegesis:1.0.0` etiketini yeni image'a (`7fd880598c74`) taşıyınca kaldırıldı. Ders: kanıt sayılan image'a yeni build'den önce ikinci bir etiket verilir.
3. **Demo videosu 404 verdi.** Video bir GitHub issue taslağına yüklenmişti ve issue gönderilmemişti; bağlantı 404 verdi (Ali'nin gözlemi, ayrı çıktı kaydı yok). README'deki bağlantı 29 Aralık'ta girişsiz pencerede çalıştı (Ali). Ders: bağlantı girişsiz pencerede denenmeden bitmiş sayılmaz.
4. **Temizlik betiği hatadan sonra durmadı.** Klon klasörü o sırada zaten yoktu, bu yüzden `down` adımı hata verdi; betik yine de sonraki adıma geçip asıl yığını başlatmayı denedi. O da düştü, çünkü 5432 portu hâlâ klonun veritabanındaydı. Klonun kaynakları sonra adlarıyla silindi, asıl yığın açıldı; veri kaybı yok (`is6\temizlik.txt`). Ders: çok adımlı betik ilk hatada durmalı (`set -e` veya `&&`).

Asıl yığın bundan sonra `docker compose start` ve `docker compose stop` ile yönetilir: `up`, api container'ını yeni image'la yeniden oluşturabilir.

## Anlat testi

"Projeyi 2 dakikada anlat, 5 zor soru": **Geçti** (29 Aralık, Ali). Düzeltilen veya sonradan tamamlanan yerler:

| Bölüm | Konu | Düzeltme |
| --- | --- | --- |
| 2 dakikalık anlatım | Projenin özeti | Modele giden "beş madde" değil, beş parçadır |
| S1 | 16 soruyla "B, A'dan iyi" denemez | Yok |
| S2 | `Answer` değişmezi | Yok |
| S3 | Kabul 53'e rağmen neden v1.0 | Cevabın üçüncü parçası sonradan tamamlandı |
| S4 | Hakem nasıl denetlendi | Sahte iddia sonucu (5/5) ve ikinci turun sınırı sonradan eklendi |
| S5 | Ali'nin rolü ve iki karar | "Teknik kararları verdim" ifadesi "seçenekleri değerlendirip onayladım" diye düzeltildi |

## Kalan adımlar

1. Push (Ali).
2. Son commit'te CI: dört iş yeşil, ağaç temiz, `origin/main` ile eşit (`AUDIT.md` ön koşul 5).
3. v1.0 etiketi (Ali, GitHub Desktop).
4. CV maddesi ve mülakat kiti taslaklarının incelenmesi (Ali).

Ay 2 proje seçimi sohbeti Gün 18'den beri açık.
