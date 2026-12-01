-- 0004: Değerlendirmeler, rozetler, şikayetler ve puan kuralları (güven katmanı).
--
-- Platformun güvenliği yalnız kurallara değil itibara da dayanır: teslim sonrası karşılıklı puan, kazanılan rozetler ve
-- kötü davranışı bildiren şikayetler burada tutulur.

-- ---------------------------------------------------------------------------------------------------------
-- ratings: teslimden sonra iki tarafın birbirine verdiği 1-5 puan ve yorum.
-- İlişkiler: requests ile N:1 (bir talepte en çok iki puan: veren ve alan), users ile N:1 (puanlayan ve puanlanan).
-- Yalnız teslim edilmiş talepte ve yalnız taraflar arasında puan verilebilir (trg_ratings_insert_guard, 0007).
-- ---------------------------------------------------------------------------------------------------------
CREATE TABLE ratings (
    id         INTEGER PRIMARY KEY,
    request_id INTEGER NOT NULL REFERENCES requests (id) ON DELETE CASCADE,
    -- Puanı veren kişi.
    rater_id   INTEGER NOT NULL REFERENCES users (id) ON DELETE RESTRICT,
    -- Puanlanan kişi.
    ratee_id   INTEGER NOT NULL REFERENCES users (id) ON DELETE RESTRICT,
    -- 1 ile 5 arası puan. Sınır dışı değer kaydedilemez.
    score      INTEGER NOT NULL CHECK (score BETWEEN 1 AND 5),
    -- İsteğe bağlı yorum.
    comment    TEXT NOT NULL DEFAULT '' CHECK (length(comment) <= 400),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    -- Bir talepte her kişi yalnız bir kez puan verebilir. Aksi halde biri kendine dost bir hesapla puanı şişirebilirdi.
    UNIQUE (request_id, rater_id),
    -- Kimse kendini puanlayamaz.
    CHECK (rater_id <> ratee_id)
) STRICT;

-- Profildeki "bu kişiye verilen puanlar, en yeni önce" sorgusu ve puan ortalaması hesabı için.
CREATE INDEX ix_ratings_ratee ON ratings (ratee_id, created_at);

-- ---------------------------------------------------------------------------------------------------------
-- user_badges: kullanıcıların kazandığı rozetler. Rozet kuralları veritabanında değil api/config/catalog.py
-- dosyasındadır,
-- bu tablo yalnız kimin neyi kazandığını kaydeder (kural değişince tablo değişmez).
-- İlişki: users ile N:1. Bileşik birincil anahtar (user_id, code) aynı rozetin iki kez verilmesini engeller.
-- WITHOUT ROWID: anahtarla erişilen küçük bir tablo olduğu için gizli rowid gereksizdir.
-- ---------------------------------------------------------------------------------------------------------
CREATE TABLE user_badges (
    user_id    INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    -- Rozet kodu (FIRST_STEP, VOLUNTEER...). Yabancı anahtar yoktur çünkü rozet listesi tabloda değil katalogdadır.
    code       TEXT NOT NULL,
    -- Rozetin kazanıldığı an.
    awarded_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    PRIMARY KEY (user_id, code)
) STRICT, WITHOUT ROWID;

-- ---------------------------------------------------------------------------------------------------------
-- reports: kullanıcı ve ilan şikayetleri. Yönetici kuyruğunda incelenir.
-- İlişkiler: users ile N:1 üç ayrı rolde (şikayet eden, şikayet edilen, sonuçlandıran).
-- target_type ve target_id şikayet edilen ilanı veya kullanıcıyı gösterir. İki farklı tabloyu gösterdiği için yabancı
-- anahtar değildir, bunun yerine subject_user_id her durumda gerçek bir kullanıcıya bağlanır.
-- ---------------------------------------------------------------------------------------------------------
CREATE TABLE reports (
    id              INTEGER PRIMARY KEY,
    -- Şikayet eden kişi.
    reporter_id     INTEGER NOT NULL REFERENCES users (id) ON DELETE RESTRICT,
    -- Hedefin türü ve numarası.
    target_type     TEXT NOT NULL CHECK (target_type IN ('LISTING', 'USER')),
    target_id       INTEGER NOT NULL,
    -- Şikayet edilen kişi: hedef ilansa ilanın sahibi, kullanıcıysa kendisi. Kuyrukta "kim kaç kez şikayet edildi"
    -- sayımı bu sütunla yapılır.
    subject_user_id INTEGER NOT NULL REFERENCES users (id) ON DELETE RESTRICT,
    -- Şikayet nedeni.
    reason          TEXT NOT NULL CHECK (reason IN ('FRAUD', 'INAPPROPRIATE', 'NO_SHOW', 'SPAM', 'OTHER')),
    -- Ayrıntı metni.
    details         TEXT NOT NULL DEFAULT '' CHECK (length(details) <= 1000),
    -- Durum: OPEN incelenmeyi bekliyor, RESOLVED çözüldü, DISMISSED yersiz bulundu.
    status          TEXT NOT NULL DEFAULT 'OPEN' CHECK (status IN ('OPEN', 'RESOLVED', 'DISMISSED')),
    -- Yöneticinin sonuç notu.
    resolution      TEXT,
    -- Sonuçlandıran yönetici ve zamanı.
    resolved_by     INTEGER REFERENCES users (id),
    created_at      TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    resolved_at     TEXT,
    -- Kimse kendini şikayet edemez.
    CHECK (reporter_id <> subject_user_id)
) STRICT;

-- Bir kişi aynı hedefi aynı anda yalnız bir kez şikayet edebilir (açık olan). Kısmi tekil indeks: şikayet sonuçlanınca
-- (OPEN dışına çıkınca) indeksten düşer, yani aynı sorun sonradan tekrar olursa yeni şikayet açılabilir.
CREATE UNIQUE INDEX uq_reports_open ON reports (reporter_id, target_type, target_id) WHERE status = 'OPEN';
-- "Bu kişi hakkında kaç açık şikayet var" sayımı için.
CREATE INDEX ix_reports_subject ON reports (subject_user_id, status);

-- ---------------------------------------------------------------------------------------------------------
-- point_rules: puan kuralları. Teslim trigger'ı (trg_delivery_statistics) ödülü buradan okur.
-- Neden tabloda: ödül değişince trigger kodu değiştirilmez, yalnız bir satır güncellenir.
-- WITHOUT ROWID: anahtarla erişilen küçük bir kural tablosu.
-- ---------------------------------------------------------------------------------------------------------
CREATE TABLE point_rules (
    -- Kural adı (başlangıç satırı DELIVERY_PER_UNIT, 0008 dosyasında).
    code   TEXT PRIMARY KEY,
    -- Verilen puan. Negatif olamaz: puan cezası bu tablonun işi değildir.
    points INTEGER NOT NULL CHECK (points >= 0)
) STRICT, WITHOUT ROWID;
