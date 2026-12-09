import '../core/api_client.dart';
import 'account.dart';

class Rating {
  Rating(Json j)
      : score = j['score'] as int,
        comment = j['comment'] as String,
        raterName = j['rater_name'] as String,
        createdAt = parseTime(j['created_at'] as Object);

  final int score;
  final String comment, raterName;
  final DateTime createdAt;
}

/// Bir teslimin karşılıklı puanları; karşı tarafınki, siz yazana kadar gizlidir (sunucu göndermez).
class RequestRatings {
  RequestRatings(Json j)
      : canRate = j['can_rate'] as bool,
        mine = j['mine'] == null ? null : Rating(j['mine'] as Json),
        theirs = j['theirs'] == null ? null : Rating(j['theirs'] as Json);

  final bool canRate;
  final Rating? mine, theirs;
}

class Profile {
  Profile(Json j)
      : id = (j['user'] as Json)['id'] as int,
        name = (j['user'] as Json)['display_name'] as String,
        avatarPath = (j['user'] as Json)['avatar_url'] as String?,
        isOrganization = (j['user'] as Json)['account_type'] == 'ORGANIZATION',
        identityVerified = (j['user'] as Json)['identity_verified'] as bool,
        eduVerified = (j['user'] as Json)['edu_verified'] as bool,
        points = (j['user'] as Json)['points'] as int,
        isAdmin = (j['user'] as Json)['is_admin'] as bool,
        memberSince = parseTime((j['user'] as Json)['member_since'] as Object),
        average = ((j['rating'] as Json)['average'] as num?)?.toDouble(),
        ratingCount = (j['rating'] as Json)['count'] as int,
        given = j['given'] as int,
        received = j['received'] as int,
        badges = [for (final b in j['badges'] as List) (b as Json)['code'] as String],
        ratings = [for (final r in j['recent_ratings'] as List) Rating(r as Json)];

  final int id, points, ratingCount, given, received;
  final String name;
  final String? avatarPath;
  final bool isOrganization, identityVerified, eduVerified, isAdmin;
  final DateTime memberSince;
  final double? average;
  final List<String> badges;
  final List<Rating> ratings;
}

class Notice {
  Notice(Json j)
      : id = j['id'] as int,
        title = j['title'] as String,
        body = j['body'] as String,
        targetType = j['target_type'] as String?,
        targetId = j['target_id'] as int?,
        read = j['read_at'] != null,
        createdAt = parseTime(j['created_at'] as Object);

  final int id;
  final String title, body;
  final String? targetType;
  final int? targetId;
  final bool read;
  final DateTime createdAt;

  /// Bildirime dokununca açılacak sayfa.
  String? get route => switch (targetType) {
        'request' => '/requests/$targetId',
        'listing' => '/listing/$targetId',
        'profile' => '/user/$targetId',
        'verify' => '/verify',
        _ => null,
      };
}

class Report {
  Report(Json j)
      : id = j['id'] as int,
        isListing = j['target_type'] == 'LISTING',
        targetId = j['target_id'] as int,
        targetLabel = j['target_label'] as String,
        subjectId = j['subject_user_id'] as int,
        subjectName = j['subject_name'] as String,
        subjectOpenReports = j['subject_open_reports'] as int,
        reporterName = j['reporter_name'] as String,
        reason = j['reason'] as String,
        details = j['details'] as String,
        createdAt = parseTime(j['created_at'] as Object);

  final int id, targetId, subjectId, subjectOpenReports;
  final bool isListing;
  final String targetLabel, subjectName, reporterName, reason, details;
  final DateTime createdAt;
}

class AuditEntry {
  AuditEntry(Json j)
      : action = j['action'] as String,
        actor = j['actor_name'] as String?,
        detail = j['detail'] as Json,
        ip = j['ip_address'] as String?,
        createdAt = parseTime(j['created_at'] as Object);

  final String action;
  final String? actor, ip;
  final Json detail;
  final DateTime createdAt;
}
