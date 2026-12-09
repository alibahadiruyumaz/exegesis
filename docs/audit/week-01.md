# Hafta 1 denetimi: kritik maddeler

Tarih: 7 Aralık 2026 (Gün 5)
Denetlenen HEAD: `b6abfb3` (çalışma ağacı temiz). `origin/main`: `9a6646e`; push edilmemiş 7 commit, bu HEAD CI'da koşmadı. Son CI kanıtı #14 (`9a6646e`, success; `docs/handoff/day-04.md` "CI koşuları").

Kaynak: `docs/kabul-kriterleri.md` kritik maddeler (16 adet). Uygulanamaz maddeler `spec.md` bölüm 11'dedir. Kanıtı olmayan madde Geçti sayılmaz. "Bekliyor" maddelerinde gün `ROADMAP.md`'den alınmıştır.

## Tablo

| No | Madde (kısa) | Durum | Kanıt | Kanıtın kaynağı |
|---|---|---|---|---|
| 1 | Git geçmişi dahil secret yok; sızan anahtar iptal edilir | Geçti | K2: `gitleaks git` "no leaks found", exit 0. Ortam olayı (`day-04.md` "Ortam olayı"): veritabanı parolası bir denetim sohbetine yapıştırıldı; yeni parola üretildi (`ALTER ROLE` ve `.env`), yeni değer hiçbir sohbete girmedi; Git geçmişinde iz yok (K2) | Bugün K2; CI #14; yerel kırmızı yol `day-02.md:30` |
| 2 | `.env` `.gitignore` ve `.dockerignore`'da; git'te görünmüyor | Geçti | `.gitignore:2-4`, `.dockerignore:4-5`; K3: `check-ignore` iki yolu eşleştirdi, `.env` `!!` (yok sayılan), takipteki tek env dosyası `.env.example` | Bugün K3. `.dockerignore`'un build davranışı denenmedi (Dockerfile Gün 17) |
| 3 | Paket kaydı doğrulaması (slop squatting) | Kısmi; Bekliyor (Gün 13) | `day-02.md:58-59,67` (httpx2 Ali tarafından kontrol edildi; `httpx2-jsfetch` doğrulanamadı); Gün 4 kararı (psycopg, import-linter ve dolaylı paketler, `STATUS.md`) | Önceki kayıtlar; bugün komut yok. Tam kontrol Gün 13 |
| 4 | Domain birim testleri CI'da çalışıyor | Geçti | K4: 97 passed, kapsama %89,22; parser, paragraphs, chunker, normalize, source testleri. `ingest_law`'un karar dalları (`written`, `metadata_updated`, `skipped`) yalnızca entegrasyon testinde (CI `integration` işi); birim testleri Gün 6. 8 Aralık: birim testleri yazıldı (`1b6a936`) ve CI'da koştu: CI #17 (`c195e7d`) `check` işinde `make test` 172 passed, 14 deselected, kapsama %94,39; `tests/unit/test_ingest_service.py` 6 test geçti (Notlar, `day-06.md`) | Bugün K4; CI #14 `make test`; CI #17 (`day-06.md` "Gün 6 kapanış CI'ı"). retrieval ve generation henüz yazılmadı; Gün 20'de yeniden bakılır |
| 5 | CI'da linter ve tip denetimi yeşil | Geçti | K4: ruff, format, mypy yeşil; `.github/workflows/ci.yml:27-34` | Bugün K4; CI #14. PR kapısı zorunlu değil, `main`'e doğrudan push |
| 6 | Test edilebilir gereksinimli spec | Geçti | K9: `spec.md` takipte, FR-1..FR-10 (`spec.md:26-35`); belge v0.1 | Bugün K9; `day-01.md:20` |
| 7 | AGENTS.md / CLAUDE.md mevcut | Geçti | K9: ikisi de `git ls-files` çıktısında | Bugün K9; `day-01.md:21` |
| 8 | Loglarda secret ve kişisel veri maskeleme | Bekliyor (Gün 12) | Genel maskeleme yok. Kısmi koruma: `StorageError` bağlantı ayrıntısı taşımaz (`test_hides_connection_details_when_connect_fails`, K4); ingest çıkış 1 ve 3 çıktısında URL ve parola yok (`assert_no_leak`, K6) | Bugün K4, K6 |
| 9 | İstemci yanıtında stack trace ve dosya yolu yok | Bekliyor (Gün 12) | `/ask` ve merkezi hata yönetimi yok. `ParseError` (çıkış 1) ve `StorageError` (çıkış 3) çıktısında dosya yolu yok (K6); `SourceError` yolu bilerek gösterir (`source.py:33, 35, 40, 55, 68, 70`); istemci yanıtı kapsamında değil. Beklenmeyen hata hâlâ traceback ile çıkar (ADR-0006, kabul 41) | Bugün K6 |
| 10 | README: amaç, kurulum, kullanım | Kısmi; Bekliyor (Gün 19) | `README.md:11` "There is no runnable code yet", `README.md:40` "Not runnable yet"; kurulum adımı yok, metin eskidi | Bugün okundu |
| 11 | SAST ve bağımlılık taraması CI'da yeşil | Geçti | K7: semgrep "Ran 151 rules on 18 files: 0 findings", exit 0; K8: pip-audit "No known vulnerabilities found", exit 0; `ci.yml:58-65` | Bugün K7, K8; CI #14. semgrep `tests/`'i atlıyor (16 dosya, açık iş); `p/python` sürümlenmedi; image taraması Gün 13/17 |
| 33 | Parametreli SQL | Geçti | K5: 6 çağrı, hepsi `infrastructure/postgres.py`; 89, 105, 117, 118, 138 sabit SQL + ayrı değer demeti, 76 paketteki `schema.sql` DDL'i; K4 ruff S608 temiz; K6 SQL metakarakter testi yeşil | Bugün K4, K5, K6; `day-04.md:56` |
| 34 | XSS: girdi doğrulama ve kaçışlama | Bekliyor (Gün 14) | Web arayüzü yok; madde uygulanır (`spec.md:92`) | `ROADMAP.md:38` |
| 35 | Sunucu tarafı yetki kontrolü (IDOR) | Uygulanamaz | `spec.md:93` "35 (hesap/rol yok)" | Bugün K10 |
| 53 | Prompt injection savunması | Bekliyor (Gün 13) | LLM çağrısı yok; madde uygulanır (`spec.md:92`) | `ROADMAP.md:37` |
| 54 | Agent max_steps ve bütçe sınırı | Uygulanamaz | `spec.md:93` "54-55 (agent yok)" | Bugün K10 |

Dağılım (9 Aralık, Gün 6 CI'ından sonra): 8 Geçti (1, 2, 4, 5, 6, 7, 11, 33), 2 Kısmi (3, 10), 4 Bekliyor (8, 9, 34, 53), 2 Uygulanamaz (35, 54). Kritik maddelerin hepsi geçmeden proje bitmiş sayılmaz; açık 6 madde Gün 12, 13, 14 ve 19'da kapanacak.

## Bugün çalıştırılan komutlar

Repo kökünde, HEAD `b6abfb3`. Ham çıktılar commit öncesi denetim sohbetinde gösterildi.

| # | Komut | Özet | Exit |
|---|---|---|---|
| K1 | `git rev-parse --short HEAD`; `git status --short` | `b6abfb3`; durum boş | 0 |
| K2 | `gitleaks version`; `gitleaks git -v --redact --no-banner .` | `8.30.1` (CI ile aynı); "49 commits scanned.", "no leaks found" | 0 |
| K3 | `git check-ignore -v .env .env.local`; `git status --short --ignored -- .env`; `git ls-files -- '.env*'` | `.gitignore:2:.env`, `.gitignore:3:.env.*`; `!! .env`; `.env.example` | 0 |
| K4 | `make check` | "All checks passed!" (2), "46 files already formatted", "Success: no issues found in 18 source files", "Contracts: 2 kept, 0 broken.", "97 passed, 14 deselected", kapsama %89,22 | 0 |
| K5 | `git grep -n "execute" -- src` | 6 satır, hepsi `infrastructure/postgres.py` (76, 89, 105, 117, 118, 138) | 0 |
| K6 | `uv run --env-file .env make test-integration` | "14 passed, 97 deselected" | 0 |
| K7 | `uv run --project tools/security --no-sync semgrep scan --config p/python --error --metrics off src tests` | "Ran 151 rules on 18 files: 0 findings."; "Files matching .semgrepignore patterns: 16" | 0 |
| K8 | `uv export --locked --no-default-groups --group dev --no-emit-project --format requirements-txt -o <scratchpad>/audit-requirements.txt`; `uv run --project tools/security --no-sync pip-audit -r <scratchpad>/audit-requirements.txt --disable-pip` | "Resolved 41 packages", 40 paket satırı; "No known vulnerabilities found" | 0 |
| K9 | `git ls-files -- spec.md AGENTS.md CLAUDE.md README.md`; `grep -n "FR-[0-9]* " spec.md` | dört dosya takipte; FR-1..FR-10 (`spec.md:26-35`) | 0 |
| K10 | `grep -n "Uygulanamaz" spec.md` | `spec.md:93` | 0 |

## Notlar

- Secret taraması yalnızca `gitleaks git` kipinde yapılır (Git nesnelerini, yani commit geçmişini tarar). `gitleaks dir` ve `--no-git` kipleri çalışma dizinindeki dosyaları okur, `.env` de buna dahildir; bu yüzden kullanılmaz.
- K2 "49 commits scanned" dedi; `git rev-list --count HEAD` 50 (merge 0, boş commit 0). Kök commit (`0b3d5cc`) ayrıca tarandı: `gitleaks git -v --redact --no-banner --log-opts="-1 0b3d5cc" .` "1 commits scanned.", "no leaks found", exit 0. Aynı bir eksik sayım 4 Aralık'ta da var (`127ad87`: rev-list 36, gitleaks 35). Nedeni belirlenmedi.
- K5 satır numaraları `day-04.md:56`'dakinden 4 küçük (80→76, 93→89, …), çünkü `StorageError` `ports.py`'ye taşındı (`19079c0`). Çağrı sayısı ve biçimi aynı.
- K3 `.env` içeriğini okumaz; yalnızca yolu Git kurallarıyla eşleştirir.
- (7 Aralık, bağımsız inceleme sonrası) Kabul 4 Geçti'den Kısmi'ye indirildi (orta 2); kabul 9'un kanıt metni düzeltildi (orta 1).
- Push sonrası gelecek ilk CI koşusu (HEAD `b6abfb3` veya sonrası) Gün 5 kapanışında `day-05.md`'ye yazılır.
- (8 Aralık, Gün 6) Kabul 4 yeniden değerlendirildi, Kısmi kaldı: orta 2'deki eksik giderildi (`ingest_law` karar dalları artık `tests/unit/test_ingest_service.py`'de, `1b6a936`; mutasyon kanıtı `day-06.md`; yerel `make check` HEAD `1be0ff4`'te 172 passed), ama madde testlerin CI'da çalışmasını da istiyor ve bu commit'ler push edilmedi. Push sonrası CI yeşilse Geçti yapılır.
- (9 Aralık, Gün 6 kapanış CI'ı) Kabul 4 Kısmi'den Geçti'ye alındı: Gün 6 commit'leri push edildi; CI #17 (`48048338661`, `c195e7d`) success. `check` işinde `make test`: 172 passed, 14 deselected, kapsama %94,39, `tests/unit/test_ingest_service.py` 6 test (karar dalları) geçti. Dağılım 7 Geçti / 3 Kısmi'den 8 Geçti / 2 Kısmi'ye. Kapsam: madde Gün 6 itibarıyla yazılmış domain bileşenlerini kapsar; retrieval (yalnızca port) ve generation gerçek bileşen içermediği için Gün 20'de yeniden bakılır.
