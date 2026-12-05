import 'package:destekol/config/strings.dart';
import 'package:destekol/features/listings/listing_page.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

/// Adet seçicinin yazılarak değiştirilebilmesini, sınırlara çekilmesini ve eksi/artı ile uyumunu doğrular.
void main() {
  int value = 3;

  Future<void> pump(WidgetTester tester) => tester.pumpWidget(MaterialApp(
        home: Scaffold(
          body: StatefulBuilder(
            builder: (context, setState) =>
                QuantityField(value: value, max: 10, onChanged: (v) => setState(() => value = v)),
          ),
        ),
      ));

  setUp(() => value = 3);

  test('sınırsız ilanda adet yerine "Sınırsız" yazılır, sınırlıda oran görünür', () {
    expect(S.stock(100, 100, unlimited: true), 'Sınırsız');
    expect(S.stock(21, 21), '21 / 21 adet');
  });

  testWidgets('yazılan geçerli sayı uygulanır, eksi/artı onun üstünden sayar', (tester) async {
    await pump(tester);
    await tester.enterText(find.byType(TextField), '7');
    await tester.pump();
    expect(value, 7);
    await tester.tap(find.byIcon(Icons.add_rounded));
    await tester.pump();
    expect(value, 8);
    expect(find.widgetWithText(TextField, '8'), findsOneWidget);
    await tester.tap(find.byIcon(Icons.remove_rounded));
    await tester.pump();
    expect(value, 7);
  });

  testWidgets('üst sınırı aşan girdi gönderilince sınıra çekilir', (tester) async {
    await pump(tester);
    await tester.enterText(find.byType(TextField), '99');
    await tester.testTextInput.receiveAction(TextInputAction.done);
    await tester.pump();
    expect(value, 10);
    expect(find.widgetWithText(TextField, '10'), findsOneWidget);
  });

  testWidgets('boş ya da sıfır girdi odak kaybında son geçerli değere döner', (tester) async {
    await pump(tester);
    await tester.enterText(find.byType(TextField), '');
    await tester.testTextInput.receiveAction(TextInputAction.done);
    await tester.pump();
    expect(value, 3);
    expect(find.widgetWithText(TextField, '3'), findsOneWidget);

    await tester.enterText(find.byType(TextField), '0');
    await tester.testTextInput.receiveAction(TextInputAction.done);
    await tester.pump();
    expect(value, 1);
  });

  testWidgets('harf girilemez', (tester) async {
    await pump(tester);
    await tester.enterText(find.byType(TextField), 'ab5');
    expect(value, 5);
  });
}
