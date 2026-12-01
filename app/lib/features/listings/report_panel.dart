import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../config/strings.dart';
import '../../core/app_state.dart';
import '../../widgets/common.dart';

/// İlan ya da kullanıcı şikâyeti.
Future<void> showReport(BuildContext context, {required String type, required int id}) =>
    showPanel<void>(context, title: S.report, builder: (_) => _ReportForm(type, id));

class _ReportForm extends StatefulWidget {
  const _ReportForm(this.type, this.id);

  final String type;
  final int id;

  @override
  State<_ReportForm> createState() => _ReportFormState();
}

class _ReportFormState extends State<_ReportForm> {
  final _details = TextEditingController();
  String _reason = 'OTHER';

  @override
  void dispose() {
    _details.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final state = context.read<AppState>();
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        DropdownButtonFormField<String>(
          initialValue: _reason,
          decoration: const InputDecoration(labelText: S.reportReason),
          items: [
            for (final e in state.meta.reportReasons.entries) DropdownMenuItem(value: e.key, child: Text(e.value)),
          ],
          onChanged: (v) => _reason = v ?? _reason,
        ),
        const SizedBox(height: 14),
        TextField(
          controller: _details,
          maxLines: 4,
          maxLength: 1000,
          decoration: const InputDecoration(labelText: S.reportDetails),
        ),
        const SizedBox(height: 14),
        BusyButton(
          label: S.report,
          onPressed: () async {
            final done = await attempt(
              context,
              () => state.community.report(widget.type, widget.id, _reason, _details.text.trim()),
              success: S.reported,
            );
            if (done && context.mounted) Navigator.pop(context);
          },
        ),
      ],
    );
  }
}
