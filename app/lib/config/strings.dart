/// Ekranda görünen bütün metinler. Ekran kodu yalnızca buradaki adları kullanır; metin değişince
/// mantığa dokunulmaz, ileride başka dil eklemek için tek dosya çevrilir.
abstract final class S {
  static const appName = 'Destekol';
  static const slogan = 'İsrafı önle, ihtiyacı karşıla.';
  static const heroTitle = 'Fazlan, birinin eksiği olabilir.';
  static const heroText = 'İhtiyacı olanla aracısız buluş, güvenli noktada elden teslim et.';
  static const giveTitle = 'Fazlam var';
  static const giveText = 'Bağış ilanı ver';
  static const needTitle = 'İhtiyacım var';
  static const needText = 'İhtiyaç ilanı ver';

  // --- Gezinme ---
  static const navDiscover = 'Keşfet';
  static const navRequests = 'Talepler';
  static const navNew = 'İlan ver';
  static const navMine = 'İlanlarım';
  static const navProfile = 'Profil';
  static const navInbox = 'Bildirimler';
  static const navAdmin = 'Yönetim';
  static const login = 'Giriş yap';
  static const logout = 'Çıkış yap';
  static const register = 'Hesap aç';

  // --- Ortak ---
  static const save = 'Kaydet';
  static const cancel = 'Vazgeç';
  static const close = 'Kapat';
  static const delete = 'Sil';
  static const edit = 'Düzenle';
  static const send = 'Gönder';
  static const add = 'Ekle';
  static const retry = 'Tekrar dene';
  static const all = 'Tümü';
  static const optional = 'isteğe bağlı';
  static const required = 'Bu alan gerekli.';
  static const invalidEmail = 'Geçerli bir e-posta girin.';
  static const shortPassword = 'En az 8 karakter olmalı.';
  static const shortText = 'Çok kısa.';
  static const invalidNumber = 'Geçerli bir sayı girin.';
  static const networkError = 'Sunucuya ulaşılamıyor. Bağlantıyı ve Ayarlar içindeki sunucu adresini kontrol edin.';
  static const unknownError = 'İşlem tamamlanamadı.';
  static const pageNotFound = 'Aradığınız sayfa yok.';
  static const goHome = 'Keşfete dön';
  static const saved = 'Kaydedildi';

  // --- Keşfet ---
  static const searchHint = 'Mont, kitap, dizüstü...';
  static const offers = 'Bağışlar';
  static const needs = 'İhtiyaçlar';
  static const offer = 'Bağış';
  static const need = 'İhtiyaç';
  static const allCities = 'Tüm iller';
  static const nearMe = 'Yakınımda';
  static const listView = 'Liste';
  static const mapView = 'Harita';
  static const filters = 'Süzgeçler';
  static const clearFilters = 'Süzgeçleri temizle';
  static const noListings = 'Bu süzgeçlerle ilan yok.';
  static const noListingsHint = 'Süzgeçleri gevşetin ya da ilk ilanı siz verin.';
  static const loadMore = 'Daha fazla göster';
  static const locationDenied = 'Konum izni verilmedi. İl seçerek arayabilirsiniz.';
  static const approximate = 'Yaklaşık konum';
  static String results(int n) => '$n ilan';
  static String kmAway(double km) => km < 1 ? '1 km içinde' : '${km.toStringAsFixed(km < 10 ? 1 : 0)} km';
  static String within(double km) => '${km.toStringAsFixed(0)} km içinde';
  /// Adet metni. Sınırsız bağış ilanında ("21 / 21" yerine) sadece [unlimited] yazısı gösterilir.
  static String stock(int left, int total, {bool unlimited = false}) =>
      unlimited ? S.unlimited : (total == 1 ? '1 adet' : '$left / $total adet');
  static const unlimited = 'Sınırsız';

  // --- İlan ---
  static const requestOffer = 'Talep et';
  static const requestNeed = 'Destek ol';
  static const requestSent = 'Talep gönderildi';
  static const helpSent = 'Destek teklifi gönderildi';
  static const requestNote = 'Not';
  static const requestNoteHint = 'Ne zaman müsaitsiniz, neden ihtiyacınız var?';
  static const quantity = 'Adet';
  static const myRequest = 'Talebime git';
  static const closeListing = 'İlanı kapat';
  static const closeListingAsk = 'İlan yayından kalkar, bekleyen talepler kapanır. Onaylanmış talepler sürer.';
  static const listingClosed = 'İlan kapatıldı';
  static const incoming = 'Gelen talepler';
  static const report = 'Şikâyet et';
  static const reported = 'Şikâyetiniz alındı';
  static const reportReason = 'Neden';
  static const reportDetails = 'Açıklama';
  static const owner = 'İlan sahibi';
  static const expiresAt = 'Yayın bitişi';
  static const hygieneOk = 'Hijyen beyanı verildi';
  static const pendingReview = 'Yönetici onayı bekliyor';
  static const rejectedReview = 'Onaylanmadı';
  static const loginToRequest = 'Talep için giriş yapın';
  static const verifyToRequest = 'Talep için hesabınızı doğrulayın';
  static const noDescription = 'Açıklama yazılmamış.';

  static const newListing = 'Yeni ilan';
  static const editListing = 'İlanı düzenle';
  static const category = 'Kategori';
  static const title = 'Başlık';
  static const titleHint = 'Örn. Kışlık mont, M beden';
  static const description = 'Açıklama';
  static const condition = 'Durumu';
  static const conditionAny = 'Belirtilmedi';
  static const tags = 'Etiketler';
  static const tagsHint = 'Aynı özelliğin birden çok değeri olabilir: renk siyah, renk lacivert.';
  static const tagKey = 'Özellik';
  static const tagKeyHint = 'renk';
  static const tagValue = 'Değer';
  static const tagValueHint = 'siyah';
  static const pickAddress = 'Teslim adresi';
  static const newAddress = 'Yeni adres ekle';
  static const hygiene = 'Gıdanın ambalajı, son tüketim tarihi ve saklama koşulu uygun.';
  static const hygieneNeeded = 'Yemek bağışında bu beyan gerekli.';
  static const photo = 'Fotoğraf';
  static const pickPhoto = 'Fotoğraf seç';
  static const takePhoto = 'Fotoğraf çek';
  static const publish = 'İlanı yayınla';
  static const published = 'İlan yayında';
  static const sentToReview = 'İlan yönetici onayına gönderildi';
  static const photoFailed = 'İlan kaydedildi ama fotoğraf yüklenemedi';
  static const myListings = 'İlanlarım';
  static const noMine = 'Henüz ilanınız yok.';
  static const noMineHint = 'Kullanmadığınız bir eşyayla başlayın.';
  static String quotaLeft(String action, int left, int limit, int days) =>
      'Son $days günde $limit $action hakkından $left kaldı';
  static String quotaUnlimited(String action) => 'Haftalık $action hakkı: sınırsız';
  static const actionDonation = 'bağış';
  static const actionRequest = 'isteme';
  static const pickCategory = 'Bir kategori seçin.';
  static const pickAddressFirst = 'Bir teslim adresi seçin.';
  static const addressNeeded = 'İlan vermek için önce bir adres ekleyin.';

  // --- Talepler ---
  static const requests = 'Talepler';
  static const tabAll = 'Hepsi';
  static const tabIncoming = 'Gelen';
  static const tabOutgoing = 'Gönderdiğim';
  static const active = 'Sürenler';
  static const history = 'Geçmiş';
  static const noRequests = 'Burada talep yok.';
  static const noRequestsHint = 'Keşfette bir ilana talep gönderdiğinizde burada görünür.';
  static const pickRequest = 'Ayrıntı için soldan bir talep seçin.';
  static const approve = 'Kabul et';
  static const reject = 'Reddet';
  static const approved = 'Talep kabul edildi';
  static const rejected = 'Talep reddedildi';
  static const cancelRequest = 'Talebi iptal et';
  static const cancelRequestAsk = 'Ayrılan adet ilana geri döner. Bu işlem geri alınamaz.';
  static const requestCancelled = 'Talep iptal edildi';
  static const giver = 'Veren';
  static const receiver = 'Alan';
  static const you = 'siz';
  static const meeting = 'Buluşma';
  static const planMeeting = 'Buluşma planla';
  static const changeMeeting = 'Buluşmayı değiştir';
  static const meetingSaved = 'Buluşma kaydedildi';
  static const noMeeting = 'Henüz buluşma noktası seçilmedi.';
  static const meetingTime = 'Gün ve saat';
  static const pickTime = 'Gün ve saat seç';
  static const noTime = 'Saat mesajla kararlaştırılacak';
  static const noSafePoints = 'Bu çevrede kayıtlı güvenli nokta yok. Yönetici ekleyince burada görünür.';
  static const noShow = 'Karşı taraf gelmedi';
  static const noShowAsk = 'Talep iptal edilir, ayrılan adet ilana geri döner ve karşı tarafa bildirilir.';
  static const noShowDone = 'Gelmedi bildirimi kaydedildi';
  static const handover = 'Teslim';
  static const showCode = 'Teslim kodumu göster';
  static const codeTitle = 'Teslim kodunuz';
  static const codeText = 'Eşyayı elinize aldıktan sonra verene okutun. Kod okunmadan teslim tamamlanmaz.';
  static const pin = 'PIN';
  static const scan = 'QR okut';
  static const scanHint = 'Alanın ekranındaki QR kodu çerçeveye getirin.';
  static const enterPin = 'PIN gir';
  static const pinHint = 'Alanın ekranındaki 6 haneli PIN';
  static const complete = 'Teslimi tamamla';
  static const delivered = 'Teslim tamamlandı';
  static const deliveredText = 'Eller buluştu. Karşı tarafı değerlendirmeyi unutmayın.';
  static const receiverWaits = 'Buluşmada kodunuzu verene okutun.';
  static const giverWaits = 'Buluşmada alanın kodunu okutun ya da PIN girin.';
  static const cameraOff = 'Kamera açılamadı. PIN ile devam edebilirsiniz.';
  static const messages = 'Mesajlar';
  static const messageHint = 'Mesaj yazın';
  static const noMessages = 'Yer ve saat için ilk mesajı yazın.';
  static const messagesClosed = 'Bu görüşme kapandı.';
  static const messagesLater = 'Mesajlaşma, talep kabul edilince açılır.';
  static const ratings = 'Değerlendirme';
  static const rate = 'Değerlendir';
  static const rateAsk = 'Teslim nasıl geçti?';
  static const rateComment = 'Yorum';
  static const rated = 'Değerlendirmeniz kaydedildi';
  static const myRating = 'Sizin değerlendirmeniz';
  static const theirRating = 'Karşı tarafın değerlendirmesi';
  static const ratingHidden = 'Karşı tarafın yorumu, siz değerlendirince görünür.';
  static String requestLine(int quantity, String who) => '$quantity adet · $who';

  // --- Hesap ---
  static const email = 'E-posta';
  static const password = 'Parola';
  static const newPassword = 'Yeni parola';
  static const currentPassword = 'Mevcut parola';
  static const firstName = 'Ad';
  static const lastName = 'Soyad';
  static const phone = 'Cep telefonu';
  static const phoneHint = '05XX XXX XX XX';
  static const individual = 'Bireysel';
  static const organization = 'Kurumsal';
  static const organizationName = 'Kurum adı';
  static const kvkk = 'KVKK aydınlatma metnini okudum, kişisel verilerimin eşleşme için işlenmesini kabul ediyorum.';
  static const kvkkNeeded = 'Devam etmek için onaylamalısınız.';
  static const haveAccount = 'Hesabım var, giriş yap';
  static const noAccount = 'Hesabım yok, hesap aç';
  static const forgot = 'Parolamı unuttum';
  static const forgotText = 'E-postanıza bir kod gönderilir. Kodla yeni parolanızı belirleyin.';
  static const sendCode = 'Kod gönder';
  static const resetDone = 'Parola değişti, giriş yapabilirsiniz';
  static const code = 'Kod';
  static const confirm = 'Doğrula';
  static const continueAsGuest = 'Giriş yapmadan göz at';
  static const loginTitle = 'Tekrar hoş geldin';
  static const registerTitle = 'Aramıza katıl';

  static const verification = 'Hesap doğrulama';
  static const verificationText = 'İlan vermek ve talepte bulunmak için e-posta ve telefon doğrulanır.';
  static const verifyEmail = 'E-posta';
  static const verifyPhone = 'Telefon';
  static const verifyEdu = 'Öğrenci e-postası';
  static const verifyEduText = '.edu.tr ya da .edu uzantılı adres öğrenci rozeti kazandırır.';
  static const verifyIdentity = 'T.C. kimlik';
  static const verifyIdentityText = 'Yönetici onaylar, haftalık başvuru hakkınız artar. Numaranız saklanmaz.';
  static const verified = 'Doğrulandı';
  static const notVerified = 'Doğrulanmadı';
  static const waiting = 'İnceleniyor';
  static const tckn = 'T.C. kimlik numarası';
  static const tcknBad = '11 haneli numarayı girin.';
  static const birthYear = 'Doğum yılı';
  static const apply = 'Başvur';
  static const applied = 'Başvurunuz alındı';
  static String codeSentTo(String to) => 'Kod gönderildi: $to';
  static String devCode(String code) => 'Yerel deneme kodu: $code';

  static const profile = 'Profil';
  static const editProfile = 'Bilgilerimi düzenle';
  static const profilePhotoSaved = 'Profil fotoğrafı güncellendi';
  static const profilePhotoRemoved = 'Profil fotoğrafı kaldırıldı';
  static const removePhoto = 'Fotoğrafı kaldır';
  static const emailChange = 'E-posta değişirse yeniden doğrulanır ve mevcut parola istenir.';
  static const changePassword = 'Parola değiştir';
  static const passwordChanged = 'Parola değişti, diğer cihazlardaki oturumlar kapandı';
  static const deleteAccount = 'Hesabımı kapat';
  static const deleteAccountAsk = 'Kişisel verileriniz silinir, ilanlarınız kaldırılır. Bu işlem geri alınamaz.';
  static const accountDeleted = 'Hesabınız kapatıldı';
  static const addresses = 'Adreslerim';
  static const noAddresses = 'Kayıtlı adres yok.';
  static const addressTitle = 'Adres adı';
  static const addressTitleHint = 'Ev, iş, yurt';
  static const city = 'İl';
  static const district = 'İlçe';
  static const neighborhood = 'Mahalle';
  static const addressLine = 'Sokak, kapı no';
  static const defaultAddress = 'Varsayılan adres';
  static const pickOnMap = 'Haritada teslim noktasına dokunun';
  static const useLocation = 'Konumumu kullan';
  static const addressPrivacy = 'Diğer kullanıcılar yalnızca yaklaşık konumu görür.';
  static const addressDeleteAsk = 'Adres silinir, mevcut ilanlarınızın konumu değişmez.';
  static const points = 'Puan';
  static const given = 'Verilen';
  static const received = 'Alınan';
  static const badges = 'Rozetler';
  static const noBadges = 'Henüz rozet yok.';
  static const recentRatings = 'Son değerlendirmeler';
  static const noRatings = 'Henüz değerlendirme yok.';
  static const memberSince = 'Üyelik';
  static const listingsOf = 'Yayındaki ilanları';
  static const publicProfile = 'Herkese açık profilim';
  static const identityVerified = 'Kimliği doğrulanmış';
  static const student = 'Doğrulanmış öğrenci';
  static const corporate = 'Kurumsal';

  static const settings = 'Ayarlar';
  static const theme = 'Görünüm';
  static const themeSystem = 'Sistem';
  static const themeLight = 'Açık';
  static const themeDark = 'Koyu';
  static const server = 'Sunucu adresi';
  static const serverText = 'Telefondan denerken bilgisayarınızın yerel ağ adresini yazın.';
  static const serverOk = 'Sunucuya bağlanıldı';
  static const serverBad = 'Adres http:// ya da https:// ile başlamalı.';

  // --- Bildirimler ---
  static const inbox = 'Bildirimler';
  static const readAll = 'Tümünü okundu say';
  static const noInbox = 'Bildirim yok.';

  // --- Yönetim ---
  static const adminOverview = 'Özet';
  static const adminListings = 'İlan onayı';
  static const adminIdentity = 'Kimlik';
  static const adminReports = 'Şikâyetler';
  static const adminUsers = 'Kullanıcılar';
  static const adminCategories = 'Kategoriler';
  static const adminPoints = 'Güvenli noktalar';
  static const adminAudit = 'Denetim';
  static const adminLimits = 'Limitler';
  static const limitsHelp =
      'Haftalık hak sayısı, kayan 7 günlük pencerede sayılır. 0 işlemi kapatır, "Sınırsız" sayaç tutmaz.';
  static const accountPersonal = 'Kişisel';
  static const accountCorporate = 'Kurumsal';
  static const limitDonation = 'Bağış ilanı açma';
  static const limitRequest = 'İsteme: ihtiyaç ilanı, talep';
  static const identityBonus = 'Kimlik onayı bonusu';
  static const identityBonusHelp = 'Kimliği onaylı hesabın sayılı limitine eklenir, sınırsız limiti değiştirmez.';
  static const adminBadge = 'Yönetici';
  static const grantAdmin = 'Yönetici yap';
  static const revokeAdmin = 'Yöneticiliği kaldır';
  static String grantAdminAsk(String name) =>
      '$name tüm yönetim ekranlarına ve işlemlerine erişecek. Yönetici yapılsın mı?';
  static String revokeAdminAsk(String name) => '$name artık yönetim ekranlarına erişemeyecek. Yetki kaldırılsın mı?';
  static const approveListing = 'Yayınla';
  static const removeListing = 'Kaldır';
  static const reason = 'Gerekçe';
  static const note = 'Not';
  static const queueEmpty = 'Bekleyen iş yok.';
  static const suspend = 'Askıya al';
  static const activate = 'Etkinleştir';
  static const resolve = 'Sonuçlandır';
  static const dismiss = 'Asılsız say';
  static const userCount = 'Üye';
  static const newThisWeek = 'Bu hafta katılan';
  static const organizations = 'Kurum';
  static const deliveredWeek = 'Bu hafta teslim';
  static const waitingListings = 'Onay bekleyen ilan';
  static const waitingIdentity = 'Onay bekleyen kimlik';
  static const openReports = 'Açık şikâyet';
  static const noShows = 'Gelinmeyen buluşma';
  static const byCategory = 'Kategoriye göre yayındaki ilan';
  static const deliveredByCategory = 'Kategoriye göre teslim edilen adet';
  static const name = 'Ad';
  static const codeField = 'Kod';
  static const iconField = 'Simge';
  static const perishable = 'Bozulabilir (hijyen beyanı ister)';
  static const usesCondition = 'Eşyanın durumu sorulur (Yeni, İyi...)';
  static const activeField = 'Kullanımda';
  static const sortOrder = 'Sıra';
  static const typeField = 'Tür';
  static const addressField = 'Adres';
  static const searchUser = 'Ad, e-posta ya da telefon';
  static String openReportsOn(int n) => 'Bu kişi hakkında $n açık şikâyet';

  // --- Durum adları ---
  static const listingStatus = {
    'ACTIVE': 'Yayında',
    'EXHAUSTED': 'Tümü ayrıldı',
    'COMPLETED': 'Tamamlandı',
    'CLOSED': 'Kapatıldı',
    'EXPIRED': 'Süresi doldu',
    'REMOVED': 'Kaldırıldı',
  };
  static const requestStatus = {
    'PENDING': 'Yanıt bekliyor',
    'APPROVED': 'Kabul edildi',
    'REJECTED': 'Reddedildi',
    'CANCELLED': 'İptal edildi',
    'DELIVERED': 'Teslim edildi',
  };
  static const statusReason = {
    'NO_SHOW': 'Buluşmaya gelinmedi',
    'LISTING_CLOSED': 'İlan kapatıldı',
    'ACCOUNT_CLOSED': 'Hesap kapatıldı',
    'OWNER': 'İlan sahibi yanıtladı',
  };
  static const accountStatus = {'ACTIVE': 'Etkin', 'SUSPENDED': 'Askıda', 'DELETED': 'Kapatılmış'};
}
