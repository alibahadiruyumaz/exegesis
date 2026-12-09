# Gün 6 devir notu (8 Aralık 2026)

Durum: hedefler karşılandı: 15 soru `verified` (9 dev, 6 test). Ölçüm yapılmadı. Kapanış `docs: close day 6` ile yapıldı. CI: run #17 (`c195e7d`) success; Gün 6 tamamlandı ("Gün 6 kapanış CI'ı" bölümü).

## ROADMAP Gün 6 hedefleri
| Hedef | Durum |
| --- | --- |
| Altın set şeması | Tamam: `docs/eval/gold-set.md`, yükleyici `evaluation/gold_set.py` |
| 15 doğrulanmış soru | Tamam: `eval/gold_set.jsonl`'de 15 soru `verified` (`3d6b983`) |
| Retrieval-only eval | İskelet tamam (port, metrikler, koşucu); gerçek retriever yok, ölçüm yapılmadı |
| İzlenebilirlik tablosu başlangıcı | Tamam: `spec.md` §12 (FR-1, FR-2, FR-8, FR-10 dolu) |
| Kabul 19, 56 | İkisi de Kısmi (aşağıda) |
| Anlat testi | Geçti (aşağıda) |
| day-04 bulgu 2'nin kalanı | Kapandı: karar dalı birim testleri (`1b6a936`) |

## Gün 7 açılışı
- Ölçümden önce 6 yeni dev sorusu yazılıp doğrulanır (ilk ölçüm 15 dev); ayrıca 4 yeni test sorusu yazılıp doğrulanacak (ROADMAP: Gün 7 sonunda 25 soru).
- Test seti Gün 16'ya kadar ölçümde kullanılmaz.

## Altın set
- Dosyalar: `docs/eval/gold-set.md` (şema ve metrik tanımları), `eval/gold_set.jsonl` (15 soru: 9 dev = 7 cevaplanabilir + 2 cevaplanamaz; 6 test = 5 + 1).
- q001–q004'ün soru cümlelerini Ali yazdı (denetim sohbetinde geri bildirimle).
- Doğrulama (8 Aralık): Ali'nin beyanı; 15 sorunun tamamını resmî metne karşı kendisi kontrol etti (`3d6b983`). q007'nin notu: "model sadeleştirmesiyle okundu, karar Ali'nin".
- Kaynak: mevzuat.gov.tr'ye erişilemedi, mevzuat.tbmm.gov.tr kullanıldı. Güncellik sınaması: 4857 md. 41'de 6552, 6698 md. 6'da 7499, 6502 md. 48'de 7392 sayılı kanunların değişiklikleri görüldü.
- Ali soruları önce ChatGPT'ye kontrol ettirdi; **bu doğrulama sayılmaz.** Öneriler `data/raw` metniyle karşılaştırılıp `draft` olarak uygulandı (`0a64604`: q001, q002, q004, q007, q009). Bu karşılaştırmayı Claude yaptı; o da doğrulama sayılmaz.
- `fikra_no` kararı: resmî fıkra sayımı (`1baa2ac`).
- Yerel denetim (`3d6b983` içeriği, scratchpad betiği, repoda değil): `expected entries=22 missing=0`, `draft=0 verified=15`. Denetim numaranın var olduğunu görür, doğru metni gösterdiğini görmez: q002 f5 ve q007 f2 ayrıştırıcıda başka cümleye denk geliyor.

## Commit'ler
| Hash | Mesaj |
| --- | --- |
| `3f55721` | `docs: record day 5 CI and split status detail` |
| `1b6a936` | `test: cover ingest decision branches with an in-memory store` |
| `f314083` | `docs: decide on 6502 article 77 amount table` |
| `49d4df9` | `docs: define gold set schema` |
| `177fb9e` | `feat: add gold set loader` |
| `5646e3d` | `docs: forbid duplicate keys in gold set lines` |
| `e24e05c` | `feat: add first 15 gold set questions` |
| `2ca441a` | `feat: add retriever port` |
| `4930be1` | `feat: add recall@k and reciprocal rank metrics` |
| `9b2bf93` | `feat: add retrieval-only eval runner` |
| `0a64604` | `docs: revise draft gold set answers` |
| `1baa2ac` | `docs: state paragraph numbering in gold set` |
| `1be0ff4` | `docs: trace FR-8 to retrieval eval skeleton` |
| `3d6b983` | `docs: verify gold set questions` |
| (bu dosyanın commit'i) | `docs: close day 6` |

Son `make check` (HEAD `3d6b983`, DB değişkenleri yokken): exit 0; 172 passed, 14 deselected; kapsama %94,39; "Contracts: 2 kept, 0 broken."; "59 files already formatted". Son kayıtlı `make test-integration` Gün 5'tendir (`f8a0575`); Gün 6 için yerel kayıtlı koşu yok (CI `integration` işi: "Gün 6 kapanış CI'ı" bölümü).

## Kabul maddeleri
| No | Durum | Kanıt |
| --- | --- | --- |
| 19 | Kısmi | `spec.md` §12 tablosu var; FR-1, FR-2, FR-8, FR-10 dolu (`1be0ff4`). FR-3–FR-7 ve FR-9 boş |
| 56 | Kısmi | Recall@k ve reciprocal rank (`evaluation/metrics.py`, `4930be1`), koşucu (`evaluation/retrieval_eval.py`, `9b2bf93`), testleri `tests/unit/test_retrieval_metrics.py` ve `test_retrieval_eval.py`. Gerçek skor çıktısı yok: gerçek retriever yok, ölçüm yapılmadı |

Kabul 4'ün yeniden değerlendirmesi: `docs/audit/week-01.md` (Kısmi → Geçti; kanıt CI #17, "Gün 6 kapanış CI'ı" bölümü).

## Karar dalı testlerinin mutasyon kanıtı (`1b6a936`, klonda)
M0 (mutasyonsuz): 6 passed. M1–M5'in her birinde beklenen test düştü; `unexpected results: 0`, exit 0.

| Mutasyon | Düşen beklenen test |
| --- | --- |
| M1: hiç yazılmamış kanun yazılmıyor | `test_writes_chunks_when_law_was_never_stored` |
| M2: yalnızca metin hash'i karşılaştırılıyor | `test_rewrites_chunks_when_chunk_set_hash_differs` |
| M3: yalnızca parça kümesi hash'i karşılaştırılıyor | `test_rewrites_chunks_when_text_hash_differs` |
| M4: metaveri değişikliği `skipped` | `test_updates_metadata_when_hashes_match_but_name_changed` |
| M5: değişmeyen kanun `metadata_updated` | `test_skips_when_hashes_and_metadata_match` |

- M1 bir assert ile değil, sahte deponun `update_law_metadata`'sındaki `KeyError: 4857` ile düştü (5 test). Gerçek PostgreSQL adaptörü olmayan kanunda hata vermez, `False` döner (`rowcount == 1`), yani sonuç `skipped` olurdu.
- Sınır: sahte deponun metaveri mantığı PostgreSQL'in kopyasıdır; otorite entegrasyon testleridir.

## 6502 md. 77 (`f314083`)
Seçenek A: tutar tablosu dışarıda. `docs/adr/0001-madde-bazli-parcalama.md` güncellendi, `README.md`'ye bilinen sınır yazıldı. Tutar sorusu dev sette cevaplanamaz (q013).

## Gün 6 kapanış CI'ı
| Run | Commit | Sonuç | Süre |
| --- | --- | --- | --- |
| #17 (`48048338661`) | `c195e7d` (`docs: close day 6`) | success | toplam 36s; `check` 17s, `security` 19s, `integration` 33s |

- İşler: `check`, `security`, `integration` üçü de success.
- `check` günlüğü: "172 passed, 14 deselected"; "Required test coverage of 70% reached. Total coverage: 94.39%"; "Contracts: 2 kept, 0 broken."; "59 files already formatted"; `tests/unit/test_ingest_service.py ......` (6 test, karar dalları, `1b6a936`).
- `integration` günlüğü: "14 passed, 172 deselected".
- `security` işinin günlüğü okunmadı; yalnızca sonucu (success) kaydedildi.

Kaynak: `gh run list --limit 4`, `gh run view 48048338661 --json …` ve `gh run view 48048338661 --log` (9 Aralık; run 8 Aralık 11:17 UTC). Aynı anda yerel `origin/main` = `c195e7d`, push edilmemiş commit 0, çalışma ağacı temiz. Gün 6 tamamlandı.

## Gün 5 kapanış CI'ı
| Run | Commit | Sonuç | Süre |
| --- | --- | --- | --- |
| `47821958947` | `06a54e5` (`docs: close day 5`) | success | toplam 30s, iş başına süre alınmadı |

Kaynak: `gh run list --limit 3` (8 Aralık). Aynı anda `origin/main` = `06a54e5`, push edilmemiş commit 0. Gün 5 tamamlandı.

## Anlat testi
- Gün açılışı, 8 Aralık, Ali'nin denetim sohbetinde: haftanın mimarisi ve `stored_hashes` ek sorusu içerik olarak geçti, ancak notlara bakılarak cevaplandı.
- Anlat testleri (8 Aralık, notsuz, ipucusuz): haftanın mimarisi geçti, stored_hashes sorusu geçti, altın set sorusu geçti (eksik: 50 = 30/20 hedefi ve test setinin Gün 16'ya kadar kullanılmaması söylenmedi).

## Kapanan açık iş: reviewer'daki `advisor` aracı
- Sonuç: sunuldu, çağrılmadı; işlevi doğrulanmadı.
- Kanıt: `day-05.md` "Reviewer araç kısıtının kırmızı yolu" (araç listesinde `advisor`, `type: advisor_20260301`, `defer_loading: true`, tool_use 0) ve "Bağımsız inceleme" araç sayımı (47 çağrı: Read 39, Grep 8; `advisor` sunuldu, çağrılmadı).
- Bundan sonraki incelemelerde araç sayımı için ayrı bir açık iş tutulmuyor.

## STATUS.md kısaltması
- Kararlar, ertelenen açık işler, bilinen sınırlar ve Gün 5 doğrulama kayıtları `docs/status-ek.md`'ye satırlar aynen taşındı.

## Scratchpad temizliği (Gün 5 kalanı)
- Kök: `886306838451\scratchpad\`. Silme öncesi liste: `close-check.txt`, `close-day5/STATUS.md`, `close-day5/day-05.md`, `day5-closing-notes.md`, `usage.py` (5 dosya, 1 klasör).
- `day-05.md` kalanları yalnızca `day5-closing-notes.md` ve `close-day5/` diye yazıyor; `close-check.txt` (Gün 5 kapanışındaki `make check` çıktısı) ve `usage.py` (oturum token kullanımı betiği) orada geçmiyor.
- Silme (8 Aralık, Ali onaylı, tek seferlik): `( set -euo pipefail … )` alt kabuğu; guard'lar: kök soneki, klasör var, `.git` yok, tam 5 dosya ve 1 klasör, her dosya adıyla var; joker ve `rm -r` yok, klasör `rmdir` ile. Sonuç: `remaining=0`, `subshell exit=0`.
