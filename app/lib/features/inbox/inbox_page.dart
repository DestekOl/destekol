import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';

import '../../config/app_config.dart';
import '../../config/strings.dart';
import '../../core/app_state.dart';
import '../../core/format.dart';
import '../../models/trust.dart';
import '../../theme/app_theme.dart';
import '../../widgets/common.dart';
import '../../widgets/loader.dart';

class InboxPage extends StatelessWidget {
  const InboxPage({super.key});

  Future<void> _open(BuildContext context, AppState state, Notice notice) async {
    final router = GoRouter.of(context);
    if (!notice.read) {
      await attempt(context, () => state.community.markRead(notice.id));
      await state.reloadUnread();
    }
    final route = notice.route;
    if (route != null) await router.push(route);
  }

  @override
  Widget build(BuildContext context) {
    final state = context.read<AppState>();
    return Scaffold(
      appBar: AppBar(
        title: const Text(S.inbox),
        actions: [
          TextButton(
            onPressed: () => attempt(context, () async {
              await state.community.markAllRead();
              await state.reloadUnread();
              state.touch();
            }),
            child: const Text(S.readAll),
          ),
          const SizedBox(width: 8),
        ],
      ),
      body: Loader<List<Notice>>(
        load: state.community.inbox,
        builder: (context, items, reload) => PageBody(
          width: AppConfig.formWidth,
          onRefresh: reload,
          children: [
            if (items.isEmpty) const EmptyState(icon: Icons.notifications_none_rounded, title: S.noInbox),
            for (final n in items)
              Padding(
                padding: const EdgeInsets.only(bottom: 8),
                child: Card(
                  color: n.read ? null : context.tones.giveSoft,
                  child: ListTile(
                    onTap: () => _open(context, state, n),
                    title: Text(
                      n.title,
                      style: TextStyle(fontWeight: n.read ? FontWeight.w500 : FontWeight.w700),
                    ),
                    subtitle: Text(n.body),
                    trailing: Text(Format.ago(n.createdAt), style: TextStyle(color: context.tones.muted)),
                  ),
                ),
              ),
          ],
        ),
      ),
    );
  }
}
