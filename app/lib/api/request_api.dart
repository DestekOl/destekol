import '../core/api_client.dart';
import '../models/request.dart';
import '../models/trust.dart';

/// Talep, teslim kodu, buluşma, mesaj ve puanlama uçları.
class RequestApi {
  const RequestApi(this._c);
  final ApiClient _c;

  SupportRequest _one(dynamic json) => SupportRequest(json as Json);

  Future<SupportRequest> create(int listingId, int quantity, String note) async =>
      _one(await _c.post('/listings/$listingId/requests', {'quantity': quantity, 'note': note}));
  Future<SupportRequest?> mineFor(int listingId) async {
    final json = await _c.get('/listings/$listingId/my-request');
    return json == null ? null : _one(json);
  }

  Future<List<SupportRequest>> list({String direction = 'all', String scope = 'all', int? listingId}) async => [
        for (final r in await _c.get('/requests', {'direction': direction, 'scope': scope, 'listing_id': listingId}) as List)
          _one(r)
      ];
  Future<SupportRequest> get(int id) async => _one(await _c.get('/requests/$id'));
  Future<SupportRequest> decide(int id, {required bool approve}) async =>
      _one(await _c.post('/requests/$id/decision', {'decision': approve ? 'APPROVE' : 'REJECT'}));
  Future<SupportRequest> cancel(int id) async => _one(await _c.post('/requests/$id/cancel'));

  Future<HandoverCode> code(int id) async => HandoverCode(await _c.get('/requests/$id/handover') as Json);

  /// QR metni talebi kendisi tanımlar; PIN kısa olduğu için talep numarasıyla birlikte gönderilir.
  Future<SupportRequest> handOver(String code, {int? requestId}) async =>
      _one(await _c.post('/handover', {'code': code, 'request_id': ?requestId}));

  Future<List<SafePoint>> safePoints(int id) async =>
      [for (final p in await _c.get('/requests/$id/safe-points') as List) SafePoint(p as Json)];
  Future<SupportRequest> plan(int id, int pointId, DateTime? at) async => _one(await _c
      .post('/requests/$id/meeting', {'safe_point_id': pointId, 'meeting_at': at?.toUtc().toIso8601String()}));
  Future<SupportRequest> noShow(int id) async => _one(await _c.post('/requests/$id/no-show'));

  Future<List<Message>> messages(int id) async =>
      [for (final m in await _c.get('/requests/$id/messages') as List) Message(m as Json)];
  Future<void> sendMessage(int id, String body) => _c.post('/requests/$id/messages', {'body': body});

  Future<RequestRatings> ratings(int id) async => RequestRatings(await _c.get('/requests/$id/ratings') as Json);
  Future<RequestRatings> rate(int id, int score, String comment) async =>
      RequestRatings(await _c.post('/requests/$id/ratings', {'score': score, 'comment': comment}) as Json);
}
