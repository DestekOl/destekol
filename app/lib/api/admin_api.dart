import '../core/api_client.dart';
import '../models/account.dart';
import '../models/listing.dart';
import '../models/meta.dart';
import '../models/request.dart';
import '../models/trust.dart';

/// Yalnızca yönetici hesabının çağırabildiği uçlar (sunucu da rolü denetler).
class AdminApi {
  const AdminApi(this._c);
  final ApiClient _c;

  Future<Json> overview() async => await _c.get('/admin/overview') as Json;
  Future<List<AuditEntry>> audit() async => [for (final a in await _c.get('/admin/audit') as List) AuditEntry(a as Json)];

  Future<List<AdminUser>> users({String? q, String? identityStatus}) async => [
        for (final u in await _c.get('/admin/users', {'q': q, 'identity_status': identityStatus}) as List)
          AdminUser(u as Json)
      ];
  Future<void> setStatus(int id, {required bool active, String? reason}) =>
      _c.post('/admin/users/$id/status', {'status': active ? 'ACTIVE' : 'SUSPENDED', 'reason': reason});
  Future<void> setRole(int id, {required bool admin}) =>
      _c.post('/admin/users/$id/role', {'role': admin ? 'ADMIN' : 'USER'});
  Future<void> reviewIdentity(int id, {required bool approve, String? note}) =>
      _c.post('/admin/identity/$id/review', {'decision': approve ? 'APPROVE' : 'REJECT', 'note': note});

  Future<QuotaLimits> quotaLimits() async => QuotaLimits(await _c.get('/admin/quota-limits') as Json);
  Future<void> saveQuotaLimits(Json data) => _c.put('/admin/quota-limits', data);

  Future<List<Listing>> listings({String? reviewStatus, String? status, String? q}) async => [
        for (final l in await _c.get('/admin/listings', {'review_status': reviewStatus, 'status': status, 'q': q}) as List)
          Listing(l as Json)
      ];
  Future<void> reviewListing(int id, {required bool approve, String? note}) =>
      _c.post('/admin/listings/$id/review', {'decision': approve ? 'APPROVE' : 'REJECT', 'note': note});
  Future<void> removeListing(int id, String reason) => _c.post('/admin/listings/$id/remove', {'reason': reason});

  Future<List<Category>> categories() async =>
      [for (final c in await _c.get('/admin/categories') as List) Category(c as Json)];
  Future<void> saveCategory(Json data, {int? id}) =>
      id == null ? _c.post('/admin/categories', data) : _c.put('/admin/categories/$id', data);

  Future<List<SafePoint>> safePoints() async =>
      [for (final p in await _c.get('/admin/safe-points') as List) SafePoint(p as Json)];
  Future<void> saveSafePoint(Json data, {int? id}) =>
      id == null ? _c.post('/admin/safe-points', data) : _c.put('/admin/safe-points/$id', data);

  Future<List<Report>> openReports() async =>
      [for (final r in await _c.get('/admin/reports', {'status': 'OPEN'}) as List) Report(r as Json)];
  Future<void> resolveReport(int id, {required bool resolved, required String note}) =>
      _c.post('/admin/reports/$id/resolve', {'status': resolved ? 'RESOLVED' : 'DISMISSED', 'note': note});
}
