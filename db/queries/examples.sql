-- Rapor ve sunum için örnek sorgular. Çalıştırmak için: sqlite3 data/destekol.db < db/queries/examples.sql
-- Her sorgunun başında ne gösterdiği ve hangi SQL tekniğini örneklediği yazılıdır.

-- 1) Yayındaki ilanlar, kategorileriyle ve bütün etiketleri tek satırda
-- Teknik: v_listings görünümü (JOIN hazır) ve ilişkili alt sorgu içinde group_concat. İlan başına birden çok etiket
-- (renk:siyah, beden:m) tek metne birleştirilir.
SELECT l.id, l.title, l.category_name, l.remaining_quantity,
       (SELECT group_concat(t.key || ':' || t.value, ', ')
        FROM listing_tags lt JOIN tags t ON t.id = lt.tag_id
        WHERE lt.listing_id = l.id) AS tags
FROM v_listings l
WHERE l.review_status = 'APPROVED' AND l.status = 'ACTIVE';

-- 2) İki etikete BİRDEN sahip ilanlar (ilişkisel bölme, relational division)
-- Teknik: "renk:siyah VE beden:m" koşulu tek satırda sağlanamaz, çünkü her etiket ayrı satırdır. İstenen çiftlerden
-- herhangi birine uyan satırlar alınır, ilana göre gruplanır ve sayısı çift sayısına (2) eşit olanlar seçilir.
SELECT lt.listing_id
FROM listing_tags lt JOIN tags t ON t.id = lt.tag_id
WHERE (t.key, t.value) IN (VALUES ('renk', 'siyah'), ('beden', 'm'))
GROUP BY lt.listing_id
HAVING count(*) = 2;

-- 3) En çok bağış yapanlar (ilk 10)
-- Teknik: pencere fonksiyonu rank() OVER. Eşit puanlı kişiler aynı sırayı alır (1, 2, 2, 4 gibi).
SELECT first_name || ' ' || last_name AS name, given_count, points,
       rank() OVER (ORDER BY points DESC) AS place
FROM users
WHERE role = 'USER' AND status = 'ACTIVE'
ORDER BY points DESC
LIMIT 10;

-- 4) Kategori başına teslim oranı
-- Teknik: koşullu toplam. (r.status = 'DELIVERED') doğruysa 1, yanlışsa 0 verir, toplamı teslim sayısıdır. Yüzde,
-- teslim edilen talep sayısının toplam talep sayısına oranıdır.
SELECT l.category_name,
       count(*)                                                             AS requests,
       sum(r.status = 'DELIVERED')                                          AS delivered,
       round(100.0 * sum(r.status = 'DELIVERED') / count(*), 1)             AS percent
FROM requests r JOIN v_listings l ON l.id = r.listing_id
GROUP BY l.category_name;

-- 5) Talepten teslime ortalama süre (saat)
-- Teknik: julianday() zamanı gün sayısına çevirir, farkı 24 ile çarpınca saat olur. Zaman damgaları sabit biçimli
-- metin olduğu için doğrudan çevrilebilir.
SELECT round(avg((julianday(delivered_at) - julianday(created_at)) * 24), 1) AS hours
FROM requests WHERE status = 'DELIVERED';

-- 6) Tutarlılık denetimleri: ikisi de satır DÖNDÜRMEMELİ
-- Satır görünürse stok veya sayaç, trigger'lar dışında bir yoldan bozulmuş demektir (bkz. 0006_views.sql).
SELECT * FROM v_stock_drift;
SELECT * FROM v_counter_drift;
