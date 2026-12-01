import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../config/strings.dart';
import '../../core/api_client.dart';
import '../../core/app_state.dart';
import '../../core/format.dart';
import '../../models/trust.dart';
import '../../theme/app_theme.dart';
import '../../widgets/common.dart';
import '../../widgets/loader.dart';

class OverviewTab extends StatelessWidget {
  const OverviewTab({super.key});

  @override
  Widget build(BuildContext context) => Loader<Json>(
        load: context.read<AppState>().admin.overview,
        builder: (context, data, reload) {
          final users = data['users'] as Json;
          final numbers = <(String, Object?)>[
            (S.userCount, users['total']),
            (S.newThisWeek, users['new_this_week']),
            (S.organizations, users['organizations']),
            (S.deliveredWeek, data['delivered_this_week']),
            (S.waitingListings, data['listings_pending_review']),
            (S.waitingIdentity, users['identity_pending']),
            (S.openReports, data['open_reports']),
            (S.noShows, data['no_shows']),
          ];
          return PageBody(
            onRefresh: reload,
            children: [
              const SizedBox(height: 12),
              Wrap(
                spacing: 12,
                runSpacing: 12,
                children: [
                  for (final (label, value) in numbers)
                    SizedBox(
                      width: 168,
                      child: Card(
                        child: Padding(
                          padding: const EdgeInsets.all(16),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Text('${value ?? 0}', style: context.text.headlineMedium),
                              Text(label, style: TextStyle(color: context.tones.muted)),
                            ],
                          ),
                        ),
                      ),
                    ),
                ],
              ),
              const SectionTitle(S.byCategory),
              _Bars(data['active_by_category'] as Json, color: Brand.navy),
              const SectionTitle(S.deliveredByCategory),
              _Bars(data['delivered_by_category'] as Json, color: Brand.green),
            ],
          );
        },
      );
}

/// Yatay çubuklar; en büyük değer tam genişliktir.
class _Bars extends StatelessWidget {
  const _Bars(this.values, {required this.color});

  final Json values;
  final Color color;

  @override
  Widget build(BuildContext context) {
    final categories = context.read<AppState>().meta.categories;
    final numbers = {for (final c in categories) c.name: (values[c.code] as num? ?? 0).toInt()};
    final top = numbers.values.fold(1, (a, b) => a > b ? a : b);
    return Column(
      children: [
        for (final e in numbers.entries)
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 4),
            child: Row(
              children: [
                SizedBox(width: 150, child: Text(e.key, overflow: TextOverflow.ellipsis)),
                Expanded(
                  child: LinearProgressIndicator(
                    value: e.value / top,
                    minHeight: 14,
                    color: color,
                    backgroundColor: context.colors.surfaceContainerHighest,
                    borderRadius: BorderRadius.circular(99),
                  ),
                ),
                SizedBox(width: 48, child: Text('${e.value}', textAlign: TextAlign.end)),
              ],
            ),
          ),
      ],
    );
  }
}

class AuditTab extends StatelessWidget {
  const AuditTab({super.key});

  @override
  Widget build(BuildContext context) => Loader<List<AuditEntry>>(
        load: context.read<AppState>().admin.audit,
        builder: (context, items, reload) => PageBody(
          onRefresh: reload,
          children: [
            for (final a in items)
              ListTile(
                title: Text(a.action, style: const TextStyle(fontWeight: FontWeight.w700)),
                subtitle: Text(
                  [
                    ?a.actor,
                    for (final e in a.detail.entries) '${e.key}: ${e.value}',
                    ?a.ip,
                  ].join(' · '),
                ),
                trailing: Text(Format.ago(a.createdAt), style: TextStyle(color: context.tones.muted)),
              ),
          ],
        ),
      );
}
