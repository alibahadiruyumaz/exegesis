# STATUS eki

`STATUS.md` kısa tutulur; ayrıntı buradadır. Otomatik yüklenmez, ihtiyaç olduğunda okunur.
Maddeler 8 Aralık'ta `STATUS.md`'den (`06a54e5`) aynen taşındı.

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
- Araç zinciri: uv + `uv.lock`, ruff (C90 max-complexity 10 ve S608 dahil), mypy (strict), pytest + kapsama, import-linter, `make check` (6 hedef; Makefile yalnızca `uv run` çağırır); ayrıntı `AGENTS.md` "Komutlar"
- Python 3.12: `.python-version` kökte ve `tools/security/`'de (uv `--project tools/security` kökteki dosyayı devralmıyor); CI'da üç iş CPython 3.12.16
- Güvenlik araçları ayrı uv projesidir (`tools/security/`, kendi kilidi): semgrep ve fastapi `opentelemetry-api` için çakışan aralıklar ister
- Test HTTP istemcisi `httpx2` (Starlette `TestClient` `httpx`'i kullanımdan kaldırdı)
- CI: `check` işi Makefile hedeflerini çağırır (`make arch` dahil); `security` işi gitleaks (sabit sürüm + `sha256sum -c`, action yok), semgrep, pip-audit; `integration` işi pgvector servis konteynerine karşı `make test-integration`; action'lar commit SHA ile sabit
- Salt okunur `reviewer` ajanı: `.claude/agents/reviewer.md`
- Kanun metni kaynağı mevzuat.gov.tr; `.doc` elle indirilir, LibreOffice ile UTF-8 metne çevrilir; ham dosyalar `data/raw/` (Git dışı), kayıt ve hash'ler `data/sources.json`
- Madde bazlı parçalama ve kaynak metin kararları: ADR-0001 (`Accepted`)
- (Gün 4) Katmanlar, port/adaptör, hata sarma, CLI çıkış kodları, idempotency, import-linter sözleşmeleri ve parçalama kuralları: ADR-0006 (`Accepted`)
- (Gün 4) PostgreSQL sürücüsü psycopg 3 (`[binary]`); katman denetimi için import-linter (dev). Dolaylı paketleri kabul edildi: tzdata, grimp, rich, markdown-it-py, mdurl
- (Gün 4) pgvector image digest ile sabit (`pgvector/pgvector:0.8.7-pg18-bookworm@sha256:38681dc6…9782`); compose portu yalnızca `127.0.0.1`
- (Gün 4, Gün 5'te güncellendi) Katmanlar: `ChunkStore` arayüzü ve `StorageError` `ingestion/ports.py`'de (`19079c0`), PostgreSQL uygulaması `infrastructure/postgres.py`'de; somut depoyu yalnızca `cli.py` kurar (composition root). Sürücü hataları yalnızca `StorageError` olarak dışarı çıkar (sabit metin + sınıf adı + SQLSTATE, `from None`)
- (Gün 4) import-linter: `layers` (`containers = ["exegesis"]`, `exhaustive = true`, `cli | api` kardeş) ve `forbidden` (çekirdek → psycopg, fastapi, uvicorn); `make arch` = `lint-imports --no-cache`
- (Gün 4) Idempotency: `text_sha256` + `chunk_set_hash`; durumlar `written` / `metadata_updated` / `skipped`; parça eşiği 1500 karakter (geçici)
- (Gün 4) `fikra_no` "(n) " önekinden türetilir; baştaki tek işaret satırı fıkra 1 ile birleşir (kural 4)
- (Gün 4) `kaynak_tarihi` = `indirme_tarihi` (`spec.md` FR-2)
- (Gün 4, Gün 5'te güncellendi) Test izolasyonu: entegrasyon testleri yalnızca `EXEGESIS_TEST_DATABASE_URL` kullanır; guard değişken yoksa, URL'de host veya port yoksa (tanımlıysa ingest URL'si için de; `008409e`), ad `_test` ile bitmiyorsa veya ingest veritabanıyla aynı host, port ve veritabanını gösteriyorsa (localhost, 127.0.0.1, ::1 aynı sayılır) hata verir, atlamaz. `make check` veritabanısızdır; `make test-integration` ayrıdır
- (Gün 4) Süreç: birden fazla dosyaya dokunan commit'te plan gösterilir, Ali'nin onayı olmadan repoya yazılmaz; commit öncesi tam diff, `git status --short`, `make check` (`day-04.md` "Süreç önlemi")
- (6 Aralık) Kullanıcı düzeyinde `~/.claude/CLAUDE.md` oluşturuldu (Karpathy davranış kuralları; kaynak andrej-karpathy-skills; dosyadaki ifade: "Lisans: MIT (README ve plugin.json beyanı; repoda LICENSE dosyası yok)"). Ali'nin kuralı: proje kurallarıyla (AGENTS.md, CLAUDE.md) çakışırsa proje kuralları uygulanır; Claude Code bu önceliği otomatik sağlamaz, çakışma görülürse bildirilir. Repoya dosya eklenmedi.
- (Gün 5) Test dublörleri: kendi port'larımız için bellek içi fake serbest (durum doğrulaması); mock (çağrı kaydı/doğrulaması) yalnızca LLM sınırında (ADR-0006 eki, AGENTS.md "Test kuralları"; `88d2a7d`)
- (Gün 15) Kapsama kapısı %70 → %90 (`dad43a1`; ölçülen %92,54; gerekçe `spec.md` §9); CI'da kırmızı yol kanıtlandı (koşu 50844625140, PR #1, merge edilmedi); "bağımsız inceleme küçük 3" kapandı. Aşağıdaki Gün 5 satırındaki %70 tarihsel kayıttır.
- (Gün 5) Kapsama: `make test` kapısı %70 (değişmedi); `make test-integration` kapsama raporu basar (`term-missing`), eşik yok, kapı değil (`f8a0575`)
- (Gün 5) Reviewer araç kısıtı: ajana `Write` verilmedi, oturum kaydıyla kanıtlı (kırmızı yol, sonuç B)
- (Gün 5) Süreç: `.env` hiçbir biçimde okunmaz (yalnızca `AGENTS.md`'de belgelenmiş `--env-file .env` komutları); diff ve komut çıktıları elle yeniden yazılmaz, ham olarak mesaj metnine konur
- (Gün 5) Hafta 1 kritik madde denetimi: `docs/audit/week-01.md` (7 Geçti, 3 Kısmi, 4 Bekliyor, 2 Uygulanamaz)
- (Gün 6) 6502 md. 77 tutar tablosu: seçenek A (tablo dışarıda); ADR-0001 ve README ayrıca güncellenir
- (Gün 6) Commit biçimi: Conventional Commits konu, boş satır, `Co-Authored-By` (değişikliği fiilen yazan modelin adı); `Claude-Session` satırı eklenmez
- (Gün 6) Altın set: `verified` yalnızca Ali'nin resmî metne karşı kendi kontrolüyle verilir; model doğrulaması (ChatGPT, Claude) sayılmaz
- (Gün 6) Altın sette `fikra_no` resmî fıkra sayımıdır (`docs/eval/gold-set.md`, `1baa2ac`)

## Sonraki günlerin ve tarihsiz açık işler
- Gün 11'den (atıf) önce: 4857 fıkra numarası kayması. Bent listesinden sonraki kapanış satırı ayrı fıkra sayılıyor, sonraki numaralar kayıyor. Elle doğrulanan: md. 17 (`4857.txt` 167; 169'daki "dördüncü fıkra" tazminatı ayrıştırıcıda fıkra 5), md. 53 (424), md. 68 (515). Aday, doğrulanmadı: md. 2, 4, 7, 21, 29, 46, 99, 102, 107, 112, Ek 1. 6502 ve 6698 numaralı fıkra öneki taşıdığı için etkilenmiyor görünüyor (doğrulanmadı). ADR-0006 bunu bilinen sınır sayıyor ("düzeltilmez, atıf madde düzeyinde doğru kalır"); Recall ve MRR madde düzeyinde olduğu için etkilenmez. Açık kalan: altın sette resmî sayım kullanıldığı için fıkra düzeyinde bir karşılaştırma veya atıf yapılacaksa sınırın yeniden değerlendirilmesi
- `infrastructure/postgres.py`: üç `except psycopg.Error` dalı hiçbir testte çalışmıyor (77-78 `apply_schema`, 90-91 `stored_hashes`, 139-140 `update_law_metadata`); birim %47, entegrasyon %84 (iki rapor ayrı)
- ruff 0.17.6 format --check .md dosyalarını da sayıyor (31 py + 16 md = 47); Markdown'da neyi biçimlendirdiği doğrulanmadı. ruff format çalıştırılırsa doküman diff'i ayrıca kontrol edilir.
- gitleaks `git` kipi 49 commit taradığını söylüyor, `rev-list` 50 (kök commit ayrıca tarandı, temiz); nedeni belirlenmedi (`week-01.md` Notlar)
- Bağımsız inceleme küçük 6: test guard'ının `hostaddr` / `PGHOSTADDR` sınırı (Gün 13)
- Bağımsız inceleme küçük 7: kabul 25 yeniden sayım (Gün 15)
- 4857 Ek 1: kapanış satırı sınırının somut örneği (resmî fıkra 2, bizde 3); sezgiyle bulunan 10 madde arasında olup olmadığı doğrulanmadı
- semgrep `tests/` klasörünü taramıyor: CI komutu `src tests` verse de semgrep'in varsayılan `.semgrepignore`'u test dosyalarını atlıyor (7 Aralık yerel koşu: 18 dosya tarandı, 16 atlandı). Düzeltme kararı yok
- Chunker boş paragraflı maddede boş metinli parça üretebilir; gerçek veride 0 (`btrim(metin) = ''` sorgusu)
- ruff isort `integration`'ı birinci taraf saymıyor (import sırası); `known-first-party` önerisi, karar yok
- Gün 13: CI güvenlik kapılarının kırmızı yolu (semgrep dahil) denenecek
- Kapandı (Gün 18): yayın plan B (canlı deploy yok, demo videosu + `docker compose up`) `spec.md`'ye işlendi; kabul 12 Kısmi, 36 ve 40 Uygulanamaz (`spec.md` bölüm 11)
- Kapandı (Gün 17): ham kanun metni repoya ve image'a girmez; `ingest` servisi `data/` klasörünü salt okunur bağlar (`compose.yaml`)
- Gün 17: `.gitattributes` gerekirse değerlendirilecek (`autocrlf=true`, indeks LF)
- Gün 18: Ay 2 proje seçimi sohbeti (hafta dosyaları, Exegesis README'si ve kabul-kriterleri.md ile)
- Kapandı (Gün 19): README yeniden yazıldı (`f47e13b`); kabul 10 durumu `docs/handoff/day-19.md`
- Kullanım koşulu: FSEK md. 31 okundu (resmen yayımlanan kanunların çoğaltılması serbest); mevzuat.gov.tr telif bildirimi bulunamadı. `spec.md` bölüm 14: 1a ve 1b kapandı, 1c (sitenin kullanım koşulları) açık; v1.0 için yazılı istisna `spec.md:6` (28 Aralık, Ali)
- `spec.md` açık soruları (bölüm 14): 1c dışında hepsi kapandı (`5f0cec5`)
- Gün 1 gözden geçirme bulguları (6 madde, `docs/handoff/day-01.md:33`): 1, 2 ve 3 kapandı (FR-4'te `disclaimer` ve `unverified`; eşik 0,46, vektör skoru üzerinde), 4 Uygulanamaz (kabul 36, `spec.md:120`), 6 kapandı (ADR-0005). 5 açık: dev 24+6 / test 16+4 dağılımı `spec.md` bölüm 8'e işlenmedi, yalnız `docs/eval/gold-set.md:72` ve `ROADMAP.md:30`'da yazılı
- `README.md` kanun adları: Türkçe başlıklar dosyalarla doğrulandı; resmî İngilizce ad doğrulanamadı, açıklamalar "unofficial"

## Bilinen sorunlar ve sınırlar
- Bugün boş geçen sözleşme kuralları: `generation` boş paket olduğu ve `src`'de uvicorn import'u olmadığı için bu kurallar şu an bir şey denetlemiyor (`evaluation` ve `retrieval` Gün 6'da kod aldı)
- Çok kanunlu ingest tek transaction değil: bir kanunda hata olursa önceki kanunlar yazılmış kalır (yeniden çalıştırmak güvenli; ADR-0006)
- `exegesis ingest`'te `SourceError`, `ParseError`, `StorageError` dışındaki beklenmeyen hatalar `sys.excepthook` ile loglanır, traceback ve mesaj basılmaz, çıkış 1 (Gün 13, `uncaught.py`); thread ve `main()` öncesi hatalar kapsanmaz; kabul 41 Geçti (Gün 17): kanca API'nin prod giriş noktasında da kurulu, yeniden başlatmayı Docker yapar (`restart: unless-stopped`; `docs/handoff/day-17.md`)
- `SourceError` mesajı dosya yolunu bilerek gösterir (`source.py:33, 35, 40, 55, 68, 70`); CLI stderr'i, istemci yanıtı değil
- semgrep test dosyalarını taramıyor (yukarıda, Açık işler)
- `httpx2-jsfetch` doğrulanamadı (PyPI kaydında kaynak adresi yok); yalnızca emscripten için, kurulmuyor ve pip-audit'te taranmıyor
- semgrep `p/python` kural seti sürümlenmedi
- `uv_build` kilitte değil; yalnızca `pyproject.toml` aralığıyla sınırlı
- Güvenlik kapılarının kırmızı yolu CI'da denenmedi
- reviewer ajanına `tools:` listesinde olmayan `advisor` aracı sunuldu (`day-05.md`); çağrılmadı, kısıtın bu araç için geçerli olduğu doğrulanmadı

## Doğrulama kayıtları (Gün 5 itibarıyla)
- Hafta 1 denetimi (7 Aralık, HEAD `b6abfb3`, `docs/audit/week-01.md`): gitleaks `git` kipi "no leaks found"; semgrep 151 kural, 0 bulgu (18 dosya); pip-audit "No known vulnerabilities found"; hepsi exit 0
- Bağımsız inceleme (7 Aralık, yeni oturum, HEAD `f8a0575`): kritik 0, orta 3, küçük 7; day-04 bulgu 5, 6, 9 kapandı, bulgu 2 kısmen. Reviewer araç sayımı: 47 çağrı (Read 39, Grep 8), yazma/komut 0, is_error 0, yasaklı yol okunmadı
- Bulgu 2 mutasyon kanıtı (klon, M1–M4): her mutasyon beklenen testte kırmızı, geri alınınca 14 passed (`day-05.md`)
- CI: #8–#14 (`day-04.md`); #15 `f8a0575` success (toplam 35s, iş başına süre alınmadı)
- Gerçek ingest: 268 madde, 624 parça (4857: 137/291, 6502: 95/249, 6698: 36/84); ikinci koşu üçü de `skipped` (4–5 Aralık; Gün 5'te yeniden çalıştırılmadı)
