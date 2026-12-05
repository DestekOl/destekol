import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:image_picker/image_picker.dart';
import 'package:provider/provider.dart';

import '../../config/app_config.dart';
import '../../config/strings.dart';
import '../../core/app_state.dart';
import '../../core/icons.dart';
import '../../core/photo_picker.dart';
import '../../models/account.dart';
import '../../models/listing.dart';
import '../../theme/app_theme.dart';
import '../../widgets/common.dart';
import '../../widgets/loader.dart';
import '../profile/address_form.dart';
import 'listing_page.dart';
import 'tag_editor.dart';

/// Yeni ilan ve ilan düzenleme. Düzenlemede tür, kategori ve adres sunucuda sabit olduğu için gösterilmez.
class ListingFormPage extends StatelessWidget {
  const ListingFormPage({super.key, this.listingId, this.offer = true});

  final int? listingId;
  final bool offer;

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    final id = listingId;
    final Widget body;
    if (id != null) {
      body = Loader<Listing>(
        load: () => state.listings.get(id),
        builder: (_, listing, _) => _ListingForm(key: ValueKey(id), listing: listing, offer: listing.isOffer),
      );
    } else if (state.me != null && !state.me!.canTransact) {
      body = EmptyState(
        icon: Icons.verified_user_outlined,
        title: S.verification,
        text: S.verificationText,
        action: S.verification,
        onAction: () => context.push('/verify'),
      );
    } else {
      body = _ListingForm(key: ValueKey(offer), offer: offer);
    }
    return Scaffold(
      appBar: AppBar(title: Text(id == null ? S.newListing : S.editListing)),
      body: body,
    );
  }
}

class _ListingForm extends StatefulWidget {
  const _ListingForm({super.key, this.listing, required this.offer});

  final Listing? listing;
  final bool offer;

  @override
  State<_ListingForm> createState() => _ListingFormState();
}

class _ListingFormState extends State<_ListingForm> {
  final _form = GlobalKey<FormState>();
  late final _title = TextEditingController(text: widget.listing?.title);
  late final _description = TextEditingController(text: widget.listing?.description);
  late bool _offer = widget.offer;
  late String? _category = widget.listing?.category;
  late String? _condition = widget.listing?.condition;
  late int _quantity = widget.listing?.total ?? 1;
  late bool _unlimited = widget.listing?.unlimited ?? false;
  late List<Tag> _tags = [...?widget.listing?.tags];
  List<Address>? _addresses;
  int? _address;
  bool _hygiene = false;
  Uint8List? _photo;

  bool get _isNew => widget.listing == null;

  @override
  void initState() {
    super.initState();
    if (_isNew) _loadAddresses();
  }

  @override
  void dispose() {
    _title.dispose();
    _description.dispose();
    super.dispose();
  }

  Future<void> _loadAddresses() async {
    final state = context.read<AppState>();
    await attempt(context, () async {
      final list = await state.accounts.addresses();
      if (!mounted) return;
      setState(() {
        _addresses = list;
        if (list.isNotEmpty && _address == null) {
          _address = list.firstWhere((a) => a.isDefault, orElse: () => list.first).id;
        }
      });
    });
  }

  Future<void> _addAddress() async {
    final added = await showAddressForm(context);
    if (added == null || !mounted) return;
    setState(() {
      _addresses = [...?_addresses, added];
      _address = added.id;
    });
  }

  Future<void> _pickPhoto(ImageSource source) async {
    final bytes = await pickPhotoBytes(source);
    if (bytes != null && mounted) setState(() => _photo = bytes);
  }

  bool get _usesCondition => context.read<AppState>().meta.category(_category ?? '')?.usesCondition ?? true;
  bool get _perishable => context.read<AppState>().meta.category(_category ?? '')?.perishable ?? false;

  Future<void> _submit() async {
    if (!_form.currentState!.validate()) return;
    if (_category == null) return toast(context, S.pickCategory);
    if (_isNew && _address == null) return toast(context, S.pickAddressFirst);
    if (_isNew && _offer && _perishable && !_hygiene) return toast(context, S.hygieneNeeded);
    final state = context.read<AppState>();
    final router = GoRouter.of(context);
    Listing? saved;
    final ok = await attempt(context, () async => saved = await _save(state));
    if (!ok || saved == null) return;
    final photo = _photo;
    var message = !_isNew
        ? S.saved
        : saved!.reviewStatus == 'PENDING'
            ? S.sentToReview
            : S.published;
    if (photo != null && mounted) {
      final uploaded = await attempt(context, () => state.listings.uploadPhoto(saved!.id, photo));
      if (!uploaded) message = S.photoFailed;
    }
    if (mounted) toast(context, message);
    state.touch();
    router.go('/listing/${saved!.id}');
  }

  Future<Listing> _save(AppState state) {
    final common = {
      'title': _title.text.trim(),
      'description': _description.text.trim(),
      'condition': _usesCondition ? _condition : null,
      'quantity': _quantity,
      'tags': [for (final t in _tags) t.toJson()],
    };
    if (!_isNew) return state.listings.update(widget.listing!.id, common);
    return state.listings.create({
      ...common,
      // Sınırsız adet yalnız bağış ilanında olur; ihtiyaç ilanına geçilmişse bayrak gönderilmez.
      'unlimited': _offer && _unlimited,
      'kind': _offer ? 'OFFER' : 'NEED',
      'category': _category,
      'address_id': _address,
      'hygiene_confirmed': _hygiene,
    });
  }

  @override
  Widget build(BuildContext context) {
    final meta = context.watch<AppState>().meta;
    const gap = SizedBox(height: 18);
    return Form(
      key: _form,
      child: PageBody(
        width: AppConfig.formWidth,
        children: [
          if (_isNew) ...[
            SegmentedButton<bool>(
              segments: const [
                ButtonSegment(value: true, label: Text(S.giveTitle), icon: Icon(Icons.volunteer_activism_rounded)),
                ButtonSegment(value: false, label: Text(S.needTitle), icon: Icon(Icons.back_hand_rounded)),
              ],
              selected: {_offer},
              showSelectedIcon: false,
              onSelectionChanged: (v) => setState(() => _offer = v.first),
              style: SegmentedButton.styleFrom(
                minimumSize: const Size(0, 52),
                selectedBackgroundColor: _offer ? Brand.navy : Brand.orange,
                selectedForegroundColor: _offer ? Colors.white : const Color(0xFF2B1603),
              ),
            ),
            gap,
            Text(S.category, style: context.text.titleMedium),
            const SizedBox(height: 8),
            Wrap(
              spacing: 8,
              runSpacing: 8,
              children: [
                for (final c in meta.categories)
                  ChoiceChip(
                    avatar: Icon(iconFor(c.icon), size: 18, color: context.tones.give),
                    label: Text(c.name),
                    selected: _category == c.code,
                    onSelected: (_) => setState(() => _category = c.code),
                  ),
              ],
            ),
            gap,
          ],
          TextFormField(
            controller: _title,
            maxLength: 120,
            decoration: const InputDecoration(labelText: S.title, hintText: S.titleHint),
            validator: (v) => (v ?? '').trim().length < 3 ? S.shortText : null,
          ),
          const SizedBox(height: 6),
          TextFormField(
            controller: _description,
            maxLength: 2000,
            minLines: 3,
            maxLines: 8,
            decoration: const InputDecoration(labelText: S.description),
          ),
          const SizedBox(height: 6),
          // Sınırsız seçeneği yalnız yeni bağış ilanında görünür: ilanın sınırsızlığı sonradan değişmez, ihtiyaç ilanı
          // sabit adetlidir. Açıkken adet seçici gizlenir (sunucu adedi yok sayar).
          if (_offer && _isNew)
            SwitchListTile(
              contentPadding: EdgeInsets.zero,
              title: const Text(S.unlimited),
              value: _unlimited,
              onChanged: (v) => setState(() => _unlimited = v),
            ),
          if (!(_offer && _unlimited))
            QuantityField(value: _quantity, max: 100, onChanged: (v) => setState(() => _quantity = v)),
          if (_usesCondition) ...[
            gap,
            DropdownButtonFormField<String?>(
              initialValue: _condition,
              decoration: const InputDecoration(labelText: S.condition),
              items: [
                const DropdownMenuItem(child: Text(S.conditionAny)),
                for (final e in meta.conditions.entries) DropdownMenuItem(value: e.key, child: Text(e.value)),
              ],
              onChanged: (v) => setState(() => _condition = v),
            ),
          ],
          gap,
          TagEditor(
            tags: _tags,
            category: _category,
            limit: meta.maxTags,
            onChanged: (v) => setState(() => _tags = v),
          ),
          gap,
          _photoPicker(context),
          if (_isNew) ...[
            gap,
            _addressPicker(context),
            if (_offer && _perishable) ...[
              const SizedBox(height: 10),
              CheckboxListTile(
                value: _hygiene,
                onChanged: (v) => setState(() => _hygiene = v ?? false),
                controlAffinity: ListTileControlAffinity.leading,
                title: const Text(S.hygiene),
              ),
            ],
          ],
          const SizedBox(height: 24),
          BusyButton(
            label: _isNew ? S.publish : S.save,
            icon: Icons.check_rounded,
            onPressed: _submit,
          ),
        ],
      ),
    );
  }

  Widget _photoPicker(BuildContext context) {
    final old = context.read<AppState>().client.photoUrl(widget.listing?.photoPath);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text('${S.photo} (${S.optional})', style: context.text.titleMedium),
        const SizedBox(height: 8),
        if (_photo != null || old != null)
          Padding(
            padding: const EdgeInsets.only(bottom: 10),
            child: ClipRRect(
              borderRadius: BorderRadius.circular(12),
              child: _photo != null
                  ? Image.memory(_photo!, height: 180, fit: BoxFit.cover)
                  : Image.network(old!, height: 180, fit: BoxFit.cover),
            ),
          ),
        Wrap(
          spacing: 10,
          runSpacing: 10,
          children: [
            OutlinedButton.icon(
              onPressed: () => _pickPhoto(ImageSource.gallery),
              icon: const Icon(Icons.image_outlined),
              label: const Text(S.pickPhoto),
            ),
            if (ImagePicker().supportsImageSource(ImageSource.camera))
              OutlinedButton.icon(
                onPressed: () => _pickPhoto(ImageSource.camera),
                icon: const Icon(Icons.photo_camera_outlined),
                label: const Text(S.takePhoto),
              ),
          ],
        ),
      ],
    );
  }

  Widget _addressPicker(BuildContext context) {
    final list = _addresses;
    if (list == null) return const LinearProgressIndicator();
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(S.pickAddress, style: context.text.titleMedium),
        const SizedBox(height: 8),
        if (list.isEmpty)
          Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: Text(S.addressNeeded, style: TextStyle(color: context.tones.muted)),
          ),
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [
            for (final a in list)
              ChoiceChip(
                avatar: const Icon(Icons.place_outlined, size: 18),
                label: Text('${a.title} · ${a.summary}'),
                selected: _address == a.id,
                onSelected: (_) => setState(() => _address = a.id),
              ),
            ActionChip(
              avatar: const Icon(Icons.add_rounded, size: 18),
              label: const Text(S.newAddress),
              onPressed: _addAddress,
            ),
          ],
        ),
      ],
    );
  }
}
