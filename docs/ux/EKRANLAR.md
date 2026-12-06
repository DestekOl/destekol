# Ekran envanteri

> Uygulamanın bütün ana ekranları, demo verisiyle, kullanıcı yolculuğunun sırasıyla. Görüntüleri `python -m tools.ux_screens` üretir; arayüz değişince betik yeniden çalıştırılır, elle görüntü alınmaz.
>
> Hesaplar `tools/seed_demo.py` içindeki demo kişiler: **Ayşe** (bağışçı), **Mehmet** (öğrenci, Ayşe'nin montunu istiyor), **Örnek Yardım Derneği**, **Yönetici**. Haritalar çekim çevrimdışı yapıldığı için gri görünür; gerçek kullanımda OpenStreetMap karoları yüklenir.

## Telefon (390 x 844)

| | Ekran | Hesap | Sayfa (`app/lib/features/...`) | Ne işe yarar | Kullandığı API |
|---|---|---|---|---|---|
| <img src="ekranlar/mobil/01-kesfet-misafir.png" width="130"> | Keşfet (misafir) | — | `home/discover_page.dart`, `home/hero_panel.dart` | Kayıt olmadan ilanlara göz atmak; "Fazlam var / İhtiyacım var" ile niyeti seçmek | `GET /listings`, `GET /meta` |
| <img src="ekranlar/mobil/02-giris.png" width="130"> | Giriş | — | `auth/login_page.dart` | Oturum açmak; "Giriş yapmadan göz at" yolu açık | `POST /auth/login` |
| <img src="ekranlar/mobil/03-kesfet.png" width="130"> | Keşfet | Ayşe | `home/discover_page.dart` | Arama, tür, il, yakınlık ve kategori süzgeci; liste ya da harita | `GET /listings` |
| <img src="ekranlar/mobil/04-ilan-detay-baskasinin.png" width="130"> | İlan detayı (başkasının) | Ayşe | `listings/listing_page.dart` | Ne, kimden, kaç adet kaldı, yaklaşık konum; "Talep et" | `GET /listings/{id}`, `POST /listings/{id}/requests` |
| <img src="ekranlar/mobil/05-ilan-detay-kendi.png" width="130"> | İlan detayı (kendi) | Ayşe | `listings/listing_page.dart` | Kendi ilanında "Talep et" yerine "Düzenle" ve "İlanı kapat" | `PATCH`, `POST /listings/{id}/close` |
| <img src="ekranlar/mobil/06-ilan-ver.png" width="130"> | Yeni ilan | Ayşe | `listings/listing_form_page.dart`, `tag_editor.dart` | Tür, kategori, başlık, adet (ya da sınırsız), durum, etiket, fotoğraf | `POST /listings` |
| <img src="ekranlar/mobil/07-ilanlarim.png" width="130"> | İlanlarım | Ayşe | `listings/mine_page.dart` | Kendi ilanları ve **haftalık başvuru hakkı** | `GET /listings/mine`, `GET /quota` |
| <img src="ekranlar/mobil/08-talepler.png" width="130"> | Talepler | Ayşe | `requests/requests_page.dart`, `request_tile.dart` | Gelen ve gönderilen talepler; süren / geçmiş; tokalaşma çubuğu | `GET /requests` |
| <img src="ekranlar/mobil/09-talep-veren.png" width="130"> | Talep (veren) | Ayşe | `requests/request_page.dart`, `meeting_panel.dart`, `scan_page.dart` | "QR okut / PIN gir", buluşma noktası, mesajlar | `POST /handover`, `POST /requests/{id}/meeting` |
| <img src="ekranlar/mobil/10-talep-alan-teslim-kodu.png" width="130"> | Talep (alan) | Mehmet | `requests/request_page.dart` | "Teslim kodumu göster": QR ve PIN yalnız alana görünür | `GET /requests/{id}/handover` |
| <img src="ekranlar/mobil/11-bildirimler.png" width="130"> | Bildirimler | Ayşe | `inbox/inbox_page.dart` | Her adımın haberi; dokununca ilgili sayfa açılır | `GET /notifications` |
| <img src="ekranlar/mobil/12-profil.png" width="130"> | Profil | Ayşe | `profile/profile_page.dart` | Puan, verilen/alınan sayısı, hesap işlemleri | `GET /auth/me` |
| <img src="ekranlar/mobil/13-dogrulama.png" width="130"> | Hesap doğrulama | Mehmet | `auth/verify_page.dart` | E-posta, telefon (zorunlu), öğrenci e-postası, T.C. kimlik (rozet ve hak artışı) | `POST /verify/...` |

## Masaüstü (1366 x 860)

| | Ekran | Hesap | Fark |
|---|---|---|---|
| <img src="ekranlar/masaustu/01-kesfet.png" width="260"> | Keşfet | Ayşe | Geniş yan menü, ilanlar üç sütun, "İlan ver" ve Bildirimler menüde |
| <img src="ekranlar/masaustu/02-talep-iki-panel.png" width="260"> | Talepler | Ayşe | İki panel: solda liste, sağda seçili talep |
| <img src="ekranlar/masaustu/03-yonetim.png" width="260"> | Yönetim | Yönetici | Özet, ilan onayı, kimlik, şikâyetler, kullanıcılar, kategoriler, güvenli noktalar, denetim kaydı |

## Görüntüleri yeniden üretmek

```bash
python -m tools.seed_demo                       # boş veritabanına demo veri
uvicorn api.main:create_app --factory           # web uygulaması da bu adresten sunulur
pip install playwright && python -m playwright install chromium
python -m tools.ux_screens
```
