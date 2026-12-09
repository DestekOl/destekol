"""Kullanıcıya gösterilen bütün sunucu metinleri. Kod yalnız anahtarlara başvurur, metin değişince mantık etkilenmez.

Katman: yapılandırma. Dört tablo vardır: ERRORS (hata mesajları), DB_CONSTRAINTS (veritabanı kısıt hatasının hangi
mesaja çevrileceği), TEXTS (mail ve sistem metinleri) ve NOTIFICATIONS (bildirim başlık ve gövdeleri).
Süslü parantezli yerler ({seconds}, {title}) çalışma anında doldurulur. Ayrıca bu dosya tek yerde olduğu için
dil eklemek veya sözleri düzeltmek tek dosyada yapılır.
"""

# Hata anahtarı -> kullanıcıya gösterilen mesaj. Anahtar "alan.durum" biçimindedir, AppError(key) bunu seçer.
ERRORS: dict[str, str] = {
    "internal.conflict": "İşlem mevcut kayıtlarla çakışıyor.",

    # Giriş ve hesap
    "auth.account_suspended": "Hesabınız askıya alınmış. Destek ekibiyle iletişime geçin.",
    "auth.bad_credentials": "E-posta veya parola hatalı.",
    "auth.bad_current_password": "Mevcut parola hatalı.",
    "auth.current_password_required": "E-posta değiştirmek için mevcut parolanızı girin.",
    "auth.email_taken": "Bu e-posta ile kayıtlı bir hesap var.",
    "auth.phone_taken": "Bu telefon numarası başka bir hesapta kayıtlı.",
    "auth.forbidden": "Bu işlem için yetkiniz yok.",
    "auth.invalid_token": "Oturum süreniz doldu, lütfen tekrar giriş yapın.",
    "auth.missing_token": "Bu işlem için giriş yapmalısınız.",
    "auth.kvkk_required": "Devam etmek için KVKK aydınlatma metnini onaylamalısınız.",
    "auth.locked": "Çok fazla hatalı deneme. {seconds} saniye sonra tekrar deneyin.",
    "report.rate_limited": "Çok fazla rapor gönderildi, {seconds} saniye sonra tekrar deneyin.",
    "auth.organization_name_required": "Kurumsal hesap için kurum adı gereklidir.",
    "account.admin_cannot_delete": "Yönetici hesabı buradan silinemez.",
    "phone.invalid": "Geçerli bir cep telefonu numarası girin (05XX XXX XX XX).",

    # Doğrulama kodları
    "verify.required": "Bu işlem için önce hesap doğrulamasını tamamlayın.",
    "verify.already": "Bu bilgi zaten doğrulanmış.",
    "verify.unavailable": "Bu doğrulama yöntemi şu anda kullanılamıyor.",
    "verify.edu_email_required": "Öğrenci e-posta adresinizi girin.",
    "verify.not_edu": "Adres .edu.tr veya .edu ile bitmelidir.",
    "verify.edu_taken": "Bu öğrenci e-postası başka bir hesapta doğrulanmış.",
    "verify.too_soon": "Yeni kod için {seconds} saniye bekleyin.",
    "verify.no_active_code": "Geçerli bir kod yok. Yeni kod isteyin.",
    "verify.too_many_attempts": "Çok fazla hatalı deneme. Yeni kod isteyin.",
    "verify.wrong_code": "Kod hatalı. Kalan deneme: {left}.",

    # Kimlik doğrulama
    "identity.already_submitted": "Kimlik başvurunuz zaten alınmış.",
    "identity.invalid_tckn": "T.C. kimlik numarası geçersiz.",
    "identity.tckn_in_use": "Bu T.C. kimlik numarası başka bir hesapta kullanılıyor.",
    "identity.not_pending": "Bu başvuru incelenmeyi beklemiyor.",

    # Adres ve kullanıcı
    "address.not_found": "Adres bulunamadı.",
    "address.title_taken": "Bu adla kayıtlı bir adresiniz var.",
    "user.not_found": "Kullanıcı bulunamadı.",
    "user.cannot_change_admin": "Yönetici hesabının durumu buradan değiştirilemez.",
    "user.role_inactive": "Yalnızca etkin bir hesap yönetici yapılabilir.",
    "user.role_last_admin": "Son etkin yönetici kaldırılamaz.",
    "user.role_self_revoke": "Kendi yönetici yetkinizi kaldıramazsınız.",

    # Kategori
    "category.not_found": "Kategori bulunamadı.",
    "category.taken": "Bu kod veya adla bir kategori zaten var.",

    # İlan, fotoğraf ve kota
    "listing.not_found": "İlan bulunamadı.",
    "listing.not_owner": "Bu ilan size ait değil.",
    "listing.not_editable": "Yalnızca yayındaki ilanlar değiştirilebilir.",
    "listing.hygiene_required": "Yemek bağışında hijyen beyanını onaylamalısınız.",
    "listing.bad_expiry": "Bitiş zamanı saat dilimi içermeli ve en az {minutes} dakika sonrası olmalı.",
    "listing.too_many_open": "Aynı anda en fazla {limit} açık ilanınız olabilir.",
    "listing.too_many_tags": "Bir ilana en fazla {limit} etiket eklenebilir.",
    "listing.quantity_below_reserved": "Onaylanmış taleplerden ({reserved} adet) daha az adet girilemez.",
    "listing.unlimited_offer_only": "Sınırsız adet yalnızca bağış ilanlarında seçilebilir.",
    "listing.already_removed": "İlan zaten kaldırılmış.",
    "listing.not_pending_review": "Bu ilan onay beklemiyor.",
    "listing.review_note_required": "Reddederken gerekçe yazmalısınız.",
    "upload.too_large": "Fotoğraf en fazla {mb} MB olabilir.",
    "upload.not_image": "Yalnızca JPG, PNG veya WEBP fotoğraf yüklenebilir.",
    "quota.exceeded": "Haftalık başvuru hakkınız doldu. Kota, son {days} güne göre yenilenir.",
    "quota.donation_exceeded": "Haftalık bağış ilanı hakkınız doldu. Kota, son {days} güne göre yenilenir.",

    # Talep (request.* anahtarlarının bir kısmı trigger tarafından fırlatılır)
    "request.not_found": "Talep bulunamadı.",
    "request.own_listing": "Kendi ilanınıza talepte bulunamazsınız.",
    "request.listing_unavailable": "Bu ilan şu anda talep kabul etmiyor.",
    "request.already_requested": "Bu ilana zaten açık bir talebiniz var.",
    "request.too_many_pending": "Bu ilan çok sayıda talep aldı, sonra tekrar deneyin.",
    "request.insufficient_stock": "İstenen adet, ilanda kalan adetten fazla.",
    "request.not_owner": "Bu talebi yalnızca ilan sahibi yanıtlayabilir.",
    "request.not_pending": "Bu talep artık yanıt beklemiyor.",
    "request.not_cancellable": "Bu talep iptal edilemez.",
    "request.use_decision": "Bekleyen talebi 'Reddet' ile yanıtlayın.",
    "request.illegal_transition": "Talep bu duruma geçirilemez.",
    "request.must_start_pending": "Talep yalnızca beklemede olarak açılabilir.",
    "request.immutable": "Talebin ilanı, sahibi ve adedi değiştirilemez.",
    "request.cannot_delete": "Talep silinemez, iptal edilebilir.",

    # Buluşma ve mesajlaşma
    "meeting.not_approved": "Buluşma yalnızca onaylanmış talepte planlanır.",
    "meeting.in_past": "Buluşma zamanı saat dilimi içermeli ve gelecekte olmalı.",
    "meeting.not_found": "Planlanmış bir buluşma yok.",
    "meeting.too_early": "Gelmedi bildirimi, buluşma saatinden {minutes} dakika sonra yapılabilir.",
    "safe_point.not_found": "Güvenli nokta bulunamadı.",
    "message.closed": "Bu görüşme kapandı.",

    # Teslim kodu
    "handover.receiver_only": "Teslim kodunu yalnızca teslim alan kişi görebilir.",
    "handover.not_ready": "Teslim kodu, talep onaylandığında oluşur.",
    "handover.code_required": "Teslim, kod doğrulanmadan tamamlanamaz.",
    "handover.invalid_code": "Kod geçersiz veya bu teslime ait değil.",
    "handover.locked": "Çok fazla hatalı deneme. {seconds} saniye sonra tekrar deneyin.",

    # Değerlendirme, şikayet, bildirim ve denetim
    "rating.not_completed": "Değerlendirme teslim tamamlandıktan sonra yapılır.",
    "rating.already": "Bu teslimi zaten değerlendirdiniz.",
    "report.self": "Kendinizi şikâyet edemezsiniz.",
    "report.duplicate": "Bu konuda açık bir şikâyetiniz zaten var.",
    "report.not_found": "Şikâyet bulunamadı.",
    "report.closed": "Bu şikâyet zaten sonuçlandırılmış.",
    "notification.not_found": "Bildirim bulunamadı.",
    "audit.append_only": "Denetim kaydı değiştirilemez.",
}

# Trigger'lar hatayı 'destekol:<hata anahtarı>' metniyle fırlatır (0007_triggers.sql). Önek, kendi hatamızı
# SQLite'ın başka hatalarından ayırmak için kullanılır.
DB_TRIGGER_PREFIX = "destekol:"

# SQLite kısıt hata metni -> hata anahtarı. Denetimi kısıtın kendisi yapar: iki eşzamanlı istek "var mı?"
# sorgusundan birlikte geçip sonra çakışamaz, ikincisi veritabanı seviyesinde reddedilir.
DB_CONSTRAINTS: dict[str, str] = {
    "UNIQUE constraint failed: users.email": "auth.email_taken",
    "UNIQUE constraint failed: users.phone": "auth.phone_taken",
    "UNIQUE constraint failed: user_verifications.channel, user_verifications.target": "verify.edu_taken",
    "UNIQUE constraint failed: identity_applications.tc_hash": "identity.tckn_in_use",
    "UNIQUE constraint failed: identity_applications.user_id": "identity.already_submitted",
    "UNIQUE constraint failed: addresses.user_id, addresses.title": "address.title_taken",
    "UNIQUE constraint failed: categories.code": "category.taken",
    "UNIQUE constraint failed: categories.name": "category.taken",
    "UNIQUE constraint failed: requests.listing_id, requests.requester_id": "request.already_requested",
    "UNIQUE constraint failed: ratings.request_id, ratings.rater_id": "rating.already",
    "UNIQUE constraint failed: reports.reporter_id, reports.target_type, reports.target_id": "report.duplicate",
}

# Mail ve sistem metinleri (hata veya bildirim olmayan sabit yazılar).
TEXTS: dict[str, str] = {
    "code.subject": "Destekol doğrulama kodu",
    "code.body": "Destekol doğrulama kodunuz: {code}. Kod {minutes} dakika geçerlidir. Kimseyle paylaşmayın.",
    "listing.removed_suspended": "Hesap askıya alındığı için kaldırıldı.",
    "listing.removed_deleted": "Hesap kapatıldığı için kaldırıldı.",
    "account.deleted_first_name": "Silinmiş",
    "account.deleted_last_name": "Kullanıcı",
}

# Bildirim türü -> başlık ve gövde. {title} gibi yerler bildirim üretilirken doldurulur (services/notifications.py).
NOTIFICATIONS: dict[str, dict[str, str]] = {
    "user.welcome": {"title": "Destekol'a hoş geldiniz",
                     "body": "İlan verip talepte bulunmak için hesabınızı doğrulayın."},
    "identity.approved": {"title": "Kimliğiniz doğrulandı",
                          "body": "Haftalık başvuru hakkınız arttı ve profilinize rozet eklendi."},
    "identity.rejected": {"title": "Kimlik başvurunuz reddedildi", "body": "Açıklama: {note}"},
    "listing.approved": {"title": "İlanınız yayında", "body": "\"{title}\" onaylandı ve yayınlandı."},
    "listing.rejected": {"title": "İlanınız onaylanmadı", "body": "\"{title}\" için gerekçe: {note}"},
    "listing.removed": {"title": "İlanınız kaldırıldı", "body": "\"{title}\" için gerekçe: {reason}"},
    "request.received_offer": {"title": "Bağışınıza talep var", "body": "\"{title}\" için yeni bir talep geldi."},
    "request.received_need": {"title": "İhtiyacınıza destek teklifi",
                              "body": "\"{title}\" için biri destek olmak istiyor."},
    "request.approved": {"title": "Talebiniz kabul edildi",
                         "body": "\"{title}\" için buluşma noktası seçip mesajlaşabilirsiniz."},
    "request.rejected": {"title": "Talebiniz yanıtlandı", "body": "\"{title}\" için talebiniz kabul edilmedi."},
    "request.listing_ended": {"title": "İlan kapandı", "body": "\"{title}\" ilanı yayından kalktı."},
    "request.cancelled": {"title": "Talep iptal edildi", "body": "\"{title}\" için talep iptal edildi."},
    "request.delivered": {"title": "Teslim tamamlandı",
                          "body": "\"{title}\" teslim edildi. Karşı tarafı değerlendirmeyi unutmayın."},
    "meeting.set": {"title": "Buluşma noktası belirlendi", "body": "\"{title}\" için güvenli nokta seçildi."},
    "meeting.no_show": {"title": "Buluşmaya gelinmedi bildirimi",
                        "body": "\"{title}\" buluşmasına gelmediğiniz bildirildi, talep iptal edildi."},
    "message.new": {"title": "Yeni mesaj", "body": "\"{title}\" görüşmesinde okunmamış mesajınız var."},
    "badge.awarded": {"title": "Yeni rozet: {badge}", "body": "Desteğiniz için teşekkürler!"},
    "report.resolved": {"title": "Şikâyetiniz sonuçlandı", "body": "Bildiriminiz yönetici tarafından incelendi."},
}
