-- 0011: Sınırsız adet. Bağış (OFFER) ilanı "elimde hep var" diyebilir (ör. her gün ekmek veren fırın, gıda bankası).
-- İhtiyaç (NEED) ilanı sabit adetli kalır: bir şeyin sınırsız ihtiyacı olmaz.
--
-- Temsil: listings.unlimited bayrağı. Adet kolonları NULL yapılmaz (tablo yeniden kurmak gerekirdi); sınırsız satırda
-- total_quantity = remaining_quantity = 100 sabit kalır. 100, talep başına izin verilen üst sınırdır, bu yüzden mevcut
-- "istenen adet kalanı aşamaz" denetimleri (0007) değişmeden doğru çalışır: sınırsız ilana talep başına en çok 100 istenir.
-- Stok hiç azalmadığı için ilan tükenmez (EXHAUSTED) ve stok yüzünden COMPLETED olmaz.
--
-- ALTER TABLE ADD COLUMN: DEFAULT 0 mevcut ilanları "sınırlı" bırakır. CHECK, sınırsız bayrağını yalnız bağışa izin verir
-- (elle SQL yazılsa bile ihtiyaç ilanı sınırsız olamaz).
ALTER TABLE listings ADD COLUMN unlimited INTEGER NOT NULL DEFAULT 0
    CHECK (unlimited IN (0, 1) AND (unlimited = 0 OR kind = 'OFFER'));

-- v_listings "SELECT l.*" olduğu için yeni kolonu kendiliğinden taşır (SQLite * işaretini her sorguda yeniden açar).

-- Trigger yerinde değiştirilemez: DROP ve CREATE. Gövdeler 0007 ile aynıdır, yalnız WHEN koşuluna sınırsız denetimi eklendi.
DROP TRIGGER trg_stock_reserve;
CREATE TRIGGER trg_stock_reserve
AFTER UPDATE OF status ON requests
WHEN OLD.status = 'PENDING' AND NEW.status = 'APPROVED'
 AND NOT (SELECT unlimited FROM listings WHERE id = NEW.listing_id)
-- Talep onaylanınca istenen adet ilanın kalan stoğundan düşer (rezerve edilir). Örnek: 5 adetlik ilanda Ayşe 3 adetlik
-- talebi onaylarsa kalan 2 olur. Stok yalnız bu trigger ile azalır, uygulama kodu kalan adedi elle değiştirmez.
-- Sınırsız ilanda stok düşmez: kalan adet hep 100'dür.
BEGIN
    UPDATE listings SET remaining_quantity = remaining_quantity - NEW.quantity WHERE id = NEW.listing_id;
END;

DROP TRIGGER trg_stock_release;
CREATE TRIGGER trg_stock_release
AFTER UPDATE OF status ON requests
WHEN OLD.status = 'APPROVED' AND NEW.status = 'CANCELLED'
 AND NOT (SELECT unlimited FROM listings WHERE id = OLD.listing_id)
-- Onaylanmış talep iptal edilirse ayrılan adet ilana geri döner. Örnek: Ayşe 3 montun 1'ini Mehmet'e onaylar, Mehmet
-- gelmez ve iptal edilir: kalan 2'den yine 3'e çıkar. Bekleyen (henüz stok ayırmamış) talebin iptali stoğa dokunmaz.
-- Sınırsız ilanda stok düşmediği için geri eklenecek bir şey de yoktur.
BEGIN
    UPDATE listings SET remaining_quantity = remaining_quantity + OLD.quantity WHERE id = OLD.listing_id;
END;

-- v_stock_drift (0006): sınırsız ilanda "kalan = ilk adet - ayrılan" kuralı geçerli değildir, bu ilanlar dışarıda tutulur.
DROP VIEW v_stock_drift;
CREATE VIEW v_stock_drift AS
-- v_stock_drift: ilan stoğunun talep kayıtlarıyla uyuşmadığı ilanlar. Her zaman BOŞ olmalıdır.
-- Kural: kalan adet = ilk adet eksi onaylı veya teslim edilmiş taleplerin toplamı. Örnek: 5 adetlik ilanda Ayşe 3 adet,
-- Mehmet 1 adet onaylandıysa kalan 1 olmalıdır. Başka bir değer stoğun trigger dışında değiştirildiğini gösterir.
-- Sınırsız ilanlar (unlimited = 1) stok tutmaz, kuralın dışındadır.
SELECT *
FROM (SELECT l.id AS listing_id, l.total_quantity, l.remaining_quantity,
             (SELECT coalesce(sum(r.quantity), 0) FROM requests r
              WHERE r.listing_id = l.id AND r.status IN ('APPROVED', 'DELIVERED')) AS reserved
      FROM listings l
      WHERE l.unlimited = 0)
WHERE remaining_quantity <> total_quantity - reserved;
