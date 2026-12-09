import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';

import '../../config/strings.dart';
import '../../core/app_state.dart';
import '../../core/format.dart';
import '../../models/account.dart';
import '../../models/listing.dart';
import '../../models/trust.dart';
import '../../theme/app_theme.dart';
import '../../widgets/common.dart';
import '../../widgets/loader.dart';

const _empty = EmptyState(icon: Icons.task_alt_rounded, title: S.queueEmpty);

/// İşi yapar, açık listeleri yeniler.
Future<void> _run(BuildContext context, Future<void> Function() action) {
  final state = context.read<AppState>();
  return attempt(context, () async {
    await action();
    state.touch();
  }, success: S.saved);
}

/// Kuyruk kartı: başlık, açıklama satırları ve düğmeler.
class _QueueCard extends StatelessWidget {
  const _QueueCard({required this.title, required this.lines, required this.actions, this.onTap, this.leading, this.badge});

  final String title;
  final List<String> lines;
  final List<Widget> actions;
  final VoidCallback? onTap;
  final Widget? leading;

  /// Başlığın yanında gösterilen küçük rozet (ör. yönetici).
  final Widget? badge;

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.only(top: 12),
        child: Card(
          child: InkWell(
            onTap: onTap,
            child: Padding(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      if (leading != null) ...[leading!, const SizedBox(width: 14)],
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Row(
                              children: [
                                Flexible(child: Text(title, style: context.text.titleMedium)),
                                if (badge != null) ...[const SizedBox(width: 8), badge!],
                              ],
                            ),
                            for (final line in lines)
                              if (line.isNotEmpty) Text(line, style: TextStyle(color: context.tones.muted)),
                          ],
                        ),
                      ),
                    ],
                  ),
                  if (actions.isNotEmpty) ...[
                    const SizedBox(height: 12),
                    Wrap(spacing: 10, runSpacing: 10, children: actions),
                  ],
                ],
              ),
            ),
          ),
        ),
      );
}

class ListingQueueTab extends StatelessWidget {
  const ListingQueueTab({super.key});

  @override
  Widget build(BuildContext context) {
    final admin = context.read<AppState>().admin;
    return Loader<List<Listing>>(
      load: () => admin.listings(reviewStatus: 'PENDING', status: 'ACTIVE'),
      builder: (context, items, reload) => PageBody(
        onRefresh: reload,
        children: [
          if (items.isEmpty) _empty,
          for (final l in items)
            _QueueCard(
              onTap: () => context.push('/listing/${l.id}'),
              leading: ClipRRect(
                borderRadius: BorderRadius.circular(10),
                child: SizedBox.square(
                  dimension: 72,
                  child: ListingPhoto(path: l.photoPath, category: l.category, offer: l.isOffer, iconSize: 30),
                ),
              ),
              title: l.title,
              lines: [
                '${l.isOffer ? S.offer : S.need} · ${l.categoryName} · ${l.owner.name} · ${l.district}, ${l.city}',
                l.description,
              ],
              actions: [
                BusyButton(
                  label: S.approveListing,
                  onPressed: () => _run(context, () => admin.reviewListing(l.id, approve: true)),
                ),
                BusyButton(
                  label: S.reject,
                  outlined: true,
                  onPressed: () async {
                    final note = await askText(context, title: S.reject, label: S.reason, minLength: 3);
                    if (note == null || !context.mounted) return;
                    await _run(context, () => admin.reviewListing(l.id, approve: false, note: note));
                  },
                ),
              ],
            ),
        ],
      ),
    );
  }
}

class IdentityQueueTab extends StatelessWidget {
  const IdentityQueueTab({super.key});

  @override
  Widget build(BuildContext context) {
    final admin = context.read<AppState>().admin;
    return Loader<List<AdminUser>>(
      load: () => admin.users(identityStatus: 'PENDING'),
      builder: (context, items, reload) => PageBody(
        onRefresh: reload,
        children: [
          if (items.isEmpty) _empty,
          for (final u in items)
            _QueueCard(
              leading: Avatar(u.name, organization: u.isOrganization),
              title: u.identityName ?? u.name,
              lines: [
                '${u.tcMasked ?? ''} · ${S.birthYear}: ${u.birthYear ?? ''}',
                '${u.name} · ${u.email}',
              ],
              actions: [
                BusyButton(
                  label: S.approve,
                  onPressed: () => _run(context, () => admin.reviewIdentity(u.id, approve: true)),
                ),
                BusyButton(
                  label: S.reject,
                  outlined: true,
                  onPressed: () async {
                    final note = await askText(context, title: S.reject, label: S.reason, minLength: 3);
                    if (note == null || !context.mounted) return;
                    await _run(context, () => admin.reviewIdentity(u.id, approve: false, note: note));
                  },
                ),
              ],
            ),
        ],
      ),
    );
  }
}

class ReportsTab extends StatelessWidget {
  const ReportsTab({super.key});

  Future<void> _resolve(BuildContext context, Report r, {required bool resolved}) async {
    final admin = context.read<AppState>().admin;
    final note = await askText(context, title: resolved ? S.resolve : S.dismiss, label: S.note, minLength: 2);
    if (note == null || !context.mounted) return;
    await _run(context, () => admin.resolveReport(r.id, resolved: resolved, note: note));
  }

  @override
  Widget build(BuildContext context) {
    final state = context.read<AppState>();
    return Loader<List<Report>>(
      load: state.admin.openReports,
      builder: (context, items, reload) => PageBody(
        onRefresh: reload,
        children: [
          if (items.isEmpty) _empty,
          for (final r in items)
            _QueueCard(
              onTap: () => context.push(r.isListing ? '/listing/${r.targetId}' : '/user/${r.targetId}'),
              title: '${state.meta.reportReasons[r.reason] ?? r.reason}: ${r.targetLabel}',
              lines: [
                r.details,
                '${r.reporterName} · ${Format.ago(r.createdAt)}',
                if (r.subjectOpenReports > 1) S.openReportsOn(r.subjectOpenReports),
              ],
              actions: [
                BusyButton(label: S.resolve, onPressed: () => _resolve(context, r, resolved: true)),
                BusyButton(
                  label: S.dismiss,
                  outlined: true,
                  onPressed: () => _resolve(context, r, resolved: false),
                ),
                if (r.isListing)
                  BusyButton(
                    label: S.removeListing,
                    outlined: true,
                    color: context.colors.error,
                    onPressed: () async {
                      final reason = await askText(context, title: S.removeListing, label: S.reason, minLength: 3);
                      if (reason == null || !context.mounted) return;
                      await _run(context, () => state.admin.removeListing(r.targetId, reason));
                    },
                  ),
              ],
            ),
        ],
      ),
    );
  }
}

class UsersTab extends StatefulWidget {
  const UsersTab({super.key});

  @override
  State<UsersTab> createState() => _UsersTabState();
}

class _UsersTabState extends State<UsersTab> {
  String _query = '';

  @override
  Widget build(BuildContext context) {
    final state = context.read<AppState>();
    final admin = state.admin;
    final me = state.me;
    return Column(
      children: [
        Padding(
          padding: const EdgeInsets.fromLTRB(20, 16, 20, 0),
          child: TextField(
            decoration: const InputDecoration(hintText: S.searchUser, prefixIcon: Icon(Icons.search_rounded)),
            onSubmitted: (v) => setState(() => _query = v.trim()),
          ),
        ),
        Expanded(
          child: Loader<List<AdminUser>>(
            key: ValueKey(_query),
            load: () => admin.users(q: _query),
            builder: (context, items, reload) => PageBody(
              onRefresh: reload,
              children: [
                if (items.isEmpty) _empty,
                for (final u in items)
                  _QueueCard(
                    onTap: () => context.push('/user/${u.id}'),
                    leading: Avatar(u.name, organization: u.isOrganization),
                    title: u.name,
                    badge: u.isAdmin ? const AdminBadge() : null,
                    lines: [
                      [u.email, ?u.phone].join(' · '),
                      [
                        S.accountStatus[u.status] ?? u.status,
                        '${S.points}: ${u.points}',
                        '${S.given}: ${u.given}',
                        '${S.received}: ${u.received}',
                        ?u.statusReason,
                      ].join(' · '),
                    ],
                    actions: [
                      if (!u.isAdmin && u.status == 'ACTIVE')
                        BusyButton(
                          label: S.suspend,
                          outlined: true,
                          color: context.colors.error,
                          onPressed: () async {
                            final reason = await askText(context, title: S.suspend, label: S.reason, minLength: 3);
                            if (reason == null || !context.mounted) return;
                            await _run(context, () => admin.setStatus(u.id, active: false, reason: reason));
                          },
                        ),
                      if (!u.isAdmin && u.status == 'SUSPENDED')
                        BusyButton(
                          label: S.activate,
                          outlined: true,
                          onPressed: () => _run(context, () => admin.setStatus(u.id, active: true)),
                        ),
                      // Kendi yetkini kaldıramazsın (sunucu da reddeder); askıdaki hesap yönetici yapılamaz.
                      if (u.id != me?.id && (u.isAdmin || u.status == 'ACTIVE'))
                        BusyButton(
                          label: u.isAdmin ? S.revokeAdmin : S.grantAdmin,
                          outlined: true,
                          color: u.isAdmin ? context.colors.error : null,
                          onPressed: () async {
                            final ok = await confirm(
                              context,
                              title: u.isAdmin ? S.revokeAdmin : S.grantAdmin,
                              text: u.isAdmin ? S.revokeAdminAsk(u.name) : S.grantAdminAsk(u.name),
                              danger: u.isAdmin,
                            );
                            if (!ok || !context.mounted) return;
                            await _run(context, () => admin.setRole(u.id, admin: !u.isAdmin));
                          },
                        ),
                    ],
                  ),
              ],
            ),
          ),
        ),
      ],
    );
  }
}
