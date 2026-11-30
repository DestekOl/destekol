-- Read models. Giver and receiver are derived from the listing kind, never stored twice.

CREATE VIEW v_requests AS
SELECT r.*,
       l.owner_id,
       l.kind                                                           AS listing_kind,
       l.title                                                          AS listing_title,
       CASE l.kind WHEN 'OFFER' THEN l.owner_id ELSE r.requester_id END AS giver_id,
       CASE l.kind WHEN 'OFFER' THEN r.requester_id ELSE l.owner_id END AS receiver_id
FROM requests r
JOIN listings l ON l.id = r.listing_id;

CREATE VIEW v_listings AS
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
JOIN users u ON u.id = l.owner_id;

CREATE VIEW v_user_ratings AS
SELECT ratee_id AS user_id, round(avg(score), 2) AS average, count(*) AS count
FROM ratings
GROUP BY ratee_id;

-- Must always be empty: rows here mean a counter was changed outside the triggers.
CREATE VIEW v_counter_drift AS
SELECT *
FROM (SELECT u.id AS user_id, u.given_count, u.received_count,
             (SELECT coalesce(sum(quantity), 0) FROM v_requests
              WHERE giver_id = u.id AND status = 'DELIVERED')    AS real_given,
             (SELECT coalesce(sum(quantity), 0) FROM v_requests
              WHERE receiver_id = u.id AND status = 'DELIVERED') AS real_received
      FROM users u)
WHERE given_count <> real_given OR received_count <> real_received;

-- Must always be empty: remaining = total - everything approved or delivered.
CREATE VIEW v_stock_drift AS
SELECT *
FROM (SELECT l.id AS listing_id, l.total_quantity, l.remaining_quantity,
             (SELECT coalesce(sum(r.quantity), 0) FROM requests r
              WHERE r.listing_id = l.id AND r.status IN ('APPROVED', 'DELIVERED')) AS reserved
      FROM listings l)
WHERE remaining_quantity <> total_quantity - reserved;
