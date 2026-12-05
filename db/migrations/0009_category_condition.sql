-- 0009: Eşyanın durumu (listings.condition) her kategori için anlamlı değildir (yemek, fidan...). Hangi kategorinin
-- durum sorduğu artık kategori satırındaki bir bayraktır.
--
-- Neden tablo yeniden kurulmuyor: listings.condition 0002'den beri zaten NULL kabul eder ("zorunlu değil"), yani
-- durum kullanmayan kategorideki ilan NULL taşıyabilir. Eklenen bayrak yalnız categories tablosundadır ve
-- ALTER TABLE ADD COLUMN ile güvenle eklenir (varsayılanlı sütun mevcut satırları bozmaz, yabancı anahtar ve trigger'lara dokunmaz).
-- Kuralı uygulayan katman API'dir: bayrağı kapalı kategoride gönderilen durum yok sayılıp NULL yazılır.
ALTER TABLE categories ADD COLUMN uses_condition INTEGER NOT NULL DEFAULT 1 CHECK (uses_condition IN (0, 1));

-- Başlangıçta yalnız yemek durum sormaz (0008'deki çabuk bozulan kategori). Diğer kategoriler yönetici panelinden ayarlanır.
UPDATE categories SET uses_condition = 0 WHERE code = 'FOOD';

-- v_listings kategori sütunlarını tek tek açtığı için yeni bayrak görünüme eklenir. SQLite görünümü yerinde
-- değiştiremez: DROP ve CREATE. Gövde 0006 ile aynıdır, yalnız c.uses_condition eklenmiştir.
DROP VIEW v_listings;
CREATE VIEW v_listings AS
-- v_listings: ilan satırı artı kategori adı ve sahibin herkese açık özet bilgisi.
-- İlan akışı, ilan ayrıntısı ve yönetici listeleri tek JOIN yazmadan bu görünümden okur. Sahibin yalnız
-- herkese açık alanları (ad, doğrulama durumu, puan) çekilir, e-posta ve telefon gibi özel alanlar yoktur.
SELECT l.*,
       c.code              AS category_code,
       c.name              AS category_name,
       c.perishable        AS perishable,
       c.uses_condition    AS uses_condition,
       u.account_type      AS owner_account_type,
       u.organization_name AS owner_organization_name,
       u.first_name        AS owner_first_name,
       u.last_name         AS owner_last_name,
       u.identity_status   AS owner_identity_status,
       u.edu_verified_at   AS owner_edu_verified_at,
       u.points            AS owner_points
FROM listings l
JOIN categories c ON c.id = l.category_id
JOIN v_users u ON u.id = l.owner_id;
