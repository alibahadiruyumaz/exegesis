# ROADMAP: 20 çalışma günü + 2 yedek gün

Varsayım: günlük 4-5 saat, toplam yaklaşık 90 saat. Süre tahmindir; gerçek hız Ali'nin zamanına, API ve hosting erişimine bağlıdır. Gün 1 başlangıç tarihi: 1 Aralık 2026 (sonraki günler iş günü sırasıyla ilerler, hafta sonları dinlenme).

## Standart gün
1. **Açılış (10 dk):** `STATUS.md` özeti, günün planı (plan modu), onay.
2. **İnşa (2-3 saat):** Claude üretir, Ali doğrular. Kod yazımı paralel ajanlara bölünmez.
3. **Doğrulama (30 dk):** `make check`; kırmızı varsa gün kapanmaz.
4. **Anlat testi (10 dk):** Günün konusunu Ali kendi cümleleriyle anlatır.
5. **Kapanış (10 dk):** commit, `STATUS.md`, `docs/handoff/day-NN.md`.

## Hafta 1: Temel ve veri
| Gün | Ne yapılır | Bitişte elde edilen | Kabul no | Anlat testi |
| --- | --- | --- | --- | --- |
| 1 | Repo açılışı, Claude Code ile ilk plan | README iskeleti, LICENSE, `.gitignore`, `.dockerignore`, `.env.example`, ilk commit; `spec.md` gözden geçirme | 2, 6, 7, 10, 14, 26 | Projeyi 3 cümleyle anlat; non-goals neden var |
| 2 | Araç zinciri ve CI | uv + lockfile, ruff, mypy, pytest, secret ve SAST taraması, yeşil CI, `/health`, `make check`, `/init` incelemesi, `reviewer` ajanı | 1, 4, 5, 11, 23, 24, 32 | CI'daki her adım neyi yakalar |
| 3 | Veri ve ayrıştırıcı | 3 kanun, kullanım koşulu kontrolü, madde ayrıştırıcı + fixture testleri, ADR-0001 | 17, 22, 25, 28 | Madde bazlı bölme neden; veri sürümü neden hash |
| 4 | Şema, parçalayıcı, ingest CLI | PostgreSQL + pgvector şeması, `exegesis ingest`, katmanlı yapı | 18, 33, 42, 43 | Parametrik sorgu SQL injection'ı neden önler |
| 5 | Hafta 1 denetimi | Kritik madde kontrolü, ilk bağımsız inceleme (yeni oturum), STATUS | 13 | Haftanın mimarisini çizerek anlat |

## Hafta 2: Retrieval ve eval
| Gün | Ne yapılır | Bitişte elde edilen | Kabul no | Anlat testi |
| --- | --- | --- | --- | --- |
| 6 | Altın set şeması, eval iskeleti | 15 doğrulanmış soru, retrieval-only eval, izlenebilirlik tablosu başlangıcı | 19, 56 | Altın set nedir; dev/test ayrımı neden |
| 7 | Baseline A: sabit bölme + vektör | İlk Recall@5 ve MRR, altın set 25 soru (ölçüm: 15 dev) | 56 | Embedding ve cosine benzerlik, Recall@k |
| 8 | B: madde bazlı + vektör | B sayıları, altın set 35 soru (ölçüm: 21 dev) | 56 | Parçalama retrieval'ı nasıl etkiler |
| 9 | C: hibrit (FTS + vektör + RRF) | C sayıları, altın set 45 soru (ölçüm: 27 dev), ADR-0002 | 28, 56 | FTS ve vektör farkı, RRF |
| 10 | Altın set dondurma + iyileştirme turu (yalnızca dev set) | Altın set 50 soru, dev 30 / test 20 dondurulur; A/B/C dev sette yeniden ölçülür; retrieval ayarları, hafta 2 denetimi | 13, 56 | Dev sete aşırı uyum nedir |

Altın set doğrulama yükü: Gün 6'da 15, Gün 7-9'da 10'ar, Gün 10'da 5 soru (toplam 50, yaklaşık 8 saat). Her parti yazılırken dev/test olarak etiketlenir (15: 9/6, her 10: 6/4, son 5: 3/2; toplam 30/20). Ara ölçümler yalnızca dev sorularında yapılır; test soruları Gün 16'ya kadar kullanılmaz (`spec.md` bölüm 8). Dev 30 = 24 cevaplanabilir + 6 cevaplanamaz, test 20 = 16 + 4. Her parti bu oranı yaklaşık korur, her partide en az 1-2 cevaplanamaz soru olur.

## Hafta 3: Üretim, API, güvenlik, test
| Gün | Ne yapılır | Bitişte elde edilen | Kabul no | Anlat testi |
| --- | --- | --- | --- | --- |
| 11 | LLM arayüzü, atıf doğrulayıcı, ret mantığı | Üretim modülü, sahte sağlayıcıyla testler, ADR-0003, kritik akış inceleme notu | 15, 17, 28 | Atıf doğrulayıcı neyi garanti eder, neyi etmez |
| 12 | API katmanı | `/ask`, merkezi hata yönetimi, request-id, JSON log + maskeleme, rate limit | 8, 9, 12, 16, 37, 38, 41 | Request-id ve log neden gerekli |
| 13 | Güvenlik turu | 10 prompt injection testi, paket gerçeklik kontrolü, Git geçmişi taraması, image taraması | 1, 3, 11, 36, 49, 53 | Prompt injection nasıl çalışır, savunmanın sınırı |
| 14 | Web arayüzü | Tek sayfa arayüz, güvenli render | 34 | XSS nedir |
| 15 | Test derinleştirme | Kapsama eşiği, mutation testi, piramit dengesi | 17, 20, 21, 22, 25 | Kapsama ile mutation skoru farkı |

## Hafta 4: Sonuçlar, yayın, belge, CV
| Gün | Ne yapılır | Bitişte elde edilen | Kabul no | Anlat testi |
| --- | --- | --- | --- | --- |
| 16 | Tam eval (LLM dahil) | Test seti üzerinde tek seferlik sonuç tablosu, farklı sağlayıcılı değerlendirici, ADR-0004 | 28, 57 | Faithfulness, değerlendirici yanlılığı, n sınırı |
| 17 | Prod Docker | Multi-stage, non-root, sabit etiket, kaynak limiti, image taraması | 45, 46, 47, 48, 49 | Multi-stage build neden |
| 18 | Yayın (plan B) ve demo; Ay 2 proje seçimi sohbeti | Demo videosu ve `docker compose up`; canlı deploy yok (`spec.md` bölüm 11) | 12 | Deploy hattı ve onay kapısı |
| 19 | Dokümantasyon | İngilizce README, mimari diyagram, izlenebilirlik tablosu, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, About/topics; stop-slop kontrolü | 10, 19, 27, 28, 29, 30, 31, 32 | ADR neden yazılır |
| 20 | Final denetim | `AUDIT.md`, bağımsız inceleme (yeni oturum), v1.0 etiketi, CV maddesi, mülakat kiti | tüm uygulanabilir | Projeyi 2 dakikada anlat, 5 zor soru |

Yedek günler: Gün 21-22.

## Gün kayarsa kesme sırası
1. Web arayüzü sadeleşir.
2. Deploy yerine demo videosu + `docker compose up`.
3. Mutation testi kapsamı daralır.
Kritik maddeler, eval ve belgeler kesilmez.

## Kritik riskler
- Altın set doğrulaması ertelenirse Gün 7-10 sayıları anlamsız olur.
- LLM API maliyeti ve hesabı (abonelikten ayrı faturalanır).
- Türkçe FTS kalitesi.
- Kapsam şişmesi (non-goals dışına çıkılmaz).
