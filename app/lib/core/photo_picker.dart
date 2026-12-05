import 'dart:typed_data';

import 'package:image_picker/image_picker.dart';

import '../config/app_config.dart';

/// Galeriden veya kameradan resim seçer ve küçültülmüş baytlarını döndürür; kullanıcı vazgeçerse null.
/// İlan fotoğrafı ve profil resmi aynı boyut ve kalite sınırlarını bu tek yerden alır.
Future<Uint8List?> pickPhotoBytes(ImageSource source) async {
  final file = await ImagePicker().pickImage(
    source: source,
    maxWidth: AppConfig.photoMaxWidth,
    imageQuality: AppConfig.photoQuality,
  );
  return file?.readAsBytes();
}
