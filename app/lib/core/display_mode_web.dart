import 'dart:js_interop';

@JS('matchMedia')
external _MediaQuery _matchMedia(String query);

@JS('navigator.userAgent')
external String get _userAgent;

extension type _MediaQuery(JSObject _) implements JSObject {
  external bool get matches;
}

/// "standalone": uygulama Chrome'dan "Ana ekrana ekle/Yükle" ile kurulmuş ve kendi penceresinde çalışıyor; "browser": sekmede.
String displayMode() {
  try {
    return _matchMedia('(display-mode: standalone)').matches ? 'standalone' : 'browser';
  } on Object {
    return 'unknown';
  }
}

String userAgent() {
  try {
    return _userAgent;
  } on Object {
    return '';
  }
}
