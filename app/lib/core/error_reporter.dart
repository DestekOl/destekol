import 'dart:async';

import 'package:flutter/foundation.dart';

import 'display_mode_stub.dart' if (dart.library.js_interop) 'display_mode_web.dart' as env;

/// Uygulamanın yakaladığı hataları sunucuya bildirir (POST /client-errors), böylece canlıdaki sorunlar (ör. yüklenmeyen
/// fotoğraf) sunucu günlüğünden teşhis edilebilir. En iyi çabayla çalışır: hiçbir koşulda uygulamayı bozmaz.
/// Aynı hata oturumda bir kez, en çok [maxPerSession] rapor ve raporlar [gap] arayla gönderilir.
class ErrorReporter {
  ErrorReporter._();

  static const maxPerSession = 30;
  static const _appVersion = String.fromEnvironment('APP_VERSION', defaultValue: 'unknown');
  static const _reportPath = '/client-errors';

  /// Testlerde kısaltılabilir.
  @visibleForTesting
  static Duration gap = const Duration(seconds: 1);

  static Future<void> Function(Map<String, Object?> body)? _send;
  static final _seen = <String>{};
  static final _queue = <Map<String, Object?>>[];
  static Timer? _timer;
  static var _count = 0;

  /// Göndericiyi ve Flutter hata kancalarını kurur. Önceki kancalar (varsayılan hata yazdırma) çalışmaya devam eder.
  static void install(Future<void> Function(Map<String, Object?> body) send) {
    _send = send;
    final previous = FlutterError.onError;
    FlutterError.onError = (details) {
      previous?.call(details);
      flutter(details.exception, details.stack, details.library);
    };
    final previousPlatform = PlatformDispatcher.instance.onError;
    PlatformDispatcher.instance.onError = (error, stack) {
      flutter(error, stack, 'platform');
      return previousPlatform?.call(error, stack) ?? false;
    };
  }

  static void flutter(Object error, StackTrace? stack, [String? library]) =>
      _report('flutter_error', '$error', stack: '${library == null ? '' : '[$library] '}${stack ?? ''}');

  /// Yüklenemeyen ağ resmi (ilan fotoğrafı, profil resmi). Adres başına oturumda bir kez.
  static void image(String url, Object error) => _report('image_load', '$error', url: url);

  /// Sunucuya hiç ulaşmayan istek. Rapor isteğinin kendisi sayılmaz (döngü olmasın).
  static void network(Uri url, Object error) {
    if (url.path.endsWith(_reportPath)) return;
    _report('network', '${error.runtimeType}', url: url.path);
  }

  static void _report(String kind, String message, {String url = '', String stack = ''}) {
    try {
      if (_send == null || _count >= maxPerSession) return;
      // Sorgu ve parça (kod, anahtar olabilir) gönderilmez.
      final clean = url.split(RegExp(r'[?#]')).first;
      if (!_seen.add('$kind|$clean|${message.length > 120 ? message.substring(0, 120) : message}')) return;
      _count++;
      _queue.add({
        'kind': kind,
        'message': _cut(message, 500),
        'url': _cut(clean, 500),
        'stack': _cut(stack, 2000),
        'app_version': _appVersion,
        'platform': '${kIsWeb ? 'web-' : ''}${defaultTargetPlatform.name}',
        'display_mode': env.displayMode(),
        'user_agent': _cut(env.userAgent(), 300),
      });
      _timer ??= Timer(Duration.zero, _drain);
    } on Object {
      // Raporlama hatası asla yayılmaz.
    }
  }

  static String _cut(String text, int max) => text.length <= max ? text : text.substring(0, max);

  static Future<void> _drain() async {
    _timer = null;
    if (_queue.isEmpty) return;
    final body = _queue.removeAt(0);
    try {
      await _send?.call(body);
    } on Object {
      // Sunucu kapalı veya sınır aşıldı: rapor kaybolur, uygulama etkilenmez.
    }
    if (_queue.isNotEmpty) _timer = Timer(gap, _drain);
  }

  @visibleForTesting
  static void reset() {
    _send = null;
    _seen.clear();
    _queue.clear();
    _timer?.cancel();
    _timer = null;
    _count = 0;
  }
}
