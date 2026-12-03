# STATUS (güncel durum)

Son güncelleme: 3 Aralık 2026, Gün 3 kapanışta.

## Şu an
- Gün: 3 kapanışta (ikinci deneme Gün 4 açılışında); sıradaki Gün 4
- Repo: `main` dalı `3156670` (Gün 3 kapanışı) itibarıyla `origin/main` ile eşitti (Gün 3'ün 7 commit'i tek push'ta gönderildi); CI yeşil; GitHub reposu private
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
- Kanun metni kaynağı mevzuat.gov.tr; `.doc` elle indirilir, LibreOffice ile UTF-8 metne çevrilir; ham dosyalar `data/raw/` (Git dışı), kayıt ve hash'ler `data/sources.json`
- Madde bazlı parçalama ve kaynak metin kararları: ADR-0001 (`Accepted`)

## Açık işler
- Gün 4 açılışı: Gün 3 kapanış anlat testi ikinci denemesi (madde bazlı bölme, hash, mypy, altın set; bakmadan); ilk ham cevaplar docs/handoff/day-03.md'de
- Gün 4: `fikra_no` "(n) " önekinden türetilecek, testle sabitlenecek; `kaynak_tarihi` `spec.md` ile netleşecek (ADR-0001 açık konular)
- Gün 4: `tests/test_health.py` `tests/unit/` dışında; türü belirlenip yerleştirilecek (kabul 22)
- 6502 md. 77 tutar tablosu: seçenek A (dışarıda, `refused`) veya B (ayrı parça), karar yok
- Gün 17 öncesi: ham kanun metninin repoya/image'a konması kararı
- Gün 4 öncesi: Docker Desktop açılıp `docker version` Server bölümü doğrulanacak; `.dockerignore` build kontrolü o zaman
- Gün 5 öncesi: reviewer ajanının araç kısıtı zorlaması çalışma anında ölçülecek
- Gün 13: CI güvenlik kapılarının kırmızı yolu (semgrep dahil) denenecek
- Gün 17: `.gitattributes` gerekirse değerlendirilecek (`autocrlf=true`, indeks LF)
- Gün 18: Ay 2 proje seçimi sohbeti (hafta dosyaları, Exegesis README'si ve kabul-kriterleri.md ile)
- Gün 19: README Status bölümü eskidi, düzeltilecek (kabul 10 de orada)
- Kullanım koşulu: FSEK md. 31 okundu (resmen yayımlanan kanunların çoğaltılması serbest); mevzuat.gov.tr telif bildirimi bulunamadı; `spec.md` açık soru 1 açık
- Gün 0'dan kalan: LLM API anahtarı ve bütçe kararı
- `spec.md` açık soruları (bölüm 14) ve Gün 1 gözden geçirme bulguları (6 madde, `day-01.md`'de) hâlâ açık
- `README.md` kanun adları: Türkçe başlıklar dosyalarla doğrulandı; resmî İngilizce ad doğrulanamadı, açıklamalar "unofficial"

## Bilinen sorunlar
- Docker Desktop motoru çalışmıyordu (2 Aralık); Gün 4 öncesi çözülecek
- `httpx2-jsfetch` doğrulanamadı (PyPI kaydında kaynak adresi yok); yalnızca emscripten için, kurulmuyor
- semgrep `p/python` kural seti sürümlenmedi
- `uv_build` kilitte değil; yalnızca `pyproject.toml` aralığıyla sınırlı
- Güvenlik kapılarının kırmızı yolu CI'da denenmedi

## Doğrulama durumu
- Son `make check`: yerelde exit 0 (28 test, kapsama %99,22); CI son koşu run #6 (`3156670`, `docs: close day 3`, `main`) success: `check` ve `security` işleri yeşil, 19 sn. Gün 3'ün 7 commit'i tek push'ta gittiği için CI yalnızca en üstteki `3156670`'ı koştu; ara commit'ler tek tek koşmadı
- Son eval sayıları: yok (Gün 7'de ilk ölçüm)
- Kabul maddeleri (Gün 2): 1, 5, 11, 23, 24, 32 geçti; 4 kısmi. Gün 1'den: 2, 6, 7, 14, 26 geçti; 10 kısmi. Gün 3: 17, 25, 28 geçti; 22 kısmi (`docs/handoff/day-03.md`). Kanıtlar `docs/handoff/day-02.md`'de. Not: repo private, CI rozeti yetkili hesapla görünür

## Sıradaki
Gün 4 açılışı: önce Gün 3 kapanış anlat testinin ikinci denemesi (bakmadan; hash ve altın set öncelikli). Sonra: şema, parçalayıcı, ingest CLI (PostgreSQL + pgvector şeması, `exegesis ingest`, katmanlı yapı; kabul 18, 33, 42, 43). Başlamadan: Docker Desktop doğrulaması (Açık işler). Plan modunda başla. Ayrıntı: `ROADMAP.md`.
