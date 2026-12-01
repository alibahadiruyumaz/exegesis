# STATUS (güncel durum)

Son güncelleme: 1 Aralık 2026, Gün 1 sürüyor (devir testi düzeltmeleri).

## Şu an
- Gün: 1 (sürüyor)
- Repo: yerel Git deposu var (`main`; Gün 1 başında commit yoktu). `origin` tanımlı, GitHub reposu private ve boş (1 Aralık'ta kontrol edildi)
- Claude Code: kullanımda (masaüstü uygulaması)

## Alınan kararlar
- Ay 1 projesi: Exegesis (çalışma adı), Türkçe mevzuat RAG soru-cevap + eval
- Veri katmanı: PostgreSQL + pgvector (+ PostgreSQL tam metin araması), Qdrant yok
- Kanunlar: 4857, 6502, 6698
- Eval: 50 soruluk altın set (30 dev / 20 test), 3 yapılandırma (sabit, madde bazlı, hibrit), değerlendirici model üretici modelden farklı
- Kabul kriterleri: `docs/kabul-kriterleri.md` (58 madde, 16 Kritik); bu projede uygulanmayanlar `spec.md` bölüm 11'de
- Her gün ayrı oturum; devir `STATUS.md` + `docs/handoff/day-NN.md` ile yapılır
- Docker/WSL kurulumu Gün 2 sonuna ertelendi (PostgreSQL için Gün 4'ten önce gerekli)
- Sistemde `ANTHROPIC_API_KEY` bilerek yok (tanımlı olsa Claude Code abonelik yerine API ücreti keserdi); projenin LLM anahtarı `EXEGESIS_LLM_API_KEY` adıyla yalnızca `.env`'de durur
- Altın set: dev/test dondurma Gün 10 başında (`ROADMAP.md`)
- Lisans: MIT
- Git yazar e-postası: GitHub noreply (yalnızca bu repo)
- Kişisel çalışma notları Git dışında tutulur (bkz. `.gitignore`)

## Açık işler
- Gün 0'dan kalan: Docker/WSL (Gün 2 sonu), kanun kaynağı ve kullanım koşulları, LLM API anahtarı ve bütçe kararı
- Gün 0'dan kapanan: GitHub repo; Git 2.55.0, Python 3.12.10, uv 0.13.10 kontrolü (1 Aralık)
- `spec.md` açık soruları (bölüm 14)
- `README.md`'deki İngilizce kanun adları Gün 3'te resmî kaynakla doğrulanacak (numaralar `spec.md` ile tutarlı, adlar henüz doğrulanmadı)

## Bilinen sorunlar
- Yok (henüz kod yok)

## Doğrulama durumu
- Son `make check`: yok (Gün 2'de kurulacak)
- Son eval sayıları: yok (Gün 7'de ilk ölçüm)

## Sıradaki
Gün 1: repo açılışı, README iskeleti, LICENSE, `.gitignore`, `.dockerignore`, `.env.example`, `spec.md` gözden geçirme, ilk commit. Plan modunda başla. Ayrıntı: `ROADMAP.md`.
