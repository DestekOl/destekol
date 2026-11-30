-- Last line of defence: these rules hold even if a bug or a manual query bypasses the API.
-- 'destekol:<key>' texts are mapped to user messages in api/config/messages.py.

-- === requests: creation ===

CREATE TRIGGER trg_requests_insert_guard
BEFORE INSERT ON requests
BEGIN
    SELECT RAISE(ABORT, 'destekol:request.must_start_pending') WHERE NEW.status <> 'PENDING';
    SELECT RAISE(ABORT, 'destekol:request.own_listing')
    WHERE EXISTS (SELECT 1 FROM listings WHERE id = NEW.listing_id AND owner_id = NEW.requester_id);
    SELECT RAISE(ABORT, 'destekol:request.listing_unavailable')
    WHERE NOT EXISTS (SELECT 1 FROM listings
                      WHERE id = NEW.listing_id AND review_status = 'APPROVED' AND status = 'ACTIVE'
                        AND expires_at > strftime('%Y-%m-%dT%H:%M:%fZ', 'now'));
    SELECT RAISE(ABORT, 'destekol:request.insufficient_stock')
    WHERE NEW.quantity > (SELECT remaining_quantity FROM listings WHERE id = NEW.listing_id);
END;

-- === requests: state machine ===
-- PENDING -> APPROVED | REJECTED | CANCELLED ;  APPROVED -> DELIVERED | CANCELLED ;  the rest is final.

CREATE TRIGGER trg_requests_transition_guard
BEFORE UPDATE OF status ON requests
WHEN OLD.status <> NEW.status
 AND NOT (OLD.status = 'PENDING' AND NEW.status IN ('APPROVED', 'REJECTED', 'CANCELLED'))
 AND NOT (OLD.status = 'APPROVED' AND NEW.status IN ('DELIVERED', 'CANCELLED'))
BEGIN
    SELECT RAISE(ABORT, 'destekol:request.illegal_transition');
END;

CREATE TRIGGER trg_requests_frozen_columns
BEFORE UPDATE OF listing_id, requester_id, quantity ON requests
BEGIN
    SELECT RAISE(ABORT, 'destekol:request.immutable');
END;

CREATE TRIGGER trg_requests_no_delete
BEFORE DELETE ON requests
BEGIN
    SELECT RAISE(ABORT, 'destekol:request.cannot_delete');
END;

CREATE TRIGGER trg_requests_approve_guard
BEFORE UPDATE OF status ON requests
WHEN OLD.status = 'PENDING' AND NEW.status = 'APPROVED'
BEGIN
    SELECT RAISE(ABORT, 'destekol:request.insufficient_stock')
    WHERE NEW.quantity > (SELECT remaining_quantity FROM listings WHERE id = NEW.listing_id);
END;

CREATE TRIGGER trg_requests_deliver_guard
BEFORE UPDATE OF status ON requests
WHEN OLD.status = 'APPROVED' AND NEW.status = 'DELIVERED'
BEGIN
    SELECT RAISE(ABORT, 'destekol:handover.code_required')
    WHERE NOT EXISTS (SELECT 1 FROM handovers WHERE request_id = NEW.id AND used_at IS NOT NULL);
END;

-- === stock ===

CREATE TRIGGER trg_stock_reserve
AFTER UPDATE OF status ON requests
WHEN OLD.status = 'PENDING' AND NEW.status = 'APPROVED'
BEGIN
    UPDATE listings SET remaining_quantity = remaining_quantity - NEW.quantity WHERE id = NEW.listing_id;
END;

CREATE TRIGGER trg_stock_release
AFTER UPDATE OF status ON requests
WHEN OLD.status = 'APPROVED' AND NEW.status = 'CANCELLED'
BEGIN
    UPDATE listings SET remaining_quantity = remaining_quantity + OLD.quantity WHERE id = OLD.listing_id;
END;

CREATE TRIGGER trg_listing_exhausted
AFTER UPDATE OF remaining_quantity ON listings
WHEN NEW.remaining_quantity = 0 AND NEW.status = 'ACTIVE'
BEGIN
    UPDATE listings SET status = 'EXHAUSTED' WHERE id = NEW.id;
END;

-- A listing closed, expired or removed in the meantime keeps its status; only EXHAUSTED reopens.
CREATE TRIGGER trg_listing_restocked
AFTER UPDATE OF remaining_quantity ON listings
WHEN NEW.remaining_quantity > 0 AND NEW.status = 'EXHAUSTED'
BEGIN
    UPDATE listings SET status = 'ACTIVE' WHERE id = NEW.id;
END;

CREATE TRIGGER trg_listing_completed
AFTER UPDATE OF status ON requests
WHEN OLD.status = 'APPROVED' AND NEW.status = 'DELIVERED'
BEGIN
    UPDATE listings SET status = 'COMPLETED'
    WHERE id = NEW.listing_id AND status = 'EXHAUSTED'
      AND NOT EXISTS (SELECT 1 FROM requests WHERE listing_id = NEW.listing_id AND status = 'APPROVED');
END;

-- === statistics and points ===

CREATE TRIGGER trg_delivery_statistics
AFTER UPDATE OF status ON requests
WHEN OLD.status = 'APPROVED' AND NEW.status = 'DELIVERED'
BEGIN
    UPDATE users
    SET given_count = given_count + NEW.quantity,
        points = points + NEW.quantity
                 * coalesce((SELECT p.points FROM point_rules p WHERE p.code = 'DELIVERY_PER_UNIT'), 0)
    WHERE id = (SELECT giver_id FROM v_requests WHERE id = NEW.id);
    UPDATE users
    SET received_count = received_count + NEW.quantity
    WHERE id = (SELECT receiver_id FROM v_requests WHERE id = NEW.id);
END;

-- === meetings and handovers follow the request ===

CREATE TRIGGER trg_meeting_completed
AFTER UPDATE OF status ON requests
WHEN OLD.status = 'APPROVED' AND NEW.status = 'DELIVERED'
BEGIN
    UPDATE meetings SET status = 'COMPLETED' WHERE request_id = NEW.id AND status = 'SCHEDULED';
END;

CREATE TRIGGER trg_meeting_cancelled
AFTER UPDATE OF status ON requests
WHEN OLD.status = 'APPROVED' AND NEW.status = 'CANCELLED'
BEGIN
    UPDATE meetings SET status = 'CANCELLED' WHERE request_id = NEW.id AND status = 'SCHEDULED';
    DELETE FROM handovers WHERE request_id = NEW.id;
END;

CREATE TRIGGER trg_handovers_insert_guard
BEFORE INSERT ON handovers
BEGIN
    SELECT RAISE(ABORT, 'destekol:handover.not_ready')
    WHERE NOT EXISTS (SELECT 1 FROM requests WHERE id = NEW.request_id AND status = 'APPROVED');
END;

CREATE TRIGGER trg_meetings_insert_guard
BEFORE INSERT ON meetings
BEGIN
    SELECT RAISE(ABORT, 'destekol:meeting.not_approved')
    WHERE NOT EXISTS (SELECT 1 FROM requests WHERE id = NEW.request_id AND status = 'APPROVED');
END;

-- === participants only ===

CREATE TRIGGER trg_messages_insert_guard
BEFORE INSERT ON messages
BEGIN
    SELECT RAISE(ABORT, 'destekol:request.not_found')
    WHERE NOT EXISTS (SELECT 1 FROM v_requests
                      WHERE id = NEW.request_id AND NEW.sender_id IN (giver_id, receiver_id));
END;

CREATE TRIGGER trg_ratings_insert_guard
BEFORE INSERT ON ratings
BEGIN
    SELECT RAISE(ABORT, 'destekol:rating.not_completed')
    WHERE NOT EXISTS (SELECT 1 FROM v_requests
                      WHERE id = NEW.request_id AND status = 'DELIVERED'
                        AND NEW.rater_id IN (giver_id, receiver_id)
                        AND NEW.ratee_id IN (giver_id, receiver_id));
END;

-- === audit trail is append-only ===

CREATE TRIGGER trg_audit_no_update BEFORE UPDATE ON audit_logs
BEGIN
    SELECT RAISE(ABORT, 'destekol:audit.append_only');
END;

CREATE TRIGGER trg_audit_no_delete BEFORE DELETE ON audit_logs
BEGIN
    SELECT RAISE(ABORT, 'destekol:audit.append_only');
END;
