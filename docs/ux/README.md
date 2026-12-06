# Kullanıcı deneyimi (UX/UI) ve test

Destekol uygulamasının kullanıcı gözüyle incelenmesi: kim kullanıyor, hangi yoldan gidiyor, ekranlar nasıl görünüyor, nerede zorlanabilir ve kullanıcıya verilen sözler testlerle nasıl korunuyor.

> Bu klasör uygulamanın **mevcut** tasarımını belgeler ve değerlendirir; yeni bir görsel kimlik önermez. Flutter kodunda değişiklik yapılmadı; bulgular dosya ve satır numarasıyla öneri olarak yazıldı. Yeni otomatik testler `tests/ux/` klasöründe.

## İçindekiler

| Klasör | İçerik |
|---|---|
| [`1-arastirma/`](1-arastirma/) | [Proje özeti ve kurallar](1-arastirma/proje-ozeti.md), [personalar](1-arastirma/personalar.md), [kullanıcı yolculukları](1-arastirma/kullanici-yolculugu.md), [akış şemaları](1-arastirma/kullanici-akislari.md), [bilgi mimarisi](1-arastirma/bilgi-mimarisi.md) |
| [`2-tasarim-sistemi/`](2-tasarim-sistemi/) | [Mevcut tasarım sisteminin belgesi](2-tasarim-sistemi/tasarim-sistemi.md) (renk anlamları, yazı, ölçüler, bileşenler, yazım dili), [kontrast raporu](2-tasarim-sistemi/kontrast-raporu.md) |
| [`3-ekranlar/`](3-ekranlar/README.md) | 16 ekranın görüntüsü (13 telefon, 3 masaüstü), her biri için dosya ve API karşılığı |
| [`4-degerlendirme/`](4-degerlendirme/) | [Sezgisel değerlendirme: 12 bulgu](4-degerlendirme/sezgisel-degerlendirme.md), [erişilebilirlik kontrol listesi](4-degerlendirme/erisilebilirlik-kontrol-listesi.md), [otomatik erişilebilirlik denetimi](4-degerlendirme/erisilebilirlik-denetimi-sonuc.md) |
| [`5-test/`](5-test/README.md) | Test katmanları, [izlenebilirlik matrisi](5-test/izlenebilirlik-matrisi.md), [kullanılabilirlik test planı](5-test/kullanilabilirlik-test-plani.md), [sonuç şablonu](5-test/test-sonuclari-sablonu.md) |
| [`araclar/`](araclar/) | Kontrast ölçümü, ekran görüntüsü alma, erişilebilirlik denetimi betikleri |

## Öne çıkanlar

**Güçlü yanlar:** Veren lacivert, alan turuncu, teslim yeşil anlamı bütün ekranlarda ve koyu temada tutarlı. Talebin durumu tokalaşma çubuğuyla yazı okumadan anlaşılıyor. QR'ın yanında PIN, misafir gezintisi, yönlendirici boş durumlar var. 31 kontrast ölçümünün 26'sı geçiyor.

**Öncelikli bulgular** (ayrıntı: [sezgisel değerlendirme](4-degerlendirme/sezgisel-degerlendirme.md)):

| No | Bulgu | Önem |
|---|---|---|
| B1 | Şifre göster/gizle ve adet seçici butonlarının ekran okuyucu adı yok | 3 |
| B2 | Okunmamış sayısı rozetinde beyaz yazı turuncu zeminde okunmuyor (2.49:1) | 3 |
| B3 | "Gelmedi" butonu sunucunun izin vermediği anda görünüyor | 2 |
| B4 | Buluşma saati seçilmezse "gelmedi" bildirimi yapılamıyor, kullanıcıya söylenmiyor | 2 |

**Yeni testler:** `tests/ux/` altında 20 test. Sunucu ile uygulamanın aynı adları kullandığını (simgeler, bildirim hedefleri, hata kodları), rozetlerin söylenen eşikte geldiğini ve yolculuğun her adımında doğru kişinin haberdar edildiğini sınar. Tüm takım: **214 test geçiyor**.

## Güncel tutmak

| Ne değişti? | Ne çalıştırılır? |
|---|---|
| Renk (`app_theme.dart`) | `python docs/ux/araclar/kontrast_hesapla.py` |
| Ekran görünümü | `python docs/ux/araclar/ekran_goruntusu_al.py` (API demo veriyle çalışırken) |
| Buton, form alanı | `python docs/ux/araclar/erisilebilirlik_denetimi.py` |
| Sunucu kataloğu, bildirim, hata kodu ya da uygulamadaki karşılığı | `python -m pytest tests/ux` |
