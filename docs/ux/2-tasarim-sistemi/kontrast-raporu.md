# Kontrast raporu (otomatik üretildi)

Bu dosyayı `docs/ux/araclar/kontrast_hesapla.py` üretir; renkleri `app/lib/theme/app_theme.dart` dosyasından okur. Elle düzenleme; renk değişirse betiği yeniden çalıştır.

WCAG 2.1 AA: normal yazı **4.5:1**; büyük yazı, anlam taşıyan simge ve form kutusu kenarı **3:1**.

| Kullanım | Tema | Ön | Arka | Oran | Gereken | Sonuç | Kodda |
|---|---|---|---|---|---|---|---|
| Ana yazı / sayfa zemini | Açık | `#10233A` | `#F3F7FA` | **14.73:1** | 4.5:1 | ✅ Geçti | app_theme.dart |
| Ana yazı / sayfa zemini | Koyu | `#E6EEF6` | `#0D1C2E` | **14.66:1** | 4.5:1 | ✅ Geçti | app_theme.dart |
| Ana yazı / kart | Açık | `#10233A` | `#FFFFFF` | **15.87:1** | 4.5:1 | ✅ Geçti | app_theme.dart |
| Ana yazı / kart | Koyu | `#E6EEF6` | `#14273D` | **12.92:1** | 4.5:1 | ✅ Geçti | app_theme.dart |
| İkincil yazı (muted) / sayfa zemini | Açık | `#56677A` | `#F3F7FA` | **5.39:1** | 4.5:1 | ✅ Geçti | app_theme.dart |
| İkincil yazı (muted) / sayfa zemini | Koyu | `#9DB0C3` | `#0D1C2E` | **7.71:1** | 4.5:1 | ✅ Geçti | app_theme.dart |
| İkincil yazı (muted) / kart | Açık | `#56677A` | `#FFFFFF` | **5.81:1** | 4.5:1 | ✅ Geçti | app_theme.dart |
| İkincil yazı (muted) / kart | Koyu | `#9DB0C3` | `#14273D` | **6.80:1** | 4.5:1 | ✅ Geçti | app_theme.dart |
| Birincil buton yazısı / buton | Açık | `#FFFFFF` | `#154472` | **9.99:1** | 4.5:1 | ✅ Geçti | app_theme.dart |
| Birincil buton yazısı / buton | Koyu | `#0E2F52` | `#9CC4EC` | **7.45:1** | 4.5:1 | ✅ Geçti | app_theme.dart |
| Bağış (veren) yazısı / kart | Açık | `#154472` | `#FFFFFF` | **9.99:1** | 4.5:1 | ✅ Geçti | app_theme.dart |
| Bağış (veren) yazısı / kart | Koyu | `#9CC4EC` | `#14273D` | **8.30:1** | 4.5:1 | ✅ Geçti | app_theme.dart |
| Bağış etiketi yazısı / etiket zemini | Açık | `#154472` | `#E3EDF7` | **8.43:1** | 4.5:1 | ✅ Geçti | Pill, listing_card.dart |
| Bağış etiketi yazısı / etiket zemini | Koyu | `#9CC4EC` | `#173656` | **6.78:1** | 4.5:1 | ✅ Geçti | Pill, listing_card.dart |
| İhtiyaç (alan) yazısı / kart | Açık | `#B85A0E` | `#FFFFFF` | **4.66:1** | 4.5:1 | ✅ Geçti | request_page.dart: "Alan" |
| İhtiyaç (alan) yazısı / kart | Koyu | `#FFB777` | `#14273D` | **8.86:1** | 4.5:1 | ✅ Geçti | request_page.dart: "Alan" |
| İhtiyaç etiketi yazısı / etiket zemini | Açık | `#B85A0E` | `#FFEBD8` | **4.02:1** | 4.5:1 | ❌ Kaldı | Pill, listing_card.dart |
| İhtiyaç etiketi yazısı / etiket zemini | Koyu | `#FFB777` | `#4A2E13` | **7.27:1** | 4.5:1 | ✅ Geçti | Pill, listing_card.dart |
| Teslim edildi yazısı / zemini | Açık | `#3C7431` | `#E4F1E0` | **4.81:1** | 4.5:1 | ✅ Geçti | Pill.request |
| Teslim edildi yazısı / zemini | Koyu | `#9FD291` | `#1F3C1B` | **7.03:1** | 4.5:1 | ✅ Geçti | Pill.request |
| Hata yazısı / kart | Açık | `#B93A2B` | `#FFFFFF` | **5.67:1** | 4.5:1 | ✅ Geçti | Hesabımı kapat, hata metinleri |
| Hata yazısı / kart | Koyu | `#FF9C8E` | `#14273D` | **7.49:1** | 4.5:1 | ✅ Geçti | Hesabımı kapat, hata metinleri |
| Form kutusu kenarı / sayfa zemini (arayüz parçası) | Açık | `#D7E0E9` | `#F3F7FA` | **1.24:1** | 3.0:1 | ❌ Kaldı | inputDecorationTheme.enabledBorder |
| Form kutusu kenarı / sayfa zemini (arayüz parçası) | Koyu | `#29405A` | `#0D1C2E` | **1.62:1** | 3.0:1 | ❌ Kaldı | inputDecorationTheme.enabledBorder |
| Kart kenarı / sayfa zemini (süs, şart yok) | Açık | `#D7E0E9` | `#F3F7FA` | **1.24:1** | 1.0:1 | ✅ Geçti | cardTheme |
| Kart kenarı / sayfa zemini (süs, şart yok) | Koyu | `#29405A` | `#0D1C2E` | **1.62:1** | 1.0:1 | ✅ Geçti | cardTheme |
| Hero 'Fazlam var' beyaz yazı / lacivert | - | `#FFFFFF` | `#154472` | **9.99:1** | 4.5:1 | ✅ Geçti | hero_panel.dart:40 |
| Hero 'İhtiyacım var' koyu yazı / turuncu | - | `#2B1603` | `#F28A2C` | **6.93:1** | 4.5:1 | ✅ Geçti | hero_panel.dart:50 |
| Okunmamış sayısı rozeti: beyaz yazı / turuncu | - | `#FFFFFF` | `#F28A2C` | **2.49:1** | 4.5:1 | ❌ Kaldı | app_shell.dart:217, request_tile.dart:49 (Badge varsayılan yazı rengi beyaz) |
| Rozet simgesi turuncu / kart (anlam taşıyan simge) | - | `#F28A2C` | `#FFFFFF` | **2.49:1** | 3.0:1 | ❌ Kaldı | user_page.dart:138 |
| Harita iğnesi beyaz simge / yeşil (simge) | - | `#FFFFFF` | `#4F8F43` | **3.93:1** | 3.0:1 | ✅ Geçti | meeting_panel.dart:65, map_box.dart |

**Kalan çiftler:** İhtiyaç etiketi yazısı / etiket zemini (Açık), Form kutusu kenarı / sayfa zemini (arayüz parçası) (Açık), Form kutusu kenarı / sayfa zemini (arayüz parçası) (Koyu), Okunmamış sayısı rozeti: beyaz yazı / turuncu (-), Rozet simgesi turuncu / kart (anlam taşıyan simge) (-)
