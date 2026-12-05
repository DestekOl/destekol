import 'package:flutter/foundation.dart';

/// Uygulamanın ayarlanabilir bütün değerleri. Başka hiçbir dosyada adres, süre veya sınır yazılmaz.
abstract final class AppConfig {
  /// Derlerken verilebilir: `flutter build apk --dart-define=API_URL=https://api.destekol.com.tr`
  static const _definedUrl = String.fromEnvironment('API_URL');

  /// Sunucu adresini değiştirme yalnız geliştirme içindir, kullanıcıya dağıtılan sürümde görünmez.
  /// Telefona kurulan deneme sürümünde açmak için: `--dart-define=DEV_SETTINGS=true`
  static const canEditServer = kDebugMode || bool.fromEnvironment('DEV_SETTINGS');

  static const apiPrefix = '/api/v1';
  static const requestTimeout = Duration(seconds: 15);

  /// Okunmamış bildirim sayısının ve açık sohbetin yenilenme aralığı.
  static const inboxInterval = Duration(seconds: 30);
  static const chatInterval = Duration(seconds: 5);
  static const searchDelay = Duration(milliseconds: 350);

  /// Gezinme simgelerinin ara sıra oynayan küçük hareketleri (bkz. widgets/nav_icons.dart).
  /// Pusula ibresi: süre ve ibrenin attığı tam tur sayısı (tam sayı olmalı ki ibre yerine dönsün).
  static const navCompassDuration = Duration(milliseconds: 1200);
  static const navCompassTurns = 1;

  /// Kutu kapağı: zıplama süresi, kapağın çıkış yüksekliği (simge boyunun oranı) ve eğilme açısı (radyan).
  static const navBoxDuration = Duration(milliseconds: 750);
  static const navBoxHop = 0.16;
  static const navBoxTilt = 0.16;

  /// Bildirim çanı: sallanma süresi, en geniş açı (radyan), tam salınım sayısı ve okunmamış varken tekrar aralığı.
  static const navBellDuration = Duration(milliseconds: 800);
  static const navBellAngle = 0.4;
  static const navBellSwings = 3;
  static const navBellInterval = Duration(seconds: 25);

  static const pageSize = 30;
  static const photoMaxWidth = 1600.0;
  static const photoQuality = 82;

  /// Ekran genişliği eşikleri: telefon < [railFrom] <= tablet < [sidebarFrom] <= masaüstü.
  static const railFrom = 720.0;
  static const sidebarFrom = 1120.0;
  static const contentWidth = 1180.0;
  static const formWidth = 720.0;

  static const mapTiles = 'https://tile.openstreetmap.org/{z}/{x}/{y}.png';
  static const mapUserAgent = 'tr.com.destekol.app';
  static const radiusChoices = [5.0, 10.0, 25.0, 50.0, 100.0];
  static const minBirthYear = 1920;

  /// Android öykünücüsünde "localhost" öykünücünün kendisidir; bilgisayara 10.0.2.2 ile ulaşılır.
  static String get defaultUrl {
    if (_definedUrl.isNotEmpty) return _definedUrl;
    // Yayındaki web uygulamasını API'nin kendisi sunar, adres sayfanın adresidir.
    if (kIsWeb && kReleaseMode) return Uri.base.origin;
    final emulator = !kIsWeb && defaultTargetPlatform == TargetPlatform.android;
    return emulator ? 'http://10.0.2.2:8000' : 'http://127.0.0.1:8000';
  }

  /// Kamera ile QR okuma eklentisinin desteklediği platformlar; diğerlerinde PIN girilir.
  static bool get canScan =>
      kIsWeb ||
      defaultTargetPlatform == TargetPlatform.android ||
      defaultTargetPlatform == TargetPlatform.iOS ||
      defaultTargetPlatform == TargetPlatform.macOS;
}
