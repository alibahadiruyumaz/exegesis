# PLAYBOOK: Her projede kullanılan çerçeve ve Claude Code kullanımı

Bu dosya projeden bağımsızdır; her yeni projenin `docs/` klasörüne kopyalanır.
Kaynak: Anthropic'in Claude Code dokümantasyonu (best practices, memory, subagents) ve Claude Destek merkezi makaleleri, Aralık 2026 itibarıyla. Özellikler değişebilir; şüphede resmî dokümana bak.

## 1. Çerçeve: 6 parça
1. **Kaynak dosyalar:** `spec.md`, `AGENTS.md`, `CLAUDE.md`, `ROADMAP.md`, `STATUS.md`, `docs/adr/`. Gerçek kaynak sohbet değil bu dosyalardır.
2. **Kapsam etiketleri ve kabul kriterleri:** Hangi maddelerin uygulanacağını belirler; kanıtsız madde "geçti" sayılmaz.
3. **Önce güvenlik ağı:** CI, test ve lint, kod büyümeden kurulur.
4. **Önce ölçüt:** Eval veya doğrulama tasarımı özelliklerden önce gelir.
5. **Günlük döngü:** açılış, plan, inşa, doğrulama, anlat testi, kapanış.
6. **Denetim:** belirli günlerde bağımsız, bağlamsız inceleme.

## 2. Proje Başlangıç Protokolü
1. Amaç ve hangi ilanlara hizmet ettiği
2. Kapsam etiketleri
3. `spec.md` (non-goals dahil)
4. `AGENTS.md` ve `CLAUDE.md`
5. Araç zinciri ve CI
6. Eval veya doğrulama tasarımı
7. En küçük çalışan dilim (önce uçtan uca iskelet, sonra genişletme)

## 3. Claude Code'u doğru kullanmak
- **Temel kısıt:** Bağlam penceresi sınırlıdır; dolunca Claude önceki talimatları unutabilir ve hata yapabilir. Kısa oturumlar, gün başına yeni oturum, uzayınca `/compact`, konu değişince `/clear`.
- **Dört faz:** keşfet (plan modu), planla, uygula, commit et. Plan modu Shift+Tab ile açılır, dosya değiştirmez; Ctrl+G planı editörde düzenletir. Değişikliği tek cümleyle anlatabiliyorsan plan atlanır.
- **Doğrulama yolu ver:** Her görevde test/lint komutunu söyle (`make check`). Hata varsa "kök nedeni çöz, hatayı bastırma" yaz.
- **Net prompt:** dosya, kısıt, kabul ölçütü, doğrulama komutu.
- **CLAUDE.md:** kısa tut, yalnızca her oturumda geçerli ve koddan çıkarılamayan bilgiler; kod gibi gözden geçir ve sadeleştir. CLAUDE.md bağlamdır, zorlayıcı yapılandırma değildir; kuralları testler, lint, CI ve gerekirse hook'lar zorlar. Yüklendiğini `/context` ile doğrula.
- **İzin modları:** Shift+Tab ile default, acceptEdits, plan arasında dönülür. Öğrenme döneminde default modda kal. İzin listesine yalnızca güvenli komutları ekle (`make check`, `git status`, `git diff`); `git push` asla.
- **Geri alma:** `/rewind`; sık commit.
- **Komutlar:** `/init` (CLAUDE.md üretir), `/plan`, `/model` (varsayılan Sonnet, karmaşık mimari ve zor hatalarda Opus), `/compact`, `/clear`, `/context`, `/cost`, `/usage` (plan limitleri), `/btw` (ana bağlamı kirletmeyen yan soru), `/rewind`, `/hooks`.
- **Alt ajanlar:** `.claude/agents/` altında Markdown dosyaları; kendi bağlamlarında çalışır ve özet döndürür. Yalnızca salt okunur araştırma ve inceleme için kullan (örn. `reviewer`); kodu paralel ajanlara bölme. Özel alt ajanlar CLAUDE.md'yi yüklediği için tam bağımsız inceleme yerine geçmez; final inceleme yeni ve boş oturumda yapılır.
- **Skills:** `.claude/skills/<ad>/SKILL.md`; tekrar eden işler için (`/gun-kapat`, `/denetim`).
- **Abonelik ve API:** Pro/Max planı Claude Code'u kapsar ve kullanım limitleri Claude ile paylaşılır (beş saatlik oturum ve haftalık limit). Sistem ortamında `ANTHROPIC_API_KEY` varsa Claude Code abonelik yerine API ücreti keser; projedeki LLM anahtarı bu yüzden `EXEGESIS_LLM_API_KEY` gibi proje özel adla yalnızca `.env`'de durur.

## 4. Yapmayacaklarımız
- Planı atlayıp "uygulamayı yaz" demek
- Test komutu vermeden "çalışıyor mu bak" demek
- Çıktıyı okumadan kabul etmek (diff'i kendi cümlelerinle anlatamıyorsan commit yok)
- CLAUDE.md'yi her şeyle doldurmak
- `.env` içeriğini veya anahtarları prompta yapıştırmak
- Kodu paralel ajanlara bölmek
- Sistem ortamına `ANTHROPIC_API_KEY` koymak

## 5. Gün 0 alıştırması (60-90 dk, Claude Code'u ilk kullanımda)
Boş bir deneme klasöründe, `slugify(text)` fonksiyonu üzerinde:
1. Klasörü aç, `/context` ile neyin yüklendiğine bak.
2. Plan modunda "bu klasörde ne var, `slugify(text)` için plan çıkar" yaz.
3. Planı onayla, testlerle yazdır, `pytest` çalıştır.
4. Testi kasıtlı kır, "kök nedeni bul" de; hatayı bastırırsa yakala.
5. `/btw` ile bir kavram sor, sonra `/cost` ve `/usage` bak.
6. `/rewind` ile bir adım geri dön, `/clear` ile sıfırla.
7. Yaptıklarını kendi cümlelerinle anlat.

## 6. Oturum devir sistemi
- Her Claude Code oturumu boş bağlamla başlar; kalıcı olan CLAUDE.md, `@` ile içe aktarılan dosyalar (AGENTS.md, STATUS.md) ve otomatik bellektir. Başka sohbetlerdeki bilgi kendiliğinden taşınmaz.
- Açılışta Claude'a şunu yazdır: "STATUS.md, ROADMAP.md ve spec.md'yi oku. Bana 5 satırda durumu özetle, bugünün planını plan modunda çıkar, onay iste."
- Kapanışta `/gun-kapat` (veya eşdeğer prompt): `STATUS.md` ve `docs/handoff/day-NN.md` güncellenir, bugün kapanan kabul maddeleri kanıtıyla yazılır, yarının açılış prompt'u hazırlanır.
- **Devir testi:** Yeni oturumda "non-goals neler, hangi kabul maddeleri uygulanmaz, yarın ne yapacağız?" sor. Cevap dosyalarla uyuşmuyorsa devir eksiktir.
