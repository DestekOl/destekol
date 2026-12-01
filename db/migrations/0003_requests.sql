-- 0003: Talepler, teslim kodları, güvenli noktalar, buluşmalar ve mesajlar.
--
-- Bir bağışın yolculuğu: talep (PENDING) -> sahibi kabul eder (APPROVED, stok ayrılır, teslim kodu oluşur) ->
-- güvenli noktada buluşulur -> kod okutulur (DELIVERED). Her adımın kuralı 0007 dosyasındaki trigger'larla korunur.

-- ---------------------------------------------------------------------------------------------------------
-- requests: bir ilana yapılan talepler.
-- Veren ve alan ayrı sütunlarda tutulmaz, ilanın türünden türetilir (v_requests görünümü, 0006): bağış ilanında sahip
-- verendir, ihtiyaç ilanında sahip alandır. Aynı bilgiyi iki yerde tutmak çelişki riski doğururdu.
-- İlişkiler: listings ile N:1, users ile N:1 (talep eden), handovers ve meetings ile 1:1, messages ve ratings ile 1:N.
-- Talep silinmez (trg_requests_no_delete): geçmiş istatistik ve değerlendirmelerin dayanağıdır.
-- ---------------------------------------------------------------------------------------------------------
CREATE TABLE requests (
    id            INTEGER PRIMARY KEY,
    -- Talep edilen ilan. RESTRICT: talebi olan ilan silinemez.
    listing_id    INTEGER NOT NULL REFERENCES listings (id) ON DELETE RESTRICT,
    -- Talebi gönderen kişi.
    requester_id  INTEGER NOT NULL REFERENCES users (id) ON DELETE RESTRICT,
    -- İstenen adet. En az 1. İlandaki kalan adedi aşıp aşmadığını trigger denetler (başka tabloya bakmak gerekir).
    quantity      INTEGER NOT NULL DEFAULT 1 CHECK (quantity >= 1),
    -- Talep eden kişinin kısa notu (ör. beden uygun).
    note          TEXT NOT NULL DEFAULT '' CHECK (length(note) <= 500),
    -- Durum makinesi: PENDING -> APPROVED veya REJECTED veya CANCELLED, APPROVED -> DELIVERED veya CANCELLED.
    -- Hangi geçişlerin yasal olduğunu trg_requests_transition_guard denetler.
    status        TEXT NOT NULL DEFAULT 'PENDING'
                  CHECK (status IN ('PENDING', 'APPROVED', 'REJECTED', 'CANCELLED', 'DELIVERED')),
    -- Talebin neden bittiği: OWNER, LISTING_CLOSED, NO_SHOW, ACCOUNT_CLOSED gibi bir kod.
    status_reason TEXT,
    -- İptali yapan kişi (iki taraftan biri veya hesap kapanışında sistem adına işlemi yapan).
    cancelled_by  INTEGER REFERENCES users (id),
    created_at    TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    -- Sahibinin kabul veya ret verdiği an.
    decided_at    TEXT,
    -- Teslimin gerçekleştiği an.
    delivered_at  TEXT
) STRICT;

-- Bir kişi bir ilana aynı anda tek açık (PENDING veya APPROVED) talep gönderebilir. Kısmi tekil indeks: kapanmış
-- talepler indekse girmez, yani Ayşe talebi iptal edip yenisini açabilir. Önce "var mı?" diye sorgulayıp sonra eklemek
-- yerine kuralı veritabanına yaptırdık: iki tarayıcı sekmesinden aynı anda tıklanırsa ikincisi çakışıp reddedilir.
CREATE UNIQUE INDEX uq_requests_open ON requests (listing_id, requester_id)
    WHERE status IN ('PENDING', 'APPROVED');
-- İlan sahibinin "bu ilana gelen talepler" ekranı ve stok denetimi için.
CREATE INDEX ix_requests_listing ON requests (listing_id, status);
-- Kişinin "gönderdiğim talepler" ekranı için.
CREATE INDEX ix_requests_requester ON requests (requester_id, status);

-- ---------------------------------------------------------------------------------------------------------
-- handovers: teslim kodu (QR anahtarı ve 6 haneli PIN). Talep onaylanınca oluşur, alan kişi gösterir, veren okutur.
-- Neden: bağışın gerçekten elden teslim edildiğinin kanıtı. used_at dolmadan talep DELIVERED olamaz
-- (trg_requests_deliver_guard).
-- İlişki: requests ile 1:1 (birincil anahtar aynı zamanda talebin numarasıdır). Talep silinirse kod da gider.
-- ---------------------------------------------------------------------------------------------------------
CREATE TABLE handovers (
    -- Hangi talebin kodu. Birincil anahtar olduğu için talep başına tek kod olur.
    request_id INTEGER PRIMARY KEY REFERENCES requests (id) ON DELETE CASCADE,
    -- QR içindeki uzun rastgele anahtar. Tekil ve en az 32 karakter: tahmin edilemesin.
    token      TEXT NOT NULL UNIQUE CHECK (length(token) >= 32),
    -- Elle yazılan 6 haneli PIN. NOT GLOB '*[^0-9]*' yalnız rakam olmasını zorunlu kılar.
    pin        TEXT NOT NULL CHECK (length(pin) = 6 AND pin NOT GLOB '*[^0-9]*'),
    -- Kodun doğru girildiği an. Dolu olması "teslim kanıtlandı" demektir.
    used_at    TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
) STRICT;

-- ---------------------------------------------------------------------------------------------------------
-- safe_points: güvenli buluşma noktaları (karakol, belediye, kampüs girişi...). Yönetici ekler.
-- Sistem, iki tarafın adreslerinin orta noktasına en yakın noktaları önerir. Yabancı birini eve çağırmamak için.
-- İlişki: meetings ile 1:N.
-- ---------------------------------------------------------------------------------------------------------
CREATE TABLE safe_points (
    id         INTEGER PRIMARY KEY,
    -- Yerin adı.
    name       TEXT NOT NULL,
    -- Yerin türü. Ekrandaki etiketler api/config/catalog.py içindedir.
    type       TEXT NOT NULL CHECK (type IN ('POLICE', 'MUNICIPALITY', 'CAMPUS', 'MALL', 'PTT', 'OTHER')),
    city       TEXT NOT NULL,
    district   TEXT NOT NULL,
    -- Açık adres.
    address    TEXT NOT NULL,
    -- Konum. Dünya sınırları dışında değer kaydedilemez.
    latitude   REAL NOT NULL CHECK (latitude BETWEEN -90 AND 90),
    longitude  REAL NOT NULL CHECK (longitude BETWEEN -180 AND 180),
    -- Kapalı nokta (active = 0) önerilmez. Silinmez: geçmiş buluşmalar bu noktaya bağlıdır.
    active     INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
) STRICT;

-- Şehre göre aktif noktaları listelemek için.
CREATE INDEX ix_safe_points_city ON safe_points (city, active);

-- ---------------------------------------------------------------------------------------------------------
-- meetings: onaylı bir talebin buluşma planı (nokta ve saat).
-- İlişkiler: requests ile 1:1 (UNIQUE), safe_points ile N:1. Planı yalnız onaylı talep için yapılabilir
-- (trg_meetings_insert_guard).
-- ---------------------------------------------------------------------------------------------------------
CREATE TABLE meetings (
    id             INTEGER PRIMARY KEY,
    -- Talep başına tek buluşma: UNIQUE. Yeniden planlama yeni satır açmaz, mevcut satırı günceller.
    request_id     INTEGER NOT NULL UNIQUE REFERENCES requests (id) ON DELETE CASCADE,
    -- Seçilen güvenli nokta. RESTRICT: buluşması olan nokta silinemez.
    safe_point_id  INTEGER NOT NULL REFERENCES safe_points (id) ON DELETE RESTRICT,
    -- Buluşma saati. Boş olabilir: önce yer belirlenip saat sonra konuşulabilir.
    meeting_at     TEXT,
    -- Durum: SCHEDULED planlı, COMPLETED teslimle bitti, CANCELLED talep iptal oldu, NO_SHOW biri gelmedi.
    status         TEXT NOT NULL DEFAULT 'SCHEDULED'
                   CHECK (status IN ('SCHEDULED', 'COMPLETED', 'CANCELLED', 'NO_SHOW')),
    -- Gelmeyen kişi. Yalnız NO_SHOW durumunda dolu olur (aşağıdaki CHECK).
    absent_user_id INTEGER REFERENCES users (id),
    -- Planı yapan kişi.
    set_by         INTEGER NOT NULL REFERENCES users (id),
    created_at     TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at     TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    -- Tutarlılık kuralı: durum NO_SHOW ise gelmeyen kişi mutlaka yazılı, değilse mutlaka boş olmalı.
    -- Böylece "gelmedi" denip kimin gelmediği belirsiz kalamaz ve tersine, gelmeyen kişi yazılıyken durum başka olamaz.
    CHECK ((status = 'NO_SHOW') = (absent_user_id IS NOT NULL))
) STRICT;

-- ---------------------------------------------------------------------------------------------------------
-- messages: talebin iki tarafı arasındaki yazışma.
-- Yalnız talebin veren ve alan tarafı mesaj yazabilir (trg_messages_insert_guard). Yabancı kişi yazamaz.
-- İlişki: requests ile N:1, users ile N:1 (gönderen).
-- ---------------------------------------------------------------------------------------------------------
CREATE TABLE messages (
    id         INTEGER PRIMARY KEY,
    request_id INTEGER NOT NULL REFERENCES requests (id) ON DELETE CASCADE,
    sender_id  INTEGER NOT NULL REFERENCES users (id) ON DELETE RESTRICT,
    -- Mesaj metni. Yalnız boşluktan oluşan veya 1000 karakteri aşan mesaj kaydedilmez.
    body       TEXT NOT NULL CHECK (length(trim(body)) BETWEEN 1 AND 1000),
    -- Karşı tarafın okuduğu an. NULL ise okunmamıştır (okunmamış mesaj sayısı bundan çıkar).
    read_at    TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
) STRICT;

-- Bir talebin yazışması, id sırasıyla (yani gönderilme sırasıyla) okunur.
CREATE INDEX ix_messages_request ON messages (request_id, id);
