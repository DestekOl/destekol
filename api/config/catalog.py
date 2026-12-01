"""Alan kataloğu: rozetler, ilan durumları, güvenli nokta türleri, şikayet nedenleri ve iller.

Kategoriler burada değil veritabanındadır (categories tablosu). Bu katalog GET /api/v1/meta ile bütün
istemcilere sunulur: web ve mobil uygulama aynı etiketleri kullanır, yani tek doğruluk kaynağı buradadır.
Etiketler (Türkçe görünen metinler) kod içinde değil burada durur, böylece ekran metni değişince iş kuralları
etkilenmez. Rozet kuralları api/services/badges.py tarafından değerlendirilir.
"""
from __future__ import annotations

# Proje sunumundaki gelecek vizyonu: istemcide "yakında" olarak gösterilir, API bunları kabul etmez.
UPCOMING: dict[str, dict] = {
    "SCHOLARSHIP": {"label": "Burs Modülü", "icon": "graduation", "text": "Öğrenciler için güvenilir nakdi burs transferi."},
    "SAPLING": {"label": "Fidan Bağışı", "icon": "sprout", "text": "Doğa odaklı entegre sosyal sorumluluk adımı."},
}

# İlan türü: OFFER bağış veren kişinin ilanı, NEED ihtiyaç sahibinin ilanıdır. Anahtar veritabanındaki değerdir.
LISTING_KINDS: dict[str, str] = {
    "OFFER": "Bağışlıyorum",
    "NEED": "İhtiyacım var",
}

# Eşyanın durumu (listings.condition sütunundaki değerler ve ekranda görünen karşılıkları).
CONDITIONS: dict[str, str] = {
    "NEW": "Yeni",
    "LIKE_NEW": "Yeni gibi",
    "GOOD": "İyi",
    "USED": "Kullanılmış",
}

# Güvenli buluşma noktası türleri (safe_points.type).
SAFE_POINT_TYPES: dict[str, str] = {
    "POLICE": "Emniyet / Karakol",
    "MUNICIPALITY": "Belediye binası",
    "CAMPUS": "Kampüs girişi",
    "MALL": "AVM / Kalabalık alan",
    "PTT": "PTT şubesi",
    "OTHER": "Diğer",
}

# Şikayet nedenleri (reports.reason).
REPORT_REASONS: dict[str, str] = {
    "FRAUD": "Dolandırıcılık şüphesi",
    "INAPPROPRIATE": "Uygunsuz içerik",
    "NO_SHOW": "Buluşmaya gelmedi",
    "SPAM": "Spam / ticari ilan",
    "OTHER": "Diğer",
}

# Rozet kuralları. `rule` alanını api.services.badges değerlendirir, etiketleri bütün istemciler gösterir.
# Kural türleri: given_total (toplam bağış), given_category (kategoriye göre bağış), rating (puan ortalaması),
# identity (kimlik onaylı), edu (öğrenci e-postası doğrulanmış).
BADGES: dict[str, dict] = {
    "FIRST_STEP": {"label": "İlk Adım", "text": "İlk bağışını tamamladı.", "icon": "footprints",
                   "rule": {"type": "given_total", "min": 1}},
    "VOLUNTEER": {"label": "Gönüllü", "text": "5 bağışı tamamladı.", "icon": "hand-heart",
                  "rule": {"type": "given_total", "min": 5}},
    "AMBASSADOR": {"label": "Destek Elçisi", "text": "15 bağışı tamamladı.", "icon": "medal",
                   "rule": {"type": "given_total", "min": 15}},
    "BOOKWORM": {"label": "Kitap Kurdu", "text": "3 kitap bağışladı.", "icon": "book",
                 "rule": {"type": "given_category", "category": "BOOK", "min": 3}},
    "TABLE_FRIEND": {"label": "Sofra Dostu", "text": "3 yemek bağışladı.", "icon": "utensils",
                     "rule": {"type": "given_category", "category": "FOOD", "min": 3}},
    "TECH_BRIDGE": {"label": "Teknoloji Köprüsü", "text": "3 teknoloji ürünü bağışladı.", "icon": "laptop",
                    "rule": {"type": "given_category", "category": "TECH", "min": 3}},
    "TRUSTED": {"label": "Güvenilir", "text": "En az 3 değerlendirmede 4.5+ puan.", "icon": "star",
                "rule": {"type": "rating", "min_avg": 4.5, "min_count": 3}},
    "VERIFIED": {"label": "Kimliği Doğrulanmış", "text": "T.C. kimlik doğrulaması onaylandı.", "icon": "fingerprint",
                 "rule": {"type": "identity"}},
    "STUDENT": {"label": "Doğrulanmış Öğrenci", "text": ".edu uzantılı e-posta doğrulandı.", "icon": "graduation",
                "rule": {"type": "edu"}},
}

# Türkiye'nin 81 ili: adres formundaki il listesi.
PROVINCES: tuple[str, ...] = (
    "Adana", "Adıyaman", "Afyonkarahisar", "Ağrı", "Amasya", "Ankara", "Antalya", "Artvin", "Aydın",
    "Balıkesir", "Bilecik", "Bingöl", "Bitlis", "Bolu", "Burdur", "Bursa", "Çanakkale", "Çankırı",
    "Çorum", "Denizli", "Diyarbakır", "Edirne", "Elazığ", "Erzincan", "Erzurum", "Eskişehir",
    "Gaziantep", "Giresun", "Gümüşhane", "Hakkari", "Hatay", "Isparta", "Mersin", "İstanbul", "İzmir",
    "Kars", "Kastamonu", "Kayseri", "Kırklareli", "Kırşehir", "Kocaeli", "Konya", "Kütahya", "Malatya",
    "Manisa", "Kahramanmaraş", "Mardin", "Muğla", "Muş", "Nevşehir", "Niğde", "Ordu", "Rize", "Sakarya",
    "Samsun", "Siirt", "Sinop", "Sivas", "Tekirdağ", "Tokat", "Trabzon", "Tunceli", "Şanlıurfa", "Uşak",
    "Van", "Yozgat", "Zonguldak", "Aksaray", "Bayburt", "Karaman", "Kırıkkale", "Batman", "Şırnak",
    "Bartın", "Ardahan", "Iğdır", "Yalova", "Karabük", "Kilis", "Osmaniye", "Düzce",
)
