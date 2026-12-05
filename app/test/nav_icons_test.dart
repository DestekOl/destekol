import 'package:destekol/config/app_config.dart';
import 'package:destekol/widgets/nav_icons.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

/// Simgeyi tek başına bir sayfaya koyar; [reduceMotion] sistemdeki "hareketi azalt" ayarını taklit eder.
Widget _host(Widget icon, {bool reduceMotion = false}) => MaterialApp(
      home: Scaffold(
        body: Center(
          child: MediaQuery(data: MediaQueryData(disableAnimations: reduceMotion), child: icon),
        ),
      ),
    );

/// Bir simge ağacı boşaltılır: bekleyen zamanlayıcı kalmadığını da sınar.
Future<void> _unmount(WidgetTester tester) => tester.pumpWidget(const SizedBox());

void main() {
  group('Duruşta boyut', () {
    testWidgets('pusula ve kutu Material simgesiyle aynı boyda', (tester) async {
      await tester.pumpWidget(_host(const Row(mainAxisSize: MainAxisSize.min, children: [
        CompassIcon(filled: false),
        BoxIcon(filled: true),
        Icon(Icons.explore_outlined),
      ])));
      expect(tester.getSize(find.byType(CompassIcon)), tester.getSize(find.byType(Icon)));
      expect(tester.getSize(find.byType(BoxIcon)), tester.getSize(find.byType(Icon)));
      expect(tester.hasRunningAnimations, isFalse);
    });

    testWidgets('çan Material simgesiyle aynı boyda ve durağan', (tester) async {
      await tester.pumpWidget(_host(const BellIcon(icon: Icons.notifications_outlined, unread: 0)));
      expect(tester.getSize(find.byType(BellIcon)), const Size(24, 24));
      expect(tester.hasRunningAnimations, isFalse);
    });
  });

  group('Pusula', () {
    testWidgets('dokununca (pulse) döner ve yerine oturur', (tester) async {
      await tester.pumpWidget(_host(const CompassIcon(filled: false)));
      expect(tester.hasRunningAnimations, isFalse);
      await tester.pumpWidget(_host(const CompassIcon(filled: false, pulse: 1)));
      await tester.pump(const Duration(milliseconds: 100));
      expect(tester.hasRunningAnimations, isTrue);
      await tester.pumpAndSettle();
      expect(tester.hasRunningAnimations, isFalse);
    });

    testWidgets('sayfa açılınca (active) ve ilk açılışta zaten açıksa oynar', (tester) async {
      await tester.pumpWidget(_host(const CompassIcon(filled: true, active: true)));
      await tester.pump(const Duration(milliseconds: 100));
      expect(tester.hasRunningAnimations, isTrue);
      await tester.pumpAndSettle();

      await tester.pumpWidget(_host(const CompassIcon(filled: false)));
      await tester.pumpWidget(_host(const CompassIcon(filled: true, active: true)));
      await tester.pump(const Duration(milliseconds: 100));
      expect(tester.hasRunningAnimations, isTrue);
      await tester.pumpAndSettle();
    });

    testWidgets('hareketi azalt açıkken oynamaz', (tester) async {
      await tester.pumpWidget(_host(const CompassIcon(filled: true, active: true), reduceMotion: true));
      await tester.pumpWidget(_host(const CompassIcon(filled: true, active: true, pulse: 1), reduceMotion: true));
      await tester.pump(const Duration(milliseconds: 100));
      expect(tester.hasRunningAnimations, isFalse);
    });
  });

  group('Kutu', () {
    testWidgets('dokununca kapak zıplar ve yerine iner', (tester) async {
      await tester.pumpWidget(_host(const BoxIcon(filled: false)));
      await tester.pumpWidget(_host(const BoxIcon(filled: false, pulse: 1)));
      await tester.pump(const Duration(milliseconds: 100));
      expect(tester.hasRunningAnimations, isTrue);
      await tester.pumpAndSettle();
      expect(tester.hasRunningAnimations, isFalse);
    });

    test('kapak başta ve sonda kapalı, ortada yukarıda', () {
      expect(BoxIcon.lift(0), 0);
      expect(BoxIcon.lift(0.4), closeTo(1, 1e-9));
      expect(BoxIcon.lift(1), closeTo(0, 1e-9));
    });

    testWidgets('hareketi azalt açıkken oynamaz', (tester) async {
      await tester.pumpWidget(_host(const BoxIcon(filled: true, active: true), reduceMotion: true));
      await tester.pump(const Duration(milliseconds: 100));
      expect(tester.hasRunningAnimations, isFalse);
    });
  });

  group('Çan', () {
    testWidgets('okunmamış yokken sallanmaz', (tester) async {
      await tester.pumpWidget(_host(const BellIcon(icon: Icons.notifications_outlined, unread: 0)));
      await tester.pump(AppConfig.navBellInterval * 2);
      expect(tester.hasRunningAnimations, isFalse);
      await _unmount(tester);
    });

    testWidgets('okunmamış varken sallanır, durur ve aralıkla yeniden sallanır', (tester) async {
      await tester.pumpWidget(_host(const BellIcon(icon: Icons.notifications_outlined, unread: 2)));
      await tester.pump(const Duration(milliseconds: 100));
      expect(tester.hasRunningAnimations, isTrue);
      await tester.pump(AppConfig.navBellDuration);
      await tester.pumpAndSettle();
      expect(tester.hasRunningAnimations, isFalse);
      await tester.pump(AppConfig.navBellInterval);
      await tester.pump(const Duration(milliseconds: 100));
      expect(tester.hasRunningAnimations, isTrue);
      await tester.pumpAndSettle();
      await _unmount(tester);
    });

    testWidgets('sayı artınca hemen sallanır, 0 olunca zamanlayıcı durur', (tester) async {
      await tester.pumpWidget(_host(const BellIcon(icon: Icons.notifications_outlined, unread: 0)));
      await tester.pumpWidget(_host(const BellIcon(icon: Icons.notifications_outlined, unread: 1)));
      await tester.pump(const Duration(milliseconds: 100));
      expect(tester.hasRunningAnimations, isTrue);
      await tester.pumpAndSettle();
      await tester.pumpWidget(_host(const BellIcon(icon: Icons.notifications_outlined, unread: 0)));
      await tester.pump(AppConfig.navBellInterval * 2);
      expect(tester.hasRunningAnimations, isFalse);
      await _unmount(tester);
    });

    test('salınım başta ve sonda dik, ortada eğik', () {
      expect(BellIcon.angle(0), 0);
      expect(BellIcon.angle(1), closeTo(0, 1e-9));
      expect(BellIcon.angle(0.1).abs(), greaterThan(0.1));
    });

    testWidgets('hareketi azalt açıkken okunmamış olsa da sallanmaz', (tester) async {
      await tester.pumpWidget(
          _host(const BellIcon(icon: Icons.notifications_outlined, unread: 3), reduceMotion: true));
      await tester.pump(AppConfig.navBellInterval);
      expect(tester.hasRunningAnimations, isFalse);
      await _unmount(tester);
    });
  });
}
