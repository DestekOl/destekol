import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';

import '../../config/strings.dart';
import '../../core/app_state.dart';
import '../../models/listing.dart';
import '../../theme/app_theme.dart';
import '../../widgets/common.dart';
import '../../widgets/loader.dart';
import '../shell/app_shell.dart';
import 'listing_card.dart';

/// Kullanıcının kendi ilanları ve haftalık başvuru hakkı.
class MinePage extends StatelessWidget {
  const MinePage({super.key});

  Future<(List<Listing>, QuotaState)> _load(AppState state) async =>
      (await state.listings.mine(), await state.listings.quota());

  @override
  Widget build(BuildContext context) {
    final state = context.read<AppState>();
    return Scaffold(
      appBar: AppBar(
        title: const Text(S.myListings),
        actions: const [InboxButton(), SizedBox(width: 8)],
      ),
      body: Loader(
        load: () => _load(state),
        builder: (context, data, reload) {
          final (items, quota) = data;
          return PageBody(
            onRefresh: reload,
            children: [
              Text(
                quota.request.unlimited
                    ? S.quotaUnlimited(S.actionRequest)
                    : S.quotaLeft(S.actionRequest, quota.request.remaining!, quota.request.limit!, quota.request.days),
                style: TextStyle(color: context.tones.muted),
              ),
              // Bağış hakkı yalnız sınırlıysa gösterilir (varsayılan sınırsızdır, sayaç gürültü olur).
              if (!quota.donation.unlimited)
                Text(
                  S.quotaLeft(S.actionDonation, quota.donation.remaining!, quota.donation.limit!, quota.donation.days),
                  style: TextStyle(color: context.tones.muted),
                ),
              const SizedBox(height: 16),
              if (items.isEmpty)
                EmptyState(
                  icon: Icons.inventory_2_outlined,
                  title: S.noMine,
                  text: S.noMineHint,
                  action: S.navNew,
                  onAction: () => context.go('/new'),
                )
              else
                ListingGrid(items, showStatus: true),
            ],
          );
        },
      ),
    );
  }
}
