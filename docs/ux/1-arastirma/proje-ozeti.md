# Proje özeti: Destekol'u kullanıcı gözüyle anlamak

> **Bu belge ne işe yarar?** Kim kullanıyor, hangi kurallar var ve bu kurallar ekranda nasıl karşılık buluyor? Kaynak: veritabanı belgesi (`docs/DATABASE.md`, `docs/tablolar.pdf`), sunucu ayarları ve kataloğu (`api/config/settings.py`, `api/config/catalog.py`) ve uygulamanın kendisi (`app/`).

## 1. Destekol tek cümlede

Elinde fazlası olanla ihtiyacı olanı aracısız buluşturan; eşyanın **kamuya açık güvenli bir noktada**, **tek kullanımlık QR ya da PIN** ile el değiştirdiği bağış ve ihtiyaç platformu. Sloganı: *İsrafı Önle, İhtiyacı Karşıla.*

## 2. Kullanıcı tipleri

| Tip | Kodda | Ne yapar? |
|---|---|---|
| **Bireysel üye** | `users.account_type = INDIVIDUAL` | Bağış ve ihtiyaç ilanı açar, talep eder, teslim eder ya da alır |
| **Kurumsal üye** (dernek, vakıf) | `ORGANIZATION`, `organization_name` | Adetli toplu bağış açar ("Erzak kolisi, 20 adet"), talepleri yönetir |
| **Öğrenci** | `.edu.tr` / `.edu` e-postası doğrulanmış üye | "Doğrulanmış Öğrenci" rozeti |
| **Kimliği doğrulanmış üye** | T.C. başvurusu yönetici onaylı | Haftalık hakkı 3'ten 6'ya çıkar, "Kimliği Doğrulanmış" rozeti |
| **Yönetici** | `users.role = ADMIN` | İlan onayı, kimlik inceleme, şikâyet, kategori, güvenli nokta, istatistik |
| **Misafir** | oturum yok | Giriş yapmadan ilanlara göz atar |

**Önemli bulgu:** "Veren" ve "alan" ayrı hesap tipi değil, talebe göre belirlenen **rol**. Aynı kişi bir talepte verir, başka birinde alır. İhtiyaç ilanında roller tersine döner: ilanı açan ihtiyaç sahibi **alan**, yardım teklif eden **veren** olur. Uygulama bu yüzden talep ekranında rolü her zaman yazıyla gösterir ("Veren (siz)", "Alan (siz)").

## 3. Kurallar ve ekrandaki karşılıkları

| # | Kural | Kaynak | Ekranda |
|---|---|---|---|
| 1 | İki ilan türü: bağış (OFFER), ihtiyaç (NEED) | `catalog.LISTING_KINDS` | Keşfet'te "Fazlam var / İhtiyacım var" panelleri; lacivert ve turuncu |
| 2 | İlan açmak ve talep göndermek için e-posta ve telefon doğrulaması | `rules.required_verifications` | Hesap doğrulama ekranı, "Talep için hesabınızı doğrulayın" |
| 3 | Yeni ilan yönetici onayından sonra yayına girer | `rules.review_required` | "İlanınız yayında" bildirimi; yönetimde onay kuyruğu |
| 4 | Haftalık hak: son 7 günde 3 başvuru (kimlik onaylıysa 6); **bağış yapmak haktan düşmez** | `weekly_quota_basic`, `weekly_quota_identity`, `quota_window_days` | İlanlarım: "Son 7 günde 3 başvuru hakkından 3 kaldı" |
| 5 | Adetli ilan, kısmi talep; onayda stok ayrılır, iptalde geri döner | `listings.remaining_quantity`, tetikleyiciler | Kartlarda "20 / 20 adet", adet seçici |
| 6 | Sınırsız bağış seçeneği (yalnız bağışta) | `test_unlimited_is_for_offers_only` | Yeni ilan: "Sınırsız" anahtarı |
| 7 | Gıda ilanı kısa ömürlüdür; gıda bağışı hijyen beyanı ister | `categories.perishable`, `api/services/listings.py` | "Hijyen beyanı verildi" etiketi |
| 8 | Tek kategori, en fazla 12 çok değerli etiket | `rules.max_tags_per_listing` | "renk: siyah", "renk: lacivert" |
| 9 | Eşya durumu yalnız bazı kategorilerde sorulur | `categories.uses_condition` | Yeni ilan: "Durumu" alanı |
| 10 | Konum başkalarına ~1 km yuvarlanmış gösterilir | `docs/ARCHITECTURE.md` | İlan detayı: "Yaklaşık konum" |
| 11 | Onaylanan talebe QR ve 6 haneli PIN; kod yalnız alana görünür, 5 hatalı denemede kilit | `handovers`, `handover_max_failures` | "Teslim kodumu göster" / "QR okut", "PIN gir" |
| 12 | Güvenli nokta önerisi: iki tarafın adresinin orta noktasına en yakın aktif noktalar | `api/services/meetings.py`, `suggest` | Buluşma kartı, harita |
| 13 | "Gelmedi" bildirimi: buluşma saatinden 30 dk sonra; stok geri döner | `rules.no_show_grace_minutes` | "Karşı taraf gelmedi" butonu |
| 14 | Mesajlaşma yalnız talebin iki tarafı arasında, talep bitince kapanır | `test_messages_are_private_and_closed_with_the_request` | Talep ekranında Mesajlar |
| 15 | Teslimden sonra karşılıklı 1-5 puan; karşı tarafın yorumu siz de puanlayınca açılır | `test_rating_is_mutual_and_revealed_together` | "Karşı tarafın yorumu, siz değerlendirince görünür." |
| 16 | Teslim edilen her adet 10 bağış puanı | `point_rules` | Profil: "Puan, Verilen, Alınan" |
| 17 | 9 rozet (İlk Adım, Gönüllü, Destek Elçisi, Kitap Kurdu, Sofra Dostu, Teknoloji Köprüsü, Güvenilir, Kimliği Doğrulanmış, Doğrulanmış Öğrenci) | `catalog.BADGES` | Herkese açık profil |
| 18 | T.C. numarası saklanmaz, yalnız özeti ve son 2 hanesi | `docs/ARCHITECTURE.md` | Doğrulama ekranı: "Numaranız saklanmaz." |
| 19 | Şikâyet nedenleri: dolandırıcılık, uygunsuz içerik, gelmedi, spam, diğer; aynı konuda tek açık şikâyet | `catalog.REPORT_REASONS` | İlan detayında "Şikâyet et" |
| 20 | Denetim kaydı değiştirilemez | `test_audit_log_is_append_only` | Yönetim → Denetim |
| 21 | Push bildirimi yok, uygulama okunmamış sayısını yoklar | `docs/ARCHITECTURE.md` | Zildeki sayı, gelen kutusu |

## 4. Platformlar

| Kim | Nerede | Bu yüzden |
|---|---|---|
| Bireysel üye | Yolda, buluşma noktasında, QR okuturken | Android ve web (telefon yerleşimi) |
| Dernek gönüllüsü | Masa başında, çok sayıda talep | Windows / web, masaüstünde iki panel |
| Yönetici | Masa başında | Masaüstünde yönetim sekmeleri |

Tek Flutter kod tabanı ekran genişliğine göre yerleşimi değiştirir (bkz. [`../2-tasarim-sistemi/tasarim-sistemi.md`](../2-tasarim-sistemi/tasarim-sistemi.md), bölüm 5).
