# Gün 10: başlık denemesi, önce/sonra ölçüm kaydı (B)

Durum: kayıt. Deneme reddedildi ve geri alındı (`84464e8` → `ecc5307`); karar ve yorum ADR-0006 "Gün 10 iyileştirme turu" ekindedir. Bu belge yalnızca raporlanmış değerleri yan yana koyar; yeni sayı hesaplamaz, nedensellik iddiası içermez.

## Kaynaklar
- Önce: `eval/reports/article-dev-20261215T083120Z-efdff2f.json` (commit `efdff2f`, `dirty: false`).
- Sonra: `eval/reports/article-dev-20261215T090741Z-84464e8.json` (commit `84464e8`, `dirty: false`).
- Ortak: config `article`, retriever `vector/chunks`, split `dev`, k=5, ölçülen 24, cevaplanamaz 6, taslak 0, `gold_set_sha256` `2c92…f0e3` (tam: `2c9225594ea2a3171b089c14cb5970706f879436862a3e763abf98c3c219f0e3`), model `BAAI/bge-m3`, revizyon `5617a9f61b028005a4858fdac845db406aefb181`.

## 1. B: 24 dev sorusu, önce/sonra
Sütunlar: `Recall` = Recall@5; `ilk sıra` = beklenen maddenin ilk görüldüğü parça sırası (`-` = ilk 5'te yok).

| id | beklenen | Recall önce | Recall sonra | ilk sıra önce | ilk sıra sonra |
| --- | --- | --- | --- | --- | --- |
| q001 | 4857/41 | 1.00 | 1.00 | 1 | 1 |
| q004 | 6698/11,6698/7 | 1.00 | 1.00 | 1 | 1 |
| q005 | 4857/53 | 1.00 | 1.00 | 1 | 2 |
| q006 | 4857/34 | 1.00 | 1.00 | 3 | 2 |
| q008 | 6502/48 | 1.00 | 0.00 | 3 | - |
| q009 | 6502/15 | 1.00 | 1.00 | 4 | 5 |
| q011 | 6698/13 | 1.00 | 1.00 | 3 | 2 |
| q016 | 4857/22 | 1.00 | 1.00 | 1 | 2 |
| q017 | 4857/46 | 1.00 | 1.00 | 1 | 1 |
| q018 | 6502/54 | 1.00 | 1.00 | 1 | 1 |
| q019 | 6502/6 | 1.00 | 1.00 | 4 | 2 |
| q020 | 6698/10 | 0.00 | 0.00 | - | - |
| q026 | 4857/24 | 0.00 | 1.00 | - | 3 |
| q027 | 4857/63 | 1.00 | 1.00 | 5 | 3 |
| q028 | 6502/11,6502/8 | 0.00 | 0.00 | - | - |
| q029 | 4857/27 | 1.00 | 1.00 | 1 | 1 |
| q030 | 6698/4 | 1.00 | 1.00 | 1 | 2 |
| q036 | 4857/15 | 1.00 | 1.00 | 1 | 1 |
| q037 | 4857/18,4857/19 | 0.50 | 0.50 | 1 | 1 |
| q038 | 6502/5 | 0.00 | 0.00 | - | - |
| q039 | 4857/41 | 1.00 | 1.00 | 1 | 1 |
| q040 | 6698/11 | 1.00 | 1.00 | 1 | 1 |
| q046 | 4857/53 | 1.00 | 1.00 | 2 | 2 |
| q047 | 6502/7 | 1.00 | 1.00 | 1 | 1 |

Toplam (rapordaki değerler): Recall@5 önce 0.8125, sonra 0.8125; MRR@5 önce 0.6333, sonra 0.5986.

## 2. q005, q016, q030: ilk 5 parça
Her hücre bir parça; aynı parçada birden çok kanundan madde varsa ` ; ` ile ayrılır, aynı kanunda birden çok madde `+` ile yazılır. Yalnızca olgu: sıra ve parça listesi.

### q005 (beklenen 4857/53)
- Önce (`efdff2f`): 4857/53 | 4857/56 | 4857/55 | 4857/56 | 4857/27
- Sonra (`84464e8`): 4857/56 | 4857/53 | 4857/55 | 4857/56 | 4857/27
- Olgu: beklenen madde 1. sıradan 2. sıraya indi; öne geçen parça: 4857/56.

### q016 (beklenen 4857/22)
- Önce (`efdff2f`): 4857/22 | 4857/41 | 4857/100 | 4857/17 | 4857/112
- Sonra (`84464e8`): 4857/38 | 4857/22 | 4857/7 | 4857/102 | 4857/62
- Olgu: beklenen madde 1. sıradan 2. sıraya indi; öne geçen parça: 4857/38.

### q030 (beklenen 6698/4)
- Önce (`efdff2f`): 6698/4 | 6698/9 | 6698/10 | 6698/5 | 6698/11
- Sonra (`84464e8`): 6698/5 | 6698/4 | 6698/6 | 6698/9 | 6698/11
- Olgu: beklenen madde 1. sıradan 2. sıraya indi; öne geçen parça: 6698/5.

## 3. Cevaplanamaz 6: "sonra" kaydı
Etiket: sonra. Dev split, k=5, 15 Aralık 2026, yerel bge-m3 (`BAAI/bge-m3`, revizyon `5617a9f61b028005a4858fdac845db406aefb181`). Koşu, başlıklı gömme ingest'inden sonra `84464e8` HEAD'indeyken yapıldı; kaynak dosyada (`day10_unanswerable_sonra.json`, etiket `sonra`, k=5) commit ve `dirty` alanı yoktur. "Önce" kaydı: `docs/handoff/day-10.md` "Cevaplanamaz 6: önce kaydı". Bu getirilen maddelerdir, ret doğruluğu değil: retrieval'ın ret eşiği yoktur, ret mantığı Gün 11'dedir. "Önce" kaydında A için bazı hücreler kısaltılmıştır (`Geçici 1+2+3+4+5`); burada aynı içerik açık yazılmıştır.

A (`fixed`, `vector/chunks_fixed`):
- q013: 6502/77 | 6502/77 | 6502/77 | 6502/77 | 6502/77
- q014: 6502/36 | 6502/34 | 6502/26+27+28 | 6502/36+37 | 6502/44+45
- q021: 6502/77 | 6502/44+45 | 6502/43+44+45 | 6502/Geçici 3+87+88 | 6502/36+37
- q031: 4857/112 | 4857/Ek 3+Geçici 1+Geçici 2+Geçici 3+Geçici 4+Geçici 5 | 4857/112 | 4857/Geçici 4+Geçici 5+Geçici 6+Geçici 7+Geçici 8 | 4857/17+18
- q041: 4857/31+32 | 4857/30 | 4857/60+61+62+63 | 4857/20+21 | 4857/Ek 2+Ek 3+Geçici 1
- q048: 6502/44+45 | 6502/43+44+45 | 4857/7 | 6502/52+53 | 6502/34

B (`article`, `vector/chunks`):
- q013: 6502/77 | 6502/77 | 6502/77 | 6502/77 | 6502/77
- q014: 6502/36 | 6502/45 | 6502/26 | 6502/37 | 6502/68
- q021: 6502/45 | 6502/77 | 6502/44 | 6502/37 | 6502/34
- q031: 4857/112 | 4857/112 | 4857/Geçici 4 | 6502/77 | 4857/112
- q041: 4857/61 | 4857/31 | 4857/30 | 4857/21 | 4857/34
- q048: 6502/45 | 6502/43 | 6502/44 | 6502/45 | 6502/18

C (`hybrid`, `hybrid/chunks(rrf_k=60,depth=20)`):
- q013: 6698/18 | 6502/77 | 6502/77 | 6502/77 | 6502/77
- q014: 6502/77 | 4857/41 | 6502/36 | 6502/45 | 4857/64
- q021: 6502/45 | 4857/37 | 6502/12 | 6502/77 | 4857/53
- q031: 4857/112 | 4857/112 | 4857/Geçici 6 | 4857/Ek 3 | 4857/Geçici 11
- q041: 4857/31 | 4857/34 | 4857/53 | 4857/30 | 4857/27
- q048: 6502/43 | 6502/47 | 6502/18 | 6502/50 | 6502/52

İlk 5 listesi "önce" kaydından farklı olan soru sayısı, ADR-0006'da raporlandığı gibi: A 0/6, B 6/6, C 4/6.

## 4. Betikler ve SHA-256
Hepsi salt okunur; yalnızca rapor JSON'larını ve `eval/gold_set.jsonl`'ı okur (`day10_unanswerable.py` ayrıca `exegesis` veritabanına salt okunur bağlanır). Kopyalar `C:\dev\inceleme\` altındadır (repo dışı).

| dosya | SHA-256 | kopya |
| --- | --- | --- |
| `day10_delta.py` | `A80DA5114903006A697E21113A95988B6ACE616C88B4F9EA7CCCB24DAC5E07D0` | var |
| `day10_review_q.py` | `3C0E99816184A4B3C5B8A8D575D3431EF565A7F61E9D2445DB29E2E07A055119` | var |
| `day10_unanswerable.py` | `1CDBC7F4DF200008E816C107ABEFA94E47962E331F59A3557A07A3D608D1C695` | var |
| `day10_unanswerable_once.json` | `07B2E5093656A82C5C98211C307F7A0E9C45AE682ED4CF12A204D9627354F447` | var |
| `day10_unanswerable_sonra.json` | `7BEF44FD1B45E90DFF5465A34C6040A2698695B5EF933BCB16EA509569062847` | var |
| `day10_unans_format.py (bölüm 3'ün biçimi)` | `60114DFD8423903258B886D873F837BB060971CB3975282DE18ACBC17090FD60` | var |
| `day10_build_eval_doc.py (bu belgenin üreticisi)` | `FCC4F76407BFF7D5242FF37A6335CF0EB0D9414723C993BFF7CA324096230FFE` | var |
