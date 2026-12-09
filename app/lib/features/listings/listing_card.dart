import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../config/strings.dart';
import '../../models/listing.dart';
import '../../theme/app_theme.dart';
import '../../widgets/common.dart';

/// İlanları ekran genişliğine göre satır (telefon) ya da ızgara (geniş) olarak dizer.
class ListingGrid extends StatelessWidget {
  const ListingGrid(this.items, {super.key, this.showStatus = false});

  final List<Listing> items;
  final bool showStatus;

  @override
  Widget build(BuildContext context) => LayoutBuilder(
        builder: (context, box) {
          if (box.maxWidth < 560) {
            return Column(
              children: [
                for (final l in items)
                  Padding(
                    padding: const EdgeInsets.only(bottom: 12),
                    child: _Frame(listing: l, child: _RowCard(l, showStatus: showStatus)),
                  ),
              ],
            );
          }
          final columns = (box.maxWidth / 280).floor().clamp(2, 5);
          const gap = 16.0;
          final width = (box.maxWidth - gap * (columns - 1)) / columns;
          return Wrap(
            spacing: gap,
            runSpacing: gap,
            children: [
              for (final l in items)
                SizedBox(
                  width: width,
                  height: 190 + MediaQuery.textScalerOf(context).scale(156),
                  child: _Frame(listing: l, child: _TileCard(l, showStatus: showStatus)),
                ),
            ],
          );
        },
      );
}

class _Frame extends StatelessWidget {
  const _Frame({required this.listing, required this.child});

  final Listing listing;
  final Widget child;

  @override
  Widget build(BuildContext context) => Card(
        child: InkWell(onTap: () => context.push('/listing/${listing.id}'), child: child),
      );
}

class _TileCard extends StatelessWidget {
  const _TileCard(this.listing, {required this.showStatus});

  final Listing listing;
  final bool showStatus;

  @override
  Widget build(BuildContext context) => Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Expanded(
            child: ListingPhoto(path: listing.photoPath, category: listing.category, offer: listing.isOffer),
          ),
          Container(height: 4, color: listing.isOffer ? Brand.navy : Brand.orange),
          Padding(
            padding: const EdgeInsets.all(14),
            child: _Info(listing, showStatus: showStatus),
          ),
        ],
      );
}

class _RowCard extends StatelessWidget {
  const _RowCard(this.listing, {required this.showStatus});

  final Listing listing;
  final bool showStatus;

  @override
  Widget build(BuildContext context) => SizedBox(
        // Yazı büyütülünce kart da uzar.
        height: MediaQuery.textScalerOf(context).scale(156),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            SizedBox(
              width: 112,
              child: ListingPhoto(
                path: listing.photoPath,
                category: listing.category,
                offer: listing.isOffer,
                iconSize: 36,
              ),
            ),
            Container(width: 4, color: listing.isOffer ? Brand.navy : Brand.orange),
            Expanded(
              child: Padding(padding: const EdgeInsets.all(12), child: _Info(listing, showStatus: showStatus)),
            ),
          ],
        ),
      );
}

class _Info extends StatelessWidget {
  const _Info(this.listing, {required this.showStatus});

  final Listing listing;
  final bool showStatus;

  @override
  Widget build(BuildContext context) {
    final muted = TextStyle(color: context.tones.muted, fontSize: 13);
    final distance = listing.distanceKm;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      mainAxisSize: MainAxisSize.min,
      children: [
        Row(
          children: [
            Flexible(
              child: showStatus ? listingStatusPill(context, listing) : Pill.kind(context, offer: listing.isOffer),
            ),
            const Spacer(),
            Text(S.stock(listing.remaining, listing.total, unlimited: listing.unlimited), style: muted),
          ],
        ),
        const SizedBox(height: 8),
        Text(listing.title, maxLines: 2, overflow: TextOverflow.ellipsis, style: context.text.titleMedium),
        const SizedBox(height: 4),
        Row(
          children: [
            Avatar(listing.owner.name, size: 18, organization: listing.owner.isOrganization, path: listing.owner.avatarPath),
            const SizedBox(width: 6),
            Flexible(child: Text(listing.owner.name, maxLines: 1, overflow: TextOverflow.ellipsis, style: muted)),
            if (listing.owner.isAdmin) ...[const SizedBox(width: 4), const AdminBadge(compact: true)],
            const Spacer(),
          ],
        ),
        Row(
          children: [
            Icon(Icons.place_outlined, size: 15, color: context.tones.muted),
            const SizedBox(width: 3),
            Expanded(
              child: Text(
                distance == null ? '${listing.district}, ${listing.city}' : '${listing.district} · ${S.kmAway(distance)}',
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: muted,
              ),
            ),
          ],
        ),
      ],
    );
  }
}

/// Yönetici onayı ile yaşam durumu iki ayrı sorudur; onay bekliyorsa önce o gösterilir.
Pill listingStatusPill(BuildContext context, Listing listing) {
  final tones = context.tones;
  if (listing.status == 'ACTIVE' && listing.reviewStatus == 'PENDING') {
    return Pill(S.pendingReview, color: tones.need, background: tones.needSoft);
  }
  if (listing.status == 'ACTIVE' && listing.reviewStatus == 'REJECTED') {
    return Pill(S.rejectedReview, color: context.colors.error, background: context.colors.surfaceContainer);
  }
  final (color, soft) = switch (listing.status) {
    'ACTIVE' => (tones.give, tones.giveSoft),
    'COMPLETED' => (tones.done, tones.doneSoft),
    'EXHAUSTED' => (tones.need, tones.needSoft),
    _ => (tones.muted, context.colors.surfaceContainer),
  };
  return Pill(S.listingStatus[listing.status] ?? listing.status, color: color, background: soft);
}
