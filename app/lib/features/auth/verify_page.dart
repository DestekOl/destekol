import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../config/app_config.dart';
import '../../config/strings.dart';
import '../../core/app_state.dart';
import '../../models/account.dart';
import '../../theme/app_theme.dart';
import '../../widgets/common.dart';
import 'auth_frame.dart';

/// E-posta, telefon, öğrenci ve T.C. kimlik doğrulaması.
class VerifyPage extends StatelessWidget {
  const VerifyPage({super.key});

  @override
  Widget build(BuildContext context) {
    final me = context.watch<AppState>().me;
    if (me == null) return const SizedBox.shrink();
    return Scaffold(
      appBar: AppBar(title: const Text(S.verification)),
      body: PageBody(
        width: AppConfig.formWidth,
        children: [
          Text(S.verificationText, style: TextStyle(color: context.tones.muted)),
          const SizedBox(height: 16),
          _CodeCard(
            channel: 'email',
            icon: Icons.mail_outline_rounded,
            title: S.verifyEmail,
            text: me.email,
            done: me.emailVerified,
          ),
          const SizedBox(height: 12),
          _CodeCard(
            channel: 'phone',
            icon: Icons.smartphone_rounded,
            title: S.verifyPhone,
            text: me.phoneMasked ?? '',
            done: me.phoneVerified,
          ),
          const SizedBox(height: 12),
          _CodeCard(
            channel: 'edu',
            icon: Icons.school_outlined,
            title: S.verifyEdu,
            text: me.eduVerified ? me.eduEmail! : S.verifyEduText,
            done: me.eduVerified,
            askEmail: true,
          ),
          const SizedBox(height: 12),
          _IdentityCard(me),
        ],
      ),
    );
  }
}

class _StepCard extends StatelessWidget {
  const _StepCard({required this.icon, required this.title, required this.text, required this.state, this.child});

  final IconData icon;
  final String title, text;
  final Pill state;
  final Widget? child;

  @override
  Widget build(BuildContext context) => Card(
        child: Padding(
          padding: const EdgeInsets.all(18),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Row(
                children: [
                  Icon(icon, color: context.tones.give),
                  const SizedBox(width: 14),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(title, style: context.text.titleMedium),
                        Text(text, style: TextStyle(color: context.tones.muted)),
                      ],
                    ),
                  ),
                  const SizedBox(width: 8),
                  state,
                ],
              ),
              if (child != null) ...[const SizedBox(height: 14), child!],
            ],
          ),
        ),
      );
}

Pill _statePill(BuildContext context, {required bool done, bool waiting = false}) => done
    ? Pill(S.verified, color: context.tones.done, background: context.tones.doneSoft, icon: Icons.check_rounded)
    : Pill(
        waiting ? S.waiting : S.notVerified,
        color: context.tones.need,
        background: context.tones.needSoft,
      );

class _CodeCard extends StatefulWidget {
  const _CodeCard({
    required this.channel,
    required this.icon,
    required this.title,
    required this.text,
    required this.done,
    this.askEmail = false,
  });

  final String channel, title, text;
  final IconData icon;
  final bool done, askEmail;

  @override
  State<_CodeCard> createState() => _CodeCardState();
}

class _CodeCardState extends State<_CodeCard> {
  final _email = TextEditingController();
  final _code = TextEditingController();
  SentCode? _sent;

  @override
  void dispose() {
    _email.dispose();
    _code.dispose();
    super.dispose();
  }

  Future<void> _send() async {
    final state = context.read<AppState>();
    await attempt(context, () async {
      final sent = await state.accounts.sendCode(widget.channel, email: widget.askEmail ? _email.text.trim() : null);
      if (!mounted) return;
      setState(() => _sent = sent);
      toast(context, sent.devCode == null ? S.codeSentTo(sent.sentTo) : S.devCode(sent.devCode!));
    });
  }

  Future<void> _confirm() async {
    final state = context.read<AppState>();
    await attempt(
      context,
      () async => state.setMe(await state.accounts.confirmCode(widget.channel, _code.text.trim())),
      success: S.verified,
    );
  }

  @override
  Widget build(BuildContext context) => _StepCard(
        icon: widget.icon,
        title: widget.title,
        text: widget.text,
        state: _statePill(context, done: widget.done),
        child: widget.done
            ? null
            : Wrap(
                spacing: 10,
                runSpacing: 10,
                crossAxisAlignment: WrapCrossAlignment.center,
                children: [
                  if (widget.askEmail)
                    SizedBox(
                      width: 260,
                      child: TextField(
                        controller: _email,
                        decoration: const InputDecoration(labelText: S.verifyEdu, isDense: true),
                      ),
                    ),
                  BusyButton(label: S.sendCode, outlined: true, onPressed: _send),
                  if (_sent != null) ...[
                    SizedBox(
                      width: 130,
                      child: TextField(
                        controller: _code,
                        keyboardType: TextInputType.number,
                        decoration: const InputDecoration(labelText: S.code, isDense: true),
                        onSubmitted: (_) => _confirm(),
                      ),
                    ),
                    BusyButton(label: S.confirm, onPressed: _confirm),
                  ],
                ],
              ),
      );
}

class _IdentityCard extends StatelessWidget {
  const _IdentityCard(this.me);

  final Me me;

  @override
  Widget build(BuildContext context) {
    final done = me.identity == 'APPROVED';
    final waiting = me.identity == 'PENDING';
    return _StepCard(
      icon: Icons.fingerprint_rounded,
      title: S.verifyIdentity,
      text: done
          ? me.tcMasked ?? ''
          : me.identity == 'REJECTED' && me.identityNote != null
              ? me.identityNote!
              : S.verifyIdentityText,
      state: _statePill(context, done: done, waiting: waiting),
      child: done || waiting
          ? null
          : Align(
              alignment: Alignment.centerLeft,
              child: OutlinedButton(
                onPressed: () => showPanel<void>(
                  context,
                  title: S.verifyIdentity,
                  builder: (_) => _IdentityForm(me),
                ),
                child: const Text(S.apply),
              ),
            ),
    );
  }
}

class _IdentityForm extends StatefulWidget {
  const _IdentityForm(this.me);

  final Me me;

  @override
  State<_IdentityForm> createState() => _IdentityFormState();
}

class _IdentityFormState extends State<_IdentityForm> {
  final _form = GlobalKey<FormState>();
  final _tckn = TextEditingController();
  late final _first = TextEditingController(text: widget.me.firstName);
  late final _last = TextEditingController(text: widget.me.lastName);
  final _year = TextEditingController();

  @override
  void dispose() {
    for (final c in [_tckn, _first, _last, _year]) {
      c.dispose();
    }
    super.dispose();
  }

  Future<void> _submit() async {
    if (!_form.currentState!.validate()) return;
    final state = context.read<AppState>();
    final done = await attempt(
      context,
      () async => state.setMe(await state.accounts.submitIdentity({
        'tckn': _tckn.text.trim(),
        'first_name': _first.text.trim(),
        'last_name': _last.text.trim(),
        'birth_year': int.parse(_year.text.trim()),
      })),
      success: S.applied,
    );
    if (done && mounted) Navigator.pop(context);
  }

  @override
  Widget build(BuildContext context) => Form(
        key: _form,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            TextFormField(
              controller: _tckn,
              keyboardType: TextInputType.number,
              decoration: const InputDecoration(labelText: S.tckn),
              validator: (v) => RegExp(r'^\d{11}$').hasMatch((v ?? '').trim()) ? null : S.tcknBad,
            ),
            const SizedBox(height: 12),
            TextFormField(
              controller: _first,
              decoration: const InputDecoration(labelText: S.firstName),
              validator: validateName,
            ),
            const SizedBox(height: 12),
            TextFormField(
              controller: _last,
              decoration: const InputDecoration(labelText: S.lastName),
              validator: validateName,
            ),
            const SizedBox(height: 12),
            TextFormField(
              controller: _year,
              keyboardType: TextInputType.number,
              decoration: const InputDecoration(labelText: S.birthYear),
              validator: (v) {
                final year = int.tryParse((v ?? '').trim()) ?? 0;
                return year < AppConfig.minBirthYear || year > DateTime.now().year ? S.invalidNumber : null;
              },
            ),
            const SizedBox(height: 18),
            BusyButton(label: S.apply, onPressed: _submit),
          ],
        ),
      );
}
