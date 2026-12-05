import 'dart:typed_data';

import '../core/api_client.dart';
import '../models/account.dart';

/// Hesap, oturum, doğrulama ve adres uçları.
class AccountApi {
  const AccountApi(this._c);
  final ApiClient _c;

  Future<Session> register(Json data) async => Session(await _c.post('/auth/register', data) as Json);
  Future<Session> login(String email, String password) async =>
      Session(await _c.post('/auth/login', {'email': email, 'password': password}) as Json);
  Future<Me> me() async => Me(await _c.get('/auth/me') as Json);
  Future<Me> update(Json data) async => Me(await _c.patch('/auth/me', data) as Json);
  /// Profil resmini yükler veya değiştirir (ilan fotoğrafıyla aynı yükleme yöntemi, alan adı `avatar`).
  Future<Me> uploadAvatar(Uint8List bytes) async => Me(await _c.upload('/auth/me/avatar', 'avatar', bytes) as Json);
  Future<Me> deleteAvatar() async => Me(await _c.delete('/auth/me/avatar') as Json);
  Future<void> deleteAccount(String password) => _c.post('/auth/me/delete', {'password': password});
  Future<Session> changePassword(String current, String next) async =>
      Session(await _c.post('/auth/password', {'current_password': current, 'new_password': next}) as Json);

  /// Hesap olsa da olmasa da aynı yanıt döner; böylece e-postanın kayıtlı olup olmadığı anlaşılmaz.
  Future<String?> forgot(String email) async =>
      (await _c.post('/auth/password/forgot', {'email': email}) as Json)['dev_code'] as String?;
  Future<void> reset(String email, String code, String password) =>
      _c.post('/auth/password/reset', {'email': email, 'code': code, 'new_password': password});

  Future<SentCode> sendCode(String channel, {String? email}) async =>
      SentCode(await _c.post('/verify/$channel/send', email == null ? null : {'email': email}) as Json);
  Future<Me> confirmCode(String channel, String code) async =>
      Me(await _c.post('/verify/$channel/confirm', {'code': code}) as Json);
  Future<Me> submitIdentity(Json data) async => Me(await _c.post('/identity', data) as Json);

  Future<List<Address>> addresses() async =>
      [for (final a in await _c.get('/addresses') as List) Address(a as Json)];
  Future<Address> saveAddress(Json data, {int? id}) async =>
      Address((id == null ? await _c.post('/addresses', data) : await _c.put('/addresses/$id', data)) as Json);
  Future<void> deleteAddress(int id) => _c.delete('/addresses/$id');
}
