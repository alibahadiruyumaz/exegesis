@AGENTS.md
@STATUS.md

## Claude Code'a özel kurallar

- Yeni modül, mimari değişiklik veya birden fazla dosyayı etkileyen iş için önce plan modunu kullan. Planı göster, onay bekle, onaydan sonra uygula.
- Tek cümleyle anlatılabilecek küçük düzeltmelerde plan gerekmez.
- Her görevin sonunda `make check` çalıştır (Gün 2'den sonra). Kırmızıysa görev bitmemiştir; hatayı bastırma, kök nedeni düzelt.
- Uzun referans dosyaları otomatik yüklenmez, ihtiyaç olduğunda oku: `spec.md`, `ROADMAP.md`, `docs/kabul-kriterleri.md`, `docs/PLAYBOOK.md`.
- Bir değişikliği yaptıktan sonra Ali'ye şunları açıkla (Türkçe): ne yaptın, neden böyle yaptın, alternatifi neydi, hangi teknik terim ne anlama geliyor.
- Gün kapanışında `STATUS.md` ve `docs/handoff/day-NN.md` dosyalarını güncelle, bugün kapanan kabul maddelerini kanıtıyla listele.
