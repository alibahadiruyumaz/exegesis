# Gün 10: altın set 50 soruya tamamlandı, iyileştirme turu bitti (kabul 13 ve anlat testi geçti)

Durum: kapandı (15 Aralık 2026). Bu not soru hazırlığı, dondurma, ölçüm ve iyileştirme turunu kapsar.

## Yapılan
- q046–q050 (`batch: day-10`) `eval/gold_set.jsonl`'a eklendi; mevcut 45 satıra dokunulmadı. Hepsi `verification.status: "verified"`, `verified_by: "Ali"`, `verified_on: "2026-12-15"`; Ali ham madde metinlerini doğruladı.
- Dağılım: dev 30 (24 + 6), test 20 (16 + 4). Cevaplanamaz 10.
- Yeni sorular: q046 dev (4857 m.53/1 ve 53/4), q047 dev (6502 m.7/1), q048 dev cevaplanamaz (kira depozitosu), q049 test (6698 m.14/1), q050 test (4857 m.35/1).
- Aday elemesi: ilk q047 (6502 m.10), q049 (6698 m.10) ve q050 (4857 m.46) adayları mevcut test/dev sorularıyla aynı maddeyi ya da aynı niyeti paylaştığı için bırakıldı; yerlerine altın sette hiç kullanılmamış maddeler seçildi.
- `gold_set.jsonl` SHA-256: `2c9225594ea2a3171b089c14cb5970706f879436862a3e763abf98c3c219f0e3`.
- Altın set donduruldu: kapsam `eval/gold_set.jsonl`, SHA-256 `2c9225594ea2a3171b089c14cb5970706f879436862a3e763abf98c3c219f0e3`, soru commit'i `6d675e6`. Kurallar ve istisna: `docs/eval/gold-set.md` "Dondurma" bölümü.
- A/B/C, 50 soruluk setin dev kısmında (24 ölçülen, 6 cevaplanamaz) yeniden ölçüldü (`efdff2f`, raporlar `f844e42`): A Recall@5 0.8125, MRR@5 0.6181; B 0.8125, 0.6333; C 0.6458, 0.4646.
- İyileştirme turu: başlığın gömme girdisine eklenmesi denendi (`84464e8`), ön kayıtlı geri alma kuralı tetiklendiği için reddedildi ve geri alındı (`ecc5307`); geri alma sonrası B raporu 24 soruda birebir aynı (`5cabf48`). Başka aday denenmedi. Ayrıntı: ADR-0006.
- Ürünün varsayılan retriever'ı B (`article`), ADR-0002 "Varsayılan retriever seçimi" eki (geçici; test Gün 16'ya kadar ölçülmedi).
- Kabul 56 geçti (`docs/audit/week-02.md`); kabul 11 Geçti (CI #55: semgrep ve pip-audit success); yerel semgrep (K7) Windows'ta dört koşuda çıkış 2 verdi, açık iş; pip-audit temiz.
- İlk reviewer turu (aynı oturumdan başlatıldı, `ebdccad..d06bdbe`): 9 bulgu; düzeltmeler `958ba54`, `cdf3ba5`, `bc315c2`, `87ec17a`, `6c06f93`, `a9bb873`; bulgu 6 ve 7 STATUS "Bilinen sorunlar"da; bulgu 8 ve 9 için kararlar kayıtlı; kabul 13 için sayılmaz (aynı oturum turu); taze oturum turu sonradan yapıldı, bkz. "Kabul 13: Gün 10 turu".

## Yapılmayanlar
- İyileştirme turunda başlık dışında aday denenmedi (1500 karakter eşiği elendi; ADR-0006 "Kapanış").
- Gün 11'e taşınanlar, kapanmış sayılmaz:
  - K7: yerel semgrep Windows'ta çıkış 2 verdi (CI'da geçiyor); neden belirlenmedi.
  - `p/python` kural kümesi sabitleme kararı (Ali).
  - pip-audit `embedding` grubu kapsamı (Gün 13 paket kaydı işiyle birlikte; Ali onaylar).
  - Gün 11 ilk iş grubu (4 madde; ayrıntı `STATUS.md` "Bilinen sorunlar"da): altın set SHA-256 kilidi testi; `test_retrieval_eval.py:80-81`; `chunker.py:11`; `cli.py:229`.
  - Eval ve `ingest --embed-articles` tepe belleği ölçülmedi.
- Test sorusu ölçülmedi (Gün 16'ya kadar).

## Sıradaki
- (b) A/B/C dev yeniden ölçümü ve (c) iyileştirme turu: yapıldı ("Yapılan" bölümü).
- (d) Kabul 56: geçti. Kabul 13: geçti ("Kabul 13: Gün 10 turu" bölümü).
- (e) Anlat testi "Dev sete aşırı uyum nedir": geçti (15 Aralık, Ali kendi cümleleriyle, birden fazla düzeltme turu ve ipucuyla); cevap metni repoya yazılmadı.
- Karar (Ali, 15 Aralık): gold_set.jsonl SHA-256 kilidi birim testi Gün 11'in ilk işi (aşağıdaki maddeye bak).
- Gün 11 ilk iş: `eval/gold_set.jsonl` SHA-256 kilidi birim testi (hash `2c92…f0e3`). Sıra: önce `spec.md:69`'a tek satır (altın set hash'i testle kilitlidir), sonra test; `AGENTS.md:16` spec kapsamı dışında iş eklemeyi yasaklar. Satır sonu kontrolü (15 Aralık): `.gitattributes` yok; `git ls-files --eol eval/gold_set.jsonl` → `i/lf w/lf attr/`; `core.autocrlf=true`. Yeni bir checkout dosyayı CRLF yapabilir ve hash'i değiştirir; testin bunu nasıl ele alacağı Gün 11'de seçilir.
- `tests/unit/test_retrieval_eval.py:80-81`: iki ayrı soru da `id="q001"` taşıyor (yardımcı `item()` `:48` kimliği sabitliyor); test `QuestionResult.id` eşlemesini ayırt etmiyor. Mutasyonla doğrulanmadı.
- `src/exegesis/cli.py:229`: `hybrid` için `text_search` yoksa `ValueError` atılır; bu tür `_eval_command`'ın yakaladığı hata türlerinde yok, traceback çıkar. Yalnızca enjeksiyonla ulaşılır, gerçek CLI yolunda `PostgresTextSearch` her zaman verilir.
- `spec.md` FR-3 metni (`rrf_k`=60, derinlik 20, OR, "Aramalardan biri hata verirse tek listeye düşülmez") `4d83c86` ile (14 Aralık, `feat: add the hybrid eval config`) eklendi. Ali'nin bu metin değişikliğine onayı repoda kayıtlı bulunamadı: belirsiz. → Ali geriye dönük onayladı (15 Aralık), bkz. "Kararlar (Ali, 15 Aralık)". `docs/handoff/day-09.md:17,20` yalnızca `spec.md` FR-3 ve FR-8'in o adımın içeriği olduğunu yazar.
- Tarihsel, tamamlandı (15 Aralık kapanışı); güncel durum yukarıdaki bölümlerde. Devam (15 Aralık, /clear sonrası): (1) Hafta 2 denetimi: week-01.md'deki 16 kritik madde komutları tek tek, sonra docs/audit/week-02.md; (2) STATUS.md ve day-10.md kapanış güncellemesi (Gün 10 durumu, "Yapılmayanlar", kabul 13 "bekliyor"); (3) kabul 13: yeni oturumda reviewer, HEAD'e karşı ebdccad.. aralığı, Gün 5 emsali (docs/handoff/day-05.md:45), ardından kabul 13'ü "geçti" yap; (4) anlat testi Ali'de ("Dev sete aşırı uyum nedir").
- Tarihsel, tamamlandı (15 Aralık kapanışı); güncel durum yukarıdaki bölümlerde. Açılış: yeni oturum "STATUS.md ve docs/handoff/day-10.md'yi oku" ile başlar.

## Cevaplanamaz 6: önce kaydı
Etiket: önce. Commit `efdff2f`, `dirty: false`, `gold_set_sha256` `2c92…f0e3`, dev split, k=5, 15 Aralık 2026, yerel bge-m3 (`BAAI/bge-m3`, revizyon `5617a9f61b028005a4858fdac845db406aefb181`). Her hücre bir parça; aynı parçada birden çok madde varsa `+` ile yazılmıştır. Bu getirilen maddelerdir, ret doğruluğu değil: retrieval'ın ret eşiği yoktur, ret mantığı Gün 11'dedir. "Sonra" kaydı alındı; bkz. docs/eval/day-10-baslik-denemesi.md.

A (`fixed`, `vector/chunks_fixed`):
- q013: 6502/77 | 6502/77 | 6502/77 | 6502/77 | 6502/77
- q014: 6502/36 | 6502/34 | 6502/26+27+28 | 6502/36+37 | 6502/44+45
- q021: 6502/77 | 6502/44+45 | 6502/43+44+45 | 6502/Geçici 3+87+88 | 6502/36+37
- q031: 4857/112 | 4857/Ek 3+Geçici 1+2+3+4+5 | 4857/112 | 4857/Geçici 4+5+6+7+8 | 4857/17+18
- q041: 4857/31+32 | 4857/30 | 4857/60+61+62+63 | 4857/20+21 | 4857/Ek 2+Ek 3+Geçici 1
- q048: 6502/44+45 | 6502/43+44+45 | 4857/7 | 6502/52+53 | 6502/34

B (`article`, `vector/chunks`):
- q013: 6502/77 | 4857/102 | 6502/77 | 6502/77 | 6502/77
- q014: 4857/17 | 6502/45 | 6502/36 | 6502/26 | 4857/41
- q021: 6502/45 | 6502/77 | 6502/44 | 4857/37 | 6502/37
- q031: 4857/112 | 4857/112 | 4857/Geçici 4 | 4857/Ek 3 | 6502/77
- q041: 4857/61 | 4857/21 | 4857/31 | 4857/31 | 4857/30
- q048: 6502/45 | 6502/43 | 6502/52 | 6502/12 | 6502/18

C (`hybrid`, `hybrid/chunks(rrf_k=60,depth=20)`):
- q013: 6698/18 | 6502/77 | 6502/77 | 6502/77 | 6502/77
- q014: 4857/41 | 4857/17 | 6502/77 | 6502/45 | 4857/64
- q021: 6502/45 | 4857/37 | 6502/12 | 6502/77 | 4857/53
- q031: 4857/112 | 4857/112 | 4857/Ek 3 | 4857/Geçici 6 | 4857/31
- q041: 4857/31 | 4857/53 | 4857/34 | 4857/31 | 4857/27
- q048: 6502/43 | 6502/50 | 6502/18 | 6502/52 | 6502/47

## Betikler ve kanıtlar (repo dışı kopyalar)
`C:\dev\inceleme\` altına kopyalandı (15 Aralık 2026; her dosyada kaynak scratchpad ile SHA-256 aynı):

| dosya | SHA-256 |
| --- | --- |
| `day10_diagnose.py` | `27FD0D8FE590FADA2C17B42ACE6689AD8BA94C562AF73E23AECAEC18C3CFCF2D` |
| `day10_common22.py` | `2204613729902CA02D5A1853722A801E621A52D61C7FD5582327221D4267902B` |
| `day10_unanswerable.py` | `1CDBC7F4DF200008E816C107ABEFA94E47962E331F59A3557A07A3D608D1C695` |
| `day10_delta.py` | `A80DA5114903006A697E21113A95988B6ACE616C88B4F9EA7CCCB24DAC5E07D0` |
| `day10_review_q.py` | `3C0E99816184A4B3C5B8A8D575D3431EF565A7F61E9D2445DB29E2E07A055119` |
| `day10_unanswerable_once.json` | `07B2E5093656A82C5C98211C307F7A0E9C45AE682ED4CF12A204D9627354F447` |
| `day10_unanswerable_sonra.json` | `7BEF44FD1B45E90DFF5465A34C6040A2698695B5EF933BCB16EA509569062847` |
| `day10_same_report.py` | `E7EC0634598740BB055EB13C855185EB8DD52E948CB5DEE4C6C826AD7496A9A2` |
| `day10_hash_snapshot.py` | `6CF7652D9ECB90CD7A12FD84C52346CE89EB4E7DCB9BAD48F9227B3256C435B1` |
| `day10_hash_compare2.py` | `32BD9333083007D36F7CABF3A75361E69F57924B5F7FBEF890EF5B4A13449C7C` |
| `day10_hashes_before.json` | `FA064EEF5BC665733A9D5BA9B1493595A100AF3F98AD6334F992570AE613D419` |
| `day10_unans_format.py` | `60114DFD8423903258B886D873F837BB060971CB3975282DE18ACBC17090FD60` |
| `day10_build_eval_doc.py` | `FCC4F76407BFF7D5242FF37A6335CF0EB0D9414723C993BFF7CA324096230FFE` |

Kopyalanmadı (yalnızca scratchpad): `day10_hash_compare.py` (`40CF6BC2CC82237F0EA70828596B4527980066DB7796EB18C4855FC5ABC2D71C`) ve `day10_hash_select.py` (`29637CF47AC117EC0B69A668A8C27023A75E107D5A8E0BA761D8FE78A4D0762A`; aşağıdaki 15 Aralık SELECT'i), ayrıca çalışma sırasında kullanılan diğer geçici betikler (`day10_probe*.py`, `day10_edit*.py` vb.). Başlık denemesinin ölçüm kaydı: `docs/eval/day-10-baslik-denemesi.md`.

## ADR-0006 "Geri alma doğrulaması" kanıtı
1. `laws.chunk_set_hash` (üç kanun). "Önce" = başlık denemesinden önce alınan yedek (`day10_hashes_before.json`, `day10_hash_snapshot.py` ile). Başlıklı ingest sonrası `day10_hash_compare.py`: `degisen kanun: 3 / 3`; o durumun değerleri kaydedilmedi. Geri alma (`ecc5307`) ve yeniden ingest sonrası `day10_hash_compare2.py`: `eski degere donen kanun: 3 / 3`; o koşunun çıktı metni dosyaya kaydedilmemişti. Aynı değerler 15 Aralık'ta `day10_hash_select.py` ile salt okunur `SELECT kanun_no, chunk_set_hash FROM laws ORDER BY kanun_no` ile yeniden okundu: 3 / 3 yedekle aynı.

| kanun | önce (yedek dosya) | geri alma sonrası (SELECT, 15 Aralık) |
| --- | --- | --- |
| 4857 | `92bda7891f2538b94e180d089bdf1a26245fc345c9da6b1fa77ef1c44a5ce79b` | `92bda7891f2538b94e180d089bdf1a26245fc345c9da6b1fa77ef1c44a5ce79b` |
| 6502 | `7e69e974916f973c1d29afd5543b239dc4ecc576c2bd8066928f44f59be0ad61` | `7e69e974916f973c1d29afd5543b239dc4ecc576c2bd8066928f44f59be0ad61` |
| 6698 | `ecf32819c1ce605f13ffc863cfc142e367e9ec5ccc5430c9a69ca032a7895156` | `ecf32819c1ce605f13ffc863cfc142e367e9ec5ccc5430c9a69ca032a7895156` |

2. `ecc5307` article raporu ile `efdff2f` article raporunun karşılaştırması (`day10_same_report.py`, 15 Aralık'ta yeniden koşuldu, yalnız iki JSON'u okur): `config`, `split`, `k`, `retriever`, `embedding_model`, `embedding_revision`, `gold_set_sha256`, `measured_count`, `unanswerable_count`, `draft_count`, `recall_at_5`, `mrr_at_5` alanlarının hepsi AYNI; 24 soruda `retrieved` listesi farklı olan: 0; soru kaydı (recall, rr, retrieved) farklı olan: 0. Raporlar: `eval/reports/article-dev-20261215T083120Z-efdff2f.json` ve `eval/reports/article-dev-20261215T091640Z-ecc5307.json`.

## Kabul 56: ortak 22 soru karşılaştırması
`day10_common22.py` (SHA-256 `2204613729902CA02D5A1853722A801E621A52D61C7FD5582327221D4267902B`, repo dışı `C:\dev\inceleme\`) 15 Aralık 2026'da `python -I` ile repo kökünde koşuldu, çıkış 0. Betik yalnızca `eval/gold_set.jsonl` ve `eval/reports/{fixed,article,hybrid}-dev-*-efdff2f.json` dosyalarını okur; dosya yazmaz, veritabanına ve modele bağlanmaz. Ortak sorular: split `dev`, cevaplanabilir, `verified`, `batch` ≠ `day-10` (22 soru). Raporlar: `gold_set_sha256` `2c92…f0e3`, `dirty: false`.

| config | Recall@5 (22) | Gün 9 | MRR@5 (22) | Gün 9 | eşleşti |
| --- | --- | --- | --- | --- | --- |
| A (`fixed`) | 0.7955 | 0.7955 | 0.6288 | 0.6288 | True |
| B (`article`) | 0.7955 | 0.7955 | 0.6227 | 0.6227 | True |
| C (`hybrid`) | 0.6136 | 0.6136 | 0.4386 | 0.4386 | True |

Yeni sorular, recall/rr: A q046 1.00/0.50, q047 1.00/0.50; B q046 1.00/0.50, q047 1.00/1.00; C q046 1.00/0.50, q047 1.00/1.00.

Sınır: "Gün 9" sütunu betiğe elle yazılmış değerlerdir (`STATUS.md` "Son eval sayıları"); betik Gün 9 rapor dosyalarını (`*-0dd6a76.json`) okumaz. Karşılaştırma dört ondalığa yuvarlanmış değerlerle yapılır.

## Kararlar (Ali, 15 Aralık)
- Q1, ADR-0006:161 başlık listesi ön koşulu: Ali, başlık listesini ingest'ten önce kontrol ettiğini onayladı. Kayıt geriye dönüktür; ingest anında yazılmış belge yok.
- Q2, `spec.md` FR-3 ve FR-8 metin değişikliği (`4d83c86`): Ali geriye dönük onayladı.
- Q3, Karpathy kuralları gözlemi (Gün 5–9): Ali çakışma görmedi; madde kapandı, kurallar kalıyor.

## Kabul 13: Gün 10 turu
Taze oturumda (`d7e250da-b361-4e74-b607-96c4b5eb933c`) salt okunur `reviewer` alt ajanı, `ebdccad..17f304c`. Kritik/yüksek 0; orta 4; düşük 4. Sınırlama: reviewer repodaki handoff notlarını okudu, diff'in 3119–3120. satırları okunmadı, komut çalıştırmadı. Doğrulanamayanlar (`make check`, mutasyonlar, `uv.lock`) belgelerin beyanı olarak kaldı. CI #55 (`17f304c`) success: işler `security`, `integration`, `check` success.

### Bulgu eşleşmesi
Tur 1 (`ebdccad..d06bdbe`, ilk reviewer turu, aynı oturumdan; 9 bulgu; kaynak: turun çıktısı, Ali mentora yapıştırdı):

| bulgu | karar |
|---|---|
| 1 (yüksek) STATUS.md ve day-10.md HEAD ile çelişiyor | Kapanış güncellemeleri (`87ec17a` ve bu kapanış) |
| 2 (orta) ADR-0006 ön kayıtlı ölçüt eksik parçaları (24 soruluk delta, q005/q016/q030, cevaplanamaz 6 "sonra") | `958ba54` (`docs/eval/day-10-baslik-denemesi.md`) |
| 3 (orta) Kategori teşhisi yeniden üretilemiyor | Betikler `C:\dev\inceleme\` altına, SHA-256 bu belgede (`87ec17a`) |
| 4 (orta) Kanıtlar repo dışı veya kayıtsız (chunk_set_hash, mutasyon, CI) | `chunk_set_hash` kaydı bu belgede (`87ec17a`); mutasyon çıktıları kayıtlı sınır; CI #55 bu kapanışta |
| 5 (düşük) ADR-0006:194 yanlış satır göndermesi | `cdf3ba5` |
| 6 (düşük) `test_retrieval_eval.py` kimlik testi | Gün 11 grubu |
| 7 (düşük) `cli.py:229` `ValueError` | Gün 11 grubu |
| 8 (düşük) `revert:` türü AGENTS.md dışı ve spec FR-3 onayı | `bc315c2` ve Q2 (geriye dönük onay) |
| 9 (düşük) Hash kilidi testi yok | Gün 11 ilk iş |

Tur 2 (`ebdccad..17f304c`, taze oturum; 8 bulgu):

| bulgu | karar |
|---|---|
| 1 (orta) `docs/audit/week-02.md` satır atıfları | Düzeltildi: `489ed25` |
| 2 (orta) ADR-0006:161 başlık listesi ön koşulu | Ali geriye dönük onayladı (Q1); ingest anında belge yok |
| 3 (orta) `spec.md` FR-3/FR-8 | Ali geriye dönük onayladı (Q2); izlenebilirlik hücreleri `b541d46` |
| 4 (orta) `test_retrieval_eval.py:80-81` kimlik | Gün 11 grubu |
| 5 (düşük) `chunker.py:11` eski yorum | Gün 11 grubu |
| 6 (düşük) ortak-22 elle yazılmış Gün 9 değerleri | Kayıtlı sınır ("Kabul 56" bölümü "Sınır") |
| 7 (düşük) "sonra" kaydında commit alanı yok | Kayıtlı sınır (`docs/eval/day-10-baslik-denemesi.md`) |
| 8 (düşük) `cli.py:229` `ValueError` | Gün 11 grubu; bundan önce kayıtlı sınır (`STATUS.md` "Bilinen sorunlar") |
