import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../config/strings.dart';
import '../features/admin/admin_page.dart';
import '../features/auth/forgot_page.dart';
import '../features/auth/login_page.dart';
import '../features/auth/register_page.dart';
import '../features/auth/verify_page.dart';
import '../features/home/discover_page.dart';
import '../features/inbox/inbox_page.dart';
import '../features/listings/listing_form_page.dart';
import '../features/listings/listing_page.dart';
import '../features/listings/mine_page.dart';
import '../features/profile/addresses_page.dart';
import '../features/profile/profile_page.dart';
import '../features/profile/settings_page.dart';
import '../features/profile/user_page.dart';
import '../features/requests/request_page.dart';
import '../features/requests/requests_page.dart';
import '../features/shell/app_shell.dart';
import '../widgets/common.dart';
import 'app_state.dart';

/// Oturum gerektiren sayfaların başlangıcı; misafir girişe yönlendirilir ve sonra buraya döner.
const _private = ['/requests', '/mine', '/new', '/profile', '/inbox', '/verify', '/addresses', '/admin', '/edit'];
const _auth = ['/login', '/register', '/forgot'];

GoRouter buildRouter(AppState state, {String start = '/'}) => GoRouter(
      initialLocation: start,
      refreshListenable: state,
      redirect: (context, route) {
        final path = route.uri.path;
        if (!state.signedIn && _private.any(path.startsWith)) {
          return Uri(path: '/login', queryParameters: {'from': path}).toString();
        }
        if (state.signedIn && _auth.contains(path)) return route.uri.queryParameters['from'] ?? '/';
        if (path.startsWith('/admin') && !state.isAdmin) return '/';
        return null;
      },
      errorBuilder: (context, _) => Scaffold(
        body: Center(
          child: EmptyState(
            icon: Icons.explore_off_rounded,
            title: S.pageNotFound,
            action: S.goHome,
            onAction: () => context.go('/'),
          ),
        ),
      ),
      routes: [
        GoRoute(path: '/login', builder: (_, _) => const LoginPage()),
        GoRoute(path: '/register', builder: (_, _) => const RegisterPage()),
        GoRoute(path: '/forgot', builder: (_, _) => const ForgotPage()),
        ShellRoute(
          builder: (context, route, child) => AppShell(path: route.uri.path, child: child),
          routes: [
            _page('/', (_) => const DiscoverPage()),
            _page('/listing/:id', (r) => ListingPageView(id: _id(r), key: ValueKey('listing${_id(r)}'))),
            _page('/edit/:id', (r) => ListingFormPage(listingId: _id(r))),
            _page('/new', (r) => ListingFormPage(offer: r.uri.queryParameters['kind'] != 'NEED')),
            _page('/mine', (_) => const MinePage()),
            _page('/requests', (_) => const RequestsPage()),
            _page('/requests/:id', (r) => RequestRoute(id: _id(r))),
            _page('/inbox', (_) => const InboxPage()),
            _page('/profile', (_) => const ProfilePage()),
            _page('/user/:id', (r) => UserPage(id: _id(r), key: ValueKey('user${_id(r)}'))),
            _page('/verify', (_) => const VerifyPage()),
            _page('/addresses', (_) => const AddressesPage()),
            _page('/settings', (_) => const SettingsPage()),
            _page('/admin', (_) => const AdminPage()),
          ],
        ),
      ],
    );

int _id(GoRouterState route) => int.tryParse(route.pathParameters['id'] ?? '') ?? 0;

GoRoute _page(String path, Widget Function(GoRouterState) builder) =>
    GoRoute(path: path, builder: (_, route) => builder(route));
