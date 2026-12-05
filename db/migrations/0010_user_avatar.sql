-- 0010: Profil resmi. Dosya veritabanında değil upload_dir/avatars klasöründe durur, kolonda yalnız göreli yolu tutulur
-- (listings.photo_path ile aynı yöntem). NULL, "profil resmi yok" demektir: istemci baş harflerle yedek avatar çizer.
--
-- ALTER TABLE ADD COLUMN: varsayılansız NULL kabul eden kolon mevcut satırları, yabancı anahtarları ve trigger'ları bozmaz.
ALTER TABLE users ADD COLUMN avatar_path TEXT;

-- v_users "SELECT u.*" olduğu için yeni kolonu kendiliğinden taşır (SQLite * işaretini her sorguda yeniden açar).
-- v_listings ise sahibin kolonlarını tek tek saydığı için yeniden kurulur. SQLite görünümü yerinde değiştiremez:
-- DROP ve CREATE. Gövde 0009 ile aynıdır, yalnız owner_avatar_path eklenmiştir.
DROP VIEW v_listings;
CREATE VIEW v_listings AS
-- v_listings: ilan satırı artı kategori adı ve sahibin herkese açık özet bilgisi.
-- İlan akışı, ilan ayrıntısı ve yönetici listeleri tek JOIN yazmadan bu görünümden okur. Sahibin yalnız
-- herkese açık alanları (ad, doğrulama durumu, puan, profil resmi) çekilir, e-posta ve telefon gibi özel alanlar yoktur.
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
       u.avatar_path       AS owner_avatar_path
FROM listings l
JOIN categories c ON c.id = l.category_id
JOIN v_users u ON u.id = l.owner_id;
