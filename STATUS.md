# STATUS (güncel durum)

Son güncelleme: 2 Aralık 2026, Gün 2 kapandı.

## Şu an
- Gün: 2 tamamlandı (iki anlat testi Gün 3 açılışında tekrarlanacak); sıradaki Gün 3
- Repo: `main` dalı `origin/main` ile senkron (kapanış commit'i push edilene kadar 1 commit önde); CI yeşil; GitHub reposu private
- Claude Code: kullanımda (masaüstü uygulaması)

## Alınan kararlar
- Ay 1 projesi: Exegesis (çalışma adı), Türkçe mevzuat RAG soru-cevap + eval
- Veri katmanı: PostgreSQL + pgvector (+ PostgreSQL tam metin araması), Qdrant yok
- Kanunlar: 4857, 6502, 6698
- Eval: 50 soruluk altın set (30 dev / 20 test), 3 yapılandırma (sabit, madde bazlı, hibrit), değerlendirici model üretici modelden farklı
- Kabul kriterleri: `docs/kabul-kriterleri.md` (58 madde, 16 Kritik); bu projede uygulanmayanlar `spec.md` bölüm 11'de
- Her gün ayrı oturum; devir `STATUS.md` + `docs/handoff/day-NN.md` ile yapılır
- Sistemde `ANTHROPIC_API_KEY` bilerek yok (tanımlı olsa Claude Code abonelik yerine API ücreti keserdi); projenin LLM anahtarı `EXEGESIS_LLM_API_KEY` adıyla yalnızca `.env`'de durur
- Altın set: dev/test dondurma Gün 10 başında (`ROADMAP.md`)
- Lisans: MIT
- Git yazar e-postası: GitHub noreply (yalnızca bu repo)
- Kişisel çalışma notları Git dışında tutulur (bkz. `.gitignore`)
- Araç zinciri: uv + `uv.lock`, ruff, mypy (strict), pytest + kapsama, `make check` (Makefile yalnızca `uv run` çağırır); ayrıntı `AGENTS.md` "Komutlar"
- Güvenlik araçları ayrı uv projesidir (`tools/security/`, kendi kilidi): semgrep ve fastapi `opentelemetry-api` için çakışan aralıklar ister
- Test HTTP istemcisi `httpx2` (Starlette `TestClient` `httpx`'i kullanımdan kaldırdı)
- CI: `check` işi Makefile hedeflerini çağırır; `security` işi gitleaks (sabit sürüm + `sha256sum -c`, action yok), semgrep, pip-audit; action'lar commit SHA ile sabit
- Salt okunur `reviewer` ajanı: `.claude/agents/reviewer.md`

## Açık işler
- Gün 3 açılışı: iki anlat testini bakmadan tekrarla (proje 3 cümle + non-goals; "CI'daki her adım neyi yakalar?"); ham ilk cevaplar `docs/handoff/day-02.md`'de
- Gün 4 öncesi: Docker Desktop açılıp `docker version` Server bölümü doğrulanacak; `.dockerignore` build kontrolü o zaman
- Gün 5 öncesi: reviewer ajanının araç kısıtı zorlaması çalışma anında ölçülecek
- Gün 13: CI güvenlik kapılarının kırmızı yolu (semgrep dahil) denenecek
- Gün 17: `.gitattributes` gerekirse değerlendirilecek (`autocrlf=true`, indeks LF)
- Gün 18: Ay 2 proje seçimi sohbeti (hafta dosyaları, Exegesis README'si ve kabul-kriterleri.md ile)
- Gün 19: README Status bölümü eskidi, düzeltilecek (kabul 10 de orada)
- Gün 0'dan kalan: kanun kaynağı ve kullanım koşulları, LLM API anahtarı ve bütçe kararı
- `spec.md` açık soruları (bölüm 14) ve Gün 1 gözden geçirme bulguları (6 madde, `day-01.md`'de) hâlâ açık
- `README.md`'deki İngilizce kanun adları Gün 3'te resmî kaynakla doğrulanacak

## Bilinen sorunlar
- Docker Desktop motoru çalışmıyordu (2 Aralık); Gün 4 öncesi çözülecek
- `httpx2-jsfetch` doğrulanamadı (PyPI kaydında kaynak adresi yok); yalnızca emscripten için, kurulmuyor
- semgrep `p/python` kural seti sürümlenmedi
- `uv_build` kilitte değil; yalnızca `pyproject.toml` aralığıyla sınırlı
- Güvenlik kapılarının kırmızı yolu CI'da denenmedi

## Doğrulama durumu
- Son `make check`: yerelde exit 0 (1 test, kapsama %100); CI son koşu `46845502388` (`3223568`) success
- Son eval sayıları: yok (Gün 7'de ilk ölçüm)
- Kabul maddeleri (Gün 2): 1, 5, 11, 23, 24, 32 geçti; 4 kısmi. Gün 1'den: 2, 6, 7, 14, 26 geçti; 10 kısmi. Kanıtlar `docs/handoff/day-02.md`'de. Not: repo private, CI rozeti yetkili hesapla görünür

## Sıradaki
Gün 3: önce iki anlat testini bakmadan tekrarla, sonra veri ve ayrıştırıcı (3 kanun, kullanım koşulu kontrolü, madde ayrıştırıcı + fixture testleri, ADR-0001). Plan modunda başla. Ayrıntı: `ROADMAP.md`.
