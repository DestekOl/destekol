import '../core/api_client.dart';
import '../models/meta.dart';
import '../models/trust.dart';

/// Katalog, herkese açık profil, şikâyet ve bildirim uçları.
class CommunityApi {
  const CommunityApi(this._c);
  final ApiClient _c;

  Future<Meta> meta() async => Meta(await _c.get('/meta') as Json);
  Future<Profile> profile(int id) async => Profile(await _c.get('/users/$id/profile') as Json);
  Future<void> report(String type, int id, String reason, String details) =>
      _c.post('/reports', {'target_type': type, 'target_id': id, 'reason': reason, 'details': details});

  Future<List<Notice>> inbox() async => [for (final n in await _c.get('/notifications') as List) Notice(n as Json)];
  Future<int> unreadCount() async => (await _c.get('/notifications/unread-count') as Json)['count'] as int;
  Future<void> markRead(int id) => _c.post('/notifications/$id/read');
  Future<void> markAllRead() => _c.post('/notifications/read-all');
}
