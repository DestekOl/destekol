import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';

import '../../config/strings.dart';
import '../../core/app_state.dart';
import '../../widgets/common.dart';
import 'auth_frame.dart';

class LoginPage extends StatefulWidget {
  const LoginPage({super.key});

  @override
  State<LoginPage> createState() => _LoginPageState();
}

class _LoginPageState extends State<LoginPage> {
  final _form = GlobalKey<FormState>();
  final _email = TextEditingController();
  final _password = TextEditingController();

  @override
  void dispose() {
    _email.dispose();
    _password.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (!_form.currentState!.validate()) return;
    final state = context.read<AppState>();
    await attempt(context, () async {
      await state.signIn(await state.accounts.login(_email.text.trim(), _password.text));
    });
  }

  @override
  Widget build(BuildContext context) => Form(
        key: _form,
        child: AuthFrame(
          title: S.loginTitle,
          children: [
            TextFormField(
              controller: _email,
              autofocus: true,
              keyboardType: TextInputType.emailAddress,
              textInputAction: TextInputAction.next,
              autofillHints: const [AutofillHints.username],
              decoration: const InputDecoration(labelText: S.email),
              validator: validateEmail,
            ),
            PasswordField(controller: _password, onSubmit: _submit),
            BusyButton(label: S.login, onPressed: _submit),
            OutlinedButton(
              onPressed: () => context.go('/register'),
              child: const Text(S.noAccount),
            ),
            TextButton(onPressed: () => context.go('/forgot'), child: const Text(S.forgot)),
          ],
        ),
      );
}
