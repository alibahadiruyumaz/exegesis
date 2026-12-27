# Gün 18 devir notu (kapandı, 27 Aralık 2026)

- İş 1 commit'lendi (7d57b97), push edildi. Plan: C:\dev\inceleme\day18-plan.md
- İş 2 commit'lendi (1fb7a47), push edildi.
- İş 3 commit'lendi (d352ab3), push edildi. CI #113 (koşu 52114110959) success, dört iş: `check`, `security`, `integration`, `image`.
- Firefox denemesi (27 Aralık, Ali, elle, sahte modelle): künye kopyalama geçti, Geçmiş çalıştı, dar pencere sorunsuz. Gerçek telefon, Safari ve gerçek model denenmedi.
- Gün kapanışında güncellendi: `STATUS.md`'deki "Künyeyi kopyala" düğmesi "henüz denenmedi" cümlesi; aynı nedenle eskiyen "Firefox ve Safari denenmedi" cümleleri (`STATUS.md` Gün 18 devirleri, ADR-0008 "Bilinen sınırlar").
- Gün 19 devri: README.md'deki "There is no runnable code yet" cümlesi güncel değil.
- İş 4 commit'lendi (d6b5f8a), push edildi. `STATUS.md` Firefox cümleleri ayrı commit (57e2227). ADR-0008 "Bilinen sınırlar"daki Firefox cümlesi gün kapanışında güncellendi.
- İş 4 ihlali (27 Aralık): ajan `docker compose config --format json ingest` komutunu `--quiet` olmadan çalıştırdı (kural: yalnız `--quiet`). Çıktı bir filtreye aktarıldı, ekrana yalnız `volumes` girdisi basıldı; ortam değerleri boru hattından geçti.
- `exegesis_model` volume'u bilerek duruyor (Ali, 27 Aralık); silinmeyecek.
- İş 6 tamam (27 Aralık). Demo videosu çekildi ve kırpıldı: 96 sn, sessiz. Dosya repo dışında, repoya eklenmeyecek.
  - Gösterilenler: `docker compose ps` (`db`, `api` healthy), 4857 sorusu, 6698 sorusu (madde 7 ve 11, künye kopyalama), kira sorusunda ret, iki eval raporu.
  - "Geçmiş" videoda gösterilmedi.
  - Gerçek model çağrısı: prova 3 soru, kayıt 3 soru.
  - Sunum notu: 6698 cevabındaki "yazılı başvuru" ifadesi muhtemelen md. 13'ten geliyor; md. 13 atıf listesinde yok. Doğrulanmadı.
- Açık iş (Gün 19): demo videosu README'ye GitHub eki olarak bağlanacak, dosya repoya girmeyecek. Yüklemeyi Ali yapacak.
- İş 5 commit'lendi (e8d4cfd), push edildi: hız sınırlayıcıda 10.000 adres tavanı. Diff: C:\dev\inceleme\day18-5.diff

## Gün sonu kontrolleri (27 Aralık, `e8d4cfd`)

| Kontrol | Sonuç |
| --- | --- |
| `make check` | çıkış 0; 1340 passed, 153 deselected; kapsama %93,96 |
| `uv run --env-file .env make test-integration` | çıkış 0; 141 passed, 1352 deselected |
| `docker compose up -d --build --wait` | çıkış 0; `db` ve `api` healthy |
| `/ui/` | HTTP 200 |
| CI #115 (koşu 52127818627) | success: `check`, `security`, `integration`, `image` |

Yeni image'la gerçek soru sorulmadı. Demo videosundaki gerçek çağrılar `e8d4cfd`'den önceki image'laydı.

## Gün 18 hedefi ve kabul eşlemesi

| Madde | Durum | Kanıt |
| --- | --- | --- |
| Hedef: yayın plan B, canlı deploy yok | Tamam | `spec.md` bölüm 2 ve 11 (`7d57b97`) |
| Hedef: demo videosu | Tamam | 96 sn, sessiz; repo dışında (yukarıda "İş 6"). README bağlantısı Gün 19 |
| Hedef: `docker compose up` | Tamam | yukarıdaki gün sonu tablosu; model indirme `d6b5f8a` |
| Hedef: Ay 2 proje seçimi sohbeti | Yapılmadı | açık |
| Anlat testi "Deploy hattı ve onay kapısı" | Geçti | 27 Aralık, Ali; iki ek soruyla. Not: bir deploy işi eklenirse `needs` listesine `security` de girmeli |
| Kabul 12 (HTTPS, TLS 1.2+) | Kısmi | Dış çağrılar HTTPS; sertifika ve asgari TLS sürümü testle sabit (`test_anthropic_llm.py` TLS 1.2, `test_gemini_judge.py` TLS 1.3). Gelen trafik HTTP, yalnız `127.0.0.1` (`compose.yaml:52`); `spec.md:91` |
| Kabul 36 (secret kasası) | Uygulanamaz | Canlı deploy yok; sırlar yerelde `.env` ile; `spec.md:97` |
| Kabul 40 (deploy onay kapısı) | Uygulanamaz | `ci.yml`'de deploy adımı yok; `spec.md:97` |
