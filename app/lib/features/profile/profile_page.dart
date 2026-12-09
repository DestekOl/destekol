import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:image_picker/image_picker.dart';
import 'package:provider/provider.dart';

import '../../config/app_config.dart';
import '../../config/strings.dart';
import '../../core/api_client.dart';
import '../../core/app_state.dart';
import '../../core/photo_picker.dart';
import '../../models/account.dart';
import '../../theme/app_theme.dart';
import '../../widgets/common.dart';
import '../auth/auth_frame.dart';
import '../shell/app_shell.dart';
import 'stat_row.dart';

/// Oturumdaki kullanıcının hesabı.
class ProfilePage extends StatelessWidget {
  const ProfilePage({super.key});

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    final me = state.me;
    if (me == null) return const SizedBox.shrink();
    Widget link(IconData icon, String text, VoidCallback onTap, {Color? color}) => ListTile(
          onTap: onTap,
          leading: Icon(icon, color: color ?? context.tones.give),
          title: Text(text, style: TextStyle(color: color)),
          trailing: const Icon(Icons.chevron_right_rounded),
        );
    return Scaffold(
      appBar: AppBar(title: const Text(S.profile), actions: const [InboxButton(), SizedBox(width: 8)]),
      body: PageBody(
        width: AppConfig.formWidth,
        onRefresh: () async => attempt(context, state.reloadMe),
        children: [
          Row(
            children: [
              Avatar(me.displayName, size: 72, organization: me.isOrganization, path: me.avatarPath),
              const SizedBox(width: 18),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(me.displayName, style: context.text.headlineMedium),
                    if (me.isAdmin) const Padding(padding: EdgeInsets.only(top: 4, bottom: 2), child: AdminBadge()),
                    Text(me.email, style: TextStyle(color: context.tones.muted)),
                  ],
                ),
              ),
            ],
          ),
          const SizedBox(height: 20),
          StatRow([(S.points, '${me.points}'), (S.given, '${me.given}'), (S.received, '${me.received}')]),
          if (!me.canTransact) ...[
            const SizedBox(height: 16),
            Card(
              color: context.tones.needSoft,
              child: link(Icons.verified_user_outlined, S.verificationText, () => context.push('/verify')),
            ),
          ],
          const SizedBox(height: 20),
          Card(
            child: Column(
              children: [
                link(Icons.account_circle_outlined, S.publicProfile, () => context.push('/user/${me.id}')),
                link(Icons.verified_user_outlined, S.verification, () => context.push('/verify')),
                link(Icons.place_outlined, S.addresses, () => context.push('/addresses')),
                link(
                  Icons.edit_outlined,
                  S.editProfile,
                  () => showPanel<void>(context, title: S.editProfile, builder: (_) => _EditForm(me)),
                ),
                link(
                  Icons.lock_outline_rounded,
                  S.changePassword,
                  () => showPanel<void>(context, title: S.changePassword, builder: (_) => const _PasswordForm()),
                ),
                if (state.isAdmin)
                  link(Icons.admin_panel_settings_outlined, S.navAdmin, () => context.push('/admin')),
                link(Icons.tune_rounded, S.settings, () => context.push('/settings')),
              ],
            ),
          ),
          const SizedBox(height: 16),
          Card(
            child: Column(
              children: [
                link(Icons.logout_rounded, S.logout, () async {
                  await state.signOut();
                  if (context.mounted) context.go('/');
                }),
                if (!state.isAdmin)
                  link(Icons.delete_forever_outlined, S.deleteAccount, () async {
                    final password = await askText(
                      context,
                      title: S.deleteAccount,
                      label: S.password,
                      help: S.deleteAccountAsk,
                      minLength: 1,
                      secret: true,
                    );
                    if (password == null || !context.mounted) return;
                    final done = await attempt(
                      context,
                      () => state.accounts.deleteAccount(password),
                      success: S.accountDeleted,
                    );
                    if (done) await state.signOut();
                  }, color: context.colors.error),
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _EditForm extends StatefulWidget {
  const _EditForm(this.me);

  final Me me;

  @override
  State<_EditForm> createState() => _EditFormState();
}

class _EditFormState extends State<_EditForm> {
  final _form = GlobalKey<FormState>();
  late final _first = TextEditingController(text: widget.me.firstName);
  late final _last = TextEditingController(text: widget.me.lastName);
  late final _email = TextEditingController(text: widget.me.email);
  final _phone = TextEditingController();
  final _password = TextEditingController();

  @override
  void dispose() {
    for (final c in [_first, _last, _email, _phone, _password]) {
      c.dispose();
    }
    super.dispose();
  }

  /// Yalnızca değişen alanlar gönderilir; sunucu telefonu maskeli döndürdüğü için boşsa dokunulmaz.
  Json get _changes {
    final email = _email.text.trim();
    return {
      if (_first.text.trim() != widget.me.firstName) 'first_name': _first.text.trim(),
      if (_last.text.trim() != widget.me.lastName) 'last_name': _last.text.trim(),
      if (_phone.text.trim().isNotEmpty) 'phone': _phone.text.trim(),
      if (email != widget.me.email) ...{'email': email, 'current_password': _password.text},
    };
  }

  Future<void> _save() async {
    if (!_form.currentState!.validate()) return;
    final state = context.read<AppState>();
    final done = await attempt(
      context,
      () async => state.setMe(await state.accounts.update(_changes)),
      success: S.saved,
    );
    if (done && mounted) Navigator.pop(context);
  }

  @override
  Widget build(BuildContext context) {
    const gap = SizedBox(height: 12);
    return Form(
      key: _form,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          _AvatarEditor(widget.me),
          const SizedBox(height: 18),
          TextFormField(
            controller: _first,
            decoration: const InputDecoration(labelText: S.firstName),
            validator: validateName,
          ),
          gap,
          TextFormField(
            controller: _last,
            decoration: const InputDecoration(labelText: S.lastName),
            validator: validateName,
          ),
          gap,
          TextFormField(
            controller: _phone,
            keyboardType: TextInputType.phone,
            decoration: InputDecoration(labelText: S.phone, hintText: widget.me.phoneMasked ?? S.phoneHint),
          ),
          gap,
          TextFormField(
            controller: _email,
            onChanged: (_) => setState(() {}),
            decoration: const InputDecoration(labelText: S.email, helperText: S.emailChange, helperMaxLines: 2),
            validator: validateEmail,
          ),
          if (_email.text.trim() != widget.me.email) ...[
            gap,
            PasswordField(controller: _password, label: S.currentPassword),
          ],
          const SizedBox(height: 18),
          BusyButton(label: S.save, onPressed: _save),
        ],
      ),
    );
  }
}

/// Profil resmi seç, çek veya kaldır. Sonuç hemen kaydedilir (profil formundaki Kaydet düğmesinden bağımsızdır)
/// ve oturumdaki kullanıcı güncellenir; böylece profil sayfasındaki avatar da anında değişir.
class _AvatarEditor extends StatelessWidget {
  const _AvatarEditor(this.initial);

  /// Panel açıldığındaki kullanıcı; güncel hali AppState'ten okunur.
  final Me initial;

  Future<void> _pick(BuildContext context, ImageSource source) async {
    final state = context.read<AppState>();
    final bytes = await pickPhotoBytes(source);
    if (bytes == null || !context.mounted) return;
    await attempt(context, () async => state.setMe(await state.accounts.uploadAvatar(bytes)),
        success: S.profilePhotoSaved);
  }

  Future<void> _remove(BuildContext context) async {
    final state = context.read<AppState>();
    await attempt(context, () async => state.setMe(await state.accounts.deleteAvatar()),
        success: S.profilePhotoRemoved);
  }

  @override
  Widget build(BuildContext context) {
    final me = context.watch<AppState>().me ?? initial;
    return Row(
      children: [
        Avatar(me.displayName, size: 72, organization: me.isOrganization, path: me.avatarPath),
        const SizedBox(width: 16),
        Expanded(
          child: Wrap(
            spacing: 8,
            runSpacing: 4,
            children: [
              OutlinedButton.icon(
                onPressed: () => _pick(context, ImageSource.gallery),
                icon: const Icon(Icons.photo_library_outlined),
                label: const Text(S.pickPhoto),
              ),
              if (ImagePicker().supportsImageSource(ImageSource.camera))
                OutlinedButton.icon(
                  onPressed: () => _pick(context, ImageSource.camera),
                  icon: const Icon(Icons.photo_camera_outlined),
                  label: const Text(S.takePhoto),
                ),
              if (me.avatarPath != null)
                TextButton.icon(
                  onPressed: () => _remove(context),
                  icon: const Icon(Icons.delete_outline_rounded),
                  label: const Text(S.removePhoto),
                ),
            ],
          ),
        ),
      ],
    );
  }
}

class _PasswordForm extends StatefulWidget {
  const _PasswordForm();

  @override
  State<_PasswordForm> createState() => _PasswordFormState();
}

class _PasswordFormState extends State<_PasswordForm> {
  final _form = GlobalKey<FormState>();
  final _current = TextEditingController();
  final _next = TextEditingController();

  @override
  void dispose() {
    _current.dispose();
    _next.dispose();
    super.dispose();
  }

  Future<void> _save() async {
    if (!_form.currentState!.validate()) return;
    final state = context.read<AppState>();
    final done = await attempt(
      context,
      // Yanıttaki yeni oturum anahtarı kullanılır; eskisi artık geçersizdir.
      () async => state.signIn(await state.accounts.changePassword(_current.text, _next.text)),
      success: S.passwordChanged,
    );
    if (done && mounted) Navigator.pop(context);
  }

  @override
  Widget build(BuildContext context) => Form(
        key: _form,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            PasswordField(controller: _current, label: S.currentPassword),
            const SizedBox(height: 12),
            PasswordField(controller: _next, label: S.newPassword, isNew: true),
            const SizedBox(height: 18),
            BusyButton(label: S.changePassword, onPressed: _save),
          ],
        ),
      );
}
