import 'dart:convert';

import 'package:destekol/core/api_client.dart';
import 'package:destekol/core/app_state.dart';
import 'package:destekol/config/strings.dart';
import 'package:destekol/main.dart';
import 'package:flutter/material.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:intl/date_symbol_data_local.dart';
import 'package:shared_preferences/shared_preferences.dart';

const _meta = {
  'categories': [
    {'id': 1, 'code': 'BOOK', 'name': 'Kitap & Kırtasiye', 'description': '', 'icon': 'book', 'perishable': false, 'uses_condition': true,
     'active': true, 'sort_order': 1},
  ],
  'conditions': {'GOOD': 'İyi'}, 'safe_point_types': {'PTT': 'PTT'}, 'report_reasons': {'OTHER': 'Diğer'},
  'badges': <String, Object>{}, 'upcoming': <String, Object>{}, 'provinces': ['Sivas'],
  'rules': {'code_length': 6, 'max_tags_per_listing': 12},
  'map': {'lat': 39.7, 'lon': 37.0, 'radius_km': 25},
};

const _listing = {
  'id': 7, 'kind': 'OFFER', 'category': 'BOOK', 'category_name': 'Kitap & Kırtasiye',
  'title': 'Çok uzun bir başlık taşmasın diye iki satıra bölünen kitap seti ilanı',
  'description': '', 'condition': null, 'total_quantity': 3, 'remaining_quantity': 2, 'unlimited': false,
  'tags': [{'key': 'renk', 'value': 'siyah'}], 'hygiene_confirmed': false, 'city': 'Sivas', 'district': 'Merkez',
  'latitude': 39.7, 'longitude': 37.0, 'approximate': true, 'distance_km': 2.4, 'photo_url': null,
  'review_status': 'APPROVED', 'review_note': null, 'status': 'ACTIVE', 'status_reason': null,
  'expires_at': '2027-01-01T00:00:00Z', 'created_at': '2026-12-01T00:00:00Z', 'is_mine': false,
  'owner': {'id': 2, 'account_type': 'ORGANIZATION', 'display_name': 'Örnek Yardım Derneği', 'identity_verified': true,
            'edu_verified': false, 'points': 10, 'avatar_url': null, 'is_admin': false},
};

Future<void> _open(WidgetTester tester, Size size, {bool offline = false}) async {
  tester.view.physicalSize = size;
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);
  SharedPreferences.setMockInitialValues({});
  FlutterSecureStorage.setMockInitialValues({});
  await initializeDateFormatting('tr');
  final client = MockClient((request) async {
    if (offline) throw http.ClientException('kapalı');
    final body = switch (request.url.path) {
      '/api/v1/meta' => _meta,
      '/api/v1/listings' => {'items': [_listing], 'total': 1},
      '/api/v1/listings/7' => _listing,
      _ => {'detail': 'Yok', 'code': 'x'},
    };
    return http.Response(jsonEncode(body), body['code'] == 'x' ? 404 : 200,
        headers: {'content-type': 'application/json; charset=utf-8'});
  });
  final state = await AppState.start(client: ApiClient('http://test', client: client));
  await tester.pumpWidget(DestekolApp(state: state));
  await tester.pumpAndSettle();
}

void main() {
  // Taşma (overflow) hatası bu testleri kendiliğinden düşürür.
  for (final (name, size) in const [
    ('dar telefon', Size(320, 640)),
    ('telefon', Size(390, 844)),
    ('tablet', Size(820, 1180)),
    ('masaüstü', Size(1440, 900)),
  ]) {
    testWidgets('keşfet $name ekranına sığar', (tester) async {
      await _open(tester, size);
      expect(find.text(S.heroTitle), findsOneWidget);
      expect(find.text(S.results(1)), findsOneWidget);
    });

    testWidgets('giriş ve kayıt $name ekranına sığar', (tester) async {
      await _open(tester, size);
      await tester.tap(find.byIcon(Icons.add_circle_outline_rounded).evaluate().isNotEmpty
          ? find.byIcon(Icons.add_circle_outline_rounded)
          : find.byIcon(Icons.add_rounded));
      await tester.pumpAndSettle();
      expect(find.text(S.loginTitle), findsOneWidget, reason: 'misafir girişe yönlendirilir');
      await tester.ensureVisible(find.text(S.noAccount));
      await tester.tap(find.text(S.noAccount));
      await tester.pumpAndSettle();
      expect(find.text(S.registerTitle), findsOneWidget);
    });
  }

  testWidgets('boş giriş formu sunucuya gitmeden uyarır', (tester) async {
    await _open(tester, const Size(390, 844));
    await tester.tap(find.byIcon(Icons.person_outline_rounded));
    await tester.pumpAndSettle();
    await tester.tap(find.widgetWithText(FilledButton, S.login));
    await tester.pumpAndSettle();
    expect(find.text(S.invalidEmail), findsOneWidget);
  });

  testWidgets('sunucu kapalıyken açıklama ve tekrar dene görünür', (tester) async {
    await _open(tester, const Size(390, 844), offline: true);
    expect(find.text(S.networkError), findsOneWidget);
    expect(find.text(S.retry), findsOneWidget);
  });

  testWidgets('misafir ilan ayrıntısında giriş düğmesi görür', (tester) async {
    await _open(tester, const Size(390, 844));
    await tester.ensureVisible(find.textContaining('Çok uzun bir başlık'));
    await tester.tap(find.textContaining('Çok uzun bir başlık'));
    await tester.pumpAndSettle();
    await tester.scrollUntilVisible(find.text(S.loginToRequest), 200, scrollable: find.byType(Scrollable).last);
    expect(find.text(S.loginToRequest), findsOneWidget);
  });
}
