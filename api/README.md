# api/ : Backend

FastAPI. Bağımlılık yönü tek yönlüdür: `routers -> services -> repositories -> SQLite`.

| Klasör | Sorumluluk | Yapmaz |
| --- | --- | --- |
| `routers/` | HTTP: yol, yetki, girdi/çıktı şeması | İş kuralı, SQL |
| `services/` | İş kuralları, işlem (transaction) sınırı, bildirim, denetim kaydı | HTTP, SQL |
| `repositories/` | Yalnızca SQL | Karar vermez |
| `schemas/` | Pydantic girdi doğrulama ve çıktı biçimi | Veritabanına erişmez |
| `core/` | Bağlantı, güvenlik, hata, QR, konum, e-posta | Alan bilgisi içermez |
| `config/` | Ayarlar, tüm metinler, katalog | Mantık içermez |

## Yeni özellik eklerken

1. Gerekirse `db/migrations/` altına yeni numaralı dosya.
2. `repositories/` içine sorgu, `services/` içine kural, `schemas/` içine biçim, `routers/` içine uç.
3. Kullanıcıya görünen her metin `config/messages.py` içinde bir anahtardır.
4. `tests/api/` altına test. `tests/conftest.py` her testten sonra stok ve sayaç tutarlılığını da denetler.

Yazan her servis `with transaction(ctx.conn):` kullanır. İç içe çağrı dış işleme katılır: ya hepsi ya hiçbiri.
