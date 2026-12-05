import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';

import '../../config/app_config.dart';
import '../../config/strings.dart';
import '../../core/app_state.dart';
import '../../theme/app_theme.dart';
import '../../widgets/nav_icons.dart';

/// Simgenin dokunma ve sayfa açılışındaki küçük hareketi (bkz. widgets/nav_icons.dart).
enum _Motion { none, compass, box, bell }

class _Destination {
  const _Destination(this.path, this.label, this.icon, this.activeIcon, [this.motion = _Motion.none]);

  final String path, label;
  final IconData icon, activeIcon;
  final _Motion motion;

  /// Hedefin simgesi. [selected] dolu/çizgili hali seçer; [active] bu sayfanın şu an açık olduğunu,
  /// [pulse] ise dokunma sayısını bildirir (ikisi de hareketi tetikler). [unread] yalnız çan içindir.
  Widget iconWidget({required bool selected, bool active = false, int pulse = 0, int unread = 0, Color? color}) {
    return switch (motion) {
      _Motion.compass => CompassIcon(filled: selected, active: active, pulse: pulse, color: color),
      _Motion.box => BoxIcon(filled: selected, active: active, pulse: pulse, color: color),
      _Motion.bell => BellIcon(icon: selected ? activeIcon : icon, unread: unread, color: color),
      _Motion.none => Icon(selected ? activeIcon : icon, color: color),
    };
  }
}

const _discover =
    _Destination('/', S.navDiscover, Icons.explore_outlined, Icons.explore_rounded, _Motion.compass);
const _requests = _Destination('/requests', S.navRequests, Icons.handshake_outlined, Icons.handshake_rounded);
const _new = _Destination('/new', S.navNew, Icons.add_circle_outline_rounded, Icons.add_circle_rounded);
const _mine =
    _Destination('/mine', S.navMine, Icons.inventory_2_outlined, Icons.inventory_2_rounded, _Motion.box);
const _profile = _Destination('/profile', S.navProfile, Icons.person_outline_rounded, Icons.person_rounded);
const _inbox =
    _Destination('/inbox', S.navInbox, Icons.notifications_outlined, Icons.notifications_rounded, _Motion.bell);
const _admin =
    _Destination('/admin', S.navAdmin, Icons.admin_panel_settings_outlined, Icons.admin_panel_settings_rounded);
const _settings = _Destination('/settings', S.settings, Icons.tune_rounded, Icons.tune_rounded);

const _accountPages = ['/verify', '/addresses', '/settings', '/admin'];

/// Sayfaların çevresi: telefonda alt çubuk, tablette dar, masaüstünde geniş yan menü.
/// Klavye: Ctrl+N yeni ilan, Ctrl+1..4 ana sayfalar.
class AppShell extends StatelessWidget {
  const AppShell({super.key, required this.path, required this.child});

  final String path;
  final Widget child;

  bool _isActive(_Destination d) => d.path == '/' ? path == '/' : path.startsWith(d.path);

  @override
  Widget build(BuildContext context) {
    final width = MediaQuery.sizeOf(context).width;
    final wide = width >= AppConfig.railFrom;
    void go(String to) => context.go(to);
    return CallbackShortcuts(
      bindings: {
        const SingleActivator(LogicalKeyboardKey.keyN, control: true): () => go('/new'),
        const SingleActivator(LogicalKeyboardKey.digit1, control: true): () => go('/'),
        const SingleActivator(LogicalKeyboardKey.digit2, control: true): () => go('/requests'),
        const SingleActivator(LogicalKeyboardKey.digit3, control: true): () => go('/mine'),
        const SingleActivator(LogicalKeyboardKey.digit4, control: true): () => go('/profile'),
      },
      child: Focus(
        autofocus: true,
        child: wide
            ? Scaffold(
                body: SafeArea(
                  child: Row(
                    children: [
                      _SideBar(extended: width >= AppConfig.sidebarFrom, isActive: _isActive),
                      VerticalDivider(width: 1, color: context.tones.line),
                      Expanded(child: child),
                    ],
                  ),
                ),
              )
            : _PhoneShell(isActive: _isActive, path: path, child: child),
      ),
    );
  }
}

class _PhoneShell extends StatefulWidget {
  const _PhoneShell({required this.isActive, required this.path, required this.child});

  final bool Function(_Destination) isActive;
  final String path;
  final Widget child;

  @override
  State<_PhoneShell> createState() => _PhoneShellState();
}

class _PhoneShellState extends State<_PhoneShell> {
  static const items = [_discover, _requests, _new, _mine, _profile];

  /// Her sekmeye kaç kez dokunulduğu; simge hareketi (zaten açık sekmeye dokunulunca da) buradan tetiklenir.
  final taps = List<int>.filled(items.length, 0);

  @override
  Widget build(BuildContext context) {
    final isActive = widget.isActive, path = widget.path;
    // Ayrıntı sayfalarında alt çubuk gizlenir; dönülecek sayfa yoksa (bağlantıyla gelindi) çubuk kalır.
    final top = items.any((d) => d.path == path) || !GoRouter.of(context).canPop();
    // Alt çubukta karşılığı olmayan hesap sayfaları (doğrulama, adresler...) Profil altında görünür.
    final index = _accountPages.contains(path) ? items.indexOf(_profile) : items.indexWhere(isActive);
    return Scaffold(
      body: widget.child,
      bottomNavigationBar: !top
          ? null
          : NavigationBar(
              selectedIndex: index < 0 ? 0 : index,
              onDestinationSelected: (i) {
                setState(() => taps[i]++);
                context.go(items[i].path);
              },
              destinations: [
                for (var i = 0; i < items.length; i++)
                  NavigationDestination(
                    // Çubuk iki simgeyi üst üste tutar; ikisi de aynı tetikleyiciyi alır, görünen oynar.
                    icon: items[i].iconWidget(selected: false, active: isActive(items[i]), pulse: taps[i]),
                    selectedIcon: items[i].iconWidget(selected: true, active: isActive(items[i]), pulse: taps[i]),
                    label: items[i].label,
                  ),
              ],
            ),
    );
  }
}

class _SideBar extends StatelessWidget {
  const _SideBar({required this.extended, required this.isActive});

  final bool extended;
  final bool Function(_Destination) isActive;

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    Widget item(_Destination d, {int badge = 0}) => _SideItem(
          destination: d,
          active: isActive(d),
          extended: extended,
          badge: badge,
        );
    return Container(
      width: extended ? 232 : 80,
      color: context.colors.surfaceContainerLowest,
      padding: EdgeInsets.symmetric(horizontal: extended ? 14 : 10, vertical: 18),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Padding(
            padding: const EdgeInsets.only(left: 6, bottom: 20),
            child: Wordmark(compact: !extended),
          ),
          item(_discover),
          item(_requests),
          item(_mine),
          if (state.signedIn) item(_inbox, badge: state.unread),
          const SizedBox(height: 12),
          extended
              ? FilledButton.icon(
                  onPressed: () => context.go('/new'),
                  icon: const Icon(Icons.add_rounded),
                  label: const Text(S.navNew),
                )
              : IconButton.filled(
                  tooltip: S.navNew,
                  onPressed: () => context.go('/new'),
                  icon: const Icon(Icons.add_rounded),
                ),
          const Spacer(),
          if (state.isAdmin) item(_admin),
          item(_settings),
          if (state.signedIn)
            item(_profile)
          else
            item(const _Destination('/login', S.login, Icons.login_rounded, Icons.login_rounded)),
        ],
      ),
    );
  }
}

class _SideItem extends StatefulWidget {
  const _SideItem({required this.destination, required this.active, required this.extended, required this.badge});

  final _Destination destination;
  final bool active, extended;
  final int badge;

  @override
  State<_SideItem> createState() => _SideItemState();
}

class _SideItemState extends State<_SideItem> {
  /// Öğeye dokunma sayısı; açık sayfaya yeniden dokunulunca da simge hareketi oynar.
  int taps = 0;

  @override
  Widget build(BuildContext context) {
    final destination = widget.destination, active = widget.active, extended = widget.extended, badge = widget.badge;
    final color = active ? context.tones.give : context.colors.onSurface;
    final icon = Badge(
      isLabelVisible: badge > 0,
      label: Text('$badge'),
      backgroundColor: Brand.orange,
      child: destination.iconWidget(selected: active, active: active, pulse: taps, unread: badge, color: color),
    );
    return Padding(
      padding: const EdgeInsets.only(bottom: 4),
      child: Tooltip(
        message: extended ? '' : destination.label,
        child: Material(
          color: active ? context.tones.giveSoft : Colors.transparent,
          borderRadius: BorderRadius.circular(12),
          child: InkWell(
            borderRadius: BorderRadius.circular(12),
            onTap: () {
              setState(() => taps++);
              context.go(destination.path);
            },
            child: Padding(
              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
              child: extended
                  ? Row(
                      children: [
                        icon,
                        const SizedBox(width: 14),
                        Text(
                          destination.label,
                          style: TextStyle(
                            color: color,
                            fontSize: 15,
                            fontWeight: active ? FontWeight.w700 : FontWeight.w500,
                          ),
                        ),
                      ],
                    )
                  : icon,
            ),
          ),
        ),
      ),
    );
  }
}

/// Logo ve üç renkli yazı.
class Wordmark extends StatelessWidget {
  const Wordmark({super.key, this.compact = false, this.size = 26});

  final bool compact;
  final double size;

  @override
  Widget build(BuildContext context) {
    final mark = Image.asset('assets/images/mark.png', height: size * 1.3, semanticLabel: S.appName);
    if (compact) return mark;
    final style = TextStyle(fontSize: size, fontWeight: FontWeight.w900, letterSpacing: -1, height: 1);
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        mark,
        const SizedBox(width: 8),
        Text.rich(
          TextSpan(children: [
            TextSpan(text: 'destek', style: TextStyle(color: context.tones.give)),
            const TextSpan(text: 'o', style: TextStyle(color: Brand.orange)),
            TextSpan(text: 'l', style: TextStyle(color: context.tones.done)),
          ]),
          style: style,
        ),
      ],
    );
  }
}

/// Telefon üst çubuğundaki bildirim düğmesi; yan menü olan ekranlarda görünmez.
class InboxButton extends StatelessWidget {
  const InboxButton({super.key});

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    if (!state.signedIn || MediaQuery.sizeOf(context).width >= AppConfig.railFrom) return const SizedBox.shrink();
    return IconButton(
      tooltip: S.navInbox,
      onPressed: () => context.push('/inbox'),
      icon: Badge(
        isLabelVisible: state.unread > 0,
        label: Text('${state.unread}'),
        backgroundColor: Brand.orange,
        child: BellIcon(icon: Icons.notifications_outlined, unread: state.unread),
      ),
    );
  }
}
