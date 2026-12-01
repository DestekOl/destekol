import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../config/app_config.dart';
import '../../config/strings.dart';
import '../../theme/app_theme.dart';
import '../../widgets/clasp.dart';
import '../shell/app_shell.dart';

/// Giriş sayfalarının ortak çerçevesi: geniş ekranda solda marka yüzeyi, sağda form.
class AuthFrame extends StatelessWidget {
  const AuthFrame({super.key, required this.title, required this.children});

  final String title;
  final List<Widget> children;

  @override
  Widget build(BuildContext context) {
    final wide = MediaQuery.sizeOf(context).width >= 900;
    final form = Center(
      child: SingleChildScrollView(
        padding: const EdgeInsets.all(28),
        child: ConstrainedBox(
          constraints: const BoxConstraints(maxWidth: 420),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const Align(alignment: Alignment.centerLeft, child: Wordmark(size: 30)),
              const SizedBox(height: 28),
              Text(title, style: context.text.headlineMedium),
              const SizedBox(height: 20),
              for (final child in children) ...[child, const SizedBox(height: 14)],
              TextButton(onPressed: () => context.go('/'), child: const Text(S.continueAsGuest)),
              Align(
                child: IconButton(
                  tooltip: S.settings,
                  onPressed: () => context.go('/settings'),
                  icon: const Icon(Icons.tune_rounded, size: 20),
                ),
              ),
            ],
          ),
        ),
      ),
    );
    return Scaffold(
      body: SafeArea(
        child: !wide
            ? form
            : Row(
                children: [
                  Expanded(
                    child: Padding(
                      padding: const EdgeInsets.all(20),
                      child: ClipRRect(
                        borderRadius: BorderRadius.circular(28),
                        child: CustomPaint(
                          painter: ClaspPainter(
                            left: Brand.navy,
                            right: Brand.orange,
                            gap: context.colors.surface,
                            reach: 70,
                            fingers: 3,
                          ),
                          child: Align(
                            alignment: Alignment.bottomLeft,
                            child: Padding(
                              padding: const EdgeInsets.all(36),
                              child: ConstrainedBox(
                                constraints: const BoxConstraints(maxWidth: 210),
                                child: Text(
                                  S.slogan,
                                  style: context.text.displaySmall?.copyWith(color: Colors.white),
                                ),
                              ),
                            ),
                          ),
                        ),
                      ),
                    ),
                  ),
                  SizedBox(width: AppConfig.formWidth * .75, child: form),
                ],
              ),
      ),
    );
  }
}

/// Parola alanı: göster/gizle düğmesiyle.
class PasswordField extends StatefulWidget {
  const PasswordField({super.key, required this.controller, this.label = S.password, this.isNew = false, this.onSubmit});

  final TextEditingController controller;
  final String label;
  final bool isNew;
  final VoidCallback? onSubmit;

  @override
  State<PasswordField> createState() => _PasswordFieldState();
}

class _PasswordFieldState extends State<PasswordField> {
  bool _hidden = true;

  @override
  Widget build(BuildContext context) => TextFormField(
        controller: widget.controller,
        obscureText: _hidden,
        autofillHints: [widget.isNew ? AutofillHints.newPassword : AutofillHints.password],
        decoration: InputDecoration(
          labelText: widget.label,
          suffixIcon: IconButton(
            onPressed: () => setState(() => _hidden = !_hidden),
            icon: Icon(_hidden ? Icons.visibility_outlined : Icons.visibility_off_outlined),
          ),
        ),
        onFieldSubmitted: (_) => widget.onSubmit?.call(),
        validator: (v) => (v ?? '').isEmpty
            ? S.required
            : widget.isNew && v!.length < 8
                ? S.shortPassword
                : null,
      );
}

String? validateEmail(String? value) =>
    RegExp(r'^[^@\s]+@[^@\s]+\.[^@\s]+$').hasMatch((value ?? '').trim()) ? null : S.invalidEmail;
String? validateRequired(String? value) => (value ?? '').trim().isEmpty ? S.required : null;
String? validateName(String? value) => (value ?? '').trim().length < 2 ? S.shortText : null;
