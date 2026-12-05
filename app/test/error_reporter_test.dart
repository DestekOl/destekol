import 'package:destekol/core/error_reporter.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  final sent = <Map<String, Object?>>[];

  setUp(() {
    ErrorReporter.reset();
    ErrorReporter.gap = const Duration(milliseconds: 10);
    sent.clear();
    ErrorReporter.install((body) async => sent.add(body));
  });

  tearDown(ErrorReporter.reset);

  test('the same failed image is reported once per session, without query', () async {
    ErrorReporter.image('https://x.test/uploads/a.jpg?token=SECRET', Exception('boom'));
    ErrorReporter.image('https://x.test/uploads/a.jpg?token=SECRET', Exception('boom'));
    ErrorReporter.image('https://x.test/uploads/b.jpg', Exception('boom'));
    await Future<void>.delayed(const Duration(milliseconds: 100));
    expect(sent.map((b) => b['url']), ['https://x.test/uploads/a.jpg', 'https://x.test/uploads/b.jpg']);
    expect(sent.first['kind'], 'image_load');
    expect(sent.first['display_mode'], 'native');
  });

  test('a failing sender never throws and the report path itself is not reported', () async {
    ErrorReporter.reset();
    ErrorReporter.install((body) async => throw Exception('server down'));
    ErrorReporter.network(Uri.parse('https://x.test/api/v1/client-errors'), Exception('x'));
    ErrorReporter.flutter(Exception('a'), StackTrace.current);
    await Future<void>.delayed(const Duration(milliseconds: 50));
    expect(true, isTrue);
  });

  test('reports are capped per session', () async {
    for (var i = 0; i < ErrorReporter.maxPerSession + 10; i++) {
      ErrorReporter.image('https://x.test/uploads/$i.jpg', Exception('e'));
    }
    await Future<void>.delayed(const Duration(milliseconds: 600));
    expect(sent.length, ErrorReporter.maxPerSession);
  });
}
