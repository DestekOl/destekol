-- 0005: Bildirim kutusu ve değiştirilemez denetim kaydı.

-- ---------------------------------------------------------------------------------------------------------
-- notifications: kullanıcının uygulama içi bildirim kutusu ("talebiniz kabul edildi", "yeni mesaj" gibi).
-- İlişki: users ile N:1. Kullanıcı silinirse bildirimleri de gider (CASCADE).
-- Başlık ve gövde, üretildiği anda api/config/messages.py şablonundan doldurulup yazılır: şablon sonradan değişse
-- bile eski bildirim o gün görüldüğü gibi kalır.
-- ---------------------------------------------------------------------------------------------------------
CREATE TABLE notifications (
    id          INTEGER PRIMARY KEY,
    -- Bildirimi alacak kişi.
    user_id     INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    -- Bildirim türü (request.approved, message.new...). Şablonu ve istemcideki simgeyi seçer.
    kind        TEXT NOT NULL,
    title       TEXT NOT NULL,
    body        TEXT NOT NULL,
    -- Bildirimin ait olduğu kayıt (tür ve numara): istemci tıklanınca doğru ekrana gitsin diye. İkisi de boş olabilir.
    target_type TEXT,
    target_id   INTEGER,
    -- Okunduğu an. NULL ise okunmamıştır.
    read_at     TEXT,
    created_at  TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
) STRICT;

-- Gelen kutusu ve "okunmamış sayısı" sorguları kişiye göre süzer ve okunma durumuna bakar.
CREATE INDEX ix_notifications_inbox ON notifications (user_id, read_at);

-- ---------------------------------------------------------------------------------------------------------
-- audit_logs: denetim kaydı, kim ne zaman ne yaptı. Yalnız eklenir, güncellenemez ve silinemez
-- (trg_audit_no_update ve trg_audit_no_delete, 0007). Bir olay olduğunda "bunu ben yapmadım" denememesi içindir.
-- İlişki: users ile N:1 (işlemi yapan). Kişi satırı silinemez (RESTRICT) çünkü kayıt kalıcı olmalıdır.
-- ---------------------------------------------------------------------------------------------------------
CREATE TABLE audit_logs (
    id         INTEGER PRIMARY KEY,
    -- İşlemi yapan kişi. Sistem kaynaklı olaylarda boş olabilir.
    actor_id   INTEGER REFERENCES users (id) ON DELETE RESTRICT,
    -- Olay adı (user.registered, request.delivered...).
    action     TEXT NOT NULL,
    -- Olayın ayrıntıları JSON metni olarak. json_valid, bozuk JSON'un kaydedilmesini engeller.
    detail     TEXT NOT NULL DEFAULT '{}' CHECK (json_valid(detail)),
    -- İşlemin geldiği IP adresi.
    ip_address TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
) STRICT;

-- Yönetici ekranı belirli bir olay türünü, en yeniden eskiye süzer.
CREATE INDEX ix_audit_logs_action ON audit_logs (action, id);
