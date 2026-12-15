# Gün 10: altın set 50 soruya tamamlandı (iyileştirme turu bekliyor)

Durum: açık (15 Aralık 2026). Bu not soru hazırlığı ve dondurmayı kapsar.

## Yapılan
- q046–q050 (`batch: day-10`) `eval/gold_set.jsonl`'a eklendi; mevcut 45 satıra dokunulmadı. Hepsi `verification.status: "verified"`, `verified_by: "Ali"`, `verified_on: "2026-12-15"`; Ali ham madde metinlerini doğruladı.
- Dağılım: dev 30 (24 + 6), test 20 (16 + 4). Cevaplanamaz 10.
- Yeni sorular: q046 dev (4857 m.53/1 ve 53/4), q047 dev (6502 m.7/1), q048 dev cevaplanamaz (kira depozitosu), q049 test (6698 m.14/1), q050 test (4857 m.35/1).
- Aday elemesi: ilk q047 (6502 m.10), q049 (6698 m.10) ve q050 (4857 m.46) adayları mevcut test/dev sorularıyla aynı maddeyi ya da aynı niyeti paylaştığı için bırakıldı; yerlerine altın sette hiç kullanılmamış maddeler seçildi.
- `gold_set.jsonl` SHA-256: `2c9225594ea2a3171b089c14cb5970706f879436862a3e763abf98c3c219f0e3`.
- Altın set donduruldu: kapsam `eval/gold_set.jsonl`, SHA-256 `2c9225594ea2a3171b089c14cb5970706f879436862a3e763abf98c3c219f0e3`, soru commit'i `6d675e6`. Kurallar ve istisna: `docs/eval/gold-set.md` "Dondurma" bölümü.

## Yapılmayanlar
- İyileştirme turu, A/B/C yeniden ölçümü, ürünün varsayılan retriever'ı: yapılmadı.
- Kabul 13 ve 56: bu turda ele alınmadı; kapanmış sayılmaz.
- Test sorusu ölçülmedi (Gün 16'ya kadar).

## Sıradaki
- (b) A/B/C'nin 50 soruluk altın setin dev kısmında (30 soru) yeniden ölçümü.
- (c) Yalnızca dev sette iyileştirme turu (`status-ek.md` ve ADR-0006 adayları).
- (d) Kabul 13 ve 56.
- (e) Anlat testi "Dev sete aşırı uyum nedir": Ali kendi cümleleriyle yapacak, hazır cevap yok.
- Öneri (karar bekliyor): gold_set.jsonl SHA-256'sını birim testiyle kilitlemek; AGENTS.md:16 gereği uygulanmadı.

## Cevaplanamaz 6: önce kaydı
Etiket: önce. Commit `efdff2f`, `dirty: false`, `gold_set_sha256` `2c92…f0e3`, dev split, k=5, 15 Aralık 2026, yerel bge-m3 (`BAAI/bge-m3`, revizyon `5617a9f61b028005a4858fdac845db406aefb181`). Her hücre bir parça; aynı parçada birden çok madde varsa `+` ile yazılmıştır. Bu getirilen maddelerdir, ret doğruluğu değil: retrieval'ın ret eşiği yoktur, ret mantığı Gün 11'dedir. Başlık değişikliğinden sonra aynı betikle "sonra" kaydı alınıp karşılaştırılacaktır (ADR-0006 "Gün 10 iyileştirme turu" eki).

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
