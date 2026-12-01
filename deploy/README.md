# Kendi bilgisayarından yayın

```
Ziyaretçi -> Cloudflare (HTTPS, alan adı) -> cloudflared (bu bilgisayar) -> 127.0.0.1:8090 (API + web)
```

Modemde port açılmaz, ev IP adresi görünmez, HTTPS sertifikasını Cloudflare verir. Bilgisayar kapanırsa site de kapanır.

## Bir kez yapılacaklar

1. **Cloudflare hesabı** açın, `destekol.com.tr` alan adını ekleyin (Free plan).
2. Alan adının kayıtlı olduğu panelde isim sunucularını Cloudflare'in verdiği ikiliyle değiştirin.
   Bu adım yapılmadan alan adı hiçbir yere yönlenmez.
3. Cloudflare **Zero Trust > Networks > Tunnels > Create a tunnel** (Cloudflared). Verilen komuttaki uzun anahtarı kopyalayın.
   Aynı ekranda **Public hostname**: `destekol.com.tr`, servis `http://127.0.0.1:8090`.
4. Uygulamayı derleyin: `cd app; ./tool/build_all.ps1 -ApiUrl https://destekol.com.tr`
5. `./deploy/start.ps1` ilk çalıştırmada `deploy/production.env` dosyasını gizli anahtarlarıyla üretir. İçine SMTP bilgisini
   ve `TUNNEL_TOKEN` değerini yazın. Bu dosya depoya girmez, kimseyle paylaşmayın.

## Her gün

| Komut | Ne yapar |
| --- | --- |
| `./deploy/start.ps1` | API, web ve tüneli başlatır, düşeni yeniden açar, günde bir yedek alır. `Ctrl+C` durdurur |
| `./deploy/start.ps1 -Quick` | Alan adı olmadan geçici `trycloudflare.com` adresi. Her açılışta adres değişir |
| `./deploy/install-autostart.ps1` | Oturum açılınca kendiliğinden başlatır (`-Remove` kaldırır) |

Yönetici yapmak için (kayıt olduktan sonra):

```powershell
$env:DATABASE_PATH = "data/live/destekol.db"; python -m tools.make_admin eposta@ornek.com
```

Canlı veri `data/live/` altındadır (veritabanı, fotoğraflar, günlükler, son 14 yedek) ve geliştirme veritabanından ayrıdır.

## Bilmeniz gerekenler

- Yayın her zaman `production` kipindedir: `local` kipte doğrulama ve parola sıfırlama kodları cevapta döner, internete
  açılırsa herkes her hesaba girebilir. Betik `local` ile başlamayı reddeder.
- SMTP olmadan sunucu açılmaz, çünkü kayıt olan kimse e-postasını doğrulayamaz.
- Kayıt ve kod isteme uçlarına Cloudflare **Security > WAF > Rate limiting** kuralı ekleyin (bot kaydına karşı).
- Yedekler aynı disktedir. Disk bozulmasına karşı `data/live/backups` klasörünü ara sıra başka yere kopyalayın.
- T.C. özeti ve telefon gibi kişisel veri bu bilgisayarda durur: diski şifreleyin (BitLocker) ve KVKK metninde belirtin.
