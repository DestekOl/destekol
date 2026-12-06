# Sezgisel değerlendirme (heuristic evaluation)

> **Yöntem:** Uygulamanın 16 ekranı (13 telefon, 3 masaüstü) Jakob Nielsen'in 10 kullanılabilirlik ilkesine göre tek tek incelendi. Ekranlar demo verisiyle gerçek web derlemesinden alındı ([`../3-ekranlar/`](../3-ekranlar/README.md)); her bulgu ekran görüntüsüne, ölçüme ya da koddaki satıra dayanıyor. Ek olarak iki otomatik ölçüm yapıldı: renk kontrastı ([`../2-tasarim-sistemi/kontrast-raporu.md`](../2-tasarim-sistemi/kontrast-raporu.md)) ve ekran okuyucu adları ([`erisilebilirlik-denetimi-sonuc.md`](erisilebilirlik-denetimi-sonuc.md)).
>
> **Önem derecesi** (Nielsen ölçeği): **0** sorun değil, **1** kozmetik, **2** küçük, **3** büyük (öncelikli), **4** felaket.
>
> **Durum:** Bulgular öneridir; Flutter kodunda değişiklik yapılmadı. Her bulguda önerilen düzeltme ve dosya/satır var.
>
> Tarih: 6 Aralık 2026, inceleme yapılan sürüm: `main` dalı, `98f2005`.

## Özet

| No | Bulgu | İlke | Önem | Dosya |
|---|---|---|---|---|
| B1 | Şifre göster/gizle ve adet seçici butonlarının ekran okuyucu adı yok | Erişilebilirlik | **3** | `auth_frame.dart:113`, `listing_page.dart:446-465` |
| B2 | Okunmamış sayısı rozetinde beyaz yazı turuncu zeminde okunmuyor (2.49:1) | Erişilebilirlik | **3** | `app_shell.dart:217`, `request_tile.dart:49` |
| B3 | "Gelmedi" butonu sunucunun izin vermediği anda görünüyor | 5. Hata önleme | **2** | `request_page.dart:337` |
| B4 | Buluşma saati seçilmezse "gelmedi" bildirimi hiç yapılamıyor, kullanıcıya söylenmiyor | 1. Durum görünürlüğü | **2** | `meeting_panel.dart`, `api/services/meetings.py:62` |
| B5 | Biçim hatalı girdide (422) kullanıcı yalnız "İşlem tamamlanamadı." görüyor | 9. Hatayı anlama | **2** | `api_client.dart:98` |
| B6 | Açık temada ihtiyaç etiketi yazısı yetersiz kontrastta (4.02:1) | Erişilebilirlik | **2** | `app_theme.dart:31` |
| B7 | Form kutusu kenarları zeminden ayırt edilmiyor (1.24:1) | Erişilebilirlik | **2** | `app_theme.dart:125` |
| B8 | "Güvenilir" rozeti, henüz gizli olan değerlendirmeleri ele veriyor | Güven / tutarlılık | **2** | `api/services/trust.py:50`, `badges.py` |
| B9 | Giriş yapmış kullanıcıda tanıtım paneli ilk ekranda ilanları aşağı itiyor | 7. Verimlilik | **1** | `discover_page.dart:107` |
| B10 | Hitap karışık: iki metin "sen", geri kalanı "siz" | 4. Tutarlılık | **1** | `strings.dart:6`, `strings.dart:216` |
| B11 | Bildirimler sayfasında alt çubukta "Keşfet" seçili görünüyor | 1. Durum görünürlüğü | **1** | `app_shell.dart:121` |
| B12 | Herkese açık profilde turuncu rozet simgeleri soluk (2.49:1) | Erişilebilirlik | **1** | `user_page.dart:138` |

---

## B1. Ekran okuyucu adı olmayan butonlar (önem 3)

**Ne oldu?** Otomatik denetim 226 etkileşimli öğeden 4'ünün adsız olduğunu buldu: giriş ekranındaki şifre göster/gizle butonu ve "Yeni ilan" ekranındaki adet seçicinin eksi butonu, sayı kutusu ve artı butonu. Ekran okuyucu (TalkBack, VoiceOver) bunları yalnızca "buton" ve "metin alanı" diye okur; görme engelli kullanıcı ne işe yaradıklarını bilemez.

**Kanıt:** [`erisilebilirlik-denetimi-sonuc.md`](erisilebilirlik-denetimi-sonuc.md); `app/lib/features/auth/auth_frame.dart:113` (`IconButton`'da `tooltip` yok), `app/lib/features/listings/listing_page.dart:446, 452, 465`.

**Öneri:** Flutter'da `IconButton`'a verilen `tooltip`, ekran okuyucunun okuduğu addır.

```dart
// strings.dart'a:
static const showPassword = 'Parolayı göster';
static const hidePassword = 'Parolayı gizle';
static const decrease = 'Azalt';
static const increase = 'Artır';

// auth_frame.dart, PasswordField:
suffixIcon: IconButton(
  tooltip: _hidden ? S.showPassword : S.hidePassword,
  ...
),

// listing_page.dart, QuantityField:
IconButton.outlined(tooltip: S.decrease, ...),
SizedBox(
  width: 72,
  child: Semantics(label: S.quantity, child: TextField(...)),   // sayı kutusuna "Adet" adı
),
IconButton.outlined(tooltip: S.increase, ...),
```

Düzeltmeden sonra `python docs/ux/araclar/erisilebilirlik_denetimi.py` "adı olmayan öğe: 0" demeli.

## B2. Okunmamış sayısı rozeti okunmuyor (önem 3)

**Ne oldu?** Bildirim zilindeki ve talep kartlarındaki okunmamış sayısı (ör. "5") beyaz yazıyla turuncu zemin üstünde. Kontrast **2.49:1**; küçük yazı için gereken 4.5:1'in çok altında. Bu sayı kullanıcının "bakmam gereken bir şey var" diye anladığı tek işaret.

**Kanıt:** Kontrast raporu, "Okunmamış sayısı rozeti" satırı. `Badge`'in varsayılan yazı rengi beyazdır; kod yalnız zemini veriyor: `app_shell.dart:217`, `request_tile.dart:49`.

**Öneri:** Tanıtım panelindeki "İhtiyacım var" yazısında zaten kullanılan koyu kahveyi kullanmak (**6.93:1**, renk de değişmez):

```dart
Badge(label: Text('$badge'), backgroundColor: Brand.orange, textColor: const Color(0xFF2B1603), ...)
```

Bu rengi `Brand` sınıfına `onOrange` adıyla eklemek, üç yerde (`hero_panel.dart:50`, `listing_form_page.dart:194` ve rozetler) aynı değeri kullanmayı sağlar.

## B3. "Gelmedi" butonu erken görünüyor (önem 2)

**Ne oldu?** Uygulama "Karşı taraf gelmedi" butonunu buluşma saati geçer geçmez gösteriyor (`at.isBefore(DateTime.now())`). Sunucu ise buluşmadan **30 dakika sonra**ya kadar bu bildirimi kabul etmiyor (`no_show_grace_minutes: 30`). Arada kalan yarım saatte butona basan kullanıcı onay penceresini geçip "Gelmedi bildirimi, buluşma saatinden 30 dakika sonra yapılabilir." hatasını alıyor. Önce yapabileceğini söyleyip sonra reddetmek güveni zedeliyor.

**Kanıt:** `app/lib/features/requests/request_page.dart:337`, `api/services/meetings.py:64`, `GET /api/v1/meta` → `rules.no_show_grace_minutes`.

**Öneri:** Bekleme süresi sunucunun meta ucunda zaten var (`rules.no_show_grace_minutes`), ama uygulamanın `Meta` modeli (`app/lib/models/meta.dart`) bu alanı okumuyor. İki küçük değişiklik:

```dart
// meta.dart: Meta'ya yeni alan
noShowGrace: Duration(minutes: rules['no_show_grace_minutes'] as int),

// request_page.dart:337
final canReportNoShow = r.isApproved && at != null && at.add(meta.noShowGrace).isBefore(DateTime.now());
```

Buton saatinden önce gizli kalacaksa, yerine "Gelmedi bildirimi 14:30'dan sonra yapılabilir" gibi bir bilgi satırı göstermek daha da iyi.

## B4. Saat seçilmeyen buluşmada "gelmedi" yolu kapalı (önem 2)

**Ne oldu?** Buluşma noktası seçilirken gün ve saat isteğe bağlı; seçilmezse ekranda "Saat mesajla kararlaştırılacak" yazıyor. Ama sunucu, saati olmayan buluşmada "gelmedi" bildirimini kabul etmiyor (`meeting.not_found`), uygulama da butonu hiç göstermiyor. Kullanıcı bunu bilmiyor: karşı taraf gelmezse ne yapacağını aradığında bir yol bulamıyor.

**Kanıt:** Ekran `09-talep-veren.png` ("Saat mesajla kararlaştırılacak"); `api/services/meetings.py:62`; `request_page.dart:337`.

**Öneri:** Saat seçilmediyse buluşma kartına tek satır ipucu: "Gelmedi bildirimi yapabilmek için buluşma saatini ekleyin." ve "Saat ekle" bağlantısı (mevcut `meeting_panel` saat seçicisini açar).

## B5. Biçim hatasında anlamsız mesaj (önem 2)

**Ne oldu?** Sunucu, biçimi hatalı girdide (ör. sınır dışı sayı, eksik alan) FastAPI'nin varsayılan 422 cevabını veriyor; bu cevapta Türkçe mesaj ve `code` yok, `detail` bir liste. Uygulama bu durumda yalnız "İşlem tamamlanamadı." gösteriyor. Formların çoğu girdiyi önceden denetlediği için seyrek görülür, ama görüldüğünde kullanıcı neyi düzelteceğini bilemez.

**Kanıt:** `app/lib/core/api_client.dart:98`; `api/core/errors.py` yalnız `AppError`'ı yakalıyor, `RequestValidationError` için yakalayıcı yok. Mevcut testler de 422'yi durum koduyla bekliyor (ör. `tests/api/test_trust_admin.py`, `score: 6`).

**Öneri (sunucu tarafı, tek yer):** `install_error_handlers` içine 422 için yakalayıcı eklemek: `{"detail": "Girilen bilgilerde hata var: <alan adı>.", "code": "input.invalid"}`. Alan adlarının Türkçe karşılığı `messages.py`'de bir sözlükte tutulabilir. Uygulama kodu değişmeden düzgün mesaj göstermeye başlar.

## B6. İhtiyaç etiketi açık temada yetersiz kontrastta (önem 2)

**Ne oldu?** "İhtiyaç" etiketinin yazısı (`#B85A0E`) yumuşak turuncu zeminde (`#FFEBD8`) **4.02:1**. Küçük yazı için 4.5:1 gerekir. Bağış etiketi (8.43:1) ve koyu tema (7.27:1) sorunsuz.

**Öneri:** `app_theme.dart:31` → `need: Color(0xFFA5510C)`: etiket zemininde **4.79:1**, beyaz kartta 5.55:1. Ton neredeyse aynı kalır.

## B7. Form kutusu kenarları seçilmiyor (önem 2)

**Ne oldu?** Form kutuları beyaz dolgulu, kenarı `tones.line` (`#D7E0E9`); sayfa zemini `#F3F7FA`. Kenarın zeminle kontrastı **1.24:1**. WCAG 1.4.11 bir form alanını tanıtan sınır için en az 3:1 ister. Görme zorluğu olan ya da güneş altında telefon kullanan biri alanın nerede başlayıp bittiğini seçemez (bkz. `06-ilan-ver.png`, "Açıklama" kutusu).

**Öneri:** Yalnız form kutularının kenarını koyulaştırmak (kart kenarları aynı kalabilir): `app_theme.dart:125` `enabledBorder` rengi açık temada `#7F8E9E` (3.11:1), koyu temada `#5A7290` (3.47:1).

## B8. Güvenilir rozeti gizli değerlendirmeyi ele veriyor (önem 2)

**Ne oldu?** Değerlendirmeler karşılıklı açılır: karşı tarafın yorumu siz de puan verene kadar gizlidir (`test_rating_is_mutual_and_revealed_together`). Ama "Güvenilir" rozeti, puan verildiği anda **gizli puanlar dahil** hesaplanıyor (`v_user_ratings` bütün puanları sayar) ve kişiye "Yeni rozet: Güvenilir" bildirimi gidiyor. Kişi böylece henüz göremediği puanların yüksek olduğunu öğreniyor; gizleme kuralının amacı (misilleme puanını önlemek) zayıflıyor.

**Kanıt:** `api/services/trust.py:50` (`badges.evaluate` puan verilir verilmez), `db/schema.sql` `v_user_ratings`. Davranış `tests/ux/test_badges.py::test_trusted_needs_three_ratings_averaging_four_and_a_half` ile gözlenebilir: tek taraflı üç puan rozeti veriyor.

**Öneri:** Ekip kararı gerekiyor. Seçenekler: (a) rozet hesabında yalnız açılmış (iki tarafın da verdiği) puanları saymak, (b) bilerek böyle bırakmak ve belgeye yazmak.

## B9. Tanıtım paneli düzenli kullanıcıda yer kaplıyor (önem 1)

**Ne oldu?** "Fazlan, birinin eksiği olabilir." başlığı ve iki büyük panel, giriş yapmış kullanıcıda da her açılışta ilk ekranın üçte birinden fazlasını kaplıyor; telefonda ilk ilan kartı ekranın son çeyreğinde başlıyor ve yalnız biri görünüyor (`03-kesfet.png`). Panel ilk ziyarette çok iyi iş görüyor; her gün gelen kullanıcı için ise ilanlara ulaşmayı geciktiriyor.

**Öneri:** Giriş yapmış kullanıcıda başlığı ve açıklamayı gizleyip yalnız iki paneli daha alçak göstermek ya da paneli kaydırınca daraltmak. Karar tasarım sahibinin; bulgu kullanılabilirlik testinde sınanmalı (görev G1 süresi).

## B10. Karışık hitap (önem 1)

**Ne oldu?** Uygulama metinleri tutarlı biçimde "siz" diyor ("Henüz ilanınız yok."), iki yer hariç: tanıtım başlığı "Fazlan, birinin eksiği olabilir." (`strings.dart:6`) ve giriş başlığı "Tekrar hoş geldin" (`strings.dart:216`). Sunucu bildirimleri de "siz" diyor ("Destekol'a hoş geldiniz").

**Öneri:** "Tekrar hoş geldiniz". Tanıtım başlığı bir slogan olduğu için bilinçli tercihse belgeye yazılsın; değilse "Fazlanız, birinin eksiği olabilir."

## B11. Bildirimlerde yanlış sekme seçili (önem 1)

**Ne oldu?** Telefonda Bildirimler alt çubukta değil; sayfa açıkken alt çubuk "Keşfet"i seçili gösteriyor (`11-bildirimler.png`). Nedeni: bulunamayan sayfa için seçili sıra 0'a düşüyor (`app_shell.dart:121`, `index < 0 ? 0 : index`). Kullanıcı nerede olduğunu yanlış okuyabilir.

**Öneri:** Bildirimler zilden açıldığı için üst çubukta geri oku göstermek ve seçili sekmeyi geldiği sayfa olarak tutmak; ya da seçim yokken göstergeyi saydam yapmak.

## B12. Profil rozet simgeleri soluk (önem 1)

**Ne oldu?** Herkese açık profildeki rozet çiplerinde simge `Brand.orange` (`user_page.dart:138`); beyaz zeminde **2.49:1**. Anlam taşıyan simge için 3:1 gerekir.

**Öneri:** `color: context.tones.need` (açık temada 4.66:1, koyu temada da okunur).

---

## İyi çalışan şeyler

Değerlendirme yalnız sorun listesi değildir; korunması gereken güçlü yanlar:

- **Renk anlamı tutarlı:** lacivert veren, turuncu alan, yeşil teslim; bütün ekranlarda ve koyu temada aynı.
- **Tokalaşma çubuğu:** talebin durumu yazı okumadan anlaşılıyor (ilke 1, 2).
- **Rol her yerde yazılı:** talep ekranında "Veren (siz)", "Alan (siz)"; ihtiyaç ilanında rollerin tersine dönmesi kullanıcıyı şaşırtmıyor.
- **Haftalık hak görünür:** "Son 7 günde 3 başvuru hakkından 3 kaldı" İlanlarım ekranında (ilke 1, 5).
- **QR'ın yanında PIN:** kamera açılmazsa "PIN ile devam edebilirsiniz" (ilke 7, 9).
- **Misafir gezintisi:** "Giriş yapmadan göz at" ile kayıt olmadan ilanlar görülüyor (ilke 3).
- **Boş durumlar yönlendirici:** "Süzgeçleri gevşetin ya da ilk ilanı siz verin." (ilke 10).
- **Hareketi azalt desteği:** gezinme simgeleri sistem ayarına uyuyor (`nav_icons.dart`).
- **Kontrast genel olarak iyi:** 31 ölçümün 26'sı geçti; ana yazı 14.7:1, birincil buton 10:1.
- **Çift dokunuş koruması:** `BusyButton` aynı isteğin iki kez gitmesini engelliyor (ilke 5).

## Sonraki adım

1. B1 ve B2 (önem 3) Flutter tarafında ilk düzeltilecekler; ikisi de birkaç satır.
2. B3, B4, B8 için ekip kararı: davranış değişikliği içeriyor.
3. Düzeltmelerden sonra `kontrast_hesapla.py` ve `erisilebilirlik_denetimi.py` yeniden çalıştırılır, bu tablo güncellenir.
4. B9 ve genel akış, kullanılabilirlik testinde gerçek kullanıcılarla sınanır ([`../5-test/kullanilabilirlik-test-plani.md`](../5-test/kullanilabilirlik-test-plani.md)).
