# Erişilebilirlik kontrol listesi (WCAG 2.1 AA)

> Otomatik ölçülebilenler betiklerle ölçüldü; geri kalanı gerçek cihazda elle denetlenecek. **Durum:** ✅ ölçüldü ve geçiyor, ⚠️ bulgu var (değerlendirmedeki numarasıyla), 🔍 elle denetlenecek.

| # | Kural | WCAG | Nasıl denetlendi | Durum |
|---|---|---|---|---|
| 1 | Yazı kontrastı en az 4.5:1 | 1.4.3 | `kontrast_hesapla.py`, açık ve koyu tema | ⚠️ B2, B6 (25 yazı ölçümünün 23'ü geçiyor) |
| 2 | Form kenarı, anlam taşıyan simge en az 3:1 | 1.4.11 | `kontrast_hesapla.py` | ⚠️ B7, B12 |
| 3 | Renk tek başına bilgi taşımıyor | 1.4.1 | Ekran incelemesi: tür ve durum etiketlerinde renk + yazı birlikte ("Bağış", "Kabul edildi"); talep çubuğunun yanında "Veren / Alan" yazıyor | ✅ |
| 4 | Her etkileşimli öğenin ekran okuyucu adı var | 4.1.2 | `erisilebilirlik_denetimi.py`, 16 ekran, 226 öğe | ⚠️ B1 (4 öğe) |
| 5 | Form alanlarının görünür etiketi var | 3.3.2 | Ekran incelemesi: Flutter `labelText` yazınca yukarı kayıp görünür kalıyor | ✅ |
| 6 | Hareket azaltılabiliyor | 2.3.3 | Kod: `nav_icons.dart` `MediaQuery.disableAnimations`'a uyuyor | ✅ |
| 7 | Hata mesajı ne olduğunu ve çözümünü söylüyor | 3.3.1, 3.3.3 | `api/config/messages.py` incelendi; `tests/ux/test_app_contract.py` her hata anahtarının mesajı olduğunu denetliyor | ⚠️ B5 (biçim hatası) |
| 8 | Kamera kullanamayan için seçenek | 2.1.1 | QR yerine PIN; Windows/Linux'ta doğrudan PIN | ✅ |
| 9 | Dokunma alanları en az 48x48 | 2.5.5 | Telefon kimliğiyle ölçülen butonlar 48x48. Çipler ve sekme seçicileri 🔍 | 🔍 |
| 10 | Yazı %200 büyütülünce bozulmuyor | 1.4.4 | 🔍 Android: Ayarlar → Ekran → Yazı tipi boyutu en büyük; iPhone: Ayarlar → Erişilebilirlik → Daha Büyük Metin | 🔍 |
| 11 | Ekran okuyucuyla ana akış yapılabiliyor | — | 🔍 TalkBack / VoiceOver açıkken: Keşfet → ilan → Talep et → Talepler → Teslim kodumu göster | 🔍 |
| 12 | Klavyeyle kullanılabiliyor (masaüstü) | 2.1.1 | 🔍 Windows sürümünde yalnız Tab, Enter, Esc ve `Ctrl+N`, `Ctrl+1..4` ile yeni ilan aç | 🔍 |
| 13 | Odak görünür (masaüstü) | 2.4.7 | 🔍 Tab ile gezinirken odak halkası her öğede görünüyor mu? | 🔍 |
| 14 | Koyu tema okunabilir | 1.4.3 | `kontrast_hesapla.py` koyu temayı da ölçüyor | ✅ |

## Elle denetim nasıl yapılır?

1. **Dokunma alanı (10 dk):** Android telefona Google'ın ücretsiz **Erişilebilirlik Tarayıcısı** (Accessibility Scanner) uygulamasını kur. Destekol'u aç, tarayıcının yüzen düğmesine bas. Uygulama küçük dokunma alanlarını ve adı olmayan öğeleri işaretler.
2. **Büyük yazı (5 dk):** Telefonun yazı boyutunu en büyüğe al. Keşfet, İlan ver ve Talep ekranlarında yazılar kesiliyor ya da üst üste biniyor mu? Ekran görüntüsü al.
3. **Ekran okuyucu (15 dk):** TalkBack'i aç, gözlerini kapat. Bir ilana talep göndermeyi dene. Her butonun adı anlaşılır okunuyor mu? Takıldığın yeri not et.
4. **Klavye (5 dk, masaüstü):** Fareyi bırak; yeni ilan aç ve gönder.

## Sonuçlar

| Tarih | Denetim | Cihaz | Sonuç | Not |
|---|---|---|---|---|
| | Erişilebilirlik Tarayıcısı | | | |
| | Büyük yazı | | | |
| | Ekran okuyucu | | | |
| | Klavye | | | |
