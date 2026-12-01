# Mimari

```mermaid
flowchart TD
    F[app: Flutter, bütün platformlar] --> R
    R[routers: HTTP, yetki] --> S[services: iş kuralları, transaction]
    S --> P[repositories: SQL]
    P --> D[(SQLite: kısıt, trigger, view)]
    S --> C[core: güvenlik, QR, e-posta]
    G[config: ayar, metin, katalog] -.-> R
    G -.-> S
```

## Aynı kural neden iki yerde?

API güzel bir hata mesajı verir, veritabanı **son savunmadır**. Uygulamada hata olsa da, biri elle SQL yazsa da stok
eksiye düşmez, onaysız talep teslim edilmez. Tekilliği yalnızca veritabanı denetler: iki istek aynı anda "kayıt var mı?"
diye sorup ikisi de "yok" yanıtı alabilir. Kısıt hatası `config/messages.py` tablosuyla kullanıcı mesajına çevrilir.

## İşlem (transaction)

Her yazma `BEGIN IMMEDIATE` ile başlar: yazma kilidi önce alınır, okunan değer işlem bitene kadar değişmez. Bildirim ve
denetim kaydı aynı işlemdedir. `tests/api/test_requests.py` 8 eşzamanlı onayda stoğun aşılmadığını doğrular.

## Güvenlik

| Konu | Uygulama |
| --- | --- |
| Parola | scrypt + tuz; bilinmeyen hesapta da aynı süre harcanır |
| Oturum | 7 günlük JWT + `token_version`: parola değişimi/askıya alma eski tokenları öldürür |
| Kod | 6 hane, 10 dk, 5 deneme, HMAC özeti, yalnız son kod geçerli |
| Teslim | 192 bit QR token; PIN yalnız talep kimliğiyle; 5 hatada kilit |
| T.C. | Algoritma + yönetici incelemesi; yalnız HMAC (ayrı `IDENTITY_PEPPER`) ve son 2 hane |
| Konum | Herkese ~1 km yuvarlanmış; mesafe de yuvarlanmış noktadan |
| Fotoğraf | İçerik imzasıyla doğrulanır, rastgele ad, boyut sınırı |
| Varsayılan ortam | `production`: `.env` unutulursa geliştirme kısayolları açılmaz, sunucu eksik ayarla başlamaz |

## Bilinen sınırlar

- SMS sağlayıcısı bağlı değil; yerel dışında `REQUIRED_VERIFICATIONS=email` zorunlu.
- Giriş ve teslim kilidi süreç belleğinde: tek sunucu süreciyle çalıştırılmalı.
- Yakınlık araması kutu ön filtresi + Python'da mesafe; binlerce aktif ilandan sonra PostGIS gerekir.
- T.C. numarasının kişiye ait olduğu NVI/e-Devlet ile doğrulanmıyor.
- Push bildirimi yok; istemci `/notifications/unread-count` yoklar.
