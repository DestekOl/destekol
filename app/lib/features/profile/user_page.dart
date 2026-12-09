import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';

import '../../config/app_config.dart';
import '../../config/strings.dart';
import '../../core/app_state.dart';
import '../../core/format.dart';
import '../../core/icons.dart';
import '../../models/listing.dart';
import '../../models/meta.dart';
import '../../models/trust.dart';
import '../../theme/app_theme.dart';
import '../../widgets/common.dart';
import '../../widgets/loader.dart';
import '../listings/listing_card.dart';
import '../listings/report_panel.dart';
import 'stat_row.dart';

/// Herkese açık profil: güven işaretleri, rozetler, yorumlar ve yayındaki ilanlar.
class UserPage extends StatelessWidget {
  const UserPage({super.key, required this.id});

  final int id;

  Future<(Profile, ListingPage)> _load(AppState state) async => (
        await state.community.profile(id),
        await state.listings.search(const ListingFilter(), limit: AppConfig.pageSize, ownerId: id),
      );

  @override
  Widget build(BuildContext context) {
    final state = context.read<AppState>();
    return Scaffold(
      appBar: AppBar(leading: BackButton(onPressed: () => context.canPop() ? context.pop() : context.go('/'))),
      body: Loader(
        load: () => _load(state),
        builder: (context, data, reload) {
          final (p, page) = data;
          final tones = context.tones;
          return PageBody(
            onRefresh: reload,
            width: 900,
            children: [
              Row(
                children: [
                  Avatar(p.name, size: 76, organization: p.isOrganization, path: p.avatarPath),
                  const SizedBox(width: 18),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(p.name, style: context.text.headlineMedium),
                        const SizedBox(height: 6),
                        Wrap(
                          spacing: 6,
                          runSpacing: 6,
                          children: [
                            if (p.isAdmin) const AdminBadge(),
                            if (p.isOrganization) Pill(S.corporate, color: tones.give, background: tones.giveSoft),
                            if (p.identityVerified)
                              Pill(S.identityVerified, color: tones.done, background: tones.doneSoft),
                            if (p.eduVerified) Pill(S.student, color: tones.done, background: tones.doneSoft),
                          ],
                        ),
                        const SizedBox(height: 4),
                        Text(
                          '${S.memberSince}: ${Format.day(p.memberSince)}',
                          style: TextStyle(color: tones.muted),
                        ),
                      ],
                    ),
                  ),
                  if (state.me?.id != p.id)
                    IconButton(
                      tooltip: S.report,
                      icon: const Icon(Icons.flag_outlined),
                      onPressed: () {
                        if (requireLogin(context)) showReport(context, type: 'USER', id: p.id);
                      },
                    ),
                ],
              ),
              const SizedBox(height: 20),
              StatRow([
                (S.points, '${p.points}'),
                (S.given, '${p.given}'),
                (S.received, '${p.received}'),
                ('${p.ratingCount} ${S.ratings.toLowerCase()}', Format.rating(p.average)),
              ]),
              const SectionTitle(S.badges),
              if (p.badges.isEmpty)
                Text(S.noBadges, style: TextStyle(color: tones.muted))
              else
                Wrap(
                  spacing: 10,
                  runSpacing: 10,
                  children: [for (final code in p.badges) _Badge(state.meta.badges[code], code)],
                ),
              if (page.items.isNotEmpty) ...[
                const SectionTitle(S.listingsOf),
                ListingGrid(page.items),
              ],
              const SectionTitle(S.recentRatings),
              if (p.ratings.isEmpty) Text(S.noRatings, style: TextStyle(color: tones.muted)),
              for (final r in p.ratings)
                Padding(
                  padding: const EdgeInsets.only(bottom: 10),
                  child: Card(
                    child: ListTile(
                      title: Row(
                        children: [
                          Expanded(child: Text(r.raterName)),
                          Stars(r.score),
                        ],
                      ),
                      subtitle: Text([if (r.comment.isNotEmpty) r.comment, Format.ago(r.createdAt)].join('\n')),
                    ),
                  ),
                ),
            ],
          );
        },
      ),
    );
  }
}

class _Badge extends StatelessWidget {
  const _Badge(this.item, this.code);

  final CatalogItem? item;
  final String code;

  @override
  Widget build(BuildContext context) => Tooltip(
        message: item?.text ?? '',
        child: Chip(
          avatar: Icon(iconFor(item?.icon), color: Brand.orange),
          label: Text(item?.label ?? code),
        ),
      );
}
