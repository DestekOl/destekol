# Tasarım sistemi (mevcut uygulamanın belgesi)

> Bu belge yeni bir tasarım önermez; uygulamanın **bugünkü** görsel dilini, kodda nerede tanımlandığıyla birlikte yazıya döker. Amaç: yeni ekran yazan herkes aynı kuralları uygulasın, tasarım değişikliği tartışılırken ortak bir referans olsun.
>
> Kaynak dosyalar: `app/lib/theme/app_theme.dart`, `app/lib/widgets/`, `app/lib/config/app_config.dart`, `app/lib/config/strings.dart`, `app/README.md` (Tasarım bölümü).

## 1. Ana fikir: tokalaşma

Logodaki iki el, bütün arayüzün renk anlamını belirler (`app_theme.dart`, `Brand` ve `Tones`):

| Anlam | Renk adı (kod) | Açık tema | Nerede görülür |
|---|---|---|---|
| **Veren / bağış** | `Brand.navy`, `tones.give` | `#154472` | "Fazlam var" paneli, bağış etiketi, birincil butonlar, talep çubuğunda verenin eli |
| **Alan / ihtiyaç** | `Brand.orange`, `tones.need` | `#F28A2C` / yazı için `#B85A0E` | "İhtiyacım var" paneli, ihtiyaç etiketi, talepte "Alan" yazısı |
| **Teslim edildi** | `Brand.green`, `tones.done` | `#4F8F43` / yazı için `#3C7431` | Teslim edildi etiketi, buluşma noktası iğnesi |
| Hata, geri alınamaz işlem | `Brand.red` | `#B93A2B` | "Hesabımı kapat", hata metinleri |

**Kural:** Lacivert her ekranda "veren", turuncu her ekranda "alan" demektir. Bu anlam tutarlı olduğu için kullanıcı rengi bir kez öğrenir, her yerde okur. Talep kartındaki **tokalaşma çubuğu** (`widgets/clasp.dart`, `HandshakeBar`) talep ilerledikçe iki eli birbirine yaklaştırır ve teslimde yeşile döner: durum bilgisi yazıya gerek kalmadan görülür.

Her anlam rengi için bir de **yumuşak** zemin tonu var (`giveSoft`, `needSoft`, `doneSoft`). Etiketlerde yazı ana renkte, zemin yumuşak tonda olur.

## 2. Açık ve koyu tema

İki tema da `AppTheme.build(Brightness)` ile aynı koddan üretilir. Koyu temada anlam renkleri açılır (ör. veren `#9CC4EC`, alan `#FFB777`) ki koyu zeminde okunsun. Renkler Material 3 `ColorScheme`'e bağlanmıştır: hazır Flutter bileşenleri (buton, çip, gezinme çubuğu) temayı kendiliğinden kullanır.

Bütün renk çiftlerinin ölçülmüş kontrastı: [`kontrast-raporu.md`](kontrast-raporu.md). Rapor, renkleri doğrudan `app_theme.dart`'tan okuyan `../araclar/kontrast_hesapla.py` ile üretilir; tema değişince betik yeniden çalıştırılır.

## 3. Yazı

| Rol | Ayar (kod) | Değer |
|---|---|---|
| Yazı tipi | `fontFamily: 'Roboto'` (uygulamaya gömülü) | Türkçe karakterlerin tamamı var |
| Büyük başlık | `displaySmall` | 34, kalınlık 900, sıkı satır (1.15) |
| Sayfa başlığı | `headlineMedium` / `headlineSmall` | 26 / 21, kalınlık 900 |
| Üst çubuk başlığı | `appBarTheme.titleTextStyle` | 21, kalınlık 900 |
| Kart başlığı | `titleLarge` / `titleMedium` | 18 / varsayılan, kalınlık 700 |
| Gövde | `bodyLarge` / `bodyMedium` | satır yüksekliği 1.5 / 1.45 |

Başlıklar çok kalın ve sıkı, gövde yazısı ferah: hiyerarşi kalınlıkla kurulur.

## 4. Biçim ve ölçüler

| Öğe | Değer | Kod |
|---|---|---|
| Kart köşesi | 16 | `AppTheme.radius` |
| Buton ve form kutusu köşesi | 12 | `filledButtonTheme`, `inputDecorationTheme` |
| Buton en az yüksekliği | 48 | `minimumSize: Size(64, 48)` |
| Alt gezinme çubuğu yüksekliği | 68 | `navigationBarTheme` |
| Kartlarda gölge | yok; ince kenar çizgisi (`tones.line`) | `cardTheme` |
| Etiket (çip) biçimi | hap (stadium), seçili olan `giveSoft` zeminli | `chipTheme` |

## 5. Ekran boyuna göre yerleşim

`app_config.dart` ve `app/README.md`:

| Ekran genişliği | Gezinme | Not |
|---|---|---|
| < 720 (telefon) | Alt çubuk: Keşfet, Talepler, İlan ver, İlanlarım, Profil; bildirim zili sağ üstte | Tek sütun |
| 720-1119 (tablet) | Dar yan menü | |
| ≥ 1120 (masaüstü) | Geniş yan menü: Bildirimler ve "İlan ver" butonu menüde | Taleplerde iki panel: solda liste, sağda ayrıntı |

Masaüstü kısayolları: `Ctrl+N` yeni ilan, `Ctrl+1..4` ana sayfalar.

## 6. Ortak bileşenler

| Bileşen | Dosya | Ne zaman kullanılır |
|---|---|---|
| `PageBody` | `widgets/common.dart` | Her sayfanın içeriği: aynı kenar boşluğu ve en geniş sınır |
| `SectionTitle` | `widgets/common.dart` | Sayfa içi bölüm başlığı |
| `EmptyState` | `widgets/common.dart` | Liste boşken: simge + ne yapılacağı (ör. "Henüz ilanınız yok. Kullanmadığınız bir eşyayla başlayın.") |
| `Pill` | `widgets/common.dart` | Tür ve durum etiketi (Bağış, İhtiyaç, Kabul edildi, Yayında...) |
| `Avatar` | `widgets/common.dart` | Profil resmi; yoksa baş harf, kurumlarda bina simgesi |
| `ListingPhoto` | `widgets/common.dart` | İlan fotoğrafı; yoksa kategorinin simgesi ilan türünün renginde |
| `Stars` | `widgets/common.dart` | Puan gösterimi |
| `BusyButton` | `widgets/common.dart` | Sunucu cevabını beklerken kilitlenen buton (çift dokunuşta iki istek gitmez) |
| `Loader` | `widgets/loader.dart` | Yükleniyor, hata ve "tekrar dene" durumları her ekranda aynı |
| `HandshakeBar` | `widgets/clasp.dart` | Talebin ilerlemesi |
| `MapBox` | `widgets/map_box.dart` | OpenStreetMap haritası, iğneler |
| `QuantityField` | `features/listings/listing_page.dart` | Adet seçici: eksi, yazılabilir sayı, artı |
| Gezinme simgeleri | `widgets/nav_icons.dart` | Dokununca bir kez oynayan küçük hareketler; sistemde "hareketi azalt" açıksa oynamaz |

## 7. Yazım dili

Bütün metinler tek dosyada: `app/lib/config/strings.dart` (uygulama) ve `api/config/messages.py` (sunucu hataları ve bildirimler).

| Kural | Uygulamadaki örnek |
|---|---|
| Kullanıcıya **"siz"** diye hitap edilir | "Henüz ilanınız yok.", "Talep için hesabınızı doğrulayın" |
| Buton ne olacağını söyler | "Teslim kodumu göster", "QR okut", "PIN gir" |
| Boş ekran ne yapılacağını söyler | "Süzgeçleri gevşetin ya da ilk ilanı siz verin." |
| Hata, çözümü de söyler | "Kamera açılamadı. PIN ile devam edebilirsiniz." |
| Sistem adları yerine günlük dil | `NO_SHOW` yerine "Karşı taraf gelmedi", `OFFER` yerine "Fazlam var / Bağış" |
| Ret kırıcı değil | Bildirim başlığı "Talebiniz yanıtlandı" (reddedildi yerine) |

İki istisna "sen" dilinde: tanıtım başlığı "Fazlan, birinin eksiği olabilir." ve giriş başlığı "Tekrar hoş geldin". Bkz. değerlendirme bulgusu B10.

## 8. Yeni ekran eklerken kontrol listesi

- [ ] Renkler `context.tones` ve `context.colors` üzerinden; ekranda sabit renk kodu yok
- [ ] Veren lacivert, alan turuncu, teslim yeşil anlamı korunuyor
- [ ] Metinler `strings.dart`'ta, "siz" dilinde
- [ ] Sadece simge olan her butonda `tooltip:` var (ekran okuyucu bunu okur)
- [ ] Boş liste için `EmptyState`, yükleme için `Loader`
- [ ] Telefon, tablet ve masaüstü genişliğinde denendi
- [ ] `kontrast_hesapla.py` ve `erisilebilirlik_denetimi.py` yeniden çalıştırıldı
