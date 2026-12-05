# Ubuntu sunucuda otomatik güncelleme

```
GitHub (DestekOl/destekol, main) --git fetch--> /var/www/destekol --systemd timer--> tools/updater.py apply
Ziyaretçi -> Cloudflare tüneli -> 127.0.0.1:<API_PORT> (uvicorn: API + web)
```

Sunucu, belirlenen saatte `main` dalında yeni commit var mı diye bakar; varsa güvenli hattı çalıştırır, yoksa hiçbir şey
yapmaz. Hat: **kilit → veritabanı yedeği → `git merge --ff-only` → (gerekirse) pip → testler → web → API'yi yeniden
başlat → sağlık denetimi**. Bir adım bozulursa eski sürüme dönülür (aşağıda "Geri dönüş").

## İlk kurulum (sunucuda bir kez)

Komutlar, `/var/www/destekol` klasörünün sahibi olan kullanıcıyla (aşağıda `sahip`) çalıştırılır; `sudo` gereken yer
belirtilmiştir.

### 1. GitHub'a salt okunur erişim (deploy key)

Depo gizli olduğu için sunucunun kendi anahtarı olmalı. Anahtar yalnız bu depoyu okuyabilir, yazamaz. **Anahtarı
depoya, update.env'e veya sohbete koymayın.**

```bash
ssh-keygen -t ed25519 -N "" -C "destekol-sunucu" -f ~/.ssh/destekol_deploy
cat ~/.ssh/destekol_deploy.pub          # bu satırı kopyalayın (yalnız .pub dosyası)
```

GitHub'da: **DestekOl/destekol → Settings → Deploy keys → Add deploy key**, başlık `sunucu`, anahtarı yapıştırın,
**Allow write access işaretlemeyin**. (Organizasyon sahibi yapabilir.)

Sunucuya bu anahtarı GitHub için kullanmasını söyleyin (`~/.ssh/config` dosyasına ekleyin):

```
Host github.com
    IdentityFile ~/.ssh/destekol_deploy
    IdentitiesOnly yes
```

Deponun adresini SSH'ye çevirip deneyin:

```bash
cd /var/www/destekol
git remote set-url origin git@github.com:DestekOl/destekol.git
ssh -T git@github.com                   # "successfully authenticated" görülmeli (ilk seferde "yes")
git fetch origin && git status          # "Your branch is up to date" veya "behind" görülmeli
```

`git status` değiştirilmiş dosya gösteriyorsa güncelleyici çalışmaz (sunucudaki elle değişiklikleri silmemek için).
Önce onları commit'leyin veya `git stash` ile kenara alın.

### 2. Python bağımlılıkları

Testler güncellemeden önce sunucuda çalıştığı için geliştirme paketleri de gerekir:

```bash
.venv/bin/pip install -r requirements-dev.txt
```

### 3. Ayar dosyası

```bash
cp deploy/update.env.example deploy/update.env
nano deploy/update.env
```

Mutlaka kontrol edin:

| Ayar | Ne olmalı |
| --- | --- |
| `SERVICE_NAME` | API'yi çalıştıran systemd servisinin adı. Bulmak için: `systemctl list-units --type=service \| grep -i -E "destekol\|uvicorn"` |
| `API_PORT`, `HEALTH_URL` | uvicorn'un dinlediği port (Cloudflare tünelinin baktığı adres). `ss -ltnp \| grep python` |
| `DATABASE_PATH`, `UPLOAD_DIR` | API'nin kullandığı dosyalarla **aynı** (servisin ortamına bakın: `systemctl cat <servis>`) |
| `SCHEDULE` | Güncelleme saati, varsayılan her gece 04:00 |

API henüz bir systemd servisi değilse (elle veya `screen` içinde açılıyorsa) `INSTALL_API_UNIT=1` yapın; kurulum
`destekol-api.service` şablonunu `SERVICE_NAME` adıyla kurar (127.0.0.1, `.venv` içindeki uvicorn, `deploy/production.env`,
düşerse yeniden açılır). Eski elle açılmış uvicorn'u kapatıp `sudo systemctl enable --now <SERVICE_NAME>` çalıştırın.

### 4. Kurulum betiği

```bash
sudo bash deploy/linux/install.sh
```

Betik tekrar tekrar çalıştırılabilir. Yaptıkları:

- `destekol-update.service` ve `destekol-update.timer` dosyalarını `/etc/systemd/system` altına yazar; zamanlayıcının
  `OnCalendar` değerini `update.env` içindeki `SCHEDULE`'dan doldurur (depodaki `.timer` dosyası yalnız şablondur).
- Güncelleyici root değilse `/etc/sudoers.d/destekol-update` dosyasına **yalnız**
  `systemctl restart <SERVICE_NAME>` komutu için şifresiz izin yazar (başka hiçbir komut için değil).
- Zamanlayıcıyı etkinleştirir ve bir sonraki çalışma zamanını gösterir.

`SERVICE_RESTART_CMD` değerini değiştirirseniz sudo izni de ona göre gerekir; varsayılanı kullanmanız önerilir.

## Elle kullanım

```bash
cd /var/www/destekol
.venv/bin/python -m tools.updater check     # "güncelleme denetle": yeni commit var mı, neler değişti
.venv/bin/python -m tools.updater apply     # "şimdi güncelle": aynı güvenli hat, hemen
.venv/bin/python -m tools.updater status    # mevcut sürüm, takvim, şu an çalışıyor mu, son sonuç
.venv/bin/python -m tools.updater history   # son 10 çalışma (-n 30 ile daha fazlası)
```

`check` çıkış kodu: 0 güncel, 10 yeni sürüm var, 1 hata (ör. GitHub'a erişilemiyor).
`apply` çıkış kodu: 0 güncellendi veya zaten güncel, 1 başarısız ve geri dönüldü, 2 başka güncelleme sürüyor,
3 geri dönüş de başarısız (elle bakın).

Zamanlayıcıyı beklemeden systemd üzerinden çalıştırmak için: `sudo systemctl start destekol-update.service`.

## Takvimi değiştirmek

`deploy/update.env` içinde `SCHEDULE` satırını değiştirip `sudo bash deploy/linux/install.sh` çalıştırın. Biçim
systemd `OnCalendar`: `*-*-* 04:00:00` (her gece), `Mon *-*-* 03:30:00` (pazartesi), `*-*-* 00/6:00:00` (6 saatte bir).
Denemek için: `systemd-analyze calendar "Mon *-*-* 03:30:00"`. Sunucu o saatte kapalıysa açılınca çalışır.
Otomatiği kapatmak: `sudo systemctl disable --now destekol-update.timer` (elle `apply` yine çalışır).

## Bakım paneli (yönetici verme, güncelleme, yedek, durum)

Sunucuda kod yazmadan iş görmek için küçük bir panel vardır. Genel API'den **ayrı** bir uygulamadır (`maintenance/`):
yalnız `127.0.0.1:8091` dinler, Cloudflare tüneline ve internete hiç açılmaz. Loopback olmayan istemciyi ve
`X-Forwarded-For`, `Forwarded`, `CF-Connecting-IP`, `CF-Ray` gibi başlıklı her isteği reddeder; adres loopback değilse
hiç açılmaz. Genel API'de panelin tek bir yolu yoktur.

`install.sh` paneli `destekol-maintenance.service` olarak kurar (`update.env` içinde `INSTALL_MAINTENANCE=1`,
varsayılan; kapatmak için `0`). Port/oturum süresi: `MAINTENANCE_PORT`, `MAINTENANCE_IDLE_MINUTES`.

**Parolayı ayarlamak** (varsayılan parola yoktur; ayarlanana kadar panel yalnız yönerge gösterir):

```bash
cd /var/www/destekol
.venv/bin/python -m maintenance set-password     # en az 10 karakter, iki kez sorulur
```

Parolanın scrypt özeti `data/live/updates/maintenance.pass` dosyasında (izin 0600) durur. Unutulursa aynı komutla yenilenir.

**Açmak** (kendi bilgisayarınızdan, tünel açık kaldığı sürece):

```bash
ssh -L 8091:127.0.0.1:8091 destekol@<sunucu>
# sonra tarayıcıda: http://127.0.0.1:8091
```

Sayfalar:

| Sayfa | Ne yapar |
| --- | --- |
| Kullanıcılar ve roller | E-posta/ad ile arar; onay sayfasından yönetici verir/alır. Son aktif yönetici düşürülemez. Her değişiklik denetim kaydına (`audit_logs`, `user.role_granted` / `user.role_revoked`, işlem yapan `maintenance-panel`) yazılır. `tools/make_admin.py` yalnız kurtarma yolu olarak durur |
| Güncelleme | `tools.updater` işlevleri: "Güncellemeyi denetle" yeni commit'leri listeler, "Şimdi güncelle" arka planda `apply` çalıştırır (sayfa kendini yeniler, günlüğün sonunu gösterir), zamanlama ve geçmiş görünür. Zamanlayıcıyla aynı kilit kullanıldığı için iki güncelleme aynı anda çalışmaz |
| Yedekler | Yedekleri listeler, "Şimdi yedek al" `tools/backup.py` ile alır. **Geri yükleme:** yedeğin adı elle yazılınca, önce güncel durumun yeni bir yedeği alınır, sonra veritabanı yedekten yüklenir ve API (`SERVICE_RESTART_CMD`) yeniden başlatılıp sağlık denetlenir. Fotoğraf dosyalarına dokunulmaz (yedekten sonra eklenenler kalsın). Yarıda kalırsa ekranda güvenlik yedeğinin adı görünür; onu aynı yolla geri yükleyin |
| Durum ve raporlar | `tools.diagnose` raporu (sürüm, göçler, fotoğraflar, disk) ve `server.log`, `error.log`, `client-errors.log` sonları |

Not: Panel kendi kodunu güncellemeden sonra otomatik yenilemez (güncelleyici yalnız API'yi yeniden başlatır). Yeni
panel kodu için: `sudo systemctl restart destekol-maintenance`.

## Kayıtlar

| Nerede | Ne var |
| --- | --- |
| `data/live/updates/history.jsonl` | Her çalışma tek JSON satırı: zaman, tetikleyen (timer/manual), eski → yeni commit, commit başlıkları, adımlar, yedek yolu, uyarılar, hata |
| `data/live/updates/update.log` | Okunur düz günlük |
| `journalctl -u destekol-update.service` | systemd'nin tuttuğu çıktı |
| `systemctl list-timers destekol-update.timer` | Bir sonraki ve son çalışma zamanı |
| `data/live/backups/<tarih>/` | Her güncellemeden önce alınan DB + fotoğraf yedeği (son 14 tutulur) |

## Geri dönüş

Bir adım bozulursa (pip, testler, web derlemesi, yeniden başlatma veya sağlık denetimi):

1. `git reset --hard <eski commit>`; bağımlılıklar değiştiyse eski `requirements` yeniden kurulur; web derlendiyse eski
   web klasörü geri konur.
2. **Veritabanı yalnız şu durumda yedekten geri yüklenir:** gelen sürümde `db/migrations/` altında değişiklik vardı **ve**
   API yeni kodla yeniden başlatılmıştı (göçler API açılırken uygulanır, yani şema gerçekten değişmiş olabilir). Göç
   yoksa veya hata yeniden başlatmadan önce olduysa veritabanına dokunulmaz; böylece yedekten sonra yazılan kullanıcı
   verisi boşuna kaybolmaz. Geri yüklemede yedek ile hata arasındaki birkaç dakikalık yazma kaybolur.
3. API yalnız yeni kodla yeniden başlatılmışsa tekrar başlatılır ve sağlık denetimi yapılır.

Sonuç `history` içinde `rolled-back` (eski sürüm çalışıyor) veya `rollback-failed` (elle bakın: `status`,
`journalctl -u <SERVICE_NAME>`) olarak görünür. Bozuk commit `main`'de kaldığı sürece her zamanlanmış çalışma onu yeniden
dener ve geri döner; düzeltmeyi itince kendiliğinden geçer.

## Web arayüzü (Flutter sunucuda yok)

API, derlenmiş web arayüzünü `WEB_DIR` (varsayılan `app/build/web`) klasöründen sunar. Bu klasör depoda yoktur
(derleme çıktısı). Sunucuya Flutter kurmak gerekmez:

- `WEB_BUILD=auto` (varsayılan): gelen sürümde `app/` değiştiyse ve sunucuda `flutter` varsa derlenir; yoksa **eski web
  dosyaları yerinde kalır**, API yine güncellenir ve kayıtta uyarı görünür. `always` Flutter'ı şart koşar, `never`
  hiç denemez.
- Arayüz değiştiğinde yayın adımı (kendi bilgisayarınızda, depo kökünde):

  ```powershell
  cd app; flutter build web --release; cd ..
  tar -czf web.tgz -C app/build web
  scp web.tgz sahip@sunucu:/tmp/
  ssh sahip@sunucu "cd /var/www/destekol/app && mkdir -p build && rm -rf build/web.new && mkdir build/web.new && tar -xzf /tmp/web.tgz -C build/web.new --strip-components=1 && rm -rf build/web.old && (mv build/web build/web.old || true) && mv build/web.new build/web"
  ```

  Önce API'yi (git push + güncelleme), sonra web'i yayınlayın; yeni arayüz eski API'ye istek atmasın.
  İleride bu adım GitHub Actions ile otomatikleştirilebilir (derlenmiş web'i sürüm eki olarak yükleyip güncelleyicinin
  indirmesi); şimdilik elle kopyalamak en az hareketli parça.
