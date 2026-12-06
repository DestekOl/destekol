# Erişilebilirlik denetimi sonucu (otomatik üretildi)

Bu dosyayı `araclar/erisilebilirlik_denetimi.py` üretir; elle düzenleme. Tarih: 2026-12-06.

Taranan ekran: **16**, etkileşimli öğe: **226**, adı olmayan öğe: **4**.

Adı olmayan öğe ekran okuyucuda yalnızca "buton" diye okunur. Çözüm: Flutter'da `IconButton` için `tooltip:`, metin kutusu için `InputDecoration(labelText: ...)` ya da `Semantics(label: ...)`.

| Cihaz | Ekran | Rol | Konum (x, y) | Boyut |
|---|---|---|---|---|
| telefon | `02-giris` | button | 314, 344 | 48x48 |
| telefon | `06-ilan-ver` | button | 202, 608 | 48x48 |
| telefon | `06-ilan-ver` | textbox | 250, 608 | 80x54 |
| telefon | `06-ilan-ver` | button | 322, 608 | 48x48 |
