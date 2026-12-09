import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../config/strings.dart';
import '../../core/app_state.dart';
import '../../models/listing.dart';
import '../../theme/app_theme.dart';
import '../../widgets/common.dart';
import '../../widgets/loader.dart';

/// Haftalık limitler: hesap türü (Kişisel, Kurumsal) x işlem (Bağış, İsteme) matrisi ve kimlik onayı bonusu.
class LimitsTab extends StatelessWidget {
  const LimitsTab({super.key});

  @override
  Widget build(BuildContext context) => Loader<QuotaLimits>(
        load: context.read<AppState>().admin.quotaLimits,
        builder: (context, limits, reload) => PageBody(
          onRefresh: reload,
          children: [_LimitsEditor(limits)],
        ),
      );
}

/// Bir hücre: sayı alanı ve "Sınırsız" anahtarı. Sınırsız iken sayı alanı kapalıdır.
class _Cell {
  _Cell(int? value)
      : unlimited = value == null,
        text = TextEditingController(text: value == null ? '' : '$value');

  bool unlimited;
  final TextEditingController text;

  int? get value => unlimited ? null : int.parse(text.text);
}

class _LimitsEditor extends StatefulWidget {
  const _LimitsEditor(this.limits);

  final QuotaLimits limits;

  @override
  State<_LimitsEditor> createState() => _LimitsEditorState();
}

class _LimitsEditorState extends State<_LimitsEditor> {
  static const _types = [('INDIVIDUAL', S.accountPersonal), ('ORGANIZATION', S.accountCorporate)];
  static const _actions = [('DONATION', S.limitDonation), ('REQUEST', S.limitRequest)];
  // Sunucudaki üst sınırla aynıdır (QUOTA_MAX).
  static const _max = 1000;

  final _form = GlobalKey<FormState>();
  late final Map<(String, String), _Cell> _cells = {
    for (final (type, _) in _types)
      for (final (action, _) in _actions) (type, action): _Cell(widget.limits.cells[(type, action)]),
  };
  late final _bonus = TextEditingController(text: '${widget.limits.identityBonus}');

  @override
  void dispose() {
    for (final c in _cells.values) {
      c.text.dispose();
    }
    _bonus.dispose();
    super.dispose();
  }

  String? _validate(String? v) {
    final n = int.tryParse(v ?? '');
    return n == null || n < 0 || n > _max ? S.invalidNumber : null;
  }

  Future<void> _save() async {
    if (!_form.currentState!.validate()) return;
    final state = context.read<AppState>();
    await attempt(context, () async {
      await state.admin.saveQuotaLimits({
        'limits': [
          for (final e in _cells.entries)
            {'account_type': e.key.$1, 'action': e.key.$2, 'weekly_limit': e.value.value},
        ],
        'identity_bonus': int.parse(_bonus.text),
      });
      state.touch();
    }, success: S.saved);
  }

  @override
  Widget build(BuildContext context) => Form(
        key: _form,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(S.limitsHelp, style: TextStyle(color: context.tones.muted)),
            for (final (type, typeLabel) in _types)
              Padding(
                padding: const EdgeInsets.only(top: 12),
                child: Card(
                  child: Padding(
                    padding: const EdgeInsets.all(16),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(typeLabel, style: context.text.titleMedium),
                        for (final (action, actionLabel) in _actions) _row(type, action, actionLabel),
                      ],
                    ),
                  ),
                ),
              ),
            const SizedBox(height: 12),
            TextFormField(
              controller: _bonus,
              keyboardType: TextInputType.number,
              decoration: const InputDecoration(labelText: S.identityBonus, helperText: S.identityBonusHelp),
              validator: _validate,
            ),
            const SizedBox(height: 16),
            BusyButton(label: S.save, onPressed: _save),
          ],
        ),
      );

  Widget _row(String type, String action, String label) {
    final cell = _cells[(type, action)]!;
    return Padding(
      padding: const EdgeInsets.only(top: 12),
      child: Wrap(
        spacing: 16,
        runSpacing: 4,
        crossAxisAlignment: WrapCrossAlignment.center,
        children: [
          SizedBox(
            width: 280,
            child: TextFormField(
              key: ValueKey('limit-$type-$action'),
              controller: cell.text,
              enabled: !cell.unlimited,
              keyboardType: TextInputType.number,
              decoration: InputDecoration(labelText: label),
              validator: (v) => cell.unlimited ? null : _validate(v),
            ),
          ),
          Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              Switch(
                key: ValueKey('unlimited-$type-$action'),
                value: cell.unlimited,
                onChanged: (v) => setState(() {
                  cell.unlimited = v;
                  // Sınırsızdan sayıya dönünce boş alan geçersiz kalmasın.
                  if (!v && cell.text.text.isEmpty) cell.text.text = '0';
                }),
              ),
              const Text(S.unlimited),
            ],
          ),
        ],
      ),
    );
  }
}
