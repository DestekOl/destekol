import 'package:intl/intl.dart';

/// Tarih ve sayı biçimleri. Sunucu zamanı UTC gönderir, kullanıcıya yerel saat gösterilir.
abstract final class Format {
  static String day(DateTime time) => DateFormat('d MMMM y', 'tr').format(time.toLocal());
  static String dayTime(DateTime time) => DateFormat('d MMMM EEEE, HH:mm', 'tr').format(time.toLocal());
  static String clock(DateTime time) => DateFormat('HH:mm', 'tr').format(time.toLocal());

  /// "az önce", "5 dk", "3 sa", "dün" ya da tarih.
  static String ago(DateTime time) {
    final gap = DateTime.now().difference(time.toLocal());
    if (gap.inMinutes < 1) return 'az önce';
    if (gap.inHours < 1) return '${gap.inMinutes} dk önce';
    if (gap.inDays < 1) return '${gap.inHours} sa önce';
    if (gap.inDays < 7) return '${gap.inDays} gün önce';
    return DateFormat('d MMM y', 'tr').format(time.toLocal());
  }

  static String rating(double? value) => value == null ? '-' : value.toStringAsFixed(1).replaceAll('.', ',');
}
