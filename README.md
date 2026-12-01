# Destekol

**İsrafı Önle, İhtiyacı Karşıla.** Bağış verenle ihtiyacı olanı aracısız buluşturan Destekol platformunun
veritabanı, REST API'si ve uygulaması (Windows, Android, web; iOS, macOS ve Linux klasörleri hazır).

| | |
| --- | --- |
| Veritabanı | SQLite, düz SQL: 21 tablo, 6 görünüm, 23 tetikleyici |
| API | Python, FastAPI: 65 uç, JWT oturum |
| Uygulama | Flutter, tek kod tabanı: telefon, tablet, masaüstü, web |
| Test | 132 test (veritabanı + API), 11 arayüz testi, 1 uçtan uca uygulama testi |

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
├── app/                 Flutter uygulaması (bütün platformlar)
├── deploy/              Kendi bilgisayarından Cloudflare Tunnel ile yayın
├── tests/
│   ├── db/              Yalnız veritabanı kuralları
│   └── api/             Uçtan uca API testleri
├── tools/               Demo veri, yönetici atama, şema çıktısı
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
| [app/README.md](app/README.md) | Uygulamayı çalıştırma, derleme, klasörler, tasarım |
| [docs/tablolar.pdf](docs/tablolar.pdf) | Bütün tablolar örnek değerlerle çizili |
| [db/README.md](db/README.md), [api/README.md](api/README.md) | Klasör kuralları |

## Kurulum

Python 3.11+ gerekir.

```bash
git clone https://github.com/SalihEfeTosunBayraktar/destekol.git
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
Kendi hesabını yönetici yapmak için: `python -m tools.make_admin eposta@ornek.com`

## Test

```bash
python -m pytest
```

Her API testinden sonra stok ve sayaç tutarlılığı da denetlenir (`v_stock_drift`, `v_counter_drift` boş olmalı).

## Neler var

- Tek hesapla hem bağış hem ihtiyaç ilanı; bireysel ve kurumsal hesap
- E-posta, SMS ve `.edu` doğrulaması; T.C. kimlik başvurusu (numara saklanmaz); parola sıfırlama; hesap silme
- Adetli ilan ve kısmi talep, yönetici ön onayı, tek kategori + çok değerli etiketler, konum ve etiketle arama, fotoğraf
- QR / PIN ile teslim, güvenli buluşma noktası önerisi, "gelmedi" bildirimi, mesajlaşma
- Bağış puanı, 9 rozet, karşılıklı puanlama, haftalık kota, şikâyet
- Yönetim: onay kuyruğu, kullanıcı, kategori, güvenli nokta, istatistik, değiştirilemez denetim kaydı

Burs Modülü ve Fidan Bağışı gelecek vizyonudur; `/meta` içinde "yakında" olarak döner.

## Emeği geçenler

Veritabanı tasarımının ilk sürümü: Emir Elbay,
[destekol-veritabani](https://github.com/EmirElbay/destekol-veritabani).
