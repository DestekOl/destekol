import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';

import '../config/app_config.dart';
import '../theme/app_theme.dart';

class MapPin {
  const MapPin(this.point, {required this.icon, required this.color, this.label, this.onTap});

  final LatLng point;
  final IconData icon;
  final Color color;
  final String? label;
  final VoidCallback? onTap;
}

/// OpenStreetMap haritası. [onPick] verilirse dokunulan nokta seçilir.
class MapBox extends StatelessWidget {
  const MapBox({super.key, required this.center, this.zoom = 13, this.pins = const [], this.onPick, this.controller});

  final LatLng center;
  final double zoom;
  final List<MapPin> pins;
  final ValueChanged<LatLng>? onPick;
  final MapController? controller;

  @override
  Widget build(BuildContext context) => ClipRRect(
        borderRadius: BorderRadius.circular(AppTheme.radius),
        child: FlutterMap(
          mapController: controller,
          options: MapOptions(
            initialCenter: center,
            initialZoom: zoom,
            maxZoom: 18,
            minZoom: 4,
            interactionOptions: const InteractionOptions(flags: InteractiveFlag.all & ~InteractiveFlag.rotate),
            onTap: onPick == null ? null : (_, point) => onPick!(point),
          ),
          children: [
            TileLayer(urlTemplate: AppConfig.mapTiles, userAgentPackageName: AppConfig.mapUserAgent),
            MarkerLayer(
              markers: [
                for (final pin in pins)
                  Marker(
                    point: pin.point,
                    width: 44,
                    height: 44,
                    child: Tooltip(
                      message: pin.label ?? '',
                      child: GestureDetector(
                        onTap: pin.onTap,
                        child: DecoratedBox(
                          decoration: BoxDecoration(
                            color: pin.color,
                            shape: BoxShape.circle,
                            border: Border.all(color: Colors.white, width: 3),
                            boxShadow: const [BoxShadow(blurRadius: 6, color: Colors.black26)],
                          ),
                          child: Icon(pin.icon, size: 20, color: Colors.white),
                        ),
                      ),
                    ),
                  ),
              ],
            ),
            const SimpleAttributionWidget(source: Text('OpenStreetMap')),
          ],
        ),
      );
}
