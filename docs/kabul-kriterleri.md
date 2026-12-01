# PROJE KABUL KRİTERLERİ (Final)

Bu liste, 8 teknik dikkat etme listesinin birleşiminden (v2) türetilmiş ve Claude tarafından düzeltilmiş nihai sürümdür. 58 madde, 3 tabloya ayrılmıştır; numaralar tüm tablolarda tekil ve sabittir.

---

## 0. Nasıl kullanılır

1. **Proje başında kapsam etiketlerini işaretle.** Hangileri geçerli? Veritabanı, web arayüzü, kullanıcı hesabı/rol, Docker, deploy edilen backend, iş mantığı yoğun (CRUD değil), Java/JVM, Node.js, LLM, RAG, agent, MCP.
2. **Tablo 1** her projede uygulanır. **Tablo 2 ve 3**'teki bir madde yalnızca kapsam sütunundaki etiket projeye uyuyorsa uygulanır, uymuyorsa "Uygulanamaz" yazılır.
3. **Kritik maddeler (16 adet): 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 33, 34, 35, 53, 54.** Bunların hepsi geçmeden proje bitmiş sayılmaz.
4. **Denetim raporu formatı:** `No | Durum (Geçti / Kaldı / Uygulanamaz) | Kanıt (komut çıktısı veya dosya yolu)`. Kanıtı olmayan madde "Geçti" sayılmaz.
5. Önemli maddelerden kalanlar README'de veya spec.md'de gerekçesiyle belgelenir; İyi olur maddeleri sıradaki projeye ertelenebilir.

---

## 1. Tablo 1: Her projede uygulanacak maddeler (1-32)

| No | Madde | Alan | Nasıl doğrulanır (komut, araç veya gözle kontrol) | Öncelik | Kapsam | Kaynak liste |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Kaynak kodda, AI istemlerinde, Dockerfile içinde ve Git geçmişinde açık metin (hardcoded) API anahtarı, şifre ve hassas veri (secret) bulunmaması; sızan anahtarın iptal edilmesi (rotate) | Güvenlik & Secret Yönetimi | git-secrets, trufflehog veya gitguardian ile Git geçmişi dahil tarama yapılır; geçmişte sızıntı bulunursa ilgili anahtarın iptal edildiği doğrulanır (satırı silip yeni commit atmak yeterli değildir). | Kritik | Her proje | AI Kod Kontrolü, Docker Güvenlik, Yazılım Güvenliği (3 listede geçti) |
| 2 | .env dosyalarının versiyon kontrolüne (Git) ve Docker imajına girmesini önlemek için .gitignore ve .dockerignore yapılandırması | Güvenlik & Secret Yönetimi | .gitignore ve .dockerignore içinde .env girdisinin yer aldığı ve git status çıktısında görünmediği doğrulanır. | Kritik | Her proje | Docker Güvenlik, Yazılım Güvenliği (2 listede geçti) |
| 3 | AI ve dış kütüphane bağımlılıklarında var olmayan/zararlı paket yüklemesini (Slop Squatting / Supply Chain Attacks) önlemek için paket kaydı doğrulaması | Güvenlik & Secret Yönetimi | npm view <paket> veya PyPI kayıtları ve dependency-check / socket.dev komutuyla doğrulanır. | Kritik | Her proje | AI Kod Kontrolü, Yazılım Güvenliği (2 listede geçti) |
| 4 | İş mantığı ve kritik domain bileşenleri için birim (Unit) testlerin yazılmış ve otomatik CI hattında çalışıyor olması | Yazılım Testi & Kalite Güvence | pytest veya jest komutu çalıştırılarak tüm birim testlerin yeşil geçtiği doğrulanır. | Kritik | Her proje | Yazılım Test Rehberi (1 listede geçti) |
| 5 | CI/CD boru hattında kod birleştirilmeden önce otomatik Linter ve Tip Denetiminin (Type Check) hatasız geçmesi | Docker & CI/CD Yayın Süreci | npm run check, tsc --noEmit veya linter komutlarının CI çıktısında yeşil olduğu doğrulanır. | Kritik | Her proje | AI Kod Kontrolü, Docker Güvenlik (2 listede geçti) |
| 6 | AI geliştirmeden önce test edilebilir gereksinimleri içeren spesifikasyon (spec.md / PRD) dokümanı oluşturulması | Yapay Zeka & RAG / Agent Mimarisi | Proje dizininde spec.md veya requirements.md dosyasının varlığı ve içeriği gözle kontrol edilir. | Kritik | Her proje | AI Kod Kontrolü (1 listede geçti) |
| 7 | Proje genel kurallarını ve standartlarını içeren kalıcı AGENTS.md / CLAUDE.md / constitution.md dosyasının mevcut olması | Yapay Zeka & RAG / Agent Mimarisi | Proje dizininde AGENTS.md, CLAUDE.md veya constitution.md dosyasının varlığı gözle denetlenir. | Kritik | Her proje | AI Kod Kontrolü (1 listede geçti) |
| 8 | Log kayıtlarında şifre, token ve kişisel verilerin açık şekilde kalmaması için Sanitization (maskeleme) yapılması | Loglama, Hata Yönetimi & Production Readiness | Log dosyaları ve sanitizer testleri çalıştırılarak ham secret bulunmadığı doğrulanır. | Kritik | Her proje | Loglama & Hata Yönetimi, Yazılım Güvenliği (2 listede geçti) |
| 9 | Üretim istemci yanıtlarında dosya yolları ve Stack Trace metinlerinin sızdırılmaması | Loglama, Hata Yönetimi & Production Readiness | curl -i ile 500 hatası tetiklenir ve yanıt gövdesinde iç yapı detaylarının olmadığı doğrulanır. Mobil projelerde hata ekranlarının iç detay göstermediği kontrol edilir. | Kritik | Her proje | Loglama & Hata Yönetimi, Yazılım Güvenliği (2 listede geçti) |
| 10 | Depo ana dizininde projenin amacını, kurulum adımlarını ve kullanımını açıklayan net bir README.md bulunması | GitHub Repo & Dokümantasyon Kalitesi | README.md dosyasının varlığı, kurulum adımları ve çalışırlığı terminalde test edilir. | Kritik | Her proje | GitHub Repo Kalitesi (1 listede geçti) |
| 11 | Statik Kod Güvenlik Analizi (SAST) ve Bağımlılık Zafiyet Taraması (Snyk / Trivy / Semgrep) çalıştırma | Güvenlik & Secret Yönetimi | CI hattında trivy/snyk/semgrep tarama adımlarının yeşil geçtiği doğrulanır. | Kritik | Her proje | Yazılım Test Rehberi, Yazılım Güvenliği (2 listede geçti) |
| 12 | Tüm HTTP ve dış servis iletişiminde HTTPS ve sertifika doğrulama (TLS 1.2+) kullanımı (Pinning mobil projeler için isteğe bağlı) | Güvenlik & Secret Yönetimi | curl -v, TLS kontrol aracı veya HTTP istemci konfigürasyonu ile HTTPS ve TLS 1.2+ zorunluluğu doğrulanır. | Önemli | Her proje | Yazılım Güvenliği (1 listede geçti) |
| 13 | AI kod incelemesinde üretimi yapan ajan yerine bağımsız, taze oturumlu sıfır bağlamlı alt ajan (Adversarial Review) kullanılması | Yapay Zeka & RAG / Agent Mimarisi | Kod incelemesinin taze oturumda veya ayrı sub-agent ile çalıştırıldığı denetlenir. | Önemli | Her proje | AI Kod Kontrolü (1 listede geçti) |
| 14 | Ajanın kontrolden çıkmasını önlemek için yapılmayacak kısıtlamaların (Non-goals / Constraints) spesifikasyona yazılması | Yapay Zeka & RAG / Agent Mimarisi | Spesifikasyonda 'Non-goals' veya 'Constraints' bölümünün varlığı kontrol edilir. | Önemli | Her proje | AI Kod Kontrolü (1 listede geçti) |
| 15 | İş-kritik alanlarda (ödeme, kimlik doğrulama, veri silme) veri akışı ve yetkilendirmeler için inceleme notu PR açıklamasında var mı? | Temiz Mimari & Kod Yapısı | PR açıklamasında iş-kritik akış kontrolü yapıldığına dair onay notunun bulunması gözle denetlenir (Evet/Hayır). | Önemli | Her proje | AI Kod Kontrolü, Temiz Mimari Rehberi (2 listede geçti) |
| 16 | Uygulamada tüm hataları tek noktada yakalayan Merkezi Hata Yönetimi (Centralized Error Middleware) bulunması | Loglama, Hata Yönetimi & Production Readiness | Rota zincirinin sonunda merkezi hata yakalayıcı yazılımın aktifliği kod incelemesiyle doğrulanır. | Önemli | Her proje | Loglama & Hata Yönetimi (1 listede geçti) |
| 17 | Testlerde aşırı Mock kullanımından (Solitary Tests) kaçınılarak gerçek nesne ve durum doğrulaması (Sociable Tests) yapılması | Yazılım Testi & Kalite Güvence | Testlerde verify(mock) yerine assertEquals(expected, actual) ile durum doğrulandığı teyit edilir. | Önemli | Her proje | Yazılım Test Rehberi (1 listede geçti) |
| 18 | Tek Sorumluluk Prensibi (SRP) gereği metot ve sınıfların tek bir iş yapması ve kod kokularından arındırılması | Temiz Mimari & Kod Yapısı | Linter veya karmaşıklık (cyclomatic complexity) analiz komutunun temiz çıkması sağlanır. | Önemli | Her proje | Temiz Mimari Rehberi (1 listede geçti) |
| 19 | AI ile kod geliştirmede spec.md'deki her gereksinimin karşılığı olan test veya dosya eşleşme tablosu var mı? | Temiz Mimari & Kod Yapısı | Spesifikasyon ile test/kod dosya eşleşme tablosunun varlığı ve güncelliği gözle denetlenir (Evet/Hayır). | Önemli | Her proje | AI Kod Kontrolü (1 listede geçti) |
| 20 | Testlerin etkinliğini ve iddiasını doğrulamak için kasıtlı kod bozma ile Mutasyon Testi (Mutation Testing) uygulanması (AI'ın yazdığı testlerin gerçekten hata yakaladığını kanıtlayan tek madde) | Yazılım Testi & Kalite Güvence | Kodda bir koşul kasıtlı değiştirilip testlerin kırmızıya düşmesi veya stryker/mutmut komutu ile doğrulanır. | Önemli | Her proje | AI Kod Kontrolü, Yazılım Test Rehberi (2 listede geçti) |
| 21 | Test kapsama (coverage) raporu üretilmesi ve CI hattında minimum eşiğin (fail-under) tanımlanması; eşik değerinin gerekçesiyle spec.md'de yazılması | Yazılım Testi & Kalite Güvence | pytest --cov, jest --coverage veya Kover/JaCoCo raporunun üretildiği; eşiğin altında kalındığında CI hattının kırmızıya düştüğü doğrulanır. | Önemli | Her proje | Yazılım Test Rehberi (1 listede geçti) |
| 22 | Test dağılımının piramit biçiminde olması: birim testler sayıca en çok, entegrasyon testleri orta, E2E/UI testleri en az | Yazılım Testi & Kalite Güvence | Test türleri ayrı klasör veya etiketle sayılır (örn. pytest --collect-only -q, jest --listTests); birim > entegrasyon > E2E sıralaması doğrulanır. | Önemli | Her proje | Yazılım Test Rehberi (Sık Yapılan Hatalar) |
| 23 | Bağımlılık sürümlerini sabitleyen lockfile'ın (package-lock.json, yarn.lock, poetry.lock, uv.lock, gradle.lockfile) depoda bulunması ve CI kurulumunun lockfile'dan yapılması | Docker & CI/CD Yayın Süreci | Depoda lockfile'ın varlığı ve CI'da npm ci, uv sync --locked veya eşdeğer komutun kullanıldığı kontrol edilir. | Önemli | Her proje (bağımlılığı olan) | Kaynak dışı (Claude eklemesi) |
| 24 | Kod tabanında ham konsol komutlarının (console.log / System.out.println / print) kullanımının yasaklanması | Loglama, Hata Yönetimi & Production Readiness | JS/TS: grep -rn "console.log" src/; Python: grep -rn "print(" src/ (CLI betikleri hariç); Kotlin: grep -rn "println" src/ komutlarının sıfır sonuç verdiği ve loglama kütüphanesinin kullanıldığı doğrulanır. | Önemli | Her proje (Node.js: console.log yasak; Python: logging; Kotlin: SLF4J/Timber) | Loglama & Hata Yönetimi (1 listede geçti) |
| 25 | İş kuralını açıkça ifade eden test metot isimlendirme standartlarına (should_do_x_when_y) uyulması | Yazılım Testi & Kalite Güvence | Test metot isimlerinin iş senaryolarını açıklar formatta olduğu kontrol edilir. | İyi olur | Her proje | Yazılım Test Rehberi (1 listede geçti) |
| 26 | Projede açık kaynak kullanım lisansı (LICENSE) dosyasının bulunması | GitHub Repo & Dokümantasyon Kalitesi | Proje ana dizininde LICENSE dosyasının bulunup bulunmadığı kontrol edilir. | İyi olur | Her proje | GitHub Repo Kalitesi (1 listede geçti) |
| 27 | Sistem mimarisini açıklayan güncel bir Mimari Diyagram (Mermaid / PNG) bulunması | GitHub Repo & Dokümantasyon Kalitesi | README veya docs/ klasöründe mimari diyagram dosyasının varlığı gözle denetlenir. | İyi olur | Her proje | GitHub Repo Kalitesi (1 listede geçti) |
| 28 | Kritik mimari kararların kayıt altına alındığı Mimari Karar Kayıtları (ADR) dokümantasyonu yapılması | GitHub Repo & Dokümantasyon Kalitesi | docs/adr/ veya docs/decisions/ altında NNNN-baslik.md dosyalarının varlığı ve her kayıtta Status alanının (Proposed / Accepted / Superseded) bulunduğu kontrol edilir. | İyi olur | Her proje | GitHub Repo Kalitesi (1 listede geçti) |
| 29 | GitHub Repo başlığında kısa açıklama (About/Description) ve ilgili teknoloji etiketlerinin (topics) eklenmesi | GitHub Repo & Dokümantasyon Kalitesi | Repo ana sayfasında About bölümünün ve teknoloji etiketlerinin varlığı kontrol edilir. | İyi olur | Her proje | GitHub Repo Kalitesi (1 listede geçti) |
| 30 | Katkı sağlama rehberi (CONTRIBUTING.md) ve Davranış Kuralları (CODE_OF_CONDUCT.md) belgelerinin eklenmesi | GitHub Repo & Dokümantasyon Kalitesi | Proje ana dizininde CONTRIBUTING.md ve CODE_OF_CONDUCT.md dosyaları denetlenir. | İyi olur | Her proje | GitHub Repo Kalitesi (1 listede geçti) |
| 31 | Git geçmişinde değişikliği açıklayan anlamlı commit mesajlarının kullanılması (Conventional Commits önerilir) | GitHub Repo & Dokümantasyon Kalitesi | git log --oneline ile son 20 commit incelenir; 'fix', 'update', 'asdf' gibi açıklamasız mesaj bulunmadığı doğrulanır. | İyi olur | Her proje | GitHub Repo Kalitesi (1 listede geçti) |
| 32 | README'de projenin CI durum rozetinin (build status) bulunması ve rozetin yeşil olması | GitHub Repo & Dokümantasyon Kalitesi | README'nin üst kısmında rozetin göründüğü ve tıklanınca GitHub Actions çalıştırma sonucuna gittiği gözle kontrol edilir. | İyi olur | Her proje | Kaynak dışı (Claude eklemesi) |

---

## 2. Tablo 2: Koşullu kapsam maddeleri (33-52)

| No | Madde | Alan | Nasıl doğrulanır (komut, araç veya gözle kontrol) | Öncelik | Kapsam | Kaynak liste |
| --- | --- | --- | --- | --- | --- | --- |
| 33 | Veritabanı erişimlerinde hazırlıklı ifadeler (Parameterized Queries / ORM) ile SQL Injection koruması | Güvenlik & Secret Yönetimi | Kod analizinde ham SQL sorgularının parametreli yazıldığı doğrulanır. | Kritik | Veritabanı kullanan projeler | Yazılım Güvenliği (1 listede geçti) |
| 34 | Kullanıcıdan gelen verilerin sunucuda doğrulanması ve arayüze basılırken kaçışlanması (escape); XSS'e açık ham HTML ekleme yöntemlerinin kullanılmaması | Güvenlik & Secret Yönetimi | grep -rn dangerouslySetInnerHTML ve grep -rn innerHTML komutlarıyla ham HTML ekleme noktalarının bulunmadığı ya da sanitize edildiği doğrulanır; `<script>alert(1)</script>` girdisiyle test yapılır. | Kritik | Web arayüzü olan projeler | Yazılım Güvenliği (v2'de prompt injection ile birleşikti, ayrıldı) |
| 35 | Sunucu tarafında her istekte oturum ve yetki kontrolü yapılması; yetkilendirmenin yalnızca istemcide (UI) bırakılmaması (Broken Access Control / IDOR) | Güvenlik & Secret Yönetimi | Başka kullanıcıya ait bir kaynağın ID'si ile ve yetkisiz rolle atılan isteklerin 403/404 döndüğü otomatik testle doğrulanır; kimlik doğrulaması olmayan açık uç nokta kalmadığı rota listesi ve kod incelemesiyle kontrol edilir. | Kritik | Kullanıcı hesabı veya rol içeren projeler | Yazılım Güvenliği, AI Kod Kontrolü, Yapay Zeka Rehberi, Yazılım Test Rehberi (v2 kaynak taramasına göre 4 listede geçti) |
| 36 | Üretim ortamında hassas verilerin (secrets) ortam değişkenleri (ENV) yerine şifrelenmiş kasa (AWS Secrets Manager / Vault / Docker Secrets) üzerinden yönetilmesi | Güvenlik & Secret Yönetimi | Sunucu konfigürasyonunda veya KMS/Vault entegrasyon kodunda sırların dinamik çekildiği doğrulanır. | Önemli | Deploy edilen backend | Docker Güvenlik, Yazılım Güvenliği (2 listede geçti) |
| 37 | Dağıtık sistemlerde isteklerin uçtan uca takibi için İstek Bazlı Korelasyon ID (X-Request-ID) kullanımı | Loglama, Hata Yönetimi & Production Readiness | HTTP yanıt header'larında X-Request-ID varlığı ve log aramasında izlenebilirlik denetlenir. | Önemli | Deploy edilen backend (Mobil projelerde uygulanmaz) | Loglama & Hata Yönetimi (1 listede geçti) |
| 38 | Serbest metin yerine arama ve indekslemeye uygun Yapılandırılmış JSON Formatında Loglama yapılması | Loglama, Hata Yönetimi & Production Readiness | Log dosyasından alınan örnek satırın jq . komutundan başarıyla geçtiği doğrulanır. | Önemli | Deploy edilen backend | Loglama & Hata Yönetimi (1 listede geçti) |
| 39 | Yeniden deneme (Retry) mekanizmalarında mükerrer işlem riskini önlemek için Idempotency Anahtarı kullanımı | Loglama, Hata Yönetimi & Production Readiness | Aynı idempotency anahtarıyla atılan ikinci POST isteğinde çift kayıt oluşmadığı test edilir. | Önemli | Deploy edilen backend | Loglama & Hata Yönetimi, AI Kod Kontrolü (2 listede geçti) |
| 40 | CI/CD hattında canlıya yayılım öncesinde manuel onay kapısının (Manual Approval Gate) bulunması | Docker & CI/CD Yayın Süreci | CI pipeline dosyasında prod dağıtımı öncesi manual_approval: true adımı kontrol edilir. | Önemli | Deploy edilen backend | Yazılım Test Rehberi (1 listede geçti) |
| 41 | Yakalanmayan programcı hatalarında süreci güvenle sonlandıran 'Log and Die' stratejisi ve Supervisor (PM2/K8s) kullanımı | Loglama, Hata Yönetimi & Production Readiness | uncaughtException dinleyicisinin süreci kapattığı ve supervisor'ın otomatik restart attığı test edilir. | Önemli | Node.js (Python: sys.exit/log, Kotlin: exitProcess; Mobil projelerde uygulanmaz) | Loglama & Hata Yönetimi (1 listede geçti) |
| 42 | Katmanlı mimaride bağımlılık yönünün daima içe (Domain/Core katmanına) doğru olması ve dış çerçevelere bağımlı olunmaması | Temiz Mimari & Kod Yapısı | Mimari kural aracıyla iç katmanların dışa bağımlı olmadığı doğrulanır: ArchUnit (Java/Kotlin), import-linter (Python), dependency-cruiser (TypeScript/React Native). | Önemli | İş mantığı yoğun projeler (basit CRUD hariç) | Temiz Mimari Rehberi (1 listede geçti) |
| 43 | SOLID prensiplerinden Bağımlılıkların Tersine Çevrilmesi (Dependency Inversion) ve Arayüz Sahipliğinin üst katmanda olması | Temiz Mimari & Kod Yapısı | Arayüzlerin (Interface) Infrastructure yerine UseCase/Domain katmanında tanımlandığı kontrol edilir. | Önemli | İş mantığı yoğun projeler (basit CRUD hariç) | Temiz Mimari Rehberi (1 listede geçti) |
| 44 | İş kurallarının DTO veya UI katmanına sızdırılmayıp Rich Domain Model içinde kapsüllenmesi (Encapsulation) | Temiz Mimari & Kod Yapısı | Entity sınıflarında validasyon mantığı ve constructor kontrollerinin varlığı doğrulanır. | Önemli | İş mantığı yoğun projeler (basit CRUD hariç) | Temiz Mimari Rehberi (1 listede geçti) |
| 45 | Dockerfile içerisinde root yetkili kullanıcı yerine non-root bir çalıştırma kullanıcısının (USER appuser) tanımlanması | Docker & CI/CD Yayın Süreci | Dockerfile içinde USER satırı ve docker exec whoami komutu ile root olunmadığı doğrulanır. | Önemli | Docker kullanan projeler | Docker Güvenlik Rehberi (1 listede geçti) |
| 46 | Taban imajlarda 'latest' etiketi yerine spesifik ve sabit sürüm etiketlerinin (ör. python:3.13-slim) kullanılması | Docker & CI/CD Yayın Süreci | Dockerfile FROM satırlarında spesifik versiyon etiketlerinin varlığı kontrol edilir. | Önemli | Docker kullanan projeler | Docker Güvenlik Rehberi (1 listede geçti) |
| 47 | Üretim konteyner boyutunu küçültmek ve derleme bağımlılıklarını arındırmak için Çok Aşamalı Derleme (Multi-Stage Build) kullanılması | Docker & CI/CD Yayın Süreci | Dockerfile içinde birden fazla FROM satırı ve COPY --from=builder varlığı kontrol edilir. | Önemli | Docker kullanan projeler | Docker Güvenlik Rehberi (1 listede geçti) |
| 48 | Konteynerler için bellek ve CPU kaynak limitlerinin (Memory & CPU limits) ve restart politikasının tanımlanması | Docker & CI/CD Yayın Süreci | docker inspect veya compose dosyasında mem_limit ve cpus parametreleri doğrulanır. | Önemli | Docker kullanan projeler | Docker Güvenlik Rehberi (1 listede geçti) |
| 49 | Docker imajlarının güvenlik zafiyetlerine karşı otomatik taranması (Trivy / Docker Scout) | Docker & CI/CD Yayın Süreci | CI akışında trivy image komutunun çalıştığı ve kritik açık bulunmadığı doğrulanır. | Önemli | Docker kullanan projeler | Docker Güvenlik Rehberi (1 listede geçti) |
| 50 | Entegrasyon testlerinde sahte DB (H2) yerine gerçek veritabanı konteynerleri (TestContainers) kullanılması | Yazılım Testi & Kalite Güvence | Entegrasyon testleri çalışırken TestContainers/Docker üzerinde SQL sorgularının koştuğu doğrulanır. | Önemli | Sadece Java/JVM (Kotlin backend dahil) | Yazılım Test Rehberi (1 listede geçti) |
| 51 | Katmanlar arası mimari bağımlılık sınırlarını denetleyen Mimari Birim Testlerinin (ArchUnit / Semgrep) tanımlı olması | Yazılım Testi & Kalite Güvence | ArchUnit veya semgrep kural komutları çalıştırılarak katman ihlali olmadığı doğrulanır. | Önemli | Sadece Java/JVM (Kotlin backend dahil) | AI Kod Kontrolü, Yazılım Test Rehberi (2 listede geçti) |
| 52 | Asenkron testlerde sabit bekleme (Thread.sleep) yerine esnek bekleme kütüphanelerinin (Awaitility) kullanılması | Yazılım Testi & Kalite Güvence | Kod deposunda Thread.sleep yerine await().until(...) kullanıldığı doğrulanır. | Önemli | Sadece Java/JVM (Kotlin backend dahil) | Yazılım Test Rehberi (1 listede geçti) |

---

## 3. Tablo 3: AI ürün özellikleri (53-58)

Bu tablo, projenin kendi içinde LLM, RAG, agent veya MCP kullanması durumunda geçerlidir. AI ile geliştirme sürecine ait maddeler (spec.md, AGENTS.md, bağımsız inceleme vb.) Tablo 1'dedir.

| No | Madde | Alan | Nasıl doğrulanır (komut, araç veya gözle kontrol) | Öncelik | Kapsam | Kaynak liste |
| --- | --- | --- | --- | --- | --- | --- |
| 53 | LLM istemlerine giren kullanıcı girdilerinde Prompt Injection saldırılarına karşı girdi doğrulama ve sanitasyon yapılması | Güvenlik & Secret Yönetimi | Prompt injection test senaryoları (örn. önceki talimatları yok say benzeri girdiler) çalıştırılır ve modelin sistem talimatını ihlal etmediği doğrulanır. | Kritik | LLM kullanan projeler | Yapay Zeka Rehberi, Yazılım Güvenliği (2 listede geçti) |
| 54 | AI agent döngülerinde maksimum adım limiti (Recursion Depth / Max Steps) ve harcama bütçesi kısıtının tanımlanması | Yapay Zeka & RAG / Agent Mimarisi | Orkestrasyon konfigürasyonunda max_steps ve budget parametrelerinin varlığı kontrol edilir. | Kritik | AI Agent kullanan projeler | Yapay Zeka Rehberi, Üretim Kontrol Listesi (2 listede geçti) |
| 55 | Ajanın durdurulması gerektiğinde tüm sistemi kapatmadan süreci kesen Acil Durum Durdurma Anahtarının (Kill Switch) bulunması | Yapay Zeka & RAG / Agent Mimarisi | Pano veya API üzerinden Kill Switch tetiklendiğinde servisin anında durduğu test edilir. | Önemli | AI Agent kullanan projeler | Yapay Zeka Rehberi, Üretim Kontrol Listesi (2 listede geçti) |
| 56 | RAG sistemlerinde bilgi getirme (Retrieval) performansının Top-K Precision/Recall veya MRR/NDCG metrikleriyle ölçülmesi | Yapay Zeka & RAG / Agent Mimarisi | Değerlendirme betiğinde retrieval doğruluk skoru çıktısının alındığı kontrol edilir. | Önemli | RAG kullanan projeler | Yapay Zeka Rehberi (1 listede geçti) |
| 57 | RAG ve LLM yanıtlarının anlamsal doğruluğu için LLM-as-a-judge / RAGAS değerlendirmesinin yapılması | Yapay Zeka & RAG / Agent Mimarisi | RAGAS veya LLM-as-a-judge metrik çıktı raporunun varlığı kontrol edilir. | Önemli | RAG kullanan projeler | Yapay Zeka Rehberi (1 listede geçti) |
| 58 | MCP tool'larının açık bir JSON şemasıyla (ad, açıklama, parametre tipleri) tanımlanması ve geçersiz parametreyle çağrıldığında tool'un hata döndürmesi | Yapay Zeka & RAG / Agent Mimarisi | Tool şema dosyası incelenir; geçersiz parametreyle tool çağıran bir test yazılır ve hata yanıtı döndüğü doğrulanır. | Önemli | MCP kullanan projeler | Yapay Zeka Rehberi (elenen maddenin doğrulanabilir yeniden yazımı) |

---

## 4. Elenen Maddeler (Doğrulanamayan Kriterler)

1. **"Basit CRUD uygulamalarında aşırı mimari (Overengineering) yapılmaması"** (*Temiz Mimari Rehberi*)
   - **Elenme Nedeni**: "Aşırı mühendislik" kişiden kişiye değişen öznel bir değerlendirmedir; komut, linter veya dosya varlığıyla evet/hayır doğrulanamaz. Konu, kapsam koşuluyla çözüldü: madde 42-44 basit CRUD projelerinde uygulanmaz.
2. **"MCP Stateful Oturum Yapısının Korunması"** (*Yapay Zeka Rehberi*)
   - **Elenme Nedeni**: Orijinal doğrulama ifadesi soyuttu. Doğrulanabilir hali madde 58 olarak yeniden yazıldı (tool şeması ve geçersiz parametre testi).

---

## 5. Çelişkiler ve Teknik Değerlendirme

1. **Satır Satır Kod Okuma vs. Otomatik Guardrail ve Mütasyon Testi** (*AI Kod Kontrolü*)
   - **Değerlendirme**: Otomatik guardrail ve mütasyon testleri insan ölçekleme sınırlarını aşmada etkilidir; ancak güvenlik (XSS/Authorization), finans ve veri silme akışlarında satır satır insan incelemesi yapılması daha güvenilirdir çünkü otomatik testler mantıksal yetkilendirme ve iş akışı açıklarını gözden kaçırabilir.
2. **Gizli Bilgilerin (Secrets) Çalışma Anında Aktarılması (-e/ENV vs. Docker Compose Secrets)** (*Docker Güvenlik Rehberi*)
   - **Değerlendirme**: Docker Compose Secrets veya şifreli kasa (Vault/KMS) kullanımı daha güvenilirdir çünkü `-e` ile aktarılan ENV değişkenleri `docker inspect` çıktılarında ve çökme raporlarında düz metin olarak açığa çıkar.
3. **Taban İmaj Seçimi (Alpine vs. Slim)** (*Docker Güvenlik Rehberi*)
   - **Değerlendirme**: Python/Node gibi dinamik dillerde Slim imajlar (ör. `python:3.13-slim`) kullanmak daha güvenilirdir çünkü Alpine üzerindeki `musl libc` ile C-extension kütüphaneleri arasında yaşanan beklenmeyen çalışma zamanı uyumsuzluklarını önler.
4. **Profil README Görselliği (Rozet Kalabalığı vs. Sade Yapı)** (*GitHub Repo Kalitesi*)
   - **Değerlendirme**: Sade README daha güvenilirdir çünkü işe alım uzmanları ve mimarlar 10-20 saniyede adayın gerçek projelerini ve teknik derinliğini görmek ister; tek istisna proje README'sindeki tek bir CI durum rozetidir (madde 32), çünkü çalışan bir pipeline'ın kanıtıdır.
5. **ADR'lerde Status (Durum) Alanının Zorunluluğu** (*GitHub Repo Kalitesi*)
   - **Değerlendirme**: Status alanını (Proposed/Accepted/Superseded) zorunlu tutmak daha güvenilirdir çünkü kararın yürürlükte mi olduğu yoksa terk mi edildiği bilinmeden mimari geçmiş takip edilemez.
6. **Küçük / CRUD Uygulamalarında Clean Architecture Kullanımı** (*Temiz Mimari Rehberi*)
   - **Değerlendirme**: Basit CRUD projelerinde katman sayısını az tutan (Flat/Feature-Folder) yapı daha güvenilirdir çünkü 4 katmanlı Clean Architecture iş mantığı olmayan projelerde gereksiz DTO/Mapper kalabalığı ve bakım maliyeti yaratır. Bu karar kapsama yansıtıldı: madde 42, 43 ve 44 yalnızca iş mantığı yoğun projelerde uygulanır.
7. **Hata Yönetiminde Exception vs. Result Pattern** (*Temiz Mimari Rehberi*)
   - **Değerlendirme**: Kaynaktaki "exception pahalıdır" gerekçesi abartılıdır; Python'da exception kullanımı idiomatiktir, Kotlin ve TypeScript'te Result tercihi ekip kararıdır. Karar: listede bu yönde bir madde yoktur, projenin dili ve ekosistemi kuralı belirler, önemli olan tutarlılık ve merkezi hata yönetimidir (madde 16).
8. **Entegrasyon Testlerinde Veri Tabanı Seçimi (H2 In-Memory vs. TestContainers/Docker)** (*Yazılım Test Rehberi*)
   - **Değerlendirme**: TestContainers (gerçek Docker veritabanı) kullanımı daha güvenilirdir çünkü H2 in-memory veritabanı üretimdeki PostgreSQL/MySQL'in SQL lehçesini (dialect), JSON indekslerini ve kilit mekanizmalarını birebir simüle edemez ve sahte bir güvenlik hissi yaratır.
9. **Test Kapsama Hedefi (%80-%90 hedef vs. kibir metriği)** (*Yazılım Test Rehberi*)
   - **Değerlendirme**: Kapsama tek başına test kalitesini ölçmez (assertion'sız test de satırı kapsar), bu yüzden madde 21 eşiği hedef değil taban olarak (fail-under) tanımlar ve kalite mutation testing ile (madde 20) denetlenir. Sayısal eşik üzerinde kaynaklar uzlaşmadığı için bu karar Claude'a aittir.

---

## 6. Sık Yapılan Hatalar (Top 10)

Yüklenen 8 listeden derlenen ve yazılım projelerinde en sık karşılaşılan 10 kritik teknik hata aşağıdadır:

1. **Hardcoded Secret Kullanımı ve Git Geçmişinde Bırakmak**: API anahtarlarını veya DB şifrelerini koda/Dockerfile'a yazmak, sızdığında ise sadece satırı silip yeni commit atmak (secret Git geçmişinde kalmaya devam eder).
2. **Boş Catch/Except Blokları ile Hataları Gizlemek**: Yakalanan istisnaların içini boş bırakarak sisteme dair arızaları gizlemek ve hata ayıklamayı imkansız kılmak.
3. **Üretim Hata Sayfalarında Stack Trace Sızdırmak**: HTTP 500 yanıtlarında istemciye sunucu dosya yollarını ve kütüphane sürümlerini açığa çıkarmak.
4. **Konteyneri Root Kullanıcısı ile Çalıştırmak**: Dockerfile içinde `USER` tanımlamayarak uygulamanın konteyner içinde root yetkisiyle çalışmasına izin vermek.
5. **AI'ya Belirsiz İstemler Verip Çıktıyı İncelemeden Onaylamak**: "Bana X özelliğini yaz" diyerek spesifikasyon olmadan kod ürettirmek ve ajanın yazdığı testlerin doğruluğunu (mütasyon testi yapmadan) varsaymak.
6. **Loglara Parola ve Kişisel Veri Yazmak (Sanitization Eksikliği)**: Kullanıcı şifrelerini, API token'larını veya ham HTTP istek gövdelerini temizlemeden loglara kaydetmek.
7. **Ters Piramit (Ice Cream Cone) Test Mimarisi Kurmak**: Hızlı birim testler yerine yavaş, kararsız (flaky) ve pahalı E2E/UI testlerine bağımlı kalmak.
8. **Yetkilendirme Kontrolünü Yalnızca İstemcide (UI) Yapmak**: Sunucu tarafında her istek için oturum ve yetki kontrolü yapmayarak IDOR açıklarına davetiye çıkarmak.
9. **Idempotency Anahtarı Olmadan Retry (Yeniden Deneme) Yapmak**: Ağ hatalarında yeniden deneme mekanizması kurarken yinelenebilirlik anahtarı kullanmayarak mükerrer işlem/çift tahsilat riski yaratmak.
10. **.gitignore ve Bağımlılık Dosyalarını (requirements.txt/package.json) Unutmak**: Geçici dosyaları ve `node_modules` klasörünü depoya sürmek, projeyi çalıştıracak bağımlılık listesini ise eklememek.

---

## 7. v2'den Final'e Değişiklik Özeti

- **Yapı:** Tek tablo yerine 3 tablo; numaralar 1-58 olarak sıfırlandı (v2 numaraları geçersizdir).
- **Yeni maddeler (8):** XSS (v2'de prompt injection ile birleşikti, ayrıldı), sunucu tarafı yetkilendirme, test kapsama eşiği, test piramidi, lockfile, commit mesajları, CI durum rozeti, MCP tool şeması. Lockfile ve CI rozeti kaynak dışı Claude eklemesidir.
- **Kapsam:** JSON loglama Deploy edilen backend'e; SQL Injection veritabanı kullananlara; XSS web arayüzü olanlara; mimari maddeleri (42-44) basit CRUD hariç iş mantığı yoğun projelere indirildi.
- **Öncelik:** Mutation testing İyi olur'dan Önemli'ye çıkarıldı. Kritik madde sayısı 16 (v2: 14; eklenenler XSS ve yetkilendirme).
- **Doğrulama düzeltmeleri:** Madde 1 (Git geçmişi taraması ve anahtar iptali), madde 9 (mobil hata ekranı), madde 24 (Python ve Kotlin için grep karşılıkları), madde 28 (ADR Status alanı), madde 42 (ArchUnit yerine dile göre araçlar).
- **Çelişkiler:** 4, 6 ve 7 yeniden yazıldı; 9 (kapsama hedefi) eklendi.
