# STATUS (güncel durum)

Son güncelleme: 1 Aralık 2026, Gün 1 kapandı.

## Şu an
- Gün: 1 tamamlandı (anlat testi Gün 2'de tekrarlanacak); sıradaki Gün 2
- Repo: `main` dalında Gün 1 commit'leri; GitHub reposu private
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
- Gün 2 açılışı: anlat testini bakmadan tekrarla (Gün 1'de tam geçmedi, ayrıntı `docs/handoff/day-01.md`)
- Push: Gün 1 sonunda kullanıcı GitHub Desktop'tan yapacak; Gün 2'de CI için gerekli
- Gün 2: `make` PATH'te yok, `make check` için çözüm gerekiyor
- Gün 0'dan kalan: Docker/WSL (Gün 2 sonu; `docker` komutu PATH'te var, çalıştığı kontrol edilmedi), kanun kaynağı ve kullanım koşulları, LLM API anahtarı ve bütçe kararı
- Gün 0'dan kapanan: GitHub repo; Git 2.55.0, Python 3.12.10, uv 0.13.10 kontrolü (1 Aralık)
- `spec.md` açık soruları (bölüm 14) ve Gün 1 gözden geçirme bulguları (6 madde, handoff'ta)
- `README.md`'deki İngilizce kanun adları Gün 3'te resmî kaynakla doğrulanacak (numaralar `spec.md` ile tutarlı, adlar henüz doğrulanmadı)

## Bilinen sorunlar
- Yok (henüz kod yok)

## Doğrulama durumu
- Son `make check`: yok (Gün 2'de kurulacak)
- Son eval sayıları: yok (Gün 7'de ilk ölçüm)
- Kabul maddeleri (Gün 1): 2, 6, 7, 14, 26 geçti; 10 kısmi (kanıt handoff'ta)

## Sıradaki
Gün 2: önce anlat testini bakmadan tekrarla, sonra araç zinciri ve CI (uv + lockfile, ruff, mypy, pytest, secret ve SAST taraması, `/health`, `make check`). Gün sonunda Docker/WSL. Plan modunda başla. Ayrıntı: `ROADMAP.md`.
