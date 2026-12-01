import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';

import '../../config/app_config.dart';
import '../../config/strings.dart';
import '../../core/app_state.dart';
import '../../models/request.dart';
import '../../theme/app_theme.dart';
import '../../widgets/common.dart';
import '../../widgets/loader.dart';
import '../shell/app_shell.dart';
import 'request_page.dart';
import 'request_tile.dart';

/// Gelen ve gönderilen talepler. Geniş ekranda liste solda, seçilen talep sağda açılır.
class RequestsPage extends StatefulWidget {
  const RequestsPage({super.key, this.selectedId});

  final int? selectedId;

  @override
  State<RequestsPage> createState() => _RequestsPageState();
}

class _RequestsPageState extends State<RequestsPage> {
  String _direction = 'all';
  String _scope = 'active';

  @override
  Widget build(BuildContext context) {
    final twoPane = isTwoPane(context);
    final list = _list(context, twoPane);
    if (!twoPane) return list;
    final id = widget.selectedId;
    return Row(
      children: [
        SizedBox(width: 400, child: list),
        VerticalDivider(width: 1, color: context.tones.line),
        Expanded(
          child: id == null
              ? const Center(child: EmptyState(icon: Icons.handshake_outlined, title: S.pickRequest))
              : RequestPage(id: id, key: ValueKey(id), embedded: true),
        ),
      ],
    );
  }

  Widget _list(BuildContext context, bool twoPane) {
    final state = context.read<AppState>();
    return Scaffold(
      appBar: AppBar(
        title: const Text(S.requests),
        actions: const [InboxButton(), SizedBox(width: 8)],
      ),
      body: Loader<List<SupportRequest>>(
        key: ValueKey('$_direction$_scope'),
        load: () => state.requests.list(direction: _direction, scope: _scope),
        builder: (context, items, reload) => PageBody(
          width: AppConfig.formWidth,
          onRefresh: reload,
          children: [
            SegmentedButton<String>(
              showSelectedIcon: false,
              segments: const [
                ButtonSegment(value: 'all', label: Text(S.tabAll)),
                ButtonSegment(value: 'incoming', label: Text(S.tabIncoming)),
                ButtonSegment(value: 'outgoing', label: Text(S.tabOutgoing)),
              ],
              selected: {_direction},
              onSelectionChanged: (v) => setState(() => _direction = v.first),
            ),
            const SizedBox(height: 10),
            Wrap(
              spacing: 8,
              children: [
                for (final (value, label) in const [('active', S.active), ('history', S.history)])
                  ChoiceChip(
                    label: Text(label),
                    selected: _scope == value,
                    onSelected: (_) => setState(() => _scope = value),
                  ),
              ],
            ),
            const SizedBox(height: 14),
            if (items.isEmpty)
              EmptyState(
                icon: Icons.handshake_outlined,
                title: S.noRequests,
                text: S.noRequestsHint,
                action: S.navDiscover,
                onAction: () => context.go('/'),
              ),
            for (final r in items)
              Padding(
                padding: const EdgeInsets.only(bottom: 10),
                child: RequestTile(
                  r,
                  selected: twoPane && r.id == widget.selectedId,
                  onTap: twoPane ? () => context.go('/requests/${r.id}') : null,
                ),
              ),
          ],
        ),
      ),
    );
  }
}

/// Liste ile ayrıntının yan yana sığdığı genişlik.
bool isTwoPane(BuildContext context) => MediaQuery.sizeOf(context).width >= AppConfig.sidebarFrom;
