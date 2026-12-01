import 'package:geolocator/geolocator.dart';
import 'package:latlong2/latlong.dart';

/// Cihazın konumu; izin yoksa ya da konum kapalıysa null döner (ekran buna göre açıklama gösterir).
Future<LatLng?> currentLocation() async {
  try {
    if (!await Geolocator.isLocationServiceEnabled()) return null;
    var permission = await Geolocator.checkPermission();
    if (permission == LocationPermission.denied) permission = await Geolocator.requestPermission();
    if (permission == LocationPermission.denied || permission == LocationPermission.deniedForever) return null;
    final position = await Geolocator.getCurrentPosition(
      locationSettings: const LocationSettings(accuracy: LocationAccuracy.medium, timeLimit: Duration(seconds: 10)),
    );
    return LatLng(position.latitude, position.longitude);
  } on Exception {
    return null;
  }
}
