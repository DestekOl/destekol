# API

Taban yol: `/api/v1`. Canlı belge: `APP_ENV=local` iken http://127.0.0.1:8000/docs. Sözleşme dosyası: [openapi.json](openapi.json)

## Ortak kurallar

- Oturum: `Authorization: Bearer <access_token>`.
- Hata: `{"detail": "Türkçe açıklama", "code": "listing.not_found"}`. İstemci `code` alanına göre davranır, `detail` gösterilir.
- Girdi biçim hatası 422, yetkisiz 401/403, taraf olmayan 404 (varlığı sızdırmamak için), çakışma/durum 409, sınır 429.
- Zaman ISO 8601 ve saat dilimli gönderilir; saat dilimsiz değer reddedilir.

Erişim: **H** herkes, **O** oturum, **D** doğrulanmış oturum, **Y** yönetici.

| Uç | Erişim | Açıklama |
| --- | --- | --- |
| `GET /health`, `GET /meta` | H | Sağlık; kategori, il, rozet, kural kataloğu |
| `POST /client-errors` | H | Uygulamanın hata raporu (`kind`: `flutter_error`, `image_load`, `network`; `message url stack app_version platform display_mode user_agent`). 204 döner, `client-errors.log`'a yazılır; geçerli anahtar varsa kullanıcı no eklenir. Gövde 16 KB, adres başına dakikada 20 (aşılırsa 429) |
| `POST /auth/register`, `/auth/login` | H | Bireysel veya kurumsal hesap; token döner |
| `GET PATCH /auth/me` | O | Profil; e-posta/telefon değişirse yeniden doğrulanır |
| `POST /auth/password` | O | Parola değişir, diğer oturumlar kapanır |
| `POST /auth/password/forgot`, `/reset` | H | Kodla parola sıfırlama |
| `POST DELETE /auth/me/avatar` | O | Profil resmi yükle/değiştir (multipart `avatar`, ilan fotoğrafıyla aynı sınırlar) veya kaldır; `avatar_url` profilde, herkese açık profilde ve ilan sahibinde döner |
| `POST /auth/me/delete` | O | Hesabı kapat, kişisel veriyi sil |
| `POST /verify/{email,phone,edu}/send`, `/confirm` | O | Tek kullanımlık kod |
| `POST /identity` | O | T.C. kimlik başvurusu |
| `GET POST /addresses`, `PUT DELETE /addresses/{id}` | O | Adresler |
| `GET /categories`, `GET /tags` | H | Kategoriler; popüler etiketler |
| `GET /listings` | H | Arama: `kind category city q tag lat lon radius_km owner_id limit offset` |
| `GET /listings/{id}` | H | Onaysız ilanı yalnız sahibi ve yönetici görür |
| `GET /listings/mine`, `GET /quota` | O | İlanlarım; kota işlem başına: `donation` (bağış ilanı) ve `request` (ihtiyaç ilanı + talep), her biri `used/limit/remaining/unlimited` (sınırsızda `limit` ve `remaining` boş) |
| `POST /listings` | D | Yönetici onayına düşer. `unlimited: true` sınırsız adet (yalnız `OFFER`, ihtiyaçta 422); `quantity` yok sayılır, çıktıda `unlimited` döner |
| `PATCH /listings/{id}`, `POST .../close`, `POST .../photo` | O | İçerik değişirse yeniden onay |
| `POST /listings/{id}/requests` | D | Adetli talep / destek teklifi |
| `GET /listings/{id}/my-request` | O | Bu ilandaki son talebim |
| `GET /requests`, `GET /requests/{id}` | O | `direction=incoming,outgoing,all`, `scope=active,history,all` |
| `POST /requests/{id}/decision`, `/cancel` | O | Onayla/reddet; iptal |
| `GET /requests/{id}/handover` | O | QR + PIN, yalnız alan |
| `POST /handover` | O | Veren QR metnini, ya da `request_id` ile PIN'i gönderir |
| `GET /safe-points`, `GET /requests/{id}/safe-points` | H / O | Güvenli noktalar; ortaya en yakınlar |
| `POST /requests/{id}/meeting`, `/no-show` | O | Buluşma planla; gelmedi bildir |
| `GET POST /requests/{id}/messages` | O | Mesajlaşma |
| `GET POST /requests/{id}/ratings` | O | Karşılıklı puanlama |
| `GET /users/{id}/profile` | H | Puan, rozet, son yorumlar |
| `POST /reports` | O | Şikâyet |
| `GET /notifications`, `/unread-count`, `POST /{id}/read`, `/read-all` | O | Bildirimler |
| `GET /admin/overview`, `/admin/audit` | Y | İstatistik, denetim kaydı |
| `GET /admin/users`, `POST /admin/users/{id}/status` | Y | Arama, askıya alma |
| `POST /admin/users/{id}/role` | Y | `{"role": "ADMIN"\|"USER"}`: yönetici verme/alma. Son etkin yönetici ve kendi yetkin kaldırılamaz, denetim satırı `user.role_granted` / `user.role_revoked` (`actor_id` işlemi yapan yönetici) |
| `GET PUT /admin/quota-limits` | Y | Haftalık limit matrisi (hesap türü x `DONATION`/`REQUEST`; `weekly_limit` boş = sınırsız, 0 = kapalı, en çok 1000) ve `identity_bonus`. Değişiklik `quota.limits_changed` olarak denetlenir |
| `POST /admin/identity/{id}/review` | Y | Kimlik onayı |
| `GET /admin/listings`, `POST .../{id}/review`, `.../{id}/remove` | Y | Ön onay kuyruğu, kaldırma |
| `GET POST /admin/categories`, `PUT /{id}` | Y | Kategoriler (`uses_condition=false` ise o kategorideki ilanda `condition` hep `null`: gönderilen değer yok sayılır) |
| `GET POST /admin/safe-points`, `PUT /{id}` | Y | Güvenli noktalar |
| `GET /admin/reports`, `POST /{id}/resolve` | Y | Şikâyet kuyruğu |

## Uçtan uca teslim akışı

```mermaid
sequenceDiagram
    participant A as Veren
    participant API
    participant Y as Yönetici
    participant B as Alan
    A->>API: POST /listings
    Y->>API: POST /admin/listings/1/review (APPROVE)
    B->>API: POST /listings/1/requests
    A->>API: POST /requests/1/decision (APPROVE)
    Note over API: stok ayrılır, QR + PIN oluşur
    A->>API: POST /requests/1/meeting
    B->>API: GET /requests/1/handover (QR gösterir)
    A->>API: POST /handover (QR okutur)
    Note over API: DELIVERED, puan, sayaç, rozet
    A->>API: POST /requests/1/ratings
    B->>API: POST /requests/1/ratings
```

## Destekol_Example istemcilerinden farklar

`app/` içindeki Flutter uygulaması bu API'yi kullanır. Example'ın eski web ve mobil istemcisi bağlanacaksa değişecekler:

| Example | Burada |
| --- | --- |
| `/matches...` | `/requests...` |
| `match_id` (`POST /handover`) | `request_id` |
| `full_name` | `first_name` + `last_name` |
| Durum `ACCEPTED / DECLINED / COMPLETED` | `APPROVED / REJECTED / DELIVERED` |
| Karar `ACCEPT / DECLINE` | `APPROVE / REJECT` |
| İlan `MATCHED` | `EXHAUSTED` |
| `quantity` (ilan çıktısı) | `total_quantity`, `remaining_quantity`, `tags` |
| İlan hemen yayında | Önce yönetici onayı (`REVIEW_REQUIRED=false` ile kapatılır) |
| Kabul edilince diğer talepler kapanır | Stok sürdükçe açık kalır, ilan tamamlanınca kapanır |
| `meta.categories` sözlük | Liste (`code`, `name`, `icon`, ...) |
| `POST /auth/password` 204 | 200 + yeni token |
