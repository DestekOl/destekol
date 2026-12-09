import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';

import '../config/app_config.dart';
import '../config/strings.dart';
import '../core/api_client.dart';
import '../core/app_state.dart';
import '../core/error_reporter.dart';
import '../core/icons.dart';
import '../theme/app_theme.dart';

void toast(BuildContext context, String text) {
  ScaffoldMessenger.of(context)
    ..hideCurrentSnackBar()
    ..showSnackBar(SnackBar(content: Text(text)));
}

/// Bir işlemi çalıştırır; hata olursa sunucunun açıklamasını gösterir. Başarılıysa true döner.
Future<bool> attempt(BuildContext context, Future<void> Function() action, {String? success}) async {
  try {
    await action();
    if (context.mounted && success != null) toast(context, success);
    return true;
  } on ApiError catch (error) {
    if (context.mounted) toast(context, error.message);
    return false;
  }
}

Future<bool> confirm(BuildContext context, {required String title, required String text, bool danger = true}) async {
  final answer = await showDialog<bool>(
    context: context,
    builder: (context) => AlertDialog(
      title: Text(title),
      content: ConstrainedBox(constraints: const BoxConstraints(maxWidth: 420), child: Text(text)),
      actions: [
        TextButton(onPressed: () => Navigator.pop(context, false), child: const Text(S.cancel)),
        FilledButton(
          style: danger
              ? FilledButton.styleFrom(
                  backgroundColor: context.colors.error, foregroundColor: context.colors.onError)
              : null,
          onPressed: () => Navigator.pop(context, true),
          child: Text(title),
        ),
      ],
    ),
  );
  return answer ?? false;
}

/// Tek satırlık metin sorar (gerekçe, not, parola). Vazgeçilirse null döner.
Future<String?> askText(
  BuildContext context, {
  required String title,
  required String label,
  String? help,
  int minLength = 0,
  bool secret = false,
}) {
  final controller = TextEditingController();
  return showDialog<String>(
    context: context,
    builder: (context) => StatefulBuilder(
      builder: (context, setState) {
        final ready = controller.text.trim().length >= minLength;
        void submit() => Navigator.pop(context, controller.text.trim());
        return AlertDialog(
          title: Text(title),
          content: SizedBox(
            width: 420,
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                if (help != null) ...[Text(help), const SizedBox(height: 16)],
                TextField(
                  controller: controller,
                  autofocus: true,
                  obscureText: secret,
                  decoration: InputDecoration(labelText: label),
                  onChanged: (_) => setState(() {}),
                  onSubmitted: ready ? (_) => submit() : null,
                ),
              ],
            ),
          ),
          actions: [
            TextButton(onPressed: () => Navigator.pop(context), child: const Text(S.cancel)),
            FilledButton(onPressed: ready ? submit : null, child: Text(title)),
          ],
        );
      },
    ),
  );
}

/// Telefonda alttan açılan sayfa, geniş ekranda pencere.
Future<T?> showPanel<T>(BuildContext context, {required String title, required WidgetBuilder builder, double width = 560}) {
  Widget body(BuildContext context) => Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(24, 20, 12, 8),
            child: Row(
              children: [
                Expanded(child: Text(title, style: context.text.headlineSmall)),
                IconButton(
                  tooltip: S.close,
                  onPressed: () => Navigator.pop(context),
                  icon: const Icon(Icons.close_rounded),
                ),
              ],
            ),
          ),
          Flexible(
            child: SingleChildScrollView(
              padding: const EdgeInsets.fromLTRB(24, 8, 24, 24),
              child: builder(context),
            ),
          ),
        ],
      );
  if (MediaQuery.sizeOf(context).width >= AppConfig.railFrom) {
    return showDialog<T>(
      context: context,
      builder: (context) => Dialog(
        child: ConstrainedBox(
          constraints: BoxConstraints(maxWidth: width, maxHeight: MediaQuery.sizeOf(context).height * .9),
          child: body(context),
        ),
      ),
    );
  }
  return showModalBottomSheet<T>(
    context: context,
    isScrollControlled: true,
    useSafeArea: true,
    builder: (context) => Padding(
      padding: EdgeInsets.only(bottom: MediaQuery.viewInsetsOf(context).bottom),
      child: body(context),
    ),
  );
}

/// İçeriği ortalar ve en geniş sınırını koyar; her sayfanın kenar boşluğu aynıdır.
class PageBody extends StatelessWidget {
  const PageBody({super.key, required this.children, this.width = AppConfig.contentWidth, this.onRefresh});

  final List<Widget> children;
  final double width;
  final Future<void> Function()? onRefresh;

  @override
  Widget build(BuildContext context) {
    final list = ListView(
      padding: const EdgeInsets.fromLTRB(20, 8, 20, 40),
      children: [
        Center(
          child: ConstrainedBox(
            constraints: BoxConstraints(maxWidth: width),
            child: Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: children),
          ),
        ),
      ],
    );
    return onRefresh == null ? list : RefreshIndicator(onRefresh: onRefresh!, child: list);
  }
}

class SectionTitle extends StatelessWidget {
  const SectionTitle(this.text, {super.key, this.trailing});

  final String text;
  final Widget? trailing;

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.only(top: 28, bottom: 12),
        child: Row(
          children: [
            Expanded(child: Text(text, style: context.text.headlineSmall)),
            ?trailing,
          ],
        ),
      );
}

class EmptyState extends StatelessWidget {
  const EmptyState({super.key, required this.icon, required this.title, this.text, this.action, this.onAction});

  final IconData icon;
  final String title;
  final String? text, action;
  final VoidCallback? onAction;

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.symmetric(vertical: 48, horizontal: 24),
        child: Column(
          children: [
            Container(
              padding: const EdgeInsets.all(20),
              decoration: BoxDecoration(color: context.tones.giveSoft, shape: BoxShape.circle),
              child: Icon(icon, size: 32, color: context.tones.give),
            ),
            const SizedBox(height: 16),
            Text(title, style: context.text.titleLarge, textAlign: TextAlign.center),
            if (text != null) ...[
              const SizedBox(height: 6),
              Text(text!, textAlign: TextAlign.center, style: TextStyle(color: context.tones.muted)),
            ],
            if (action != null) ...[
              const SizedBox(height: 20),
              FilledButton(onPressed: onAction, child: Text(action!)),
            ],
          ],
        ),
      );
}

/// Küçük renkli etiket (tür, durum).
class Pill extends StatelessWidget {
  const Pill(this.text, {super.key, required this.color, required this.background, this.icon});

  final String text;
  final Color color, background;
  final IconData? icon;

  factory Pill.kind(BuildContext context, {required bool offer}) => Pill(
        offer ? S.offer : S.need,
        color: context.tones.kind(offer: offer),
        background: context.tones.kindSoft(offer: offer),
      );

  factory Pill.request(BuildContext context, String status) {
    final tones = context.tones;
    final (color, soft) = switch (status) {
      'DELIVERED' => (tones.done, tones.doneSoft),
      'APPROVED' => (tones.give, tones.giveSoft),
      'PENDING' => (tones.need, tones.needSoft),
      _ => (tones.muted, context.colors.surfaceContainer),
    };
    return Pill(S.requestStatus[status] ?? status, color: color, background: soft);
  }

  @override
  Widget build(BuildContext context) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
        decoration: BoxDecoration(color: background, borderRadius: BorderRadius.circular(99)),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            if (icon != null) ...[Icon(icon, size: 14, color: color), const SizedBox(width: 4)],
            Flexible(
              child: Text(
                text,
                overflow: TextOverflow.ellipsis,
                style: TextStyle(color: color, fontSize: 12.5, fontWeight: FontWeight.w700),
              ),
            ),
          ],
        ),
      );
}

/// Yönetici rozeti. [compact] yalnız simgedir (kalabalık kart satırları için), yoksa "Yönetici" yazılı hap.
class AdminBadge extends StatelessWidget {
  const AdminBadge({super.key, this.compact = false});

  final bool compact;

  @override
  Widget build(BuildContext context) {
    final tones = context.tones;
    if (compact) {
      return Tooltip(
        message: S.adminBadge,
        child: Icon(Icons.admin_panel_settings_rounded, size: 16, color: tones.give),
      );
    }
    return Pill(S.adminBadge, icon: Icons.admin_panel_settings_rounded, color: tones.give, background: tones.giveSoft);
  }
}

/// Kişinin yuvarlak avatarı: [path] (sunucudaki `/uploads/...` yolu) doluysa profil resmi, yoksa (veya resim
/// yüklenemezse) baş harf; kurumlarda bina simgesi.
class Avatar extends StatelessWidget {
  const Avatar(this.name, {super.key, this.size = 40, this.organization = false, this.path});

  final String name;
  final double size;
  final bool organization;
  final String? path;

  @override
  Widget build(BuildContext context) {
    final radius = BorderRadius.circular(organization ? size * .28 : size);
    final fallback = Container(
      width: size,
      height: size,
      alignment: Alignment.center,
      decoration: BoxDecoration(color: context.tones.giveSoft, borderRadius: radius),
      child: organization
          ? Icon(Icons.apartment_rounded, size: size * .52, color: context.tones.give)
          : Text(
              name.isEmpty ? '?' : name.characters.first.toUpperCase(),
              style: TextStyle(fontWeight: FontWeight.w900, fontSize: size * .42, color: context.tones.give),
            ),
    );
    final url = path == null ? null : context.read<AppState>().client.photoUrl(path);
    if (url == null) return fallback;
    return ClipRRect(
      borderRadius: radius,
      child: Image.network(url, width: size, height: size, fit: BoxFit.cover, errorBuilder: (_, error, _) {
        ErrorReporter.image(url, error);
        return fallback;
      }),
    );
  }
}

/// İlan fotoğrafı; yoksa kategorinin simgesi, ilan türünün rengiyle.
class ListingPhoto extends StatelessWidget {
  const ListingPhoto({super.key, required this.path, required this.category, required this.offer, this.iconSize = 44});

  final String? path;
  final String category;
  final bool offer;
  final double iconSize;

  @override
  Widget build(BuildContext context) {
    final state = context.read<AppState>();
    final placeholder = ColoredBox(
      color: context.tones.kindSoft(offer: offer),
      child: Center(
        child: Icon(
          iconFor(state.meta.category(category)?.icon),
          size: iconSize,
          color: context.tones.kind(offer: offer),
        ),
      ),
    );
    final url = state.client.photoUrl(path);
    if (url == null) return SizedBox.expand(child: placeholder);
    return SizedBox.expand(
      child: Image.network(url, fit: BoxFit.cover, errorBuilder: (_, error, _) {
        ErrorReporter.image(url, error);
        return placeholder;
      }),
    );
  }
}

class Stars extends StatelessWidget {
  const Stars(this.score, {super.key, this.size = 18, this.onPick});

  final int score;
  final double size;
  final ValueChanged<int>? onPick;

  @override
  Widget build(BuildContext context) => Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          for (var i = 1; i <= 5; i++)
            if (onPick == null)
              Icon(i <= score ? Icons.star_rounded : Icons.star_outline_rounded, size: size, color: Brand.orange)
            else
              IconButton(
                tooltip: '$i',
                iconSize: size,
                onPressed: () => onPick!(i),
                icon: Icon(i <= score ? Icons.star_rounded : Icons.star_outline_rounded, color: Brand.orange),
              ),
        ],
      );
}

/// Sonucu beklerken kendini kilitleyen düğme; çift dokunuşta iki istek gitmez.
class BusyButton extends StatefulWidget {
  const BusyButton({super.key, required this.label, required this.onPressed, this.icon, this.outlined = false, this.color});

  final String label;
  final Future<void> Function()? onPressed;
  final IconData? icon;
  final bool outlined;
  final Color? color;

  @override
  State<BusyButton> createState() => _BusyButtonState();
}

class _BusyButtonState extends State<BusyButton> {
  bool _busy = false;

  Future<void> _run() async {
    setState(() => _busy = true);
    try {
      await widget.onPressed!();
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final action = _busy || widget.onPressed == null ? null : _run;
    final icon = _busy
        ? const SizedBox.square(dimension: 18, child: CircularProgressIndicator(strokeWidth: 2.4))
        : widget.icon == null
            ? null
            : Icon(widget.icon, size: 20);
    final label = Text(widget.label);
    if (widget.outlined) {
      return OutlinedButton.icon(
        onPressed: action,
        icon: icon,
        label: label,
        style: widget.color == null ? null : OutlinedButton.styleFrom(foregroundColor: widget.color),
      );
    }
    return FilledButton.icon(
      onPressed: action,
      icon: icon,
      label: label,
      style: widget.color == null
          ? null
          : FilledButton.styleFrom(backgroundColor: widget.color, foregroundColor: Colors.white),
    );
  }
}

/// Oturum gerektiren işlemden önce: misafirse giriş sayfasına gönderir.
bool requireLogin(BuildContext context) {
  if (context.read<AppState>().signedIn) return true;
  context.push('/login');
  return false;
}
