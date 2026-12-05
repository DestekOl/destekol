# Veritabanı tasarımı

Temel: Emir Elbay'ın [destekol-veritabani](https://github.com/EmirElbay/destekol-veritabani) şeması.
Eski ad / yeni ad eşlemesi: [EMIR_SEMASINDAN_GECIS.md](EMIR_SEMASINDAN_GECIS.md)

## ER diyagramı

```mermaid
erDiagram
    users ||--o{ addresses : "has"
    users ||--o{ listings : "owns"
    users ||--o{ requests : "makes"
    users ||--o{ verification_codes : "receives"
    users ||--o{ user_verifications : "proves"
    users ||--o{ identity_applications : "submits"
    users ||--o{ quota_uses : "spends"
    users ||--o{ notifications : "receives"
    users ||--o{ user_badges : "earns"
    users ||--o{ reports : "files"
    users ||--o{ audit_logs : "acts"
    categories ||--o{ listings : "groups"
    listings ||--o{ listing_tags : ""
    tags ||--o{ listing_tags : ""
    listings ||--o{ requests : "receives"
    requests ||--o| handovers : "QR / PIN"
    requests ||--o| meetings : "plans"
    safe_points ||--o{ meetings : "hosts"
    requests ||--o{ messages : "contains"
    requests ||--o{ ratings : "gets 0..2"

    users {
        int id PK
        text account_type "INDIVIDUAL, ORGANIZATION"
        text email UK
        text phone UK
        text password_hash "scrypt + salt"
        text role "USER, ADMIN"
        text tc_hash UK "HMAC, numara saklanmaz"
        int given_count "trigger"
        int received_count "trigger"
        int points "trigger"
        text avatar_path "0010, profil resmi yolu (uploads/avatars/...), NULL ise yok"
    }
    categories {
        int id PK
        text code UK
        text name UK
        int perishable
        int uses_condition "0009, durum sorulur mu"
    }
    listings {
        int id PK
        int owner_id FK
        text kind "OFFER, NEED"
        int category_id FK
        int total_quantity
        int remaining_quantity "trigger"
        int unlimited "0011, 1 = sınırsız bağış; adetler 100 sabit"
        text review_status "PENDING, APPROVED, REJECTED"
        text status "ACTIVE, EXHAUSTED, COMPLETED, CLOSED, EXPIRED, REMOVED"
    }
    tags {
        int id PK
        text key "renk"
        text value "siyah"
    }
    user_verifications {
        int user_id PK
        text channel PK "email, phone, edu"
        text target
        text verified_at
    }
    identity_applications {
        int id PK
        int user_id FK
        text status "PENDING, APPROVED, REJECTED"
        text tc_hash UK
        int reviewed_by FK
    }
    listing_tags {
        int listing_id PK
        int tag_id PK
    }
    requests {
        int id PK
        int listing_id FK
        int requester_id FK
        int quantity
        text status "PENDING, APPROVED, REJECTED, CANCELLED, DELIVERED"
    }
    handovers {
        int request_id PK
        text token UK
        text pin
        text used_at
    }
    meetings {
        int id PK
        int request_id FK
        int safe_point_id FK
        text status "SCHEDULED, COMPLETED, CANCELLED, NO_SHOW"
        int absent_user_id FK
    }
```

Diyagramda sade kalsın diye her tablonun yalnızca önemli kolonları var; tamamı [db/schema.sql](../db/schema.sql).

## Tasarım kararları

| Karar | Gerekçe |
| --- | --- |
| Tek `categories` tablosu, ilan başına **bir** kategori | Akış filtresi, yemek hijyen kuralı ve rozetler tek ve kesin bir kategoriye dayanır. |
| Çok değerli özellikler `tags` + `listing_tags` (M:N) | İlk şemadaki JSON `Ozellikler` kolonu 1NF'i bozuyor ve indekslenemiyordu. Artık aynı ilanda `renk:siyah` ve `renk:beyaz` birlikte durur, etiketle arama yapılır. |
| Veren / alan **saklanmaz**, `v_requests` görünümü türetir | `OFFER` ilanda veren ilan sahibidir, `NEED` ilanda talep eden. İki yerde saklanan bilgi bir gün çelişir. |
| `review_status` ve `status` ayrı | "Yönetici onayladı mı?" ile "ilan yaşamının neresinde?" bağımsız sorulardır (ilk şemadaki `Onay_Durumu` / `Ilan_Durumu` ayrımı korunmuştur). |
| Silme yok, durum var | Talep silmek stoğu ve geçmişi bozuyordu. Hesap silmede kişisel veri anonimleştirilir, teslim geçmişi kalır (KVKK). |
| Sayaçlar yalnızca tetikleyiciyle | `v_counter_drift` ve `v_stock_drift` her zaman boş olmalı; her API testinden sonra denetlenir. |
| Onaylar `users` içinde değil: `user_verifications`, `identity_applications` | Çoğu kişide boş kalan 11 kolon kalktı, reddedilen kimlik başvurusu yenisiyle ezilmiyor, kararı kimin verdiği satırda duruyor. Okuyan kod `v_users` görünümünü kullanır, API cevabı değişmedi. |
| `handovers` ayrı tablo | Doğru kod okutulmadan (`used_at`) talep `DELIVERED` olamaz; kural veritabanındadır. |
| Puan katsayısı `point_rules` tablosunda | Tetikleyici kodu değişmeden ödül değişebilir. |

## Talep durum makinesi

```mermaid
stateDiagram-v2
    [*] --> PENDING
    PENDING --> APPROVED : ilan sahibi onaylar (stok ayrılır, QR/PIN oluşur)
    PENDING --> REJECTED : ilan sahibi reddeder / ilan biter
    PENDING --> CANCELLED : talep eden vazgeçer
    APPROVED --> DELIVERED : veren QR/PIN okutur (puan, sayaç, rozet)
    APPROVED --> CANCELLED : iptal / gelinmedi (stok iade)
    DELIVERED --> [*]
    REJECTED --> [*]
    CANCELLED --> [*]
```

Diğer tüm geçişleri `trg_requests_transition_guard` reddeder.

## İlan durum makinesi

```mermaid
stateDiagram-v2
    [*] --> ACTIVE
    ACTIVE --> EXHAUSTED : kalan = 0 (trigger)
    EXHAUSTED --> ACTIVE : stok iade (trigger)
    EXHAUSTED --> COMPLETED : son teslim (trigger)
    ACTIVE --> CLOSED : sahibi kapatır
    EXHAUSTED --> CLOSED : sahibi kapatır
    ACTIVE --> EXPIRED : süresi dolar
    ACTIVE --> REMOVED : yönetici / hesap kapanışı
    EXHAUSTED --> REMOVED : yönetici / hesap kapanışı
```

## Tetikleyiciler

| Grup | Tetikleyici | Kural |
| --- | --- | --- |
| Talep açma | `trg_requests_insert_guard` | Beklemede başlar; kendi ilanına, onaysız/süresi dolmuş ilana, stoktan fazlasına talep açılamaz |
| Durum | `trg_requests_transition_guard`, `trg_requests_frozen_columns`, `trg_requests_no_delete` | Yalnız izinli geçiş; adet/ilan değişmez; silinmez |
| Stok | `trg_requests_approve_guard`, `trg_stock_reserve`, `trg_stock_release` | Onayda ayır, iptalde iade et, fazla onayı engelle. `unlimited = 1` (0011, yalnız OFFER) ilanda ayırma ve iade atlanır, adetler 100 sabit kalır, ilan tükenmez; `v_stock_drift` bu ilanları saymaz |
| İlan | `trg_listing_exhausted`, `trg_listing_restocked`, `trg_listing_completed` | Durum stoktan türer |
| Teslim | `trg_requests_deliver_guard`, `trg_handovers_insert_guard`, `trg_delivery_statistics` | Kodsuz teslim yok; puan ve sayaç |
| Buluşma | `trg_meetings_insert_guard`, `trg_meeting_completed`, `trg_meeting_cancelled` | Buluşma talebi izler |
| Taraflar | `trg_messages_insert_guard`, `trg_ratings_insert_guard` | Yalnız taraflar mesaj atar, teslimden sonra puanlar |
| Onay | `trg_users_contact_changed`, `trg_verifications_insert_guard`, `trg_identity_review_guard` | Adres değişince doğrulama düşer; yalnız kayıtlı adres doğrulanır; sonuçlanan başvuru değişmez |
| Denetim | `trg_audit_no_update`, `trg_audit_no_delete` | Kayıt yalnızca eklenir |
