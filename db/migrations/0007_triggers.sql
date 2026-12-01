-- 0007: Trigger'lar. Savunmanın son hattı: bu kurallar API'de bir hata olsa ya da biri veritabanına elle SQL yazsa
-- bile geçerlidir.
--
-- Trigger, bir tabloda INSERT, UPDATE veya DELETE olduğunda veritabanının kendiliğinden çalıştırdığı koddur.
-- BEFORE trigger işlemden önce çalışır ve RAISE(ABORT, ...) ile işlemi reddeder. AFTER trigger işlemden sonra çalışır
-- ve bağlı kayıtları günceller (stok, sayaç, buluşma durumu). Hepsi, tetikleyen komutla aynı işlemde (transaction)
-- çalışır: biri hata verirse hepsi geri alınır.
-- 'destekol:<anahtar>' biçimindeki hata metinleri api/config/messages.py içinde kullanıcı mesajına çevrilir.
-- NEW değişecek veya eklenecek satırın yeni halini, OLD eski halini gösterir.

-- === requests: oluşturma ===

CREATE TRIGGER trg_requests_insert_guard
BEFORE INSERT ON requests
-- Yeni talep eklenirken dört kuralı denetler:
-- 1) Talep her zaman PENDING başlar (doğrudan APPROVED eklenip onay atlanamaz).
-- 2) Kimse kendi ilanına talep gönderemez.
-- 3) İlan onaylı, yayında ve süresi dolmamış olmalı. Onay bekleyen veya kapanmış ilana talep açılamaz.
-- 4) İstenen adet ilandaki kalan adedi aşamaz. Örnek: 2 adet kalmışken 3 istenemez.
-- Bunlar başka tabloya (listings) bakmayı gerektirdiği için CHECK ile yazılamaz, trigger gerekir.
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

-- === requests: durum makinesi ===
-- PENDING -> APPROVED | REJECTED | CANCELLED ,  APPROVED -> DELIVERED | CANCELLED , gerisi son durumdur.

CREATE TRIGGER trg_requests_transition_guard
BEFORE UPDATE OF status ON requests
WHEN OLD.status <> NEW.status
 AND NOT (OLD.status = 'PENDING' AND NEW.status IN ('APPROVED', 'REJECTED', 'CANCELLED'))
 AND NOT (OLD.status = 'APPROVED' AND NEW.status IN ('DELIVERED', 'CANCELLED'))
-- Yasal olmayan durum geçişini reddeder. Örnekler: reddedilmiş talep sonradan onaylanamaz, beklerken doğrudan teslim
-- edilemez, teslim edilmiş talep geri alınamaz. WHEN koşulu "durum değişiyor ve izin verilen geçişlerden hiçbiri değil"
-- demektir. Böylece talep yaşam döngüsü tek yönlüdür ve geçmiş bozulamaz.
BEGIN
    SELECT RAISE(ABORT, 'destekol:request.illegal_transition');
END;

CREATE TRIGGER trg_requests_frozen_columns
BEFORE UPDATE OF listing_id, requester_id, quantity ON requests
-- Talebin ilanı, sahibi ve adedi sonradan değiştirilemez. Stok hesapları ve puanlar bu üç değere dayanır: onaylandıktan
-- sonra adedin 1'den 50'ye çıkarılması stoğu ve puanı bozardı.
BEGIN
    SELECT RAISE(ABORT, 'destekol:request.immutable');
END;

CREATE TRIGGER trg_requests_no_delete
BEFORE DELETE ON requests
-- Talep silinemez, yalnız iptal edilebilir. Teslim geçmişi, puanlar, değerlendirmeler ve istatistikler talep
-- kayıtlarına dayanır. Silme bunları sessizce bozar.
BEGIN
    SELECT RAISE(ABORT, 'destekol:request.cannot_delete');
END;

CREATE TRIGGER trg_requests_approve_guard
BEFORE UPDATE OF status ON requests
WHEN OLD.status = 'PENDING' AND NEW.status = 'APPROVED'
-- Onay anında stok yeniden denetlenir. Talep açılırken stok yeterliydi ama aradan geçen sürede başka talepler
-- onaylanmış olabilir. Örnek: 3 adetlik ilanda 2 + 2 talep bekliyor, ilki onaylanınca kalan 1 olur, ikincisi
-- reddedilir. Aynı anda iki onay gelse bile yazma işlemleri sıraya girdiği için fazladan satış (oversell) olamaz.
BEGIN
    SELECT RAISE(ABORT, 'destekol:request.insufficient_stock')
    WHERE NEW.quantity > (SELECT remaining_quantity FROM listings WHERE id = NEW.listing_id);
END;

CREATE TRIGGER trg_requests_deliver_guard
BEFORE UPDATE OF status ON requests
WHEN OLD.status = 'APPROVED' AND NEW.status = 'DELIVERED'
-- Teslim kodu (QR veya PIN) doğru girilip handovers.used_at dolmadan talep teslim edilmiş sayılamaz. Veren tek
-- taraflı olarak "teslim ettim" diyerek puan toplayamaz, alan elinde kodla gerçekten buluşmuş olmalıdır.
BEGIN
    SELECT RAISE(ABORT, 'destekol:handover.code_required')
    WHERE NOT EXISTS (SELECT 1 FROM handovers WHERE request_id = NEW.id AND used_at IS NOT NULL);
END;

-- === stok ===

CREATE TRIGGER trg_stock_reserve
AFTER UPDATE OF status ON requests
WHEN OLD.status = 'PENDING' AND NEW.status = 'APPROVED'
-- Talep onaylanınca istenen adet ilanın kalan stoğundan düşer (rezerve edilir). Örnek: 5 adetlik ilanda Ayşe 3 adetlik
-- talebi onaylarsa kalan 2 olur. Stok yalnız bu trigger ile azalır, uygulama kodu kalan adedi elle değiştirmez.
BEGIN
    UPDATE listings SET remaining_quantity = remaining_quantity - NEW.quantity WHERE id = NEW.listing_id;
END;

CREATE TRIGGER trg_stock_release
AFTER UPDATE OF status ON requests
WHEN OLD.status = 'APPROVED' AND NEW.status = 'CANCELLED'
-- Onaylanmış talep iptal edilirse ayrılan adet ilana geri döner. Örnek: Ayşe 3 montun 1'ini Mehmet'e onaylar, Mehmet
-- gelmez ve iptal edilir: kalan 2'den yine 3'e çıkar. Bekleyen (henüz stok ayırmamış) talebin iptali stoğa dokunmaz.
BEGIN
    UPDATE listings SET remaining_quantity = remaining_quantity + OLD.quantity WHERE id = OLD.listing_id;
END;

CREATE TRIGGER trg_listing_exhausted
AFTER UPDATE OF remaining_quantity ON listings
WHEN NEW.remaining_quantity = 0 AND NEW.status = 'ACTIVE'
-- Stok sıfırlanınca yayındaki ilan EXHAUSTED (tükendi) olur: yeni talep almaz ama onaylı teslimler sürer.
BEGIN
    UPDATE listings SET status = 'EXHAUSTED' WHERE id = NEW.id;
END;

-- Bu arada kapatılmış, süresi dolmuş veya kaldırılmış ilan durumunu korur, yalnız EXHAUSTED yeniden açılır.
CREATE TRIGGER trg_listing_restocked
AFTER UPDATE OF remaining_quantity ON listings
WHEN NEW.remaining_quantity > 0 AND NEW.status = 'EXHAUSTED'
-- Tükenmiş ilanda stok geri gelirse (onaylı talep iptal edildiğinde veya sahibi adedi artırdığında) ilan yeniden ACTIVE
-- olur.
-- Koşul yalnız EXHAUSTED durumuna bakar: CLOSED, EXPIRED veya REMOVED bir ilan stok dönse bile yeniden açılmaz.
BEGIN
    UPDATE listings SET status = 'ACTIVE' WHERE id = NEW.id;
END;

CREATE TRIGGER trg_listing_completed
AFTER UPDATE OF status ON requests
WHEN OLD.status = 'APPROVED' AND NEW.status = 'DELIVERED'
-- Bir teslim tamamlanınca ilan, stoğu bitmişse ve bekleyen onaylı başka teslim kalmadıysa COMPLETED (tamamlandı) olur.
-- Stok bitti ama başka onaylı talep teslim bekliyorsa ilan EXHAUSTED kalır, sıra o teslimde gelir.
BEGIN
    UPDATE listings SET status = 'COMPLETED'
    WHERE id = NEW.listing_id AND status = 'EXHAUSTED'
      AND NOT EXISTS (SELECT 1 FROM requests WHERE listing_id = NEW.listing_id AND status = 'APPROVED');
END;

-- === istatistik ve puan ===

CREATE TRIGGER trg_delivery_statistics
AFTER UPDATE OF status ON requests
WHEN OLD.status = 'APPROVED' AND NEW.status = 'DELIVERED'
-- Teslimde gerçek verenin verilen adedi ve puanı, alanın alınan adedi artar. Gerçek veren v_requests görünümünden
-- bulunur: bağış ilanında ilan sahibi, ihtiyaç ilanında talep eden. Puan = adet x point_rules tablosundaki
-- DELIVERY_PER_UNIT değeri. Kural satırı yoksa puan 0 sayılır (coalesce) ve teslim yine de tamamlanır.
-- Örnek: Ayşe 3 adet verirse ve katsayı 10 ise Ayşe +3 verilen, +30 puan, alan +3 alınan olur.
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

-- === buluşma ve teslim kodu talebi izler ===

CREATE TRIGGER trg_meeting_completed
AFTER UPDATE OF status ON requests
WHEN OLD.status = 'APPROVED' AND NEW.status = 'DELIVERED'
-- Teslim tamamlanınca planlı (SCHEDULED) buluşma COMPLETED olur. Buluşma elle kapatılmak zorunda kalmaz.
BEGIN
    UPDATE meetings SET status = 'COMPLETED' WHERE request_id = NEW.id AND status = 'SCHEDULED';
END;

CREATE TRIGGER trg_meeting_cancelled
AFTER UPDATE OF status ON requests
WHEN OLD.status = 'APPROVED' AND NEW.status = 'CANCELLED'
-- Onaylı talep iptal edilince planlı buluşma da iptal olur ve teslim kodu silinir: iptal edilmiş bir talebin QR'ı
-- artık kimseye teslim kanıtı olamaz. NO_SHOW olarak işaretlenmiş buluşmaya dokunulmaz, çünkü yalnız SCHEDULED
-- olanlar güncellenir.
BEGIN
    UPDATE meetings SET status = 'CANCELLED' WHERE request_id = NEW.id AND status = 'SCHEDULED';
    DELETE FROM handovers WHERE request_id = NEW.id;
END;

CREATE TRIGGER trg_handovers_insert_guard
BEFORE INSERT ON handovers
-- Teslim kodu yalnız onaylı (APPROVED) talep için oluşturulabilir. Beklemedeki, reddedilmiş veya iptal edilmiş talebe
-- kod verilemez.
BEGIN
    SELECT RAISE(ABORT, 'destekol:handover.not_ready')
    WHERE NOT EXISTS (SELECT 1 FROM requests WHERE id = NEW.request_id AND status = 'APPROVED');
END;

CREATE TRIGGER trg_meetings_insert_guard
BEFORE INSERT ON meetings
-- Buluşma yalnız onaylı talep için planlanabilir. Henüz kabul edilmemiş bir talep için yer ve saat belirlenmez.
BEGIN
    SELECT RAISE(ABORT, 'destekol:meeting.not_approved')
    WHERE NOT EXISTS (SELECT 1 FROM requests WHERE id = NEW.request_id AND status = 'APPROVED');
END;

-- === yalnız taraflar ===

CREATE TRIGGER trg_messages_insert_guard
BEFORE INSERT ON messages
-- Mesajı yalnız talebin iki tarafı (veren veya alan) yazabilir. Talepten habersiz üçüncü bir kişi mesaj gönderemez.
-- Hata metni bilerek "talep bulunamadı" der: yabancıya talebin var olduğu bile sezdirilmez.
BEGIN
    SELECT RAISE(ABORT, 'destekol:request.not_found')
    WHERE NOT EXISTS (SELECT 1 FROM v_requests
                      WHERE id = NEW.request_id AND NEW.sender_id IN (giver_id, receiver_id));
END;

CREATE TRIGGER trg_ratings_insert_guard
BEFORE INSERT ON ratings
-- Değerlendirme için üç şart gerekir: talep teslim edilmiş olmalı, puanı veren talebin tarafı olmalı ve puanlanan da
-- talebin
-- tarafı olmalı. Böylece teslim olmamış bir işlem hakkında veya hiç tanışmamış iki kişi arasında puan verilemez.
BEGIN
    SELECT RAISE(ABORT, 'destekol:rating.not_completed')
    WHERE NOT EXISTS (SELECT 1 FROM v_requests
                      WHERE id = NEW.request_id AND status = 'DELIVERED'
                        AND NEW.rater_id IN (giver_id, receiver_id)
                        AND NEW.ratee_id IN (giver_id, receiver_id));
END;

-- === hesap onayları ===

CREATE TRIGGER trg_users_contact_changed
AFTER UPDATE OF email, phone ON users
WHEN NEW.email <> OLD.email OR NEW.phone IS NOT OLD.phone
-- E-posta veya telefon değişince eski adresin doğrulaması silinir: yeni adres yeniden kanıtlanmalıdır.
-- IS NOT karşılaştırması NULL telefonu da doğru karşılaştırır.
BEGIN
    DELETE FROM user_verifications
    WHERE user_id = NEW.id
      AND ((channel = 'email' AND target <> NEW.email) OR (channel = 'phone' AND target IS NOT NEW.phone));
END;

CREATE TRIGGER trg_verifications_insert_guard
BEFORE INSERT ON user_verifications
WHEN NEW.channel IN ('email', 'phone')
-- Yalnız hesapta kayıtlı e-posta ve telefon doğrulanmış sayılabilir. Öğrenci e-postası ayrı bir adres olduğu için dışarıdadır.
BEGIN
    SELECT RAISE(ABORT, 'destekol:verify.no_active_code')
    WHERE NOT EXISTS (SELECT 1 FROM users
                      WHERE id = NEW.user_id
                        AND NEW.target = CASE NEW.channel WHEN 'email' THEN email ELSE phone END);
END;

CREATE TRIGGER trg_identity_review_guard
BEFORE UPDATE ON identity_applications
WHEN OLD.status <> 'PENDING'
-- Sonuçlanmış kimlik başvurusu değiştirilemez. Ret geçmişi böyle korunur, yeniden başvuru yeni satırdır.
BEGIN
    SELECT RAISE(ABORT, 'destekol:identity.not_pending');
END;

-- === denetim kaydı yalnız eklenir ===

CREATE TRIGGER trg_audit_no_update BEFORE UPDATE ON audit_logs
-- Denetim kaydı değiştirilemez: geçmişe dönük olarak "kim ne yaptı" bilgisi saklanamaz veya düzeltilemez.
BEGIN
    SELECT RAISE(ABORT, 'destekol:audit.append_only');
END;

CREATE TRIGGER trg_audit_no_delete BEFORE DELETE ON audit_logs
-- Denetim kaydı silinemez. İz bırakmadan işlem yapmanın yolu kapatılır.
BEGIN
    SELECT RAISE(ABORT, 'destekol:audit.append_only');
END;
