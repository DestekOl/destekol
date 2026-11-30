# db/ : Veritabanı

SQLite, düz SQL. Bu klasör API'den bağımsızdır; tek başına kurulur ve test edilir.

| Yol | Ne işe yarar |
| --- | --- |
| `migrations/0001_users.sql` | Kullanıcı, adres, doğrulama kodu |
| `migrations/0002_listings.sql` | Kategori, ilan, etiket (`tags` + `listing_tags`), haftalık kota |
| `migrations/0003_requests.sql` | Talep, teslim kodu, güvenli nokta, buluşma, mesaj |
| `migrations/0004_trust.sql` | Puanlama, rozet, şikâyet, puan kuralı |
| `migrations/0005_notifications_audit.sql` | Bildirim, denetim kaydı |
| `migrations/0006_views.sql` | Okuma görünümleri ve tutarlılık denetimi |
| `migrations/0007_triggers.sql` | Stok, durum makinesi, puan, yetki tetikleyicileri |
| `migrations/0008_reference_data.sql` | Kategoriler, puan kuralı |
| `migrate.py` | Migration'ları sırayla, her birini bir kez uygular |
| `schema.sql` | Tüm şemanın okunur kopyası (üretilir, elle değiştirilmez) |
| `queries/examples.sql` | Rapor ve sunum için örnek sorgular |

```bash
python -m db.migrate            # data/destekol.db oluşturur / günceller
python -m db.migrate --status   # bekleyen migration'lar
```

## Kurallar

- Uygulanmış migration dosyası **değiştirilmez**; `migrate.py` sağlama toplamından anlar ve durur. Değişiklik = yeni numaralı dosya.
- Bağlantı yalnızca `open_connection()` ile açılır: SQLite'ta yabancı anahtar denetimi her bağlantıda ayrıca açılmalıdır.
- Tablolar `STRICT`: sayı kolonuna metin yazılamaz.
- Zaman UTC metindir (`2026-11-30T17:36:53.123Z`); sabit genişlikte olduğu için metin sırası zaman sırasıdır.

ER diyagramı ve tasarım gerekçeleri: [docs/DATABASE.md](../docs/DATABASE.md)
