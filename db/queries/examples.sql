-- Example queries for reports and presentations. Run with: sqlite3 data/destekol.db < db/queries/examples.sql

-- 1) Published listings with their category and all tags in one row
SELECT l.id, l.title, l.category_name, l.remaining_quantity,
       (SELECT group_concat(t.key || ':' || t.value, ', ')
        FROM listing_tags lt JOIN tags t ON t.id = lt.tag_id
        WHERE lt.listing_id = l.id) AS tags
FROM v_listings l
WHERE l.review_status = 'APPROVED' AND l.status = 'ACTIVE';

-- 2) Listings that carry BOTH tags (relational division)
SELECT lt.listing_id
FROM listing_tags lt JOIN tags t ON t.id = lt.tag_id
WHERE (t.key, t.value) IN (VALUES ('renk', 'siyah'), ('beden', 'm'))
GROUP BY lt.listing_id
HAVING count(*) = 2;

-- 3) Top givers
SELECT first_name || ' ' || last_name AS name, given_count, points,
       rank() OVER (ORDER BY points DESC) AS place
FROM users
WHERE role = 'USER' AND status = 'ACTIVE'
ORDER BY points DESC
LIMIT 10;

-- 4) Delivery rate per category
SELECT l.category_name,
       count(*)                                                             AS requests,
       sum(r.status = 'DELIVERED')                                          AS delivered,
       round(100.0 * sum(r.status = 'DELIVERED') / count(*), 1)             AS percent
FROM requests r JOIN v_listings l ON l.id = r.listing_id
GROUP BY l.category_name;

-- 5) Average hours from request to delivery
SELECT round(avg((julianday(delivered_at) - julianday(created_at)) * 24), 1) AS hours
FROM requests WHERE status = 'DELIVERED';

-- 6) Consistency checks: both must return no rows
SELECT * FROM v_stock_drift;
SELECT * FROM v_counter_drift;
