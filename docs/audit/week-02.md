# Hafta 2 denetimi: kritik maddeler

Tarih: 15 Aralık 2026 (Gün 10)
Denetlenen HEAD: `28d3fa5` (çalışma ağacı temiz). Denetim sırasında `origin/main`: `efdff2f`; push edilmemiş 13 commit. Sonradan push edildi: CI #55 (`17f304c`) success, #54 (`efdff2f`) success, #53 (`6be5251`) success.

Kaynak: `docs/audit/week-01.md` (16 kritik madde, aynı K1–K10 komutları). Kanıtı olmayan madde Geçti sayılmaz.

## (a) 16 kritik madde

| No | Madde (kısa) | Hafta 1 | Hafta 2 | Kanıt |
|---|---|---|---|---|
| 1 | Git geçmişinde secret yok | Geçti | Geçti | K2: 152 commit tarandı, "no leaks found", exit 0 |
| 2 | `.env` ignore'da, git'te yok | Geçti | Geçti | K3: `.gitignore:2`, `:3` eşleşti; `!! .env`; takipte yalnızca `.env.example` |
| 3 | Paket kaydı doğrulaması | Kısmi; Gün 13 | Kısmi; Gün 13 | Komut yok. Not: Hafta 1'den sonra `embedding` grubu (sentence-transformers, transformers, torch) eklendi; kayıt doğrulaması Gün 13'te |
| 4 | Domain birim testleri CI'da | Geçti | Geçti | K4 (yerel): 477 passed, 134 deselected, kapsama %90,01; K6: 122 passed. CI #55 (`17f304c`, `gh run view 49513837347`): iş `check` success, adım "Tests with coverage" success (`ci.yml:37-38`: `make test`); iş `integration` success, adım "Integration tests (PostgreSQL + pgvector)" success (`ci.yml:99`: `make test-integration`) |
| 5 | Linter ve tip denetimi yeşil | Geçti | Geçti | K4 (yerel): ruff, format (123 dosya), mypy (29 dosya), "Contracts: 2 kept, 0 broken". CI #55 (`17f304c`), iş `check`: "Lint (ruff)", "Forbid print (ruff T20)", "Format check (ruff)", "Type check (mypy)", "Layer contracts (import-linter)" adımlarının hepsi success (`.github/workflows/ci.yml:27-36`) |
| 6 | Test edilebilir spec | Geçti | Geçti | K9: `spec.md` takipte, FR-1..FR-10 (`spec.md:26-35`) |
| 7 | AGENTS.md / CLAUDE.md | Geçti | Geçti | K9: ikisi `git ls-files` çıktısında |
| 8 | Log maskeleme | Bekliyor (Gün 12) | Bekliyor (Gün 12) | Bu hafta yeniden aranmadı; K6 yeşil |
| 9 | Stack trace/dosya yolu yok | Bekliyor (Gün 12) | Bekliyor (Gün 12) | Bu hafta yeniden aranmadı; `src/exegesis/cli.py:229` açık notu `docs/handoff/day-10.md` "Sıradaki" |
| 10 | README | Kısmi; Gün 19 | Kısmi; Gün 19 | K9: `README.md` takipte; içeriği bu hafta okunmadı |
| 11 | SAST ve bağımlılık taraması | Geçti | Geçti (CI) | CI #55 (`17f304c`), iş `security`: adımlar "SAST (semgrep)" ve "Dependency audit (pip-audit)" success (`ci.yml:58-65`); semgrep 1.187.0, 151 kural, 29 dosya, 0 bulgu; pip-audit 2.10.1, "No known vulnerabilities found". Denetlenen küme: `uv export --locked --no-default-groups --group dev --no-emit-project` (yalnızca `dev` grubu ve ana bağımlılıklar: fastapi, psycopg[binary], pydantic, uvicorn ve geçişli bağımlılıkları). CI günlüğündeki 40 `paket==sürüm` satırının paket adları ile aynı komutun yerel çıktısındaki 40 paket adı karşılaştırıldı (15 Aralık; adlar küçük harfe çevrildi, `_` ve `.` `-` yapıldı): fark yok. `embedding` grubu (sentence-transformers, transformers, torch ve geçişli bağımlılıkları; `dev` kümesinde olmayan 48 paket) denetim kapsamında değil. "Resolved 89 packages" kilit dosyasının tamamıdır: `uv export --locked --all-groups --no-emit-project` 88 `==` satırı verir (40 `dev` kümesi + 48 yalnızca `embedding`), `--no-emit-project` olmadan çıktıda `-e .` (projenin kendisi) satırı da vardır, 88 + 1 = 89. Yerel: K8 temiz; K7 Windows'ta çıkış 2, semgrep sürümü CI ile aynı (1.187.0), neden belirlenmedi, Windows kaynaklı olduğu kanıtlanmadı. Açık işler: bkz. Açık işler (kabul 11) |
| 33 | Parametreli SQL | Geçti | Geçti | K5: 17 satır, hepsi `infrastructure/postgres.py`; SQL metinleri modül sabiti, değerler ayrı demet; tek dinamik kuruluş `postgres.py:195` vektör literali (`float()`); f-string ve `.format(` yok |
| 34 | XSS | Bekliyor (Gün 14) | Bekliyor (Gün 14) | Web arayüzü yok |
| 35 | IDOR | Uygulanamaz | Uygulanamaz | K10: `spec.md:93` |
| 53 | Prompt injection | Bekliyor (Gün 13) | Bekliyor (Gün 13) | LLM çağrısı yok |
| 54 | Agent max_steps | Uygulanamaz | Uygulanamaz | K10: `spec.md:93` |

Dağılım: 8 Geçti (1, 2, 4, 5, 6, 7, 11, 33), 2 Kısmi (3, 10), 4 Bekliyor (8, 9, 34, 53), 2 Uygulanamaz (35, 54).

## Açık işler (kabul 11)
- `p/python` kural kümesi uzak kayıttan çekiliyor ve sabitlenmemiş (151 kural: Hafta 1, yerel ve CI'da sayı aynı, kural kimlikleri karşılaştırılmadı); sabitleme kararı Ali'nin onayına bağlı.
- pip-audit kapsamı `embedding` grubunu (torch, transformers, sentence-transformers) içermiyor; kapsam kararı bekliyor (Gün 13 paket kaydı işiyle birlikte ele alınması önerilir; Ali onaylar).

## Bugün çalıştırılan komutlar

| # | Komut | Özet | Exit |
|---|---|---|---|
| K1 | `git rev-parse --short HEAD`; `git status --short` | `28d3fa5`; durum boş | 0 |
| K2 | `gitleaks git -v --redact --no-banner .` | `8.30.1`; "152 commits scanned", "no leaks found" | 0 |
| K3 | `git check-ignore -v .env .env.local`; `git status --short --ignored -- .env`; `git ls-files -- '.env*'` | `.gitignore:2:.env`, `.gitignore:3:.env.*`; `!! .env`; `.env.example` | 0 |
| K4 | `make check` | ruff, format 123 dosya, mypy 29 dosya, "Contracts: 2 kept, 0 broken", 477 passed, 134 deselected, kapsama %90,01 | 0 |
| K5 | `git grep -n "execute" -- src` | 17 satır, hepsi `infrastructure/postgres.py` | 0 |
| K6 | `uv run --env-file .env make test-integration` | "122 passed, 489 deselected"; sonrasında salt okunur SELECT (`exegesis`): laws 3, chunks 624, chunks_fixed 356 (beklenenle aynı) | 0 |
| K7 | `uv run --project tools/security --no-sync semgrep scan --config p/python --error --metrics off src tests` | KIRMIZI: "semgrep-core rule validation failed (SemgrepError)", "Failed to obtain target files from semgrep-core" | 2 |
| K8 | `uv export --locked --no-default-groups --group dev --no-emit-project --format requirements-txt -o <scratchpad>/audit-requirements.txt`; `uv run --project tools/security --no-sync pip-audit -r <scratchpad>/audit-requirements.txt --disable-pip` | 40 paket satırı; "No known vulnerabilities found" | 0, 0 |
| K9 | `git ls-files -- spec.md AGENTS.md CLAUDE.md README.md`; `grep -n "FR-[0-9]* " spec.md` | dört dosya takipte; FR-1..FR-10 | 0 |
| K10 | `grep -n "Uygulanamaz" spec.md` | `spec.md:93` | 0 |

K7 ham çıktı:

```
RPC subprocess failed: semgrep-core exited with code 1.
semgrep-core rule validation failed (SemgrepError)
RPC subprocess failed: semgrep-core exited with code 1.
RPC subprocess failed: semgrep-core exited with code 1.
[ERROR] Failed to obtain target files from semgrep-core
```

K7 ek denemeler (15 Aralık):
- İkinci koşu (aynı komut): aynı 5 satır, exit 2.
- `--debug` koşusu (`--config p/python --metrics off --debug src`), exit 2: "loaded 1 configs … with 0 errors and 923 missed rules" ve "running 151 rules from 1 config remote-registry_0" satırları görüldü; 151 kural `remote-registry_0`'dan 0 hatayla yüklendi. Ardından "semgrep-core rule validation failed (SemgrepError)" ("Failed to validate rule configuration at" geçici bir kural dosyası, `rule_id=None`). Hata, semgrep-core alt süreçlerinde tekrarlayan "Unix_error: Invalid argument socketpair" satırlarıyla birlikte görüldü.
- `--jobs 1` koşusu (komut Hafta 1 K7'den yalnızca `--jobs 1` ile ayrılır): aynı 5 satır, exit 2.
- `semgrep --version` (`tools/security`): `1.187.0`.
- Hafta 1'de aynı komut çalıştı ("Ran 151 rules on 18 files: 0 findings", exit 0; `week-01.md:22,43`); o gün semgrep sürümü kaydedilmedi. Hafta 1 notunda `p/python` sürümlenmediği yazar.
- Neden belirlenmedi; "socketpair" satırları ile kural doğrulama hatası arasındaki ilişki kanıtlanmadı. Yerel K7 açık iş; kabul 11 CI kanıtıyla Geçti (CI) (bkz. (a) tablosu, kabul 11).

## (b) Kabul 19, 28, 56, 13

| Kabul | Durum | Kanıt (dosya:satır) | Not |
|---|---|---|---|
| 19 | Kısmi (değişmedi) | İzlenebilirlik tablosu `spec.md:96-108`; FR-1, FR-2, FR-3, FR-8, FR-10 satırları dolu (`spec.md:99-101,106,108`); FR-4–FR-7 ve FR-9 boş (`spec.md:102-105,107`, kod henüz yok) | Satırlardaki dosya adlarının varlığı bu turda kontrol edilmedi |
| 28 | Geçti | `docs/adr/0001-madde-bazli-parcalama.md:3`, `docs/adr/0002-hibrit-arama-ve-embedding-modeli.md:3`, `docs/adr/0006-katmanlar-ve-depo-arayuzu.md:3`: üçünde `Durum: Accepted` | ADR-0003, -0004, -0005 dosyaları yok; `spec.md:113-115` ve `ROADMAP.md:35,44` bunları planlı olarak anar (Gün 11, Gün 16); alan adı `Durum`, ölçüt metni `Status` diyor |
| 56 | Geçti | Gün 9: `eval/reports/{fixed,article,hybrid}-dev-20261214T…-0dd6a76.{json,md}` (`4d80e3d`), sayılar `STATUS.md` "Doğrulama durumu", "Gün 9 sayıları" maddesi. Gün 10: `f844e42` (`efdff2f` raporları: `fixed-dev-20261215T082959Z`, `article-dev-20261215T083120Z`, `hybrid-dev-20261215T083211Z`), `59225d7` (`84464e8` raporları), `5cabf48` (`article-dev-20261215T091640Z-ecc5307`). Atıflar: `docs/adr/0002-hibrit-arama-ve-embedding-modeli.md:317`, `docs/adr/0006-katmanlar-ve-depo-arayuzu.md:165,192`. Geri alma doğrulaması: `docs/handoff/day-10.md` "ADR-0006 'Geri alma doğrulaması' kanıtı" (24 soruda `retrieved` farkı 0) | Common-22 kaydı: `docs/handoff/day-10.md` "Betikler ve kanıtlar (repo dışı kopyalar)" tablosu yalnızca `day10_common22.py` betiğini ve SHA-256'sını (`2204…902B`) kaydeder; betik repo dışında (`C:\dev\inceleme\`). Betik çıktısı (15 Aralık, `python -I`, yalnızca `eval/gold_set.jsonl` ve `eval/reports/*-efdff2f.json` okur): ortak 22 dev sorusunda A, B, C'nin Recall@5 ve MRR@5 değerleri Gün 9 sayılarıyla birebir aynı; ayrıntı `day-10.md` "Kabul 56: ortak 22 soru karşılaştırması". Betik repo dışında olduğundan yeniden üretim betik kopyasına bağlıdır. Test split ölçülmedi |
| 13 | Geçti | Emsal: Gün 5 kaydı `docs/handoff/day-05.md:45`; Gün 8 turu `63fbb6f..ebdccad`. Gün 10 turu: taze oturumda (`d7e250da-b361-4e74-b607-96c4b5eb933c`) salt okunur `reviewer` alt ajanı, `ebdccad..17f304c`. Bulgu: kritik/yüksek 0; orta 4 (1: satır atıfları, işlendi (`489ed25`); 2: ADR-0006:161 başlık listesi ön koşulu, Ali geriye dönük onayladı; 3: `spec.md` FR-3/FR-8 metni (`4d83c86`), Ali geriye dönük onayladı; 4: `test_retrieval_eval.py:80-81` kimlik testi, Gün 11'e); düşük 4 (5: `chunker.py:11` eski yorum; 6: ortak-22'de elle yazılmış Gün 9 değerleri; 7: "sonra" kaydında commit alanı yok; 8: `cli.py:229` `ValueError`, kayıtlı sınır veya Gün 11). Eşleşme tablosu: `docs/handoff/day-10.md` "Kabul 13: Gün 10 turu" | Sınırlama: reviewer repodaki handoff notlarını okudu, diff'in 3119–3120. satırları okunmadı, komut çalıştırmadı. Reviewer aralığı `17f304c`'de biter; `17f304c` sonrası commit'ler yalnızca belge değişikliğidir (`git diff --name-only 17f304c..HEAD`, 15 Aralık: yalnızca .md) ve bu turda incelenmedi. |
