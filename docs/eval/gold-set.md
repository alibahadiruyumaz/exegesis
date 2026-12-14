# Altın set: şema ve metrik tanımları

Altın set, doğru cevabı resmî metne karşı elle işaretlenmiş soru listesidir; eval sayıları buna göre hesaplanır (`spec.md` bölüm 8). Dosya `eval/gold_set.jsonl`'dir: UTF-8, her satır bir JSON nesnesi (bir soru). Boş satırlar atlanır.

## Örnek satır
Yalnızca biçimi gösterir:

```json
{"id": "q001", "question": "Deneme süresi en fazla ne kadar olabilir?", "split": "dev", "answerable": true, "expected": [{"kanun_no": 4857, "madde_no": "15", "fikra_no": null}], "reference_answer": null, "verification": {"status": "draft", "verified_by": null, "verified_on": null, "note": null}, "batch": "day-06"}
```

## Alanlar
Her alan zorunludur (değeri yoksa `null` yazılır); tanınmayan alan hatadır.

| Alan | Tip | Anlam |
| --- | --- | --- |
| `id` | metin | `q` + 3 rakam (`q001`). Tekildir ve sonradan değişmez. |
| `question` | metin, boş değil | Soru. |
| `split` | `dev` veya `test` | Sonradan değişmez. |
| `answerable` | `true` veya `false` | Cevap kaynakta var mı. |
| `expected` | liste | Doğru cevabın dayandığı yerler; cevaplanamaz soruda `[]`. |
| `expected[].kanun_no` | tamsayı | Kanun numarası. |
| `expected[].madde_no` | metin, boş değil | `5`, `5/A`, `Ek 1`, `Geçici 1` (ADR-0001). |
| `expected[].fikra_no` | tamsayı (en az 1) veya `null` | `null`: maddenin tamamı. |
| `reference_answer` | boş olmayan metin veya `null` | Beklenen cevap. |
| `verification.status` | `draft` veya `verified` | Doğrulama durumu. |
| `verification.verified_by` | boş olmayan metin veya `null` | Doğrulayan kişi. |
| `verification.verified_on` | `YYYY-AA-GG` veya `null` | Doğrulama tarihi. |
| `verification.note` | metin veya `null` | Serbest not. |
| `batch` | metin, boş değil | Sorunun eklendiği parti (`day-06`). |

## Kurallar
Yükleyici şunları denetler ve ihlalde hata verir:
- Bir JSON nesnesinde (iç nesneler dahil) aynı anahtar iki kez bulunmaz.
- `answerable` `true` ise `expected` doludur, `false` ise boştur.
- Cevaplanamaz soruda `reference_answer` `null`'dır.
- `verified` ve cevaplanabilir soruda `reference_answer` doludur; `draft` soruda boş kalabilir.
- `verified` ise `verified_by` ve `verified_on` doludur.
- `expected` içinde birebir aynı girdi (`kanun_no`, `madde_no`, `fikra_no`) iki kez bulunmaz.
- `id` dosya içinde tekildir.

Kodla denetlenmeyen kurallar:
- `verified` durumunu yalnızca Ali, soruyu resmî metne karşı doğruladıktan sonra verir.
- `id` ve `split` bir kez verildikten sonra değişmez.
- Test soruları retrieval ayarında kullanılmaz (`spec.md` bölüm 8).

`expected`'daki maddenin kanunda gerçekten bulunduğunu yükleyici denetlemez; bu, ayrıştırıcı çıktısına karşı ayrıca denetlenir.

`fikra_no` kanunun resmî fıkra sayımıdır; 4857'de bent listesinden sonraki kapanış satırını ayrıştırıcı ayrı fıkra saydığı için ayrıştırıcı numarası kayabilir ve yukarıdaki varlık denetimi numaranın doğru metni gösterdiğini kanıtlamaz.

## Metrikler
`k` getirilen **parça** sayısıdır (madde sayısı değil). Eşleşme `(kanun_no, madde_no)` düzeyindedir; `fikra_no` metriğe girmez. Bir parça birden çok maddeye ait olabilir.

- **Recall@5** = ilk 5 parçanın kapsadığı beklenen maddeler / tüm beklenen maddeler. Payda, `expected` içindeki tekil `(kanun_no, madde_no)` sayısıdır: aynı maddenin iki fıkrası iki kez sayılmaz.
- **MRR@5** = beklenen bir maddeyi içeren ilk parçanın sırasının tersi (1. sırada 1, 2. sırada 0,5). İlk 5 parçada yoksa 0.

İkisi de soru başına hesaplanır, sonra ortalaması alınır.

- Yalnızca `verified` sorular ölçülür.
- Cevaplanamaz sorular Recall ve MRR'a girmez; sayıları raporlanır.
- Varsayılan koşu yalnızca `dev` sorularını ölçer.
- Seçilen bölümde `verified` ve cevaplanabilir soru yoksa sonuç 0 değil, hatadır.

## Bilinen yanlılık
Sabit boy parçalamada (A yapılandırması) bir parça birden çok madde içerebilir. İlk 5 parça daha çok maddeye değebileceği için A, Recall'da madde bazlı yapılandırmalara göre avantajlı görünebilir. A/B/C karşılaştırması bu notla okunmalıdır.

Uzun bir madde, parçaları birden çok olduğu için ilk 5'te birden çok yer tutabilir; bu her iki parçalamada da geçerlidir ve başka maddelere kalan yeri azaltır.

q003 (test) ve q028 (dev) ikisi de 6502 m.11/1'i bekliyor. Dev sette yapılan bir ayar bu fıkra üzerinden bir test sorusunu da etkileyebilir; `split` değiştirilmez.
