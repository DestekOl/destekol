# Testler

Destekol'da test dört katmanda yapılıyor. İlk ikisi otomatik, son ikisi insanla.

| Katman | Sorduğu soru | Nerede | Nasıl çalıştırılır |
|---|---|---|---|
| **Veritabanı ve API testleri** | Kurallar doğru uygulanıyor mu? (stok, kota, teslim kodu, yetki...) | `tests/db`, `tests/api` | `python -m pytest` |
| **Kullanıcı deneyimi testleri** | Kullanıcıya verilen sözler tutuluyor mu? (simgeler, bildirimler, rozet metinleri) | `tests/ux` | `python -m pytest tests/ux` |
| **Kullanılabilirlik testi** | İnsanlar uygulamayı anlayıp işini bitirebiliyor mu? | [KULLANILABILIRLIK_TESTI.md](KULLANILABILIRLIK_TESTI.md) | 5 katılımcı, moderatörlü |
| **Erişilebilirlik denetimi** | Görme ya da hareket güçlüğü olan biri kullanabiliyor mu? | [ERISILEBILIRLIK.md](ERISILEBILIRLIK.md) | Araçlar + gerçek cihaz |

Hangi kuralın hangi testle sınandığı: [IZLENEBILIRLIK.md](IZLENEBILIRLIK.md).

## Kullanıcı deneyimi testleri (`tests/ux`)

Mevcut testlerle aynı düzeneği (`tests/conftest.py`, `world`) kullanır: her test kendi geçici veritabanında çalışır, sonunda stok ve sayaç tutarlılığı denetlenir, depodaki hiçbir dosyaya yazmaz.

| Dosya | Test | Ne sınar |
|---|---|---|
| `test_app_contract.py` | 7 | Sunucu ile uygulama aynı adları kullanıyor mu: her simgenin uygulamada karşılığı, her bildirim hedefinin açtığı bir sayfa, her hata anahtarının Türkçe mesajı, uygulamanın beklediği hata kodlarının sunucuda varlığı, rozet metninin kuraldaki sayıyı söylemesi |
| `test_badges.py` | 7 | Rozetlerin söylenen eşikte gelmesi, erken gelmemesi, kategoriye göre sayılması, adet değil teslim sayılması, alana verilmemesi, bir kez duyurulması |
| `test_notification_journey.py` | 6 | Bağış ve ihtiyaç yolculuğunun her adımında doğru kişiye, doğru sayfaya açılan, ilan adını içeren bildirim gitmesi; ilgisiz kişiye gitmemesi |

Ayrıca `tests/tools/test_ux_contrast.py` (6 test): kontrast hesabının WCAG'ın bilinen üç değerini vermesi, tema dosyasının eksiksiz okunması, raporun yalnız verilen yola yazılması, Windows satır sonlarıyla da çalışması.

Sözleşme testleri Dart dosyalarını metin olarak okur (`app/lib/core/icons.dart`, `app/lib/models/trust.dart`); Flutter kurulu olması gerekmez.

**Bu testler gerçekten hata yakalıyor mu?** Kod bilerek 15 farklı biçimde bozuldu, her seferinde testler çalıştırılıp değişiklik geri alındı. 14'ü yakalandı:

| Bozulan şey | Yakalayan test |
|---|---|
| Gönüllü rozetinin eşiği 5'ten 6'ya (metin 5 kaldı) | `test_badge_texts_tell_the_real_rule` |
| Kitap Kurdu yanlış kategoriyi sayıyor | `test_count_badges_arrive_exactly_at_their_threshold` |
| Güvenilir rozetinin ortalaması 4.5'ten 4.0'a | `test_badge_texts_tell_the_real_rule` |
| Rozet sayımı alanın teslimlerini sayıyor | `test_count_badges_arrive_exactly_at_their_threshold` |
| Rozet sayımı teslim yerine adet sayıyor | `test_badges_count_deliveries_not_units` |
| Kazanılmış rozet yeniden duyuruluyor | `test_each_badge_is_announced_once` |
| Talep onayında bildirim gitmiyor | `test_offer_journey_tells_each_side_what_happened` |
| Teslim bildirimi yalnız verene gidiyor | `test_offer_journey_tells_each_side_what_happened` |
| Ret bildiriminin başlığı "reddedildi" oldu | `test_rejection_is_told_gently_and_points_to_the_request` |
| Kodda kullanılan bir hata mesajı silindi | `test_every_error_the_server_raises_has_a_message` |
| Uygulamadan bir rozet simgesi silindi | `test_every_catalogue_icon_has_an_app_icon` |
| Uygulamadan bir bildirim hedefi silindi | `test_every_notification_target_opens_a_screen` |
| Yönetici simge seçicisine çizilemeyen simge eklendi | `test_admin_icon_picker_only_offers_drawable_icons` |
| Tema dosyasının biçimi değişti | `test_theme_is_read_completely` |

Yakalanmayan tek bozma (rozetlerin alan kişi için de hesaplanması) kullanıcıya görünen hiçbir şeyi değiştirmiyor: rozet kuralları yalnız vermeyi saydığı için alan kişi zaten rozet kazanmıyor.

## Son çalıştırma

`main` dalının `98f2005` sürümü üzerine, `python -m pytest`: **220 passed** (194 mevcut + 20 `tests/ux` + 6 `tests/tools/test_ux_contrast.py`). Python 3.11 ve 3.13'te, rastgele sırayla ve paralel çalıştırmada da aynı sonuç.

## Araçlar

| Komut | Ne yapar | Çıktı | Gerekenler |
|---|---|---|---|
| `python -m tools.ux_contrast` | Renkleri `app_theme.dart`'tan okur, WCAG kontrastını ölçer | [KONTRAST.md](KONTRAST.md) | Yalnız Python |
| `python -m tools.ux_screens` | Web derlemesinden 16 ekranın görüntüsünü alır | `ekranlar/` | Demo verili çalışan API, Playwright |
| `python -m tools.ux_a11y` | Ekran okuyucu adı olmayan butonları bulur | [ERISILEBILIRLIK_DENETIMI.md](ERISILEBILIRLIK_DENETIMI.md) | Aynı |

Playwright `requirements-dev.txt` içinde değildir, yalnız son iki araç için gerekir: `pip install playwright && python -m playwright install chromium`.
