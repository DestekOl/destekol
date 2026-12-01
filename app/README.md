# Destekol uygulaması

Tek Flutter kod tabanı: Windows, Android, web, iOS, macOS ve Linux. Veriyi bu deponun `api/` klasöründeki
REST API'den okur.

## Çalıştırma

Önce API'yi başlatın (kök klasörde, `python -m tools.seed_demo` demo hesap ekler):

```bash
uvicorn api.main:create_app --factory
```

Sonra bu klasörde:

```bash
flutter pub get
flutter run -d windows                    # masaüstü
flutter run -d chrome --web-port 8081     # web (bu port .env.example içinde izinli)
flutter run -d <telefon>                  # Android / iOS
```

Derlenmiş web sürümü (`build/web`) için ayrı sunucu gerekmez: API onu da sunar, `http://localhost:8000` yeterlidir.

| Nerede | API adresi |
| --- | --- |
| Masaüstü, `flutter run` ile web | `http://127.0.0.1:8000` (varsayılan) |
| Android öykünücüsü | `http://10.0.2.2:8000` (varsayılan) |
| Gerçek telefon | API'yi `--host 0.0.0.0` ile başlatın; `flutter run` ile (ya da `--dart-define=DEV_SETTINGS=true` ile derleyip) **Ayarlar > Sunucu adresi** bölümüne bilgisayarın ağ adresini yazın. Bu bölüm yayın sürümünde görünmez |
| Yayın | `--dart-define=API_URL=https://...` ile derleyin |

## Derleme

```powershell
./tool/build_all.ps1                                  # web + APK + Windows
./tool/build_all.ps1 -ApiUrl https://api.ornek.com
```

- Android derlemesi JDK 17-21 ister (Gradle 8.12, Java 24 ile çalışmaz). APK şimdilik deneme anahtarıyla imzalanır;
  mağazaya çıkmadan önce kendi imza anahtarınız gerekir.
- Visual Studio 2026 varsa Flutter 3.35 onu tanımaz; betik Windows sürümünü CMake ile derler.
- iOS ve macOS yalnız Mac'te, Linux yalnız Linux'ta derlenir. Klasörleri ve izinleri hazırdır, denenmedi.

## Klasörler

```
lib/
├── config/      Ayarlar ve bütün Türkçe metinler (strings.dart)
├── core/        HTTP istemcisi, oturum, yönlendirme, konum, biçimlendirme
├── models/      API cevaplarının Dart karşılığı
├── api/         Uç başına bir metot
├── theme/       Renkler, açık ve koyu tema
├── widgets/     Ortak parçalar (tokalaşma çizimi, harita, yükleyici)
└── features/    Ekranlar: keşfet, ilan, talep, profil, bildirim, yönetim
test/
├── app_test.dart        Sahte sunucuyla arayüz testleri (4 ekran boyu)
└── live_api_test.dart   Gerçek sunucuyla uçtan uca akış
```

## Tasarım

İmza öğesi logodaki tokalaşma: lacivert **veren**, turuncu **alan**, yeşil **teslim edildi** anlamına gelir ve bu
anlam bütün ekranlarda aynıdır. Talep ilerledikçe iki el çubukta birbirine yaklaşır, teslimde buluşur.

| Ekran | Yerleşim |
| --- | --- |
| Telefon (< 720) | Alt çubuk, tek sütun |
| Tablet (720-1119) | Dar yan menü |
| Masaüstü (>= 1120) | Geniş yan menü, taleplerde iki panel |

Kısayollar: `Ctrl+N` yeni ilan, `Ctrl+1..4` ana sayfalar. Windows ve Linux'ta kamera ile QR okuma yoktur, PIN girilir.

## Test

```bash
flutter test                                                              # arayüz testleri
flutter test test/live_api_test.dart --dart-define=LIVE_URL=http://127.0.0.1:8000   # yalnız demo verili deneme sunucusunda
```
