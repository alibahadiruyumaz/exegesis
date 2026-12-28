# Gün 19 devir notu (kapandı, 28 Aralık 2026)

Gün 19: Dokümantasyon. Plan: `C:\dev\inceleme\day19-plan.md` (repo dışı).

## Commit'ler

| İş | Commit | Konu |
| --- | --- | --- |
| 1 | `0c2b1b2` | ADR-0003 `Accepted` |
| 2 | `972b23b` | Mimari diyagramı |
| 3 | `af21aa1` | İzlenebilirlik tablosu |
| 4a | `0447a90` | Retrieval gecikmesi |
| 4b | `bfeaa84` | `/ask` gecikmesi |
| 4c | `350cdc9` | `spec.md` §5 gecikme hedefleri |
| 5 | `87dde06` | `CONTRIBUTING.md` |
| ADR-0005 | `431f716` | Zengin domain modeli kararı |
| 6 | `6bad86c` | `CODE_OF_CONDUCT.md` |
| 7 | `f47e13b` | README yeniden yazıldı |
| 8 | yok | Demo videosu bağlantısı Gün 20'ye ertelendi |
| 9 | bu notun commit'i ve ondan önceki `spec.md` commit'i | Kapanış |

`f47e13b` push edildi; CI #122 (koşu 52250070429) success.

## Kabul tablosu

| No | Durum | Kanıt | Sınır |
| --- | --- | --- | --- |
| 10 | Geçti | `README.md` kurulum ve kullanım; temiz klon denemesi (`C:\dev\inceleme\day19-7-deneme.md`): image build, model indirme, ingest, `/health` ve `/ui/` 200; commit'li README denenen taslakla aynı (`diff` çıkış 0); README'deki üç `.doc` bağlantısından indirme çalışıyor (28 Aralık, Ali, tarayıcıda elle) | İndirilen bu dosyalardan kurulum yapılmadı; URL'den clone ve gerçek anahtarla soru denenmedi |
| 19 | Geçti | `spec.md` bölüm 12; denetim betiği `day19-3-audit.py`: `rows=22 ... problems=0`, çıkış 0 | Betik yol ve test adının varlığını denetler, "Durum" sütununun doğruluğunu denetlemez |
| 27 | Geçti | `spec.md` ve `README.md` Mermaid bloklarının `diff`'i çıkış 0; README'deki diyagram GitHub'da çiziliyor (28 Aralık, Ali, ekran görüntüsü) | |
| 28 | Geçti | `docs/adr/` altındaki 8 dosyanın 8'i `Durum: Accepted` | |
| 29 | Geçti | `gh repo view --json description,repositoryTopics`: açıklama dolu, 10 topic; girişler 28 Aralık (Ali, ekran görüntüsü) | |
| 30 | Geçti | `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`; iletişim adresine deneme e-postası ulaştı (28 Aralık, Ali) | Temiz klonda `uv sync --locked` ve `make check` adımları denenmedi |
| 31 | Geçti | `f47e13b`'ye kadar 291 commit konusunun tamamı Conventional Commits biçiminde | |
| 32 | Geçti | `README.md:3` rozet; rozet yeşil, tıklayınca Actions açılıyor (28 Aralık, Ali, giriş yapılmış oturumda); CI #122 success | Repo private olduğu için rozet girişsiz görünmüyor |

## Paket taraması (kabul 3)

28 Aralık, `f47e13b`. Betik `C:\dev\inceleme\day13\package_reality_check.py` (SHA-256 `eb67a21d30432ea431698ca96ee41e400498bda4b95f55beab852360b84076ef`, Gün 13 ile aynı). PyPI'ye ad ve sürüm, OSV'ye ad ve sürüm gitti; hash gönderilmedi. Çıktılar `C:\dev\inceleme\day19-paket\`: `package-reality-output.txt` (SHA-256 `d699c1ce43b99f3dcd3d498b860dfa799d1a0eaf521fc0454918c319e6a30172`), `package-reality-raw.json` (`9a76d26e75dd372841da8a73d211ac792076dcd95bb63e9ce38fe00a081bfdc1`). Çıkış 0; betik sorun bulsa da 0 döner, sonuç satırlardan okunur.

| Kilit | Satır | Sorunlu | Kontrol edilemeyen |
| --- | --- | --- | --- |
| `uv.lock` | 74 | 1 | 0 |
| `tools/security/uv.lock` | 85 | 0 | 0 |

- Sorunlu satır: `torch 2.15.0+cpu`. Kaynağı bilerek PyTorch CPU dizini (`pyproject.toml` `[tool.uv.sources]`, `8c39a56`). PyPI'de bu sürüm yok; betik bu durumda hash denetimine geçmeden döndüğü için kilitteki 16 dosyanın hash'leri hiçbir kaynakla karşılaştırılmadı.
- İkinci denetim (28 Aralık, Ali onayıyla): `https://download.pytorch.org/whl/cpu/torch/` adresine tek istek (yönlendirme kapalı, wheel indirilmedi). 16 dosya ad ve sha256 ile karşılaştırıldı: 16 eşleşen, 0 uyuşmayan, 0 bulunamayan; çıkış 0. `C:\dev\inceleme\day19-paket\`: `torch_hash_check.py` (SHA-256 `93e1acda68608d64a1424b28cce1a90c748d91a217041587acfcdb61e5256053`), `torch-index.html` (`1f147810b58e67dfb9419dc5965358393d675f2538ea9aa8689af3ba2aef09bf`), `torch-hash-output.txt` (`e3c9ab1ac51880a399136876a615999e54d252ab0d2d16f537dd37c097558822`).
- **Kabul 3 (Kritik): Geçti.** Sınır: hash'ler PyTorch dizininin yayımladığı değerle eşleşiyor, dosya içeriği incelenmedi.
- Araç kilidinde `MAL-` dışı OSV kaydı: `mcp 1.29.0` (5), `opentelemetry-api 1.37.0` (2), `wcmatch 8.5.2` (2; `GHSA-5fhc-4v76-7q52` Gün 13 kaydında yoktu). İncelenmedi; uygulamaya girmez.

## Anlat testi

"ADR neden yazılır": Geçti (28 Aralık, Ali, iki ek soruyla: ADR-0005'in gerekçesi ve yeniden açma koşulu; değişen kararda eski ADR'nin `Superseded` işaretlenip yeni ADR yazılması).

## Açık işler

- **Kabul 53 (Kritik):** 11 senaryo yalnız sahte modelle koşuyor. Gerçek model koşusu Gün 20'de karar bekliyor (API ücreti ve ayrı onay).
- **q008 bulgusu:** `/ask` cevabı 6502 md. 48/4'ü yanlış aktardı ("yöneltilmiş olması yeterlidir" yerine "ulaşmış olması") ve bilgilendirilmeyen tüketici için bir yıllık üst sınırı yazmadı. Atıf doğrulayıcı yalnız madde numarasına bakar. README "Limitations" bölümünde yazılı; ham cevap `C:\dev\inceleme\day19-4b-raw.jsonl`.
- **`Answer.__post_init__`:** değişmez kodda denetlenmiyor (ADR-0005). Ayrı kod işi; kabul 44 Kısmi.
- Ay 2 proje seçimi sohbeti yapılmadı (Gün 18'den).

## Gün 20 devri

- Repo public yapılmadan önce tüm Git geçmişinde gitleaks.
- `docs/context`, `BASLANGIC.md` ve kişisel veri taraması.
- CI loglarının taranması: repo public olunca eski Actions logları da görünür olabilir.
- Public olunca demo videosu yeniden yüklenip README'ye bağlanacak (iş 8).
- Kabul 53 için gerçek model koşusu kararı.
