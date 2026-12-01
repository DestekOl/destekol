import 'dart:async';
import 'dart:io';

import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';

/// Testler gerçek yazı tipiyle çizilir; varsayılan test yazı tipi harfleri kare yaptığı için sahte taşma üretir.
Future<void> testExecutable(FutureOr<void> Function() testMain) async {
  TestWidgetsFlutterBinding.ensureInitialized();
  final loader = FontLoader('Roboto');
  for (final weight in ['regular', 'medium', 'bold', 'black']) {
    final bytes = File('assets/fonts/roboto-$weight.ttf').readAsBytesSync();
    loader.addFont(Future.value(ByteData.sublistView(bytes)));
  }
  await loader.load();
  // Canlı sunucu testi gerçek ağa çıkabilsin.
  HttpOverrides.global = null;
  await testMain();
}
