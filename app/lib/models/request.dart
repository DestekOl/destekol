import '../core/api_client.dart';
import 'account.dart';

class SafePoint {
  SafePoint(Json j)
      : id = j['id'] as int,
        name = j['name'] as String,
        type = j['type'] as String,
        city = j['city'] as String,
        district = j['district'] as String,
        address = j['address'] as String,
        latitude = (j['latitude'] as num).toDouble(),
        longitude = (j['longitude'] as num).toDouble(),
        active = j['active'] as bool,
        distanceKm = (j['distance_km'] as num?)?.toDouble();

  final int id;
  final String name, type, city, district, address;
  final double latitude, longitude;
  final double? distanceKm;
  final bool active;
}

class Party {
  Party(Json j)
      : id = j['id'] as int,
        name = j['display_name'] as String,
        identityVerified = j['identity_verified'] as bool;

  final int id;
  final String name;
  final bool identityVerified;
}

class Meeting {
  Meeting(Json j)
      : status = j['status'] as String,
        at = parseTimeOrNull(j['meeting_at']),
        absentUserId = j['absent_user_id'] as int?,
        point = SafePoint(j['safe_point'] as Json);

  final String status;
  final DateTime? at;
  final int? absentUserId;
  final SafePoint point;
}

/// Bir ilana yapılan talep. Veren/alan rolü ilanın türünden gelir: ihtiyaç ilanında talebi gönderen verendir.
class SupportRequest {
  SupportRequest(Json j)
      : id = j['id'] as int,
        status = j['status'] as String,
        statusReason = j['status_reason'] as String?,
        quantity = j['quantity'] as int,
        note = j['note'] as String,
        listingId = (j['listing'] as Json)['id'] as int,
        listingTitle = (j['listing'] as Json)['title'] as String,
        listingIsOffer = (j['listing'] as Json)['kind'] == 'OFFER',
        listingCategory = (j['listing'] as Json)['category'] as String,
        photoPath = (j['listing'] as Json)['photo_url'] as String?,
        city = (j['listing'] as Json)['city'] as String,
        district = (j['listing'] as Json)['district'] as String,
        giver = Party(j['giver'] as Json),
        receiver = Party(j['receiver'] as Json),
        iGive = j['my_role'] == 'GIVER',
        iOwnListing = j['is_listing_owner'] as bool,
        meeting = j['meeting'] == null ? null : Meeting(j['meeting'] as Json),
        unread = j['unread_messages'] as int,
        createdAt = parseTime(j['created_at'] as Object),
        deliveredAt = parseTimeOrNull(j['delivered_at']);

  final int id, quantity, listingId, unread;
  final String status, note, listingTitle, listingCategory, city, district;
  final String? statusReason, photoPath;
  final bool listingIsOffer, iGive, iOwnListing;
  final Party giver, receiver;
  final Meeting? meeting;
  final DateTime createdAt;
  final DateTime? deliveredAt;

  bool get isPending => status == 'PENDING';
  bool get isApproved => status == 'APPROVED';
  bool get isDelivered => status == 'DELIVERED';
  bool get isOver => status == 'REJECTED' || status == 'CANCELLED';
  Party get other => iGive ? receiver : giver;
}

/// Alanın göstereceği teslim kodu.
class HandoverCode {
  HandoverCode(Json j)
      : pin = j['pin'] as String,
        svg = j['qr_svg'] as String;

  final String pin, svg;
}

class Message {
  Message(Json j)
      : id = j['id'] as int,
        body = j['body'] as String,
        mine = j['mine'] as bool,
        read = j['read'] as bool,
        createdAt = parseTime(j['created_at'] as Object);

  final int id;
  final String body;
  final bool mine, read;
  final DateTime createdAt;
}
