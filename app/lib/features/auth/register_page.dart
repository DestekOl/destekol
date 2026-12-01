import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';

import '../../config/strings.dart';
import '../../core/app_state.dart';
import '../../widgets/common.dart';
import 'auth_frame.dart';

class RegisterPage extends StatefulWidget {
  const RegisterPage({super.key});

  @override
  State<RegisterPage> createState() => _RegisterPageState();
}

class _RegisterPageState extends State<RegisterPage> {
  final _form = GlobalKey<FormState>();
  final _organization = TextEditingController();
  final _first = TextEditingController();
  final _last = TextEditingController();
  final _email = TextEditingController();
  final _phone = TextEditingController();
  final _password = TextEditingController();
  bool _corporate = false;
  bool _consent = false;

  @override
  void dispose() {
    for (final c in [_organization, _first, _last, _email, _phone, _password]) {
      c.dispose();
    }
    super.dispose();
  }

  Future<void> _submit() async {
    if (!_form.currentState!.validate()) return;
    if (!_consent) return toast(context, S.kvkkNeeded);
    final state = context.read<AppState>();
    final router = GoRouter.of(context);
    final done = await attempt(context, () async {
      await state.signIn(await state.accounts.register({
        'account_type': _corporate ? 'ORGANIZATION' : 'INDIVIDUAL',
        'organization_name': _corporate ? _organization.text.trim() : null,
        'first_name': _first.text.trim(),
        'last_name': _last.text.trim(),
        'email': _email.text.trim(),
        'phone': _phone.text.trim(),
        'password': _password.text,
        'kvkk_consent': _consent,
      }));
    });
    if (done) router.go('/verify');
  }

  @override
  Widget build(BuildContext context) => Form(
        key: _form,
        child: AuthFrame(
          title: S.registerTitle,
          children: [
            SegmentedButton<bool>(
              segments: const [
                ButtonSegment(value: false, label: Text(S.individual), icon: Icon(Icons.person_rounded)),
                ButtonSegment(value: true, label: Text(S.organization), icon: Icon(Icons.apartment_rounded)),
              ],
              selected: {_corporate},
              onSelectionChanged: (v) => setState(() => _corporate = v.first),
            ),
            if (_corporate)
              TextFormField(
                controller: _organization,
                decoration: const InputDecoration(labelText: S.organizationName),
                validator: validateName,
              ),
            Row(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Expanded(
                  child: TextFormField(
                    controller: _first,
                    autofillHints: const [AutofillHints.givenName],
                    decoration: const InputDecoration(labelText: S.firstName),
                    validator: validateName,
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: TextFormField(
                    controller: _last,
                    autofillHints: const [AutofillHints.familyName],
                    decoration: const InputDecoration(labelText: S.lastName),
                    validator: validateName,
                  ),
                ),
              ],
            ),
            TextFormField(
              controller: _email,
              keyboardType: TextInputType.emailAddress,
              autofillHints: const [AutofillHints.email],
              decoration: const InputDecoration(labelText: S.email),
              validator: validateEmail,
            ),
            TextFormField(
              controller: _phone,
              keyboardType: TextInputType.phone,
              decoration: const InputDecoration(labelText: S.phone, hintText: S.phoneHint),
              validator: (v) => (v ?? '').replaceAll(RegExp(r'\D'), '').length < 10 ? S.shortText : null,
            ),
            PasswordField(controller: _password, isNew: true),
            CheckboxListTile(
              value: _consent,
              onChanged: (v) => setState(() => _consent = v ?? false),
              controlAffinity: ListTileControlAffinity.leading,
              contentPadding: EdgeInsets.zero,
              title: Text(S.kvkk, style: Theme.of(context).textTheme.bodySmall),
            ),
            BusyButton(label: S.register, onPressed: _submit),
            OutlinedButton(onPressed: () => context.go('/login'), child: const Text(S.haveAccount)),
          ],
        ),
      );
}
