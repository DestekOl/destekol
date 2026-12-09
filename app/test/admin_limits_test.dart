import 'dart:convert';

import 'package:destekol/config/strings.dart';
import 'package:destekol/core/api_client.dart';
import 'package:destekol/core/app_state.dart';
import 'package:destekol/features/admin/limits_tab.dart';
import 'package:destekol/models/listing.dart';
import 'package:destekol/theme/app_theme.dart';
import 'package:destekol/widgets/common.dart';
import 'package:flutter/material.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:intl/date_symbol_data_local.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';

const _meta = {
  'categories': <Object>[], 'conditions': <String, Object>{}, 'safe_point_types': <String, Object>{},
  'report_reasons': <String, Object>{}, 'badges': <String, Object>{}, 'upcoming': <String, Object>{},
  'provinces': <String>[], 'rules': {'code_length': 6, 'max_tags_per_listing': 12},
  'map': {'lat': 39.7, 'lon': 37.0, 'radius_km': 25},
};

Map<String, Object?> _limits({int? donation, int request = 3, int bonus = 3}) => {
      'limits': [
        for (final type in ['INDIVIDUAL', 'ORGANIZATION']) ...[
          {'account_type': type, 'action': 'DONATION', 'weekly_limit': donation},
          {'account_type': type, 'action': 'REQUEST', 'weekly_limit': request},
        ],
      ],
      'identity_bonus': bonus,
    };

Future<List<Map<String, Object?>>> _open(WidgetTester tester) async {
  tester.view.physicalSize = const Size(900, 1400);
  tester.view.devicePixelRatio = 1;
  addTearDown(tester.view.reset);
  SharedPreferences.setMockInitialValues({});
  FlutterSecureStorage.setMockInitialValues({});
  await initializeDateFormatting('tr');
  final saved = <Map<String, Object?>>[];
  final client = MockClient((request) async {
    Object body = _meta;
    if (request.url.path == '/api/v1/admin/quota-limits') {
      if (request.method == 'PUT') saved.add(jsonDecode(request.body) as Map<String, Object?>);
      body = _limits();
    }
    return http.Response(jsonEncode(body), 200, headers: {'content-type': 'application/json; charset=utf-8'});
  });
  final state = await AppState.start(client: ApiClient('http://test', client: client));
  await tester.pumpWidget(ChangeNotifierProvider.value(
    value: state,
    child: MaterialApp(theme: AppTheme.build(Brightness.light), home: const Scaffold(body: LimitsTab())),
  ));
  await tester.pumpAndSettle();
  return saved;
}

void main() {
  testWidgets('limit ekranı 2x2 matrisi, sınırsız anahtarlarını ve bonusu gösterir', (tester) async {
    await _open(tester);
    expect(find.text(S.accountPersonal), findsOneWidget);
    expect(find.text(S.accountCorporate), findsOneWidget);
    expect(find.byType(Switch), findsNWidgets(4));
    expect(find.widgetWithText(TextFormField, S.limitRequest), findsNWidgets(2));
    // Bağış tohumu sınırsızdır: sayı alanı kapalı, anahtar açık.
    final donation = tester.widget<TextFormField>(find.byKey(const ValueKey('limit-INDIVIDUAL-DONATION')));
    expect(donation.enabled, isFalse);
    expect(tester.widget<Switch>(find.byKey(const ValueKey('unlimited-INDIVIDUAL-DONATION'))).value, isTrue);
    expect(tester.widget<Switch>(find.byKey(const ValueKey('unlimited-INDIVIDUAL-REQUEST'))).value, isFalse);
  });

  testWidgets('kaydet sınırsızı null, sayıyı sayı olarak yollar ve geçersiz sayıyı reddeder', (tester) async {
    final saved = await _open(tester);
    await tester.enterText(find.byKey(const ValueKey('limit-INDIVIDUAL-REQUEST')), '1001');
    await tester.ensureVisible(find.text(S.save));
    await tester.tap(find.text(S.save));
    await tester.pumpAndSettle();
    expect(saved, isEmpty, reason: 'üst sınırı aşan sayı sunucuya gitmez');
    expect(find.text(S.invalidNumber), findsOneWidget);

    await tester.enterText(find.byKey(const ValueKey('limit-INDIVIDUAL-REQUEST')), '5');
    // Bağışı sayıya çevir (sınırsız kapat), isteme kurumsalı sınırsız yap.
    await tester.tap(find.byKey(const ValueKey('unlimited-INDIVIDUAL-DONATION')));
    await tester.tap(find.byKey(const ValueKey('unlimited-ORGANIZATION-REQUEST')));
    await tester.pump();
    await tester.ensureVisible(find.text(S.save));
    await tester.tap(find.text(S.save));
    await tester.pumpAndSettle();
    expect(saved, hasLength(1));
    final cells = {
      for (final c in saved.single['limits']! as List)
        '${(c as Map)['account_type']}-${c['action']}': c['weekly_limit'],
    };
    expect(cells['INDIVIDUAL-REQUEST'], 5);
    expect(cells['INDIVIDUAL-DONATION'], 0);
    expect(cells['ORGANIZATION-REQUEST'], isNull);
    expect(cells['ORGANIZATION-DONATION'], isNull);
    expect(saved.single['identity_bonus'], 3);
  });

  test('Quota sınırsızda sayaç taşımaz', () {
    final q = Quota({'unlimited': true, 'remaining': null, 'limit': null, 'window_days': 7, 'used': 4});
    expect(q.unlimited, isTrue);
    expect(q.remaining, isNull);
    expect(q.limit, isNull);
  });

  testWidgets('yönetici rozeti yazılı ve yalnız simge biçiminde çizilir', (tester) async {
    await tester.pumpWidget(MaterialApp(
      theme: AppTheme.build(Brightness.light),
      home: const Scaffold(body: Column(children: [AdminBadge(), AdminBadge(compact: true)])),
    ));
    expect(find.text(S.adminBadge), findsOneWidget);
    expect(find.byIcon(Icons.admin_panel_settings_rounded), findsNWidgets(2));
  });
}
