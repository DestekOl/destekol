import '../core/api_client.dart';

class Category {
  Category(Json j)
      : id = j['id'] as int,
        code = j['code'] as String,
        name = j['name'] as String,
        description = j['description'] as String,
        icon = j['icon'] as String,
        perishable = j['perishable'] as bool,
        active = j['active'] as bool,
        sortOrder = j['sort_order'] as int;

  final int id, sortOrder;
  final String code, name, description, icon;
  final bool perishable, active;
}

/// Rozet ve "yakında" modüllerinin ortak biçimi.
class CatalogItem {
  CatalogItem(Json j)
      : label = j['label'] as String,
        text = j['text'] as String,
        icon = j['icon'] as String;

  final String label, text, icon;
}

/// `GET /meta`: formların ve süzgeçlerin tek kaynağı. Kategori, il, rozet gibi listeler istemcide tutulmaz.
class Meta {
  const Meta._({
    required this.categories,
    required this.conditions,
    required this.safePointTypes,
    required this.reportReasons,
    required this.badges,
    required this.upcoming,
    required this.provinces,
    required this.codeLength,
    required this.maxTags,
    required this.latitude,
    required this.longitude,
    required this.radiusKm,
  });

  factory Meta(Json j) {
    final rules = j['rules'] as Json;
    final map = j['map'] as Json;
    return Meta._(
      categories: [for (final c in j['categories'] as List) Category(c as Json)],
      conditions: Map<String, String>.from(j['conditions'] as Map),
      safePointTypes: Map<String, String>.from(j['safe_point_types'] as Map),
      reportReasons: Map<String, String>.from(j['report_reasons'] as Map),
      badges: {for (final e in (j['badges'] as Json).entries) e.key: CatalogItem(e.value as Json)},
      upcoming: {for (final e in (j['upcoming'] as Json).entries) e.key: CatalogItem(e.value as Json)},
      provinces: List<String>.from(j['provinces'] as List),
      codeLength: rules['code_length'] as int,
      maxTags: rules['max_tags_per_listing'] as int,
      latitude: (map['lat'] as num).toDouble(),
      longitude: (map['lon'] as num).toDouble(),
      radiusKm: (map['radius_km'] as num).toDouble(),
    );
  }

  /// Sunucuya ulaşılamadığında boş katalog.
  static const empty = Meta._(
    categories: [],
    conditions: {},
    safePointTypes: {},
    reportReasons: {},
    badges: {},
    upcoming: {},
    provinces: [],
    codeLength: 6,
    maxTags: 12,
    latitude: 39.0,
    longitude: 35.0,
    radiusKm: 25,
  );

  final List<Category> categories;
  final Map<String, String> conditions, safePointTypes, reportReasons;
  final Map<String, CatalogItem> badges, upcoming;
  final List<String> provinces;
  final int codeLength, maxTags;
  final double latitude, longitude, radiusKm;

  bool get isEmpty => categories.isEmpty;

  Category? category(String code) {
    for (final c in categories) {
      if (c.code == code) return c;
    }
    return null;
  }
}
