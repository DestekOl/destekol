# Bilgi mimarisi

> Uygulamanın sayfaları nasıl gruplanıyor, nasıl adlandırılıyor ve birbirine nasıl bağlanıyor. Kaynak: `app/lib/core/router.dart`, `app/lib/features/shell/app_shell.dart`.

## 1. Gezinme yapısı

```mermaid
flowchart TD
    subgraph Telefon["Telefon: alt çubuk (5 sekme) + sağ üstte zil"]
        K[Keşfet /] --- T[Talepler /requests] --- N[İlan ver /new] --- M[İlanlarım /mine] --- P[Profil /profile]
    end
    K --> LD[İlan detayı /listing/:id]
    LD --> ED[Düzenle /edit/:id]
    T --> RD[Talep /requests/:id]
    RD --> SC[QR okut / PIN gir]
    P --> PU[Herkese açık profil /user/:id]
    P --> V[Hesap doğrulama /verify]
    P --> AD[Adreslerim /addresses]
    P --> ST[Ayarlar /settings]
    Z((Zil)) --> IN[Bildirimler /inbox]
    IN -.dokununca.-> RD
    IN -.dokununca.-> LD
    IN -.dokununca.-> PU
    IN -.dokununca.-> V
    P --> YN[Yönetim /admin, yalnız yönetici]
```

Masaüstünde (≥ 1120 piksel) aynı sayfalar geniş yan menüde: Keşfet, Talepler, İlanlarım, Bildirimler, "İlan ver" butonu; altta Ayarlar, Profil ve (yöneticiyse) Yönetim.

## 2. Erişim kuralları

| Sayfa grubu | Misafir | Üye | Yönetici |
|---|---|---|---|
| Keşfet, ilan detayı, herkese açık profil | Görür | Görür | Görür |
| Talepler, İlan ver, İlanlarım, Profil, Bildirimler, Doğrulama, Adresler | Girişe yönlendirilir, girişten sonra **aynı sayfaya döner** (`?from=`) | Görür | Görür |
| Yönetim | Ana sayfaya | Ana sayfaya | Görür |

Girişten sonra kalınan yere dönmek, misafirin "Talep et"e basıp giriş yaptıktan sonra işine devam edebilmesini sağlar.

## 3. Bildirim → sayfa bağlantısı

Sunucu her bildirime bir hedef yazar; uygulama dokunulunca o sayfayı açar (`app/lib/models/trust.dart`, `Notice.route`).

| Hedef türü | Açılan sayfa | Örnek bildirim |
|---|---|---|
| `request` | `/requests/:id` | Bağışınıza talep var, Talebiniz kabul edildi, Buluşma noktası belirlendi, Yeni mesaj, Teslim tamamlandı |
| `listing` | `/listing/:id` | İlanınız yayında, İlanınız onaylanmadı, İlan kapandı |
| `profile` | `/user/:id` | Yeni rozet |
| `verify` | `/verify` | Hoş geldiniz (doğrulayın), Kimliğiniz doğrulandı |

Sunucuya yeni bir hedef türü eklenip uygulamaya eklenmezse bildirim hiçbir yere açılmaz. Bunu `tests/ux/test_app_contract.py::test_every_notification_target_opens_a_screen` yakalar.

## 4. Adlandırma: sistemin dili değil, kullanıcının dili

| Veritabanı / API | Ekranda |
|---|---|
| `OFFER` | Fazlam var · Bağış |
| `NEED` | İhtiyacım var · İhtiyaç |
| `requests` | Talepler |
| `APPROVED` | Kabul edildi |
| `handovers` (token, pin) | Teslim kodu, QR okut, PIN gir |
| `safe_points` | Buluşma, güvenli nokta |
| `NO_SHOW` | Karşı taraf gelmedi |
| `quota_uses` | Başvuru hakkı |
| `review_status` | Yayında / onay bekliyor |
| `listings` (kendi) | İlanlarım |
