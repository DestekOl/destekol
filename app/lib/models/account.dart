import '../core/api_client.dart';

DateTime parseTime(Object value) => DateTime.parse(value as String);
DateTime? parseTimeOrNull(Object? value) => value == null ? null : DateTime.parse(value as String);

/// Oturumdaki kullanıcı (`MeOut`).
class Me {
  Me(Json j)
      : id = j['id'] as int,
        organizationName = j['organization_name'] as String?,
        firstName = j['first_name'] as String,
        lastName = j['last_name'] as String,
        displayName = j['display_name'] as String,
        avatarPath = j['avatar_url'] as String?,
        email = j['email'] as String,
        phoneMasked = j['phone_masked'] as String?,
        isAdmin = j['role'] == 'ADMIN',
        isOrganization = j['account_type'] == 'ORGANIZATION',
        eduEmail = j['edu_email'] as String?,
        tcMasked = j['tc_masked'] as String?,
        identityNote = j['identity_note'] as String?,
        points = j['points'] as int,
        given = j['given_count'] as int,
        received = j['received_count'] as int,
        emailVerified = (j['verification'] as Json)['email'] as bool,
        phoneVerified = (j['verification'] as Json)['phone'] as bool,
        eduVerified = (j['verification'] as Json)['edu'] as bool,
        identity = (j['verification'] as Json)['identity'] as String,
        canTransact = j['can_transact'] as bool;

  final int id, points, given, received;
  final String firstName, lastName, displayName, email, identity;
  final String? organizationName, avatarPath, phoneMasked, eduEmail, tcMasked, identityNote;
  final bool isAdmin, isOrganization, emailVerified, phoneVerified, eduVerified;

  /// Zorunlu doğrulamalar tamam mı: ilan verebilir ve talepte bulunabilir.
  final bool canTransact;
}

class Session {
  Session(Json j)
      : token = j['access_token'] as String,
        user = Me(j['user'] as Json);

  final String token;
  final Me user;
}

/// Gönderilen doğrulama kodu; [devCode] yalnızca yerel sunucuda doludur.
class SentCode {
  SentCode(Json j)
      : sentTo = j['sent_to'] as String,
        devCode = j['dev_code'] as String?;

  final String sentTo;
  final String? devCode;
}

class Address {
  Address(Json j)
      : id = j['id'] as int,
        title = j['title'] as String,
        city = j['city'] as String,
        district = j['district'] as String,
        neighborhood = j['neighborhood'] as String?,
        line = j['line'] as String?,
        latitude = (j['latitude'] as num).toDouble(),
        longitude = (j['longitude'] as num).toDouble(),
        isDefault = j['is_default'] as bool;

  final int id;
  final String title, city, district;
  final String? neighborhood, line;
  final double latitude, longitude;
  final bool isDefault;

  String get summary => [district, city].join(', ');
}

/// Yönetici ekranındaki kullanıcı satırı.
class AdminUser {
  AdminUser(Json j)
      : id = j['id'] as int,
        name = j['organization_name'] as String? ?? '${j['first_name']} ${j['last_name']}',
        email = j['email'] as String,
        phone = j['phone'] as String?,
        isAdmin = j['role'] == 'ADMIN',
        isOrganization = j['account_type'] == 'ORGANIZATION',
        status = j['status'] as String,
        statusReason = j['status_reason'] as String?,
        identityStatus = j['identity_status'] as String,
        identityName = j['identity_name'] as String?,
        tcMasked = j['tc_masked'] as String?,
        birthYear = j['birth_year'] as int?,
        points = j['points'] as int,
        given = j['given_count'] as int,
        received = j['received_count'] as int,
        createdAt = parseTime(j['created_at'] as Object);

  final int id, points, given, received;
  final String name, email, status, identityStatus;
  final String? phone, statusReason, identityName, tcMasked;
  final int? birthYear;
  final bool isAdmin, isOrganization;
  final DateTime createdAt;
}
