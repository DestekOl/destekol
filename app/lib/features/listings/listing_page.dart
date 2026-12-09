import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:go_router/go_router.dart';
import 'package:latlong2/latlong.dart';
import 'package:provider/provider.dart';

import '../../config/strings.dart';
import '../../core/app_state.dart';
import '../../core/format.dart';
import '../../core/icons.dart';
import '../../models/listing.dart';
import '../../models/request.dart';
import '../../theme/app_theme.dart';
import '../../widgets/common.dart';
import '../../widgets/loader.dart';
import '../../widgets/map_box.dart';
import '../requests/request_tile.dart';
import 'listing_card.dart';
import 'report_panel.dart';

/// İlan ayrıntısı. Sahibine gelen talepleri, başkasına talep düğmesini gösterir.
class ListingPageView extends StatelessWidget {
  const ListingPageView({super.key, required this.id});

  final int id;

  /// İlan, benim bu ilandaki talebim ve (sahibiysem) gelen talepler birlikte yüklenir.
  Future<(Listing, SupportRequest?, List<SupportRequest>)> _load(AppState state) async {
    final listing = await state.listings.get(id);
    if (!state.signedIn) return (listing, null, const <SupportRequest>[]);
    if (listing.isMine) {
      return (listing, null, await state.requests.list(direction: 'incoming', listingId: id));
    }
    return (listing, await state.requests.mineFor(id), const <SupportRequest>[]);
  }

  @override
  Widget build(BuildContext context) {
    final state = context.read<AppState>();
    return Scaffold(
      appBar: AppBar(
        leading: BackButton(onPressed: () => context.canPop() ? context.pop() : context.go('/')),
      ),
      body: Loader(
        load: () => _load(state),
        builder: (context, data, reload) {
          final (listing, request, incoming) = data;
          return PageBody(
            onRefresh: reload,
            children: [
              LayoutBuilder(
                builder: (context, box) {
                  final photo = _Photo(listing);
                  final info = _Details(listing, request);
                  if (box.maxWidth < 820) {
                    return Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [photo, const SizedBox(height: 20), info],
                    );
                  }
                  return Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Expanded(flex: 11, child: photo),
                      const SizedBox(width: 32),
                      Expanded(flex: 10, child: info),
                    ],
                  );
                },
              ),
              if (listing.isMine && incoming.isNotEmpty) ...[
                const SectionTitle(S.incoming),
                for (final r in incoming)
                  Padding(padding: const EdgeInsets.only(bottom: 10), child: RequestTile(r)),
              ],
            ],
          );
        },
      ),
    );
  }
}

class _Photo extends StatelessWidget {
  const _Photo(this.listing);

  final Listing listing;

  @override
  Widget build(BuildContext context) {
    final point = LatLng(listing.latitude, listing.longitude);
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        ClipRRect(
          borderRadius: BorderRadius.circular(AppTheme.radius),
          child: AspectRatio(
            aspectRatio: 4 / 3,
            child: ListingPhoto(
              path: listing.photoPath,
              category: listing.category,
              offer: listing.isOffer,
              iconSize: 88,
            ),
          ),
        ),
        const SizedBox(height: 16),
        SizedBox(
          height: 200,
          child: MapBox(
            center: point,
            pins: [
              MapPin(
                point,
                icon: iconFor(context.read<AppState>().meta.category(listing.category)?.icon),
                color: listing.isOffer ? Brand.navy : Brand.orange,
              ),
            ],
          ),
        ),
        const SizedBox(height: 6),
        Text(
          [
            '${listing.district}, ${listing.city}',
            if (listing.distanceKm != null) S.kmAway(listing.distanceKm!),
            if (listing.approximate) S.approximate,
          ].join(' · '),
          style: TextStyle(color: context.tones.muted),
        ),
      ],
    );
  }
}

class _Details extends StatelessWidget {
  const _Details(this.listing, this.request);

  final Listing listing;
  final SupportRequest? request;

  @override
  Widget build(BuildContext context) {
    final meta = context.read<AppState>().meta;
    final facts = [
      (S.category, listing.categoryName),
      (S.quantity, S.stock(listing.remaining, listing.total, unlimited: listing.unlimited)),
      if (listing.condition != null) (S.condition, meta.conditions[listing.condition] ?? listing.condition!),
      (S.expiresAt, Format.day(listing.expiresAt)),
    ];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [
            Pill.kind(context, offer: listing.isOffer),
            if (listing.isMine || !listing.isOpen) listingStatusPill(context, listing),
            if (listing.hygieneConfirmed)
              Pill(
                S.hygieneOk,
                color: context.tones.done,
                background: context.tones.doneSoft,
                icon: Icons.check_rounded,
              ),
          ],
        ),
        const SizedBox(height: 12),
        Text(listing.title, style: context.text.headlineMedium),
        if (listing.reviewNote != null || listing.statusReason != null) ...[
          const SizedBox(height: 8),
          Text(
            listing.statusReason ?? listing.reviewNote!,
            style: TextStyle(color: context.colors.error),
          ),
        ],
        const SizedBox(height: 12),
        Text(
          listing.description.isEmpty ? S.noDescription : listing.description,
          style: context.text.bodyLarge?.copyWith(
            color: listing.description.isEmpty ? context.tones.muted : null,
          ),
        ),
        const SizedBox(height: 18),
        for (final (label, value) in facts)
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 5),
            child: Row(
              children: [
                SizedBox(width: 120, child: Text(label, style: TextStyle(color: context.tones.muted))),
                Expanded(child: Text(value, style: const TextStyle(fontWeight: FontWeight.w500))),
              ],
            ),
          ),
        if (listing.tags.isNotEmpty) ...[
          const SizedBox(height: 10),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [for (final t in listing.tags) Chip(label: Text('${t.key}: ${t.value}'))],
          ),
        ],
        const SizedBox(height: 20),
        _OwnerCard(listing.owner),
        const SizedBox(height: 20),
        _Actions(listing, request),
      ],
    );
  }
}

class _OwnerCard extends StatelessWidget {
  const _OwnerCard(this.owner);

  final Owner owner;

  @override
  Widget build(BuildContext context) => Card(
        child: ListTile(
          onTap: () => context.push('/user/${owner.id}'),
          leading: Avatar(owner.name, organization: owner.isOrganization, path: owner.avatarPath),
          title: Wrap(
            spacing: 8,
            runSpacing: 4,
            crossAxisAlignment: WrapCrossAlignment.center,
            children: [
              Text(owner.name, style: context.text.titleMedium),
              if (owner.isAdmin) const AdminBadge(),
            ],
          ),
          subtitle: Text(
            [
              S.owner,
              if (owner.identityVerified) S.identityVerified,
              if (owner.eduVerified) S.student,
              '${owner.points} ${S.points.toLowerCase()}',
            ].join(' · '),
          ),
          trailing: const Icon(Icons.chevron_right_rounded),
        ),
      );
}

class _Actions extends StatelessWidget {
  const _Actions(this.listing, this.request);

  final Listing listing;
  final SupportRequest? request;

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    if (listing.isMine) return _ownerActions(context, state);
    final open = request != null && !request!.isOver && !request!.isDelivered;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        if (open)
          FilledButton.icon(
            onPressed: () => context.push('/requests/${request!.id}'),
            icon: const Icon(Icons.handshake_rounded),
            label: const Text(S.myRequest),
          )
        else if (listing.isOpen)
          _requestButton(context, state),
        const SizedBox(height: 6),
        TextButton.icon(
          onPressed: () {
            if (requireLogin(context)) showReport(context, type: 'LISTING', id: listing.id);
          },
          icon: const Icon(Icons.flag_outlined, size: 18),
          label: const Text(S.report),
        ),
      ],
    );
  }

  Widget _requestButton(BuildContext context, AppState state) {
    if (!state.signedIn) {
      return FilledButton(onPressed: () => requireLogin(context), child: const Text(S.loginToRequest));
    }
    if (!state.me!.canTransact) {
      return FilledButton(onPressed: () => context.push('/verify'), child: const Text(S.verifyToRequest));
    }
    return FilledButton.icon(
      style: listing.isOffer
          ? null
          : FilledButton.styleFrom(backgroundColor: Brand.orange, foregroundColor: const Color(0xFF2B1603)),
      onPressed: () => showPanel<void>(
        context,
        title: listing.isOffer ? S.requestOffer : S.requestNeed,
        builder: (_) => _RequestForm(listing),
      ),
      icon: Icon(listing.isOffer ? Icons.back_hand_rounded : Icons.volunteer_activism_rounded),
      label: Text(listing.isOffer ? S.requestOffer : S.requestNeed),
    );
  }

  Widget _ownerActions(BuildContext context, AppState state) {
    final editable = listing.status == 'ACTIVE' || listing.status == 'EXHAUSTED';
    if (!editable) return const SizedBox.shrink();
    return Row(
      children: [
        if (listing.status == 'ACTIVE') ...[
          Expanded(
            child: OutlinedButton.icon(
              onPressed: () => context.push('/edit/${listing.id}'),
              icon: const Icon(Icons.edit_outlined),
              label: const Text(S.edit),
            ),
          ),
          const SizedBox(width: 12),
        ],
        Expanded(
          child: BusyButton(
            label: S.closeListing,
            outlined: true,
            color: context.colors.error,
            onPressed: () async {
              if (!await confirm(context, title: S.closeListing, text: S.closeListingAsk) || !context.mounted) return;
              await attempt(context, () async {
                await state.listings.close(listing.id);
                state.touch();
              }, success: S.listingClosed);
            },
          ),
        ),
      ],
    );
  }
}

class _RequestForm extends StatefulWidget {
  const _RequestForm(this.listing);

  final Listing listing;

  @override
  State<_RequestForm> createState() => _RequestFormState();
}

class _RequestFormState extends State<_RequestForm> {
  final _note = TextEditingController();
  int _quantity = 1;

  @override
  void dispose() {
    _note.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final state = context.read<AppState>();
    final router = GoRouter.of(context);
    SupportRequest? created;
    final done = await attempt(
      context,
      () async => created = await state.requests.create(widget.listing.id, _quantity, _note.text.trim()),
      success: widget.listing.isOffer ? S.requestSent : S.helpSent,
    );
    if (!done || !mounted) return;
    Navigator.pop(context);
    state.touch();
    await router.push('/requests/${created!.id}');
  }

  @override
  Widget build(BuildContext context) => Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text(widget.listing.title, style: context.text.titleMedium),
          const SizedBox(height: 16),
          QuantityField(
            value: _quantity,
            max: widget.listing.remaining,
            onChanged: (v) => setState(() => _quantity = v),
          ),
          const SizedBox(height: 16),
          TextField(
            controller: _note,
            maxLines: 3,
            maxLength: 500,
            decoration: const InputDecoration(labelText: S.requestNote, hintText: S.requestNoteHint),
          ),
          const SizedBox(height: 12),
          BusyButton(label: widget.listing.isOffer ? S.requestOffer : S.requestNeed, onPressed: _submit),
        ],
      );
}

/// Eksi/artı düğmeli adet seçici. Ortadaki sayıya dokunulup değer elle de yazılabilir.
class QuantityField extends StatefulWidget {
  const QuantityField({super.key, required this.value, required this.max, required this.onChanged, this.min = 1});

  final int value, min, max;
  final ValueChanged<int> onChanged;

  @override
  State<QuantityField> createState() => _QuantityFieldState();
}

class _QuantityFieldState extends State<QuantityField> {
  /// Alanda görünen yazı; düğmelerle değer değişince yeniden eşitlenir.
  late final _controller = TextEditingController(text: '${widget.value}');
  final _focus = FocusNode();

  @override
  void initState() {
    super.initState();
    // Odak kaybında yarım kalan girdiyi sınıra çeker ya da son geçerli değere döndürür.
    _focus.addListener(() {
      if (!_focus.hasFocus) _commit();
    });
  }

  @override
  void didUpdateWidget(QuantityField old) {
    super.didUpdateWidget(old);
    // Eksi/artı düğmesi ya da dışarıdan gelen değer, yazılmakta olan sayıyı ezmeden alana yansır.
    if (int.tryParse(_controller.text) != widget.value && widget.value != old.value) _show(widget.value);
  }

  @override
  void dispose() {
    _controller.dispose();
    _focus.dispose();
    super.dispose();
  }

  void _show(int v) => _controller.value = TextEditingValue(
        text: '$v',
        selection: TextSelection.collapsed(offset: '$v'.length),
      );

  /// Yazarken aralık içindeki sayılar anında uygulanır; aralık dışı ya da boş girdi odak kaybını bekler.
  void _typed(String text) {
    final v = int.tryParse(text);
    if (v != null && v >= widget.min && v <= widget.max && v != widget.value) widget.onChanged(v);
  }

  /// Girdiyi [min, max] aralığına sıkıştırır; boşsa son geçerli değere döner.
  void _commit() {
    final v = int.tryParse(_controller.text);
    final fixed = v == null ? widget.value : v.clamp(widget.min, widget.max);
    _show(fixed);
    if (fixed != widget.value) widget.onChanged(fixed);
  }

  @override
  Widget build(BuildContext context) => Row(
        children: [
          Text(S.quantity, style: context.text.titleMedium),
          const Spacer(),
          IconButton.outlined(
            onPressed: widget.value > widget.min ? () => widget.onChanged(widget.value - 1) : null,
            icon: const Icon(Icons.remove_rounded),
          ),
          SizedBox(
            width: 72,
            child: TextField(
              controller: _controller,
              focusNode: _focus,
              textAlign: TextAlign.center,
              style: context.text.headlineSmall,
              keyboardType: TextInputType.number,
              inputFormatters: [FilteringTextInputFormatter.digitsOnly, LengthLimitingTextInputFormatter(4)],
              decoration: const InputDecoration(isDense: true, border: InputBorder.none),
              onChanged: _typed,
              onSubmitted: (_) => _commit(),
              onTapOutside: (_) => _focus.unfocus(),
            ),
          ),
          IconButton.outlined(
            onPressed: widget.value < widget.max ? () => widget.onChanged(widget.value + 1) : null,
            icon: const Icon(Icons.add_rounded),
          ),
        ],
      );
}
