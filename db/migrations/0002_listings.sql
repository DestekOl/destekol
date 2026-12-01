-- 0002: Kategoriler, ilanlar, etiketler ve haftalık başvuru kotası.
--
-- Bir bağış platformunun çekirdeği: kişiler ilan açar (elimde fazla var ya da ihtiyacım var), diğerleri bu ilanlara
-- talepte bulunur (talepler 0003 dosyasındadır). Burada iki ayrı soru bilerek ayrı sütunlarda tutulur:
-- "Yönetici onayladı mı?" (review_status) ve "İlan hayatının hangi aşamasında?" (status).

-- ---------------------------------------------------------------------------------------------------------
-- categories: ilan kategorileri (Yemek, Giyim, Teknoloji...). Başlangıç satırları 0008 dosyasında eklenir.
-- Neden kodda sabit değil tabloda: yönetici yeni kategoriyi program değişmeden ekleyebilsin.
-- İlişki: listings ile 1:N (bir kategoride çok ilan, bir ilanın tek kategorisi).
-- ---------------------------------------------------------------------------------------------------------
CREATE TABLE categories (
    id          INTEGER PRIMARY KEY,
    -- Program içinde kullanılan kısa kimlik (FOOD, BOOK...). Büyük harf zorunlu ve tekil: iki kategori aynı kodu
    -- taşıyamaz.
    code        TEXT NOT NULL UNIQUE CHECK (code = upper(code)),
    -- Ekranda görünen ad (Yemek & Erzak). Tekildir, aynı adlı iki kategori kafa karıştırır.
    name        TEXT NOT NULL UNIQUE,
    -- Kısa açıklama. Kategori seçim ekranında gösterilir.
    description TEXT NOT NULL DEFAULT '',
    -- Ekranda kullanılacak simge adı.
    icon        TEXT NOT NULL DEFAULT 'box',
    -- Çabuk bozulan kategori mi (yemek gibi)? Öyleyse ilanın ömrü kısa olur ve hijyen beyanı istenir.
    perishable  INTEGER NOT NULL DEFAULT 0 CHECK (perishable IN (0, 1)),
    -- Pasif kategori yeni ilan almaz ama eski ilanlar bozulmaz. Kategori silinmez, pasife alınır.
    active      INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    -- Listede görünme sırası. Küçük olan önce gelir.
    sort_order  INTEGER NOT NULL DEFAULT 100
) STRICT;

-- ---------------------------------------------------------------------------------------------------------
-- listings: bağış (OFFER) ve ihtiyaç (NEED) ilanları.
-- OFFER: ilan sahibi verir, talep eden alır. NEED: ilan sahibi ister, talep eden yardım eder (roller ters döner).
-- İlişkiler: users ile N:1 (sahip), categories ile N:1, addresses ile N:1 (isteğe bağlı), requests ile 1:N.
-- Kullanan görünüm: v_listings. Kullanan trigger'lar: trg_stock_* ve trg_listing_* (0007).
-- ---------------------------------------------------------------------------------------------------------
CREATE TABLE listings (
    id                 INTEGER PRIMARY KEY,
    -- İlan sahibi. RESTRICT: ilanı olan kullanıcı satırı silinemez (zaten kullanıcılar silinmez, anonimleştirilir).
    owner_id           INTEGER NOT NULL REFERENCES users (id) ON DELETE RESTRICT,
    -- OFFER: bağış veriyorum. NEED: ihtiyacım var. Veren ve alan taraf buna göre belirlenir (v_requests).
    kind               TEXT NOT NULL CHECK (kind IN ('OFFER', 'NEED')),
    -- Kategori. RESTRICT: ilanı olan kategori silinemez, yalnız pasife alınır.
    category_id        INTEGER NOT NULL REFERENCES categories (id) ON DELETE RESTRICT,
    -- Başlık. trim ile yalnız boşluktan oluşan başlık reddedilir.
    title              TEXT NOT NULL CHECK (length(trim(title)) BETWEEN 3 AND 120),
    -- Serbest açıklama.
    description        TEXT NOT NULL DEFAULT '',
    -- Eşyanın durumu. Zorunlu değil: yemek gibi kategorilerde anlamsızdır.
    condition          TEXT CHECK (condition IN ('NEW', 'LIKE_NEW', 'GOOD', 'USED')),
    -- İlk adet. 1 ile 100 arası: tek ilanla yüzlerce parça vermek yerine ayrı ilan açılması beklenir.
    total_quantity     INTEGER NOT NULL DEFAULT 1 CHECK (total_quantity BETWEEN 1 AND 100),
    -- Kalan adet. 0 ile ilk adet arasında kalmak zorundadır: stok eksiye düşemez ve ilk adedi aşamaz.
    -- Onaylanan talep düşürür, iptal geri ekler. Elle değil trigger'larla (0007) değişir.
    remaining_quantity INTEGER NOT NULL CHECK (remaining_quantity BETWEEN 0 AND total_quantity),
    -- Yemek ilanında verenin hijyen koşullarını onayladığı beyan.
    hygiene_confirmed  INTEGER NOT NULL DEFAULT 0 CHECK (hygiene_confirmed IN (0, 1)),
    -- İlanın açıldığı kayıtlı adres. Adres silinirse alan boşalır (SET NULL), ilan ve konumu bozulmaz.
    address_id         INTEGER REFERENCES addresses (id) ON DELETE SET NULL,
    -- İl, ilçe ve koordinat adresten kopyalanır: kişi adresini sonradan değiştirse de mevcut ilan yerinden oynamaz.
    city               TEXT NOT NULL,
    district           TEXT NOT NULL,
    latitude           REAL NOT NULL CHECK (latitude BETWEEN -90 AND 90),
    longitude          REAL NOT NULL CHECK (longitude BETWEEN -180 AND 180),
    -- Yüklenen fotoğrafın upload klasöründeki yolu. Dosya veritabanında değil diskte durur.
    photo_path         TEXT,
    -- İki bağımsız soru: "yönetici onayladı mı?" (review_status) ve "ilan hayatının neresinde?" (status).
    -- Onay bekleyen ilan ACTIVE olabilir ama yayına girmez, onaylı ilan da kapalı olabilir.
    review_status      TEXT NOT NULL DEFAULT 'PENDING' CHECK (review_status IN ('PENDING', 'APPROVED', 'REJECTED')),
    -- Yöneticinin onay veya ret notu (ret gerekçesi).
    review_note        TEXT,
    -- İncelemeyi yapan yönetici ve zamanı.
    reviewed_by        INTEGER REFERENCES users (id),
    reviewed_at        TEXT,
    -- Yaşam durumu: ACTIVE yayında, EXHAUSTED stok bitti ama teslimler sürüyor, COMPLETED bütün teslimler bitti,
    -- CLOSED sahibi kapattı, EXPIRED süresi doldu, REMOVED yönetici kaldırdı.
    status             TEXT NOT NULL DEFAULT 'ACTIVE'
                       CHECK (status IN ('ACTIVE', 'EXHAUSTED', 'COMPLETED', 'CLOSED', 'EXPIRED', 'REMOVED')),
    -- Kapanma veya kaldırma nedeni.
    status_reason      TEXT,
    -- Son yayın zamanı. Yemek ilanında kısa, diğerlerinde uzundur. Bakım turu süresi dolanları EXPIRED yapar.
    expires_at         TEXT NOT NULL,
    created_at         TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at         TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
) STRICT;

-- Ana sayfa akışı: "onaylı ve yayında olan, şu türde ve şu kategorideki ilanlar" sorgusu için bileşik indeks.
-- Sütun sırası eşitlik süzgeçlerinin en seçiciden en genele dizilişini izler.
CREATE INDEX ix_listings_feed ON listings (review_status, status, kind, category_id);
-- "İlanlarım" ekranı ve sahibin açık ilan sayısı sınırı için.
CREATE INDEX ix_listings_owner ON listings (owner_id, status);
-- Şehre göre süzme için.
CREATE INDEX ix_listings_city ON listings (city);
-- Yarıçap aramasında enlem ve boylam kutusuyla kaba eleme için (önce kutu, sonra tam uzaklık hesabı).
CREATE INDEX ix_listings_location ON listings (latitude, longitude);
-- Bakım turu "süresi dolmuş ve hâlâ yayında" ilanları bulurken bütün tabloyu taramasın diye.
CREATE INDEX ix_listings_expiry ON listings (status, expires_at);

-- ---------------------------------------------------------------------------------------------------------
-- tags: etiketler, anahtar/değer çifti olarak. Örnek: ("renk", "siyah"), ("beden", "m").
-- Neden ayrı tablo: bir ilanın birden çok değeri olabilir (hem siyah hem lacivert). Böyle çok değerli özellik
-- tek sütuna virgülle yazılırsa birinci normal formu bozar ve aranamaz. Burada her çift bir kez saklanır,
-- birçok ilan paylaşır.
-- İlişki: listings ile listing_tags üzerinden N:M.
-- ---------------------------------------------------------------------------------------------------------
CREATE TABLE tags (
    id    INTEGER PRIMARY KEY,
    -- Özellik adı (renk, beden...). Boş veya yalnız boşluktan oluşan anahtar olmaz.
    key   TEXT NOT NULL CHECK (length(trim(key)) BETWEEN 1 AND 30),
    -- Özellik değeri (siyah, m...).
    value TEXT NOT NULL CHECK (length(trim(value)) BETWEEN 1 AND 60),
    -- Aynı çift iki kez saklanmaz: "renk siyah" bir tanedir ve bütün ilanlar onu paylaşır.
    UNIQUE (key, value)
) STRICT;

-- ---------------------------------------------------------------------------------------------------------
-- listing_tags: ilan ile etiket arasındaki N:M ara tablosu.
-- Bileşik birincil anahtar (listing_id, tag_id) aynı etiketin aynı ilana iki kez bağlanmasını engeller.
-- WITHOUT ROWID: satırı zaten anahtarıyla bulduğumuz için gizli rowid sütunu gereksizdir, tablo daha küçük olur.
-- ---------------------------------------------------------------------------------------------------------
CREATE TABLE listing_tags (
    -- İlan silinirse etiket bağlantıları da gider (CASCADE). Etiketin kendisi başka ilanlarda kalır.
    listing_id INTEGER NOT NULL REFERENCES listings (id) ON DELETE CASCADE,
    -- Kullanımdaki etiket silinemez (RESTRICT): kimsenin bağlı olmadığı etiket ancak elle temizlenebilir.
    tag_id     INTEGER NOT NULL REFERENCES tags (id) ON DELETE RESTRICT,
    PRIMARY KEY (listing_id, tag_id)
) STRICT, WITHOUT ROWID;

-- Birincil anahtar "ilan -> etiketleri" yönünü hızlandırır. Bu indeks ters yönü, yani "bu etikete sahip ilanlar"
-- sorgusunu (etiketle filtreleme ve öneri sayımı) hızlandırır.
CREATE INDEX ix_listing_tags_tag ON listing_tags (tag_id, listing_id);

-- ---------------------------------------------------------------------------------------------------------
-- quota_uses: haftalık başvuru hakkı kullanımları. Her satır bir hak harcamasıdır.
-- Neden: bir şey istemek (ihtiyaç ilanı açmak veya bağış ilanına talep göndermek) haftada sınırlıdır, kötüye kullanım
-- ve toplu talep yağmuru önlensin. Bağış vermek hiçbir zaman sınırlanmaz. Kota, kayan 7 günlük pencerede satır
-- sayısıdır.
-- İlişki: users ile N:1.
-- ---------------------------------------------------------------------------------------------------------
CREATE TABLE quota_uses (
    id         INTEGER PRIMARY KEY,
    user_id    INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    -- Hakkın neye harcandığı: ihtiyaç ilanı açmaya veya talep göndermeye.
    reason     TEXT NOT NULL CHECK (reason IN ('NEED_LISTING', 'REQUEST')),
    -- Harcamanın bağlı olduğu kaydın numarası (ilan veya talep id'si). Yabancı anahtar değildir, çünkü reason'a göre
    -- iki farklı tabloyu gösterir.
    ref_id     INTEGER NOT NULL,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    -- Aynı kayıt için hak iki kez düşülemez (tekrarlanan istek veya hata durumunda çifte sayım olmasın).
    UNIQUE (reason, ref_id)
) STRICT;

-- Kota sorgusu "bu kişinin son 7 gündeki kullanımları" der: kişiye göre sınırlar, zamana göre aralık tarar.
CREATE INDEX ix_quota_uses_window ON quota_uses (user_id, created_at);
