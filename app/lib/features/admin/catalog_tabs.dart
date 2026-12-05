import 'package:flutter/material.dart';
import 'package:latlong2/latlong.dart';
import 'package:provider/provider.dart';

import '../../config/strings.dart';
import '../../core/app_state.dart';
import '../../core/icons.dart';
import '../../models/meta.dart';
import '../../models/request.dart';
import '../../theme/app_theme.dart';
import '../../widgets/common.dart';
import '../../widgets/loader.dart';
import '../../widgets/map_box.dart';
import '../auth/auth_frame.dart';

class CategoriesTab extends StatelessWidget {
  const CategoriesTab({super.key});

  void _edit(BuildContext context, [Category? category]) => showPanel<void>(
        context,
        title: category?.name ?? S.category,
        builder: (_) => _CategoryForm(category),
      );

  @override
  Widget build(BuildContext context) => Loader<List<Category>>(
        load: context.read<AppState>().admin.categories,
        builder: (context, items, reload) => PageBody(
          onRefresh: reload,
          children: [
            for (final c in items)
              ListTile(
                onTap: () => _edit(context, c),
                leading: Icon(iconFor(c.icon), color: c.active ? context.tones.give : context.tones.muted),
                title: Text(c.name),
                subtitle: Text('${c.code} · ${c.description}'),
                trailing: const Icon(Icons.edit_outlined),
              ),
            const SizedBox(height: 12),
            OutlinedButton.icon(
              onPressed: () => _edit(context),
              icon: const Icon(Icons.add_rounded),
              label: const Text(S.add),
            ),
          ],
        ),
      );
}

class _CategoryForm extends StatefulWidget {
  const _CategoryForm(this.category);

  final Category? category;

  @override
  State<_CategoryForm> createState() => _CategoryFormState();
}

class _CategoryFormState extends State<_CategoryForm> {
  final _form = GlobalKey<FormState>();
  late final _code = TextEditingController(text: widget.category?.code);
  late final _name = TextEditingController(text: widget.category?.name);
  late final _text = TextEditingController(text: widget.category?.description);
  late final _order = TextEditingController(text: '${widget.category?.sortOrder ?? 100}');
  late String _icon = widget.category?.icon ?? 'box';
  late bool _perishable = widget.category?.perishable ?? false;
  late bool _usesCondition = widget.category?.usesCondition ?? true;
  late bool _active = widget.category?.active ?? true;

  @override
  void dispose() {
    for (final c in [_code, _name, _text, _order]) {
      c.dispose();
    }
    super.dispose();
  }

  Future<void> _save() async {
    if (!_form.currentState!.validate()) return;
    final state = context.read<AppState>();
    final done = await attempt(context, () async {
      await state.admin.saveCategory({
        'code': _code.text.trim(),
        'name': _name.text.trim(),
        'description': _text.text.trim(),
        'icon': _icon,
        'perishable': _perishable,
        'uses_condition': _usesCondition,
        'active': _active,
        'sort_order': int.parse(_order.text),
      }, id: widget.category?.id);
      await state.refresh();
      state.touch();
    }, success: S.saved);
    if (done && mounted) Navigator.pop(context);
  }

  @override
  Widget build(BuildContext context) {
    const gap = SizedBox(height: 12);
    return Form(
      key: _form,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          TextFormField(
            controller: _code,
            decoration: const InputDecoration(labelText: S.codeField, hintText: 'TOY'),
            validator: (v) => RegExp(r'^[A-Z][A-Z0-9_]{1,23}$').hasMatch(v ?? '') ? null : 'A-Z, 0-9, _',
          ),
          gap,
          TextFormField(
            controller: _name,
            decoration: const InputDecoration(labelText: S.name),
            validator: validateName,
          ),
          gap,
          TextFormField(controller: _text, decoration: const InputDecoration(labelText: S.description)),
          gap,
          TextFormField(
            controller: _order,
            keyboardType: TextInputType.number,
            decoration: const InputDecoration(labelText: S.sortOrder),
            validator: (v) => int.tryParse(v ?? '') == null ? S.invalidNumber : null,
          ),
          gap,
          const Text(S.iconField),
          Wrap(
            children: [
              for (final name in categoryIcons)
                IconButton(
                  isSelected: _icon == name,
                  onPressed: () => setState(() => _icon = name),
                  style: IconButton.styleFrom(backgroundColor: _icon == name ? context.tones.giveSoft : null),
                  icon: Icon(iconFor(name)),
                ),
            ],
          ),
          SwitchListTile(
            contentPadding: EdgeInsets.zero,
            title: const Text(S.perishable),
            value: _perishable,
            onChanged: (v) => setState(() => _perishable = v),
          ),
          SwitchListTile(
            contentPadding: EdgeInsets.zero,
            title: const Text(S.usesCondition),
            value: _usesCondition,
            onChanged: (v) => setState(() => _usesCondition = v),
          ),
          SwitchListTile(
            contentPadding: EdgeInsets.zero,
            title: const Text(S.activeField),
            value: _active,
            onChanged: (v) => setState(() => _active = v),
          ),
          gap,
          BusyButton(label: S.save, onPressed: _save),
        ],
      ),
    );
  }
}

class SafePointsTab extends StatelessWidget {
  const SafePointsTab({super.key});

  void _edit(BuildContext context, [SafePoint? point]) => showPanel<void>(
        context,
        title: point?.name ?? S.adminPoints,
        builder: (_) => _SafePointForm(point),
      );

  @override
  Widget build(BuildContext context) => Loader<List<SafePoint>>(
        load: context.read<AppState>().admin.safePoints,
        builder: (context, items, reload) => PageBody(
          onRefresh: reload,
          children: [
            for (final p in items)
              ListTile(
                onTap: () => _edit(context, p),
                leading: Icon(iconFor(p.type), color: p.active ? context.tones.give : context.tones.muted),
                title: Text(p.name),
                subtitle: Text('${p.address}, ${p.district}, ${p.city}'),
                trailing: const Icon(Icons.edit_outlined),
              ),
            const SizedBox(height: 12),
            OutlinedButton.icon(
              onPressed: () => _edit(context),
              icon: const Icon(Icons.add_rounded),
              label: const Text(S.add),
            ),
          ],
        ),
      );
}

class _SafePointForm extends StatefulWidget {
  const _SafePointForm(this.point);

  final SafePoint? point;

  @override
  State<_SafePointForm> createState() => _SafePointFormState();
}

class _SafePointFormState extends State<_SafePointForm> {
  final _form = GlobalKey<FormState>();
  late final _name = TextEditingController(text: widget.point?.name);
  late final _district = TextEditingController(text: widget.point?.district);
  late final _address = TextEditingController(text: widget.point?.address);
  late String _type = widget.point?.type ?? 'POLICE';
  late String? _city = widget.point?.city;
  late bool _active = widget.point?.active ?? true;
  late LatLng? _point = widget.point == null ? null : LatLng(widget.point!.latitude, widget.point!.longitude);

  @override
  void dispose() {
    _name.dispose();
    _district.dispose();
    _address.dispose();
    super.dispose();
  }

  Future<void> _save() async {
    if (!_form.currentState!.validate()) return;
    final point = _point;
    if (point == null) return toast(context, S.pickOnMap);
    final state = context.read<AppState>();
    final done = await attempt(context, () async {
      await state.admin.saveSafePoint({
        'name': _name.text.trim(),
        'type': _type,
        'city': _city,
        'district': _district.text.trim(),
        'address': _address.text.trim(),
        'latitude': point.latitude,
        'longitude': point.longitude,
        'active': _active,
      }, id: widget.point?.id);
      state.touch();
    }, success: S.saved);
    if (done && mounted) Navigator.pop(context);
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
            controller: _name,
            decoration: const InputDecoration(labelText: S.name),
            validator: (v) => (v ?? '').trim().length < 3 ? S.shortText : null,
          ),
          gap,
          DropdownButtonFormField<String>(
            initialValue: _type,
            decoration: const InputDecoration(labelText: S.typeField),
            items: [
              for (final e in meta.safePointTypes.entries) DropdownMenuItem(value: e.key, child: Text(e.value)),
            ],
            onChanged: (v) => _type = v ?? _type,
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
            decoration: const InputDecoration(labelText: S.district),
            validator: validateName,
          ),
          gap,
          TextFormField(
            controller: _address,
            decoration: const InputDecoration(labelText: S.addressField),
            validator: (v) => (v ?? '').trim().length < 3 ? S.shortText : null,
          ),
          gap,
          const Text(S.pickOnMap),
          const SizedBox(height: 8),
          SizedBox(
            height: 240,
            child: MapBox(
              center: _point ?? LatLng(meta.latitude, meta.longitude),
              onPick: (p) => setState(() => _point = p),
              pins: [if (_point != null) MapPin(_point!, icon: iconFor(_type), color: Brand.green)],
            ),
          ),
          SwitchListTile(
            contentPadding: EdgeInsets.zero,
            title: const Text(S.activeField),
            value: _active,
            onChanged: (v) => setState(() => _active = v),
          ),
          BusyButton(label: S.save, onPressed: _save),
        ],
      ),
    );
  }
}
