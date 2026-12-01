import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:latlong2/latlong.dart';
import 'package:provider/provider.dart';

import '../../config/strings.dart';
import '../../core/app_state.dart';
import '../../core/location.dart';
import '../../models/account.dart';
import '../../theme/app_theme.dart';
import '../../widgets/common.dart';
import '../../widgets/map_box.dart';
import '../auth/auth_frame.dart';

/// Adres ekler ya da düzenler; kaydedilen adresi döndürür.
Future<Address?> showAddressForm(BuildContext context, {Address? address}) => showPanel<Address>(
      context,
      title: address == null ? S.newAddress : S.edit,
      builder: (_) => _AddressForm(address),
    );

class _AddressForm extends StatefulWidget {
  const _AddressForm(this.address);

  final Address? address;

  @override
  State<_AddressForm> createState() => _AddressFormState();
}

class _AddressFormState extends State<_AddressForm> {
  final _form = GlobalKey<FormState>();
  final _map = MapController();
  late final _title = TextEditingController(text: widget.address?.title);
  late final _district = TextEditingController(text: widget.address?.district);
  late final _neighborhood = TextEditingController(text: widget.address?.neighborhood);
  late final _line = TextEditingController(text: widget.address?.line);
  late String? _city = widget.address?.city;
  late bool _default = widget.address?.isDefault ?? true;
  late LatLng? _point =
      widget.address == null ? null : LatLng(widget.address!.latitude, widget.address!.longitude);

  @override
  void dispose() {
    for (final c in [_title, _district, _neighborhood, _line]) {
      c.dispose();
    }
    _map.dispose();
    super.dispose();
  }

  Future<void> _locate() async {
    final place = await currentLocation();
    if (!mounted) return;
    if (place == null) return toast(context, S.locationDenied);
    setState(() => _point = place);
    _map.move(place, 15);
  }

  String? _orNull(TextEditingController c) => c.text.trim().isEmpty ? null : c.text.trim();

  Future<void> _save() async {
    if (!_form.currentState!.validate()) return;
    final point = _point;
    if (point == null) return toast(context, S.pickOnMap);
    final state = context.read<AppState>();
    Address? saved;
    final done = await attempt(
      context,
      () async => saved = await state.accounts.saveAddress({
        'title': _title.text.trim(),
        'city': _city,
        'district': _district.text.trim(),
        'neighborhood': _orNull(_neighborhood),
        'line': _orNull(_line),
        'latitude': point.latitude,
        'longitude': point.longitude,
        'is_default': _default,
      }, id: widget.address?.id),
      success: S.saved,
    );
    if (done && mounted) Navigator.pop(context, saved);
  }

  @override
  Widget build(BuildContext context) {
    final meta = context.read<AppState>().meta;
    const gap = SizedBox(height: 12);
    return Form(
      key: _form,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          TextFormField(
            controller: _title,
            maxLength: 40,
            decoration: const InputDecoration(labelText: S.addressTitle, hintText: S.addressTitleHint, counterText: ''),
            validator: validateName,
          ),
          gap,
          DropdownButtonFormField<String>(
            initialValue: _city,
            decoration: const InputDecoration(labelText: S.city),
            items: [for (final c in meta.provinces) DropdownMenuItem(value: c, child: Text(c))],
            onChanged: (v) => _city = v,
            validator: (v) => v == null ? S.required : null,
          ),
          gap,
          TextFormField(
            controller: _district,
            maxLength: 60,
            decoration: const InputDecoration(labelText: S.district, counterText: ''),
            validator: validateName,
          ),
          gap,
          TextFormField(
            controller: _neighborhood,
            maxLength: 80,
            decoration: const InputDecoration(labelText: '${S.neighborhood} (${S.optional})', counterText: ''),
          ),
          gap,
          TextFormField(
            controller: _line,
            maxLength: 200,
            decoration: const InputDecoration(labelText: '${S.addressLine} (${S.optional})', counterText: ''),
          ),
          const SizedBox(height: 16),
          Row(
            children: [
              const Expanded(child: Text(S.pickOnMap)),
              TextButton.icon(
                onPressed: _locate,
                icon: const Icon(Icons.my_location_rounded, size: 18),
                label: const Text(S.useLocation),
              ),
            ],
          ),
          SizedBox(
            height: 240,
            child: MapBox(
              controller: _map,
              center: _point ?? LatLng(meta.latitude, meta.longitude),
              zoom: 13,
              onPick: (p) => setState(() => _point = p),
              pins: [if (_point != null) MapPin(_point!, icon: Icons.home_rounded, color: Brand.navy)],
            ),
          ),
          const SizedBox(height: 6),
          Text(S.addressPrivacy, style: TextStyle(color: context.tones.muted, fontSize: 13)),
          SwitchListTile(
            contentPadding: EdgeInsets.zero,
            title: const Text(S.defaultAddress),
            value: _default,
            onChanged: (v) => setState(() => _default = v),
          ),
          const SizedBox(height: 8),
          BusyButton(label: S.save, onPressed: _save),
        ],
      ),
    );
  }
}
