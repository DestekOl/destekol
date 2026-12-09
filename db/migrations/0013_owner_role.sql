-- 0013: İlan sahibinin rolü. İstemci ilan kartında "Yönetici" rozetini göstersin diye v_listings'e owner_role eklenir.
-- SQLite görünümü yerinde değiştiremez: DROP ve CREATE. Gövde 0010 ile aynıdır, yalnız owner_role eklenmiştir.
DROP VIEW v_listings;
CREATE VIEW v_listings AS
-- v_listings: ilan satırı artı kategori adı ve sahibin herkese açık özet bilgisi.
-- İlan akışı, ilan ayrıntısı ve yönetici listeleri tek JOIN yazmadan bu görünümden okur. Sahibin yalnız
-- herkese açık alanları (ad, doğrulama durumu, puan, profil resmi, rol) çekilir, e-posta ve telefon gibi özel alanlar yoktur.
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
       u.points            AS owner_points,
       u.avatar_path       AS owner_avatar_path,
       u.role              AS owner_role
FROM listings l
JOIN categories c ON c.id = l.category_id
JOIN v_users u ON u.id = l.owner_id;
