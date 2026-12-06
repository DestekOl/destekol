# Test

Destekol'da test dört katmanda yapılıyor. İlk ikisi otomatik, son ikisi insanla.

| Katman | Sorduğu soru | Nerede | Nasıl çalıştırılır |
|---|---|---|---|
| **Veritabanı ve API testleri** | Kurallar doğru uygulanıyor mu? (stok, kota, teslim kodu, yetki...) | `tests/db`, `tests/api` | `python -m pytest` |
| **Kullanıcı deneyimi testleri** (yeni) | Kullanıcıya verilen sözler tutuluyor mu? (simgeler, bildirimler, rozet metinleri) | `tests/ux` | `python -m pytest tests/ux` |
| **Kullanılabilirlik testi** | İnsanlar uygulamayı anlayıp işini bitirebiliyor mu? | [`kullanilabilirlik-test-plani.md`](kullanilabilirlik-test-plani.md) | 5 katılımcı, moderatörlü |
| **Erişilebilirlik denetimi** | Görme ya da hareket güçlüğü olan biri kullanabiliyor mu? | [`../4-degerlendirme/`](../4-degerlendirme/erisilebilirlik-kontrol-listesi.md) | Betikler + gerçek cihaz |

Hangi kuralın hangi testle sınandığı: [`izlenebilirlik-matrisi.md`](izlenebilirlik-matrisi.md).

## Kullanıcı deneyimi testleri (`tests/ux`)

Mevcut testlerle aynı düzeneği (`tests/conftest.py`, `world`) kullanır, her test kendi geçici veritabanında çalışır ve sonunda stok/sayaç tutarlılığı denetlenir.

| Dosya | Test sayısı | Ne sınar |
|---|---|---|
| `test_app_contract.py` | 7 | Sunucu ile uygulama aynı adları mı kullanıyor: her simgenin uygulamada karşılığı, her bildirim hedefinin açtığı bir sayfa, her hata anahtarının Türkçe mesajı, uygulamanın beklediği hata kodlarının sunucuda varlığı, rozet metninin kuraldaki sayıyı söylemesi |
| `test_badges.py` | 7 | Rozetlerin söylenen eşikte gelmesi, erken gelmemesi, kategoriye göre sayılması, adet değil teslim sayılması, alana verilmemesi, bir kez duyurulması |
| `test_notification_journey.py` | 6 | Bağış ve ihtiyaç yolculuğunun her adımında doğru kişiye, doğru sayfaya açılan, ilan adını içeren bildirim gitmesi; ilgisiz kişiye gitmemesi |

**Bu testler gerçekten hata yakalıyor mu?** Denendi: Gönüllü rozetinin eşiği 5'ten 6'ya çekildi (metin 5 kaldı), uygulamadan bir rozet simgesi ve bir bildirim hedefi silindi. Dört test kırıldı, değişiklik geri alınınca hepsi geçti.

Sözleşme testleri Dart dosyalarını metin olarak okur (`app/lib/core/icons.dart`, `app/lib/models/trust.dart`); Flutter kurulu olması gerekmez.

## Son çalıştırma

6 Aralık 2026, `main` dalının `98f2005` sürümü üzerine:

```
python -m pytest
214 passed
```

194 mevcut test + 20 yeni kullanıcı deneyimi testi.

## Yardımcı betikler (`docs/ux/araclar`)

| Betik | Ne yapar | Çıktı |
|---|---|---|
| `kontrast_hesapla.py` | Renkleri `app_theme.dart`'tan okur, WCAG kontrastını ölçer | `../2-tasarim-sistemi/kontrast-raporu.md` |
| `ekran_goruntusu_al.py` | Web derlemesinden 16 ekranın görüntüsünü alır | `../3-ekranlar/` |
| `erisilebilirlik_denetimi.py` | Ekran okuyucu adı olmayan butonları bulur | `../4-degerlendirme/erisilebilirlik-denetimi-sonuc.md` |

İlki yalnız Python ister. Diğer ikisi çalışan bir API (demo verili) ve Playwright ister: `pip install playwright && python -m playwright install chromium`.
