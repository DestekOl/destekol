import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';

import '../../config/strings.dart';
import '../../core/app_state.dart';
import '../../widgets/common.dart';
import 'auth_frame.dart';

/// Parola sıfırlama: önce kod istenir, sonra kod ve yeni parola girilir.
class ForgotPage extends StatefulWidget {
  const ForgotPage({super.key});

  @override
  State<ForgotPage> createState() => _ForgotPageState();
}

class _ForgotPageState extends State<ForgotPage> {
  final _form = GlobalKey<FormState>();
  final _email = TextEditingController();
  final _code = TextEditingController();
  final _password = TextEditingController();
  bool _sent = false;

  @override
  void dispose() {
    _email.dispose();
    _code.dispose();
    _password.dispose();
    super.dispose();
  }

  Future<void> _send() async {
    if (!_form.currentState!.validate()) return;
    final state = context.read<AppState>();
    await attempt(context, () async {
      final dev = await state.accounts.forgot(_email.text.trim());
      if (!mounted) return;
      setState(() => _sent = true);
      toast(context, dev == null ? S.codeSentTo(_email.text.trim()) : S.devCode(dev));
    });
  }

  Future<void> _reset() async {
    if (!_form.currentState!.validate()) return;
    final state = context.read<AppState>();
    final done = await attempt(
      context,
      () => state.accounts.reset(_email.text.trim(), _code.text.trim(), _password.text),
      success: S.resetDone,
    );
    if (done && mounted) context.go('/login');
  }

  @override
  Widget build(BuildContext context) => Form(
        key: _form,
        child: AuthFrame(
          title: S.forgot,
          children: [
            const Text(S.forgotText),
            TextFormField(
              controller: _email,
              readOnly: _sent,
              decoration: const InputDecoration(labelText: S.email),
              validator: validateEmail,
            ),
            if (_sent) ...[
              TextFormField(
                controller: _code,
                keyboardType: TextInputType.number,
                decoration: const InputDecoration(labelText: S.code),
                validator: validateRequired,
              ),
              PasswordField(controller: _password, label: S.newPassword, isNew: true),
            ],
            BusyButton(label: _sent ? S.changePassword : S.sendCode, onPressed: _sent ? _reset : _send),
            OutlinedButton(onPressed: () => context.go('/login'), child: const Text(S.haveAccount)),
          ],
        ),
      );
}
