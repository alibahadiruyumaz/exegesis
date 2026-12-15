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
