-- 0006: Okuma modelleri (görünümler). Veren ve alan ilanın türünden türetilir, iki kez saklanmaz.
--
-- Görünüm (VIEW) bir sorgunun adıdır: veri kopyalamaz, her çağrıda güncel tablolardan hesaplanır.
-- Böylece uygulama karmaşık JOIN'leri tekrar tekrar yazmaz ve veren/alan mantığı tek yerde durur.

CREATE VIEW v_requests AS
-- v_requests: talep satırı artı ilan bilgisi ve türetilen taraflar.
-- Bağış ilanında (OFFER) sahibi verir, talep eden alır. İhtiyaç ilanında (NEED) sahibi alır, talep eden (yardım eden)
-- verir.
-- Trigger'lar (puan, sayaç, mesaj ve değerlendirme denetimi) ve repository sorguları "kim veren kim alan" sorusunu bu
-- görünümle cevaplar.
SELECT r.*,
       l.owner_id,
       l.kind                                                           AS listing_kind,
       l.title                                                          AS listing_title,
       CASE l.kind WHEN 'OFFER' THEN l.owner_id ELSE r.requester_id END AS giver_id,
       CASE l.kind WHEN 'OFFER' THEN r.requester_id ELSE l.owner_id END AS receiver_id
FROM requests r
JOIN listings l ON l.id = r.listing_id;

CREATE VIEW v_users AS
-- v_users: hesap satırı artı onay durumu. Onay bilgileri ayrı tablolarda durur, okuyan kod tek satırda görür.
-- Doğrulanmamış kanalın zamanı NULL gelir. Kimlik durumu kişinin son başvurusundan okunur, hiç başvurmadıysa NONE olur.
SELECT u.*,
       e.verified_at               AS email_verified_at,
       p.verified_at               AS phone_verified_at,
       s.target                    AS edu_email,
       s.verified_at               AS edu_verified_at,
       coalesce(i.status, 'NONE')  AS identity_status,
       i.full_name                 AS identity_name,
       i.tc_masked                 AS tc_masked,
       i.birth_year                AS birth_year,
       i.note                      AS identity_note,
       i.submitted_at              AS identity_submitted_at
FROM users u
LEFT JOIN user_verifications e ON e.user_id = u.id AND e.channel = 'email'
LEFT JOIN user_verifications p ON p.user_id = u.id AND p.channel = 'phone'
LEFT JOIN user_verifications s ON s.user_id = u.id AND s.channel = 'edu'
LEFT JOIN identity_applications i ON i.id = (SELECT max(id) FROM identity_applications WHERE user_id = u.id);

CREATE VIEW v_listings AS
-- v_listings: ilan satırı artı kategori adı ve sahibin herkese açık özet bilgisi.
-- İlan akışı, ilan ayrıntısı ve yönetici listeleri tek JOIN yazmadan bu görünümden okur. Sahibin yalnız
-- herkese açık alanları (ad, doğrulama durumu, puan) çekilir, e-posta ve telefon gibi özel alanlar yoktur.
SELECT l.*,
       c.code              AS category_code,
       c.name              AS category_name,
       c.perishable        AS perishable,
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

CREATE VIEW v_user_ratings AS
-- v_user_ratings: kişi başına puan ortalaması (iki ondalık) ve değerlendirme sayısı. Profil sayfası ve "Güvenilir"
-- rozeti kullanır.
-- Hiç puanı olmayan kişi bu görünümde yer almaz.
SELECT ratee_id AS user_id, round(avg(score), 2) AS average, count(*) AS count
FROM ratings
GROUP BY ratee_id;

CREATE VIEW v_counter_drift AS
-- v_counter_drift: kullanıcı sayaçlarının gerçek teslimlerle uyuşmadığı kayıtlar. Her zaman BOŞ olmalıdır.
-- given_count ve received_count yalnız trigger'larla artar. Bu görünüm, her kullanıcı için gerçek teslimleri (DELIVERED
-- talepler) yeniden toplar ve saklanan sayaçla karşılaştırır. Satır görünüyorsa biri sayacı trigger dışında
-- değiştirmiştir.
-- Testlerin her sonunda ve elle "SELECT * FROM v_counter_drift" ile denetlenir.
SELECT *
FROM (SELECT u.id AS user_id, u.given_count, u.received_count,
             (SELECT coalesce(sum(quantity), 0) FROM v_requests
              WHERE giver_id = u.id AND status = 'DELIVERED')    AS real_given,
             (SELECT coalesce(sum(quantity), 0) FROM v_requests
              WHERE receiver_id = u.id AND status = 'DELIVERED') AS real_received
      FROM users u)
WHERE given_count <> real_given OR received_count <> real_received;

CREATE VIEW v_stock_drift AS
-- v_stock_drift: ilan stoğunun talep kayıtlarıyla uyuşmadığı ilanlar. Her zaman BOŞ olmalıdır.
-- Kural: kalan adet = ilk adet eksi onaylı veya teslim edilmiş taleplerin toplamı. Örnek: 5 adetlik ilanda Ayşe 3 adet,
-- Mehmet 1 adet onaylandıysa kalan 1 olmalıdır. Başka bir değer stoğun trigger dışında değiştirildiğini gösterir.
SELECT *
FROM (SELECT l.id AS listing_id, l.total_quantity, l.remaining_quantity,
             (SELECT coalesce(sum(r.quantity), 0) FROM requests r
              WHERE r.listing_id = l.id AND r.status IN ('APPROVED', 'DELIVERED')) AS reserved
      FROM listings l)
WHERE remaining_quantity <> total_quantity - reserved;
