import '../core/api_client.dart';
import 'account.dart';

/// Anahtar-değer etiketi. Aynı anahtar birden çok kez kullanılabilir (renk: siyah, renk: lacivert).
class Tag {
  const Tag(this.key, this.value);
  Tag.of(Json j)
      : key = j['key'] as String,
        value = j['value'] as String;

  final String key, value;

  Json toJson() => {'key': key, 'value': value};
  String get query => '$key:$value';

  @override
  bool operator ==(Object other) => other is Tag && other.key == key && other.value == value;
  @override
  int get hashCode => Object.hash(key, value);
}

class Owner {
  Owner(Json j)
      : id = j['id'] as int,
        name = j['display_name'] as String,
        isOrganization = j['account_type'] == 'ORGANIZATION',
        identityVerified = j['identity_verified'] as bool,
        eduVerified = j['edu_verified'] as bool,
        points = j['points'] as int,
        avatarPath = j['avatar_url'] as String?,
        isAdmin = j['is_admin'] as bool;

  final int id, points;
  final String name;

  /// Profil resminin `/uploads/...` yolu; yoksa null (baş harfler gösterilir).
  final String? avatarPath;
  final bool isOrganization, identityVerified, eduVerified;

  /// Yönetici rozeti gösterilir.
  final bool isAdmin;
}

class Listing {
  Listing(Json j)
      : id = j['id'] as int,
        isOffer = j['kind'] == 'OFFER',
        category = j['category'] as String,
        categoryName = j['category_name'] as String,
        title = j['title'] as String,
        description = j['description'] as String,
        condition = j['condition'] as String?,
        total = j['total_quantity'] as int,
        remaining = j['remaining_quantity'] as int,
        unlimited = j['unlimited'] as bool,
        tags = [for (final t in j['tags'] as List) Tag.of(t as Json)],
        hygieneConfirmed = j['hygiene_confirmed'] as bool,
        city = j['city'] as String,
        district = j['district'] as String,
        latitude = (j['latitude'] as num).toDouble(),
        longitude = (j['longitude'] as num).toDouble(),
        approximate = j['approximate'] as bool,
        distanceKm = (j['distance_km'] as num?)?.toDouble(),
        photoPath = j['photo_url'] as String?,
        reviewStatus = j['review_status'] as String,
        reviewNote = j['review_note'] as String?,
        status = j['status'] as String,
        statusReason = j['status_reason'] as String?,
        expiresAt = parseTime(j['expires_at'] as Object),
        createdAt = parseTime(j['created_at'] as Object),
        owner = Owner(j['owner'] as Json),
        isMine = j['is_mine'] as bool;

  final int id, total, remaining;
  /// Sınırsız bağış ilanı: stok düşmez, adet yerine "Sınırsız" gösterilir.
  final bool unlimited;
  final bool isOffer, hygieneConfirmed, approximate, isMine;
  final String category, categoryName, title, description, city, district, reviewStatus, status;
  final String? condition, photoPath, reviewNote, statusReason;
  final double latitude, longitude;
  final double? distanceKm;
  final List<Tag> tags;
  final DateTime expiresAt, createdAt;
  final Owner owner;

  /// Yayında ve onaylı: talep alabilir.
  bool get isOpen => status == 'ACTIVE' && reviewStatus == 'APPROVED';
}

class ListingPage {
  ListingPage(Json j)
      : items = [for (final i in j['items'] as List) Listing(i as Json)],
        total = j['total'] as int;

  final List<Listing> items;
  final int total;
}

/// Bir işlemin (bağış veya isteme) haftalık kotası. [unlimited] ise sayaç yoktur ([remaining] ve [limit] null).
class Quota {
  Quota(Json j)
      : unlimited = j['unlimited'] as bool,
        remaining = j['remaining'] as int?,
        limit = j['limit'] as int?,
        days = j['window_days'] as int;

  final bool unlimited;
  final int? remaining, limit;
  final int days;
}

/// `GET /quota`: bağış ilanı açmak ve isteme (ihtiyaç ilanı, talep) ayrı sayılır.
class QuotaState {
  QuotaState(Json j)
      : donation = Quota(j['donation'] as Json),
        request = Quota(j['request'] as Json);

  final Quota donation, request;
}

/// Yönetici limit ayarı: (hesap türü, işlem) -> haftalık hak (null sınırsız) ve kimlik onayı bonusu.
class QuotaLimits {
  QuotaLimits(Json j)
      : cells = {
          for (final c in j['limits'] as List)
            ((c as Json)['account_type'] as String, c['action'] as String): c['weekly_limit'] as int?,
        },
        identityBonus = j['identity_bonus'] as int;

  final Map<(String, String), int?> cells;
  final int identityBonus;
}

/// Keşfet ekranının süzgeçleri; null olan alan sunucuya gönderilmez.
class ListingFilter {
  const ListingFilter({this.kind, this.category, this.city, this.text, this.tags = const [], this.lat, this.lon, this.radiusKm});

  final String? kind, category, city, text;
  final List<Tag> tags;
  final double? lat, lon, radiusKm;

  bool get nearby => lat != null;
  bool get isEmpty => kind == null && category == null && city == null && (text ?? '').isEmpty && tags.isEmpty && !nearby;

  /// Verilmeyen alan aynı kalır; alanı boşaltmak için fonksiyon null döndürür: `copy(city: () => null)`.
  ListingFilter copy({
    String? Function()? kind,
    String? Function()? category,
    String? Function()? city,
    String? Function()? text,
    List<Tag>? tags,
    (double, double, double)? Function()? near,
  }) {
    final place = near == null ? (lat == null ? null : (lat!, lon!, radiusKm!)) : near();
    return ListingFilter(
      kind: kind == null ? this.kind : kind(),
      category: category == null ? this.category : category(),
      city: city == null ? this.city : city(),
      text: text == null ? this.text : text(),
      tags: tags ?? this.tags,
      lat: place?.$1,
      lon: place?.$2,
      radiusKm: place?.$3,
    );
  }

  Map<String, dynamic> get query => {
        'kind': kind,
        'category': category,
        'city': city,
        'q': text,
        'tag': tags.isEmpty ? null : [for (final t in tags) t.query],
        'lat': lat,
        'lon': lon,
        'radius_km': radiusKm,
      };
}
