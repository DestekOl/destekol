# Kullanıcı deneyimi (UX/UI) ve test

Destekol uygulamasının kullanıcı gözüyle incelenmesi: kim kullanıyor, hangi yoldan gidiyor, ekranlar nasıl görünüyor, nerede zorlanabilir ve kullanıcıya verilen sözler testlerle nasıl korunuyor.

> Bu klasör uygulamanın **mevcut** tasarımını belgeler ve değerlendirir; yeni bir görsel kimlik önermez. `app/`, `api/` ve `db/` altında hiçbir dosya değişmedi; bulgular dosya ve satır numarasıyla öneri olarak yazıldı. Yeni testler `tests/ux/` ve `tests/tools/test_ux_contrast.py`, araçlar `tools/ux_*.py`.

## Belgeler (okuma sırası)

| Belge | İçerik |
|---|---|
| [PROJE_OZETI.md](PROJE_OZETI.md) | Kullanıcı tipleri, 21 kural ve her birinin ekrandaki karşılığı |
| [PERSONALAR.md](PERSONALAR.md) | Ayşe (bağışçı), Mehmet (öğrenci), Zeynep (dernek), yönetici |
| [KULLANICI_YOLCULUKLARI.md](KULLANICI_YOLCULUKLARI.md) | Üç yolculuk: her aşamada ne yapıyor, ne düşünüyor, uygulama ne cevap veriyor |
| [KULLANICI_AKISLARI.md](KULLANICI_AKISLARI.md) | Kayıt, talep-teslim, ihtiyaç ilanı akışları ve talebin durumları (Mermaid) |
| [BILGI_MIMARISI.md](BILGI_MIMARISI.md) | Gezinme yapısı, erişim kuralları, bildirim → sayfa bağlantısı, adlandırma |
| [TASARIM_SISTEMI.md](TASARIM_SISTEMI.md) | Mevcut tasarımın belgesi: renk anlamları, yazı, ölçüler, bileşenler, yazım dili |
| [KONTRAST.md](KONTRAST.md) | 31 renk çiftinin ölçülmüş kontrastı (açık ve koyu tema) |
| [EKRANLAR.md](EKRANLAR.md) | 16 ekranın görüntüsü (13 telefon, 3 masaüstü), dosya ve API karşılığı |
| [DEGERLENDIRME.md](DEGERLENDIRME.md) | Sezgisel değerlendirme: 12 bulgu, önem derecesi, önerilen düzeltme |
| [ERISILEBILIRLIK.md](ERISILEBILIRLIK.md) | WCAG kontrol listesi ve gerçek cihazda elle denetim adımları |
| [ERISILEBILIRLIK_DENETIMI.md](ERISILEBILIRLIK_DENETIMI.md) | Ekran okuyucu adı olmayan öğelerin otomatik listesi |
| [TESTLER.md](TESTLER.md) | Test katmanları, yeni testler, araçlar |
| [IZLENEBILIRLIK.md](IZLENEBILIRLIK.md) | Her kuralın hangi testle sınandığı |
| [KULLANILABILIRLIK_TESTI.md](KULLANILABILIRLIK_TESTI.md) | 5 kişilik kullanılabilirlik testi planı, görevler, SUS anketi |
| [TEST_SONUCLARI_SABLONU.md](TEST_SONUCLARI_SABLONU.md) | Kullanılabilirlik testi sonuç şablonu |

## Öne çıkanlar

**Güçlü yanlar:** Veren lacivert, alan turuncu, teslim yeşil anlamı bütün ekranlarda ve koyu temada tutarlı. Talebin durumu tokalaşma çubuğuyla yazı okumadan anlaşılıyor. QR'ın yanında PIN, misafir gezintisi, yönlendirici boş durumlar var. 31 kontrast ölçümünün 26'sı geçiyor.

**Öncelikli bulgular** (ayrıntı: [DEGERLENDIRME.md](DEGERLENDIRME.md)):

| No | Bulgu | Önem |
|---|---|---|
| B1 | Şifre göster/gizle ve adet seçici butonlarının ekran okuyucu adı yok | 3 |
| B2 | Okunmamış sayısı rozetinde beyaz yazı turuncu zeminde okunmuyor (2.49:1) | 3 |
| B3 | "Gelmedi" butonu sunucunun izin vermediği anda görünüyor | 2 |
| B4 | Buluşma saati seçilmezse "gelmedi" bildirimi yapılamıyor, kullanıcıya söylenmiyor | 2 |

## Güncel tutmak

| Ne değişti? | Komut |
|---|---|
| Renk (`app_theme.dart`) | `python -m tools.ux_contrast` |
| Ekran görünümü | `python -m tools.ux_screens` (API demo veriyle çalışırken, Playwright gerekir) |
| Buton, form alanı | `python -m tools.ux_a11y` (aynı ön koşullar) |
| Sunucu kataloğu, bildirim, hata kodu ya da uygulamadaki karşılığı | `python -m pytest tests/ux` |
