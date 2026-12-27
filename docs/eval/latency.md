# Gecikme ölçümü (B yapılandırması)

Ölçüm tarihi 27 Aralık 2026. Ölçülen commit `af21aa1bb498adcfcf14013f44cc6dc3442a8cc0` (çalışma ağacı temiz). Bu bölümler yalnız retrieval ölçümüdür (LLM çağrısı yok); `/ask` süresi en sondaki bölümdedir.

## Sonuç

| Süre (ms) | p50 | p95 | En yüksek |
| --- | --- | --- | --- |
| Soru gömme | 158.0 | 210.4 | 260.3 |
| Veritabanı araması | 9.5 | 11.2 | 17.2 |
| Toplam (gömme dahil) | 167.6 | 220.5 | 268.7 |

## Neyi ölçer

- Soru başına bir `VectorRetriever.retrieve` çağrısı: `PgVectorSearch`, madde bazlı parçalar, **k = 5** (`/ask` ile aynı: `src/exegesis/api/main.py` `RETRIEVED_CHUNKS`).
- Toplam süre soru gömmesini içerir. "Veritabanı araması" toplamdan gömmenin çıkarılmasıdır: index kimliği sorgusu, en yakın parça sorgusu ve host ile container arası iletişim.
- **Bağlantı açma süresi dahil değildir.** Ölçüm tek bağlantı kullandı; API her soru için yeni bağlantı açar.
- Örnek sayısı 90: 30 dev sorusu, 3 tekrar. **Tekrarlar aynı soruların sıcak ölçümüdür**, bağımsız örnek değildir.
- Isınma: ilk dev sorusuyla bir çağrı yapıldı; modeli yükler (33,4 sn) ve örneklere girmez. Soru kümesinin tamamı için ayrı bir ısınma turu yoktur.
- p50 medyandır. p95 "nearest rank" yöntemidir: örneklerin en az %95'inin altında veya eşit olduğu en küçük değer.
- Test soruları ölçülmedi. Veritabanı oturumu salt okunurdu.

## Donanım ve ortam

| | |
| --- | --- |
| İşlemci | AMD Ryzen 5 5600H (6 çekirdek, 12 mantıksal) |
| Bellek | 16 GiB |
| İşletim sistemi | Windows 11 Home, 10.0.26300 |
| Ölçüm süreci | host (container değil), CPU; torch iş parçacığı 6 |
| Veritabanı | Docker container: PostgreSQL 18.7, pgvector 0.8.7, 624 parça |
| Yazılım | Python 3.12.10, torch 2.15.0, sentence-transformers 6.3.0 |

Ölçüm sırasında `api` container'ı durduruldu (ikinci model süreci olmasın diye), `db` açıktı. Makinedeki diğer yük ve güç planı denetlenmedi. Tek koşudur. Prod image Linux'ta ve container içinde çalışır; bu sayılar onun gecikmesi değildir.

## Betik ve ham çıktı

Betik repo dışındadır: `day19_latency.py`, SHA-256 `d9e3be9f1589920b1f202cf7743890f4d61f0af3edb0224734973ae84a6a6ff3`.

```text
date=2026-12-27T22:38:29+03:00
commit=af21aa1bb498adcfcf14013f44cc6dc3442a8cc0 dirty=False
script_sha256=d9e3be9f1589920b1f202cf7743890f4d61f0af3edb0224734973ae84a6a6ff3
cpu=AMD Ryzen 5 5600H with Radeon Graphics logical_processors=12
memory_gib=16.0
os=Windows 10.0.26300 process=host database=docker
python=3.12.10 torch=2.15.0
sentence_transformers=6.3.0
torch_threads=6
postgres=18.7 (Debian 18.7-1.pgdg12+2) pgvector=0.8.7 read_only=on
chunks=624 embedded=624
questions=30 repeats=3 samples=90 k=5
warmup_calls=1 warmup_ms=33360.3 (model load included)

id,repeat,embed_ms,db_ms,total_ms
q001,1,223.9,11.1,235.0
q004,1,204.1,11.0,215.1
q005,1,175.3,12.4,187.8
q006,1,176.6,8.6,185.3
q008,1,204.1,12.3,216.4
q009,1,157.9,10.0,167.8
q011,1,177.8,17.2,195.0
q013,1,185.1,8.9,194.0
q014,1,178.3,10.6,188.8
q016,1,199.9,8.1,208.0
q017,1,145.7,8.0,153.7
q018,1,183.8,9.3,193.1
q019,1,210.4,10.2,220.5
q020,1,177.3,10.5,187.7
q021,1,146.7,9.8,156.5
q026,1,161.6,9.5,171.1
q027,1,170.2,9.6,179.8
q028,1,140.9,8.1,149.1
q029,1,144.3,9.7,154.1
q030,1,143.7,10.1,153.8
q031,1,147.0,10.7,157.7
q036,1,158.2,9.9,168.1
q037,1,260.3,8.4,268.7
q038,1,171.3,9.7,181.0
q039,1,134.2,8.2,142.4
q040,1,139.7,9.4,149.1
q041,1,152.5,8.3,160.7
q046,1,201.5,9.6,211.1
q047,1,180.1,7.8,187.9
q048,1,157.0,9.4,166.4
q001,2,190.6,9.6,200.2
q004,2,174.9,8.5,183.3
q005,2,154.5,10.0,164.5
q006,2,168.2,10.0,178.2
q008,2,159.7,8.2,167.8
q009,2,156.7,8.6,165.3
q011,2,148.4,9.9,158.3
q013,2,187.9,8.3,196.2
q014,2,135.3,10.5,145.8
q016,2,180.3,10.2,190.5
q017,2,163.1,11.2,174.3
q018,2,155.2,9.6,164.7
q019,2,166.2,9.5,175.7
q020,2,159.2,8.7,167.9
q021,2,145.2,9.4,154.6
q026,2,154.4,7.8,162.2
q027,2,137.1,9.8,147.0
q028,2,155.2,8.0,163.2
q029,2,150.9,7.4,158.4
q030,2,126.2,8.3,134.5
q031,2,143.8,9.4,153.1
q036,2,140.7,9.7,150.4
q037,2,229.0,10.1,239.1
q038,2,172.0,8.9,180.8
q039,2,150.8,8.0,158.8
q040,2,150.8,7.7,158.5
q041,2,145.4,8.6,154.0
q046,2,181.5,7.9,189.4
q047,2,171.8,7.8,179.7
q048,2,195.2,7.8,203.0
q001,3,188.2,8.3,196.5
q004,3,149.1,7.8,156.9
q005,3,126.3,8.4,134.7
q006,3,152.8,9.3,162.1
q008,3,154.5,8.0,162.5
q009,3,134.3,9.4,143.7
q011,3,168.0,9.4,177.4
q013,3,158.2,11.5,169.7
q014,3,159.5,7.8,167.3
q016,3,173.9,8.0,181.9
q017,3,132.8,9.1,141.9
q018,3,144.9,7.8,152.8
q019,3,138.5,9.5,148.0
q020,3,170.3,10.3,180.6
q021,3,148.8,10.3,159.1
q026,3,152.2,9.7,161.9
q027,3,145.4,10.0,155.3
q028,3,148.1,9.7,157.8
q029,3,146.1,10.1,156.3
q030,3,129.7,8.2,137.9
q031,3,164.8,9.7,174.5
q036,3,143.9,9.5,153.4
q037,3,246.0,10.2,256.2
q038,3,164.3,9.5,173.9
q039,3,135.5,9.5,145.0
q040,3,143.2,9.7,152.9
q041,3,147.3,10.2,157.5
q046,3,207.0,7.9,215.0
q047,3,185.8,7.7,193.5
q048,3,159.7,10.3,170.0

metric,p50_ms,p95_ms,max_ms
embed,158.0,210.4,260.3
db,9.5,11.2,17.2
total,167.6,220.5,268.7
```

## Uçtan uca `/ask`

27 Aralık 2026, `HEAD` `0447a90`. Beş dev sorusu, soru başına tek istek, yeniden deneme yok; gerçek model (`claude-haiku-5-5`).

| Soru | Süre (sn) | Sonuç |
| --- | --- | --- |
| q036 | 6.996 | cevap, atıf 4857/15 |
| q037 | 6.834 | cevap, atıf 4857/18 |
| q008 | 6.173 | cevap, atıf 6502/48 |
| q030 | 3.435 | cevap, atıf 6698/4 |
| q014 | 1.543 | ret (no_source) |

n=5: medyan 6.173 sn, en düşük 1.543 sn, en yüksek 6.996 sn. p95 verilmez.

- Süre istemciden ölçülür: HTTP, bağlantı açma, soru gömme, arama ve LLM çağrısı dahil. Container 4 CPU ile çalışır, retrieval ölçümü ise host'taydı; iki ölçümün sayıları birbirinden çıkarılmaz.
- Tek koşudur; model çıktısı ve sağlayıcı süresi koşudan koşuya değişir. Cevapların doğruluğu bu ölçümün konusu değildir.
- Sunucu logunda her istek için bir `api.anthropic.com` isteği görünür (200), yani bu koşuda yeniden üretim olmadı. Log repoda değildir.
- API token sayısı vermez; gerçek maliyet bu koşudan ölçülmedi. Koşu öncesi tahmin yaklaşık 0,003 USD idi.

Koşudan önce çalışan image'ın `HEAD` ile aynı kodu ve `uv.lock`'taki paketleri içerdiği denetlendi (`day19_4b_verify.py`, SHA-256 `a398b420d5e9f0bf1070bc2ff3fefdab2a761e6c2f2250b81ca9cfc4c45904ad`):

```text
head=0447a9038ca088d5333088b02309ed2b84d80010
running_image=sha256:377b7940284eb4953f340895e9d4854f3bac566c083f9f77c5d74ce77d2f5908
tagged_image=sha256:377b7940284eb4953f340895e9d4854f3bac566c083f9f77c5d74ce77d2f5908
installed_at=/app/.venv/lib/python3.12/site-packages/exegesis
head_files=66 image_files=66 different=[]
packages=58 not_in_uv_lock=[]
```

Ölçüm betiği `day19_4b_ask.py`, SHA-256 `20f7059d7d64a5f717617d3753bc9a53a168691e1fc00d4eb4cdb648e7bf2bf8`. Cevap metinlerini de içeren ham dosya repo dışındadır (`day19-4b-raw.jsonl`, SHA-256 `2ff20b2b847faa967bdd1a1760bda2922cec4cdfb7aa230b43717edddea03bad`). Betiğin çıktı satırları:

```text
q036 status=200 seconds=6.996 refused=False reason=None citations=4857/15 request_id=045be970-6cf4-4698-8770-53b8d91e8317
q037 status=200 seconds=6.834 refused=False reason=None citations=4857/18 request_id=eb9b281e-5dfc-457e-9604-19ae69a46ce6
q008 status=200 seconds=6.173 refused=False reason=None citations=6502/48 request_id=a0f9804c-0ee2-462f-938d-253fba1cd0f0
q030 status=200 seconds=3.435 refused=False reason=None citations=6698/4 request_id=100c2907-377d-49d5-b39e-6d90036c1891
q014 status=200 seconds=1.543 refused=True reason=no_source citations=- request_id=05bc50fc-e94f-489d-a5ee-49a4df6cb5a3
n=5 median_s=6.173 min_s=1.543 max_s=6.996
```
