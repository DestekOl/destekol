# Destekol

**İsrafı Önle, İhtiyacı Karşıla.** Bağış verenle ihtiyacı olanı aracısız buluşturan Destekol platformunun
veritabanı, REST API'si ve uygulaması (Windows, Android, web; iOS, macOS ve Linux klasörleri hazır).

| | |
| --- | --- |
| Veritabanı | SQLite, düz SQL: 21 tablo, 6 görünüm, 23 tetikleyici |
| API | Python, FastAPI: 68 uç, JWT oturum |
| Uygulama | Flutter, tek kod tabanı: telefon, tablet, masaüstü, web |
| Test | 220 test (veritabanı, API, bakım paneli, araçlar, kullanıcı deneyimi), 32 arayüz testi, 1 uçtan uca uygulama testi |

## Depo haritası

```
destekol/
├── db/                  Veritabanı (API'den bağımsız)
│   ├── migrations/      Numaralı SQL dosyaları
│   ├── queries/         Örnek sorgular
│   ├── schema.sql       Tüm şema, okumak için
│   └── migrate.py       Kurulum / güncelleme
├── api/                 Backend
│   ├── routers/         HTTP uçları
│   ├── services/        İş kuralları
│   ├── repositories/    SQL sorguları
│   ├── schemas/         Girdi / çıktı biçimleri
│   ├── core/            Güvenlik, bağlantı, QR, e-posta
│   └── config/          Ayarlar, metinler, katalog
├── maintenance/         Sunucuya özel bakım paneli (yalnız 127.0.0.1)
├── app/                 Flutter uygulaması (bütün platformlar)
├── web_dist/            Derlenmiş web uygulaması (API bunu sunar)
├── deploy/              Cloudflare Tunnel ile yayın; linux/: Ubuntu sunucu, otomatik güncelleme
├── tests/
│   ├── db/              Yalnız veritabanı kuralları
│   ├── api/             Uçtan uca API testleri
│   ├── maintenance/     Bakım paneli
│   ├── tools/           Güncelleyici, kontrast aracı
│   └── ux/              Kullanıcı yolculuğu ve uygulama sözleşmesi
├── tools/               Demo veri, yönetici atama, şema çıktısı, yedek, tanılama, güncelleyici, tablo/E/R çizimi
└── docs/                Belgeler
```

## Belgeler

| Belge | Kim için |
| --- | --- |
| [docs/DATABASE.md](docs/DATABASE.md) | ER diyagramı, tasarım kararları, durum makineleri, tetikleyiciler |
| [docs/API.md](docs/API.md) | Tüm uçlar, hata biçimi, teslim akışı, istemci farkları |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Katmanlar, güvenlik, bilinen sınırlar |
| [docs/EMIR_SEMASINDAN_GECIS.md](docs/EMIR_SEMASINDAN_GECIS.md) | İlk şemadan ad eşlemesi ve giderilen pürüzler |
| [deploy/README.md](deploy/README.md) | Alan adıyla yayına alma, yedek, otomatik başlatma |
| [deploy/linux/README.md](deploy/linux/README.md) | Ubuntu sunucu: otomatik güncelleme, bakım paneli |
| [app/README.md](app/README.md) | Uygulamayı çalıştırma, derleme, klasörler, tasarım |
| [docs/ux/README.md](docs/ux/README.md) | Kullanıcı deneyimi: personalar, akışlar, erişilebilirlik, ekranlar, testler |
| [docs/tablolar.pdf](docs/tablolar.pdf) | Chen gösterimiyle E/R diyagramı ve bütün tablolar örnek değerlerle (`python -m tools.draw_tables`) |
| [db/README.md](db/README.md), [api/README.md](api/README.md) | Klasör kuralları |

## Kurulum

Python 3.11+ gerekir.

```bash
git clone https://github.com/DestekOl/destekol.git
cd destekol
python -m venv .venv
.venv\Scripts\activate          # macOS / Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
copy .env.example .env          # macOS / Linux: cp .env.example .env
python -m tools.seed_demo       # isteğe bağlı: demo hesaplar ve ilanlar
uvicorn api.main:create_app --factory --reload
```

Veritabanı ilk açılışta kendiliğinden kurulur. Swagger: **http://127.0.0.1:8000/docs**

Demo hesapları (`Demo12345`): `admin@`, `ayse@`, `mehmet@`, `dernek@demo.destekol.com.tr`.
Kendi hesabını yönetici yapmak için: `python -m tools.make_admin eposta@ornek.com` (sunucuda normal yol: bakım paneli, `deploy/linux/README.md`)

## Test

```bash
python -m pytest
```

Her API testinden sonra stok ve sayaç tutarlılığı da denetlenir (`v_stock_drift`, `v_counter_drift` boş olmalı).

## Neler var

- Tek hesapla hem bağış hem ihtiyaç ilanı; bireysel ve kurumsal hesap, profil resmi
- E-posta, SMS ve `.edu` doğrulaması; T.C. kimlik başvurusu (numara saklanmaz); parola sıfırlama; hesap silme
- Adetli ilan ve kısmi talep, sınırsız bağış ilanı, durumu yalnız gereken kategoride sorma, yönetici ön onayı, tek kategori + çok değerli etiketler, konum ve etiketle arama, fotoğraf
- QR / PIN ile teslim, güvenli buluşma noktası önerisi, "gelmedi" bildirimi, mesajlaşma
- Bağış puanı, 9 rozet, karşılıklı puanlama, haftalık kota, şikâyet
- Yönetim: onay kuyruğu, kullanıcı, kategori, güvenli nokta, istatistik, değiştirilemez denetim kaydı
- Sunucu: otomatik güncelleme (yedek, test, geri dönüş), yalnız sunucudan açılan bakım paneli, sunucu ve uygulama hata raporları

## Emeği geçenler

Veritabanı tasarımının ilk sürümü: Emir Elbay,
[destekol-veritabani](https://github.com/EmirElbay/destekol-veritabani).
