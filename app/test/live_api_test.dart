import 'dart:math';

import 'package:destekol/api/account_api.dart';
import 'package:destekol/api/admin_api.dart';
import 'package:destekol/api/community_api.dart';
import 'package:destekol/api/listing_api.dart';
import 'package:destekol/api/request_api.dart';
import 'package:destekol/core/api_client.dart';
import 'package:destekol/models/listing.dart';
import 'package:flutter_test/flutter_test.dart';

/// Gerçek sunucuya karşı uçtan uca akış. Demo verili geçici bir veritabanında çalıştırılır:
/// `flutter test test/live_api_test.dart --dart-define=LIVE_URL=http://127.0.0.1:8000`
const _url = String.fromEnvironment('LIVE_URL');

class _User {
  _User() : client = ApiClient(_url);

  final ApiClient client;
  late final accounts = AccountApi(client);
  late final listings = ListingApi(client);
  late final requests = RequestApi(client);
  late final community = CommunityApi(client);
  late final admin = AdminApi(client);

  static Future<_User> demo(String name) async {
    final user = _User();
    final session = await user.accounts.login('$name@demo.destekol.com.tr', 'Demo12345');
    user.client.token = session.token;
    return user;
  }
}

void main() {
  test('kayıttan teslime ve puanlamaya bütün akış', skip: _url.isEmpty ? 'LIVE_URL verilmedi' : false, () async {
    final admin = await _User.demo('admin');
    final giver = await _User.demo('ayse');

    // Yeni üye: kayıt, kodla doğrulama, adres.
    final number = 100000000 + Random().nextInt(899999999);
    final receiver = _User();
    final session = await receiver.accounts.register({
      'account_type': 'INDIVIDUAL',
      'first_name': 'Deneme',
      'last_name': 'Alan',
      'email': 'alan$number@demo.destekol.com.tr',
      'phone': '05${number.toString().padLeft(9, '0')}',
      'password': 'Demo12345',
      'kvkk_consent': true,
    });
    receiver.client.token = session.token;
    expect(session.user.canTransact, isFalse);
    for (final channel in ['email', 'phone']) {
      final sent = await receiver.accounts.sendCode(channel);
      await receiver.accounts.confirmCode(channel, sent.devCode!);
    }
    expect((await receiver.accounts.me()).canTransact, isTrue);
    final address = await receiver.accounts.saveAddress({
      'title': 'Ev', 'city': 'Sivas', 'district': 'Merkez', 'latitude': 39.75, 'longitude': 37.01, 'is_default': true,
    });
    expect((await receiver.accounts.addresses()).single.id, address.id);

    // İlan: çok değerli etiket, yönetici onayı, arama.
    final meta = await giver.community.meta();
    expect(meta.category('BOOK'), isNotNull);
    final listing = await giver.listings.create({
      'kind': 'OFFER', 'category': 'BOOK', 'title': 'Roman seti $number', 'quantity': 2, 'condition': 'GOOD',
      'tags': [const Tag('tür', 'roman').toJson(), const Tag('tür', 'öykü').toJson()],
      'address_id': (await giver.accounts.addresses()).first.id, 'hygiene_confirmed': false,
    });
    expect(listing.reviewStatus, 'PENDING');
    expect((await admin.admin.listings(reviewStatus: 'PENDING', status: 'ACTIVE')).map((l) => l.id), contains(listing.id));
    await admin.admin.reviewListing(listing.id, approve: true);
    final page = await receiver.listings.search(
      ListingFilter(text: 'Roman seti $number', tags: const [Tag('tür', 'öykü')]), limit: 10);
    expect(page.items.single.tags, hasLength(2));
    expect(page.items.single.approximate, isTrue);

    // Talep, onay, buluşma, mesaj.
    expect(await receiver.requests.mineFor(listing.id), isNull);
    final request = await receiver.requests.create(listing.id, 1, 'Not');
    expect((await giver.requests.list(direction: 'incoming', scope: 'active')).map((r) => r.id), contains(request.id));
    await giver.requests.decide(request.id, approve: true);
    expect((await giver.listings.get(listing.id)).remaining, 1);
    final points = await receiver.requests.safePoints(request.id);
    final planned = await receiver.requests.plan(request.id, points.first.id, DateTime.now().add(const Duration(hours: 3)));
    expect(planned.meeting!.at!.isUtc, isTrue);
    await receiver.requests.sendMessage(request.id, 'Merhaba');
    expect((await giver.requests.messages(request.id)).single.mine, isFalse);

    // Teslim: yanlış PIN reddedilir, doğru PIN tamamlar.
    final code = await receiver.requests.code(request.id);
    expect(code.svg, contains('<svg'));
    final wrong = code.pin == '000000' ? '000001' : '000000';
    await expectLater(
      giver.requests.handOver(wrong, requestId: request.id),
      throwsA(isA<ApiError>().having((e) => e.code, 'code', 'handover.invalid_code')),
    );
    expect((await giver.requests.handOver(code.pin, requestId: request.id)).isDelivered, isTrue);

    // Karşılıklı puan ve profil.
    final mine = await receiver.requests.rate(request.id, 5, 'Harika');
    expect(mine.theirs, isNull);
    await giver.requests.rate(request.id, 4, '');
    expect((await receiver.requests.ratings(request.id)).theirs!.score, 4);
    final me = await giver.accounts.me();
    expect((await receiver.community.profile(me.id)).given, greaterThanOrEqualTo(1));

    // Bildirim, şikâyet, yönetici ekranları.
    expect(await giver.community.unreadCount(), greaterThan(0));
    expect(await giver.community.inbox(), isNotEmpty);
    await receiver.community.report('LISTING', listing.id, 'OTHER', 'Deneme');
    final report = (await admin.admin.openReports()).firstWhere((r) => r.targetId == listing.id);
    await admin.admin.resolveReport(report.id, resolved: false, note: 'Uygun');
    expect(await admin.admin.users(q: 'Deneme'), isNotEmpty);
    expect(await admin.admin.audit(), isNotEmpty);
    expect((await admin.admin.overview())['users'], isNotNull);
    expect(await admin.admin.categories(), isNotEmpty);
    expect(await admin.admin.safePoints(), isNotEmpty);
    expect((await receiver.listings.quota()).request.remaining!, lessThan(4));

    await expectLater(
      receiver.admin.audit(),
      throwsA(isA<ApiError>().having((e) => e.status, 'status', 403)),
    );
    await receiver.accounts.deleteAccount('Demo12345');
  });
}
