import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../api/account_api.dart';
import '../api/admin_api.dart';
import '../api/community_api.dart';
import '../api/listing_api.dart';
import '../api/request_api.dart';
import '../config/app_config.dart';
import '../models/account.dart';
import '../models/meta.dart';
import 'api_client.dart';

/// Uygulamanın ortak durumu: oturum, katalog, tema, okunmamış bildirim sayısı.
/// Ekranlar `context.watch<AppState>()` ile okur, değişince yeniden çizilir.
class AppState extends ChangeNotifier {
  AppState._(this.client, this._prefs, this._secure)
      : accounts = AccountApi(client),
        listings = ListingApi(client),
        requests = RequestApi(client),
        community = CommunityApi(client),
        admin = AdminApi(client) {
    client.onSignedOut = _forgetSession;
  }

  static const _tokenKey = 'token';
  static const _themeKey = 'theme';
  static const _urlKey = 'server';

  final ApiClient client;
  final SharedPreferences _prefs;
  final FlutterSecureStorage _secure;

  final AccountApi accounts;
  final ListingApi listings;
  final RequestApi requests;
  final CommunityApi community;
  final AdminApi admin;

  Meta meta = Meta.empty;
  Me? me;
  int unread = 0;
  ThemeMode themeMode = ThemeMode.system;

  /// Bir kayıt değiştiğinde artar; açık listeler bunu dinleyip kendini yeniler.
  final ValueNotifier<int> changes = ValueNotifier(0);
  Timer? _inboxTimer;

  bool get signedIn => me != null;
  bool get isAdmin => me?.isAdmin ?? false;

  static Future<AppState> start({ApiClient? client}) async {
    final prefs = await SharedPreferences.getInstance();
    final state = AppState._(
      client ?? ApiClient((AppConfig.canEditServer ? prefs.getString(_urlKey) : null) ?? AppConfig.defaultUrl),
      prefs,
      const FlutterSecureStorage(),
    );
    state.themeMode = ThemeMode.values.byName(prefs.getString(_themeKey) ?? ThemeMode.system.name);
    state.client.token = await state._readToken();
    await state.refresh();
    return state;
  }

  /// Katalog ve oturum yeniden okunur. Sunucu kapalıysa uygulama yine açılır, ekranlar hata gösterir.
  Future<void> refresh() async {
    try {
      meta = await community.meta();
      if (client.token != null) me = await accounts.me();
    } on ApiError {
      // Ekranlar kendi isteklerinde hatayı ve "tekrar dene" düğmesini gösterir.
    }
    _watchInbox();
    notifyListeners();
  }

  Future<void> signIn(Session session) async {
    client.token = session.token;
    me = session.user;
    await _writeToken(session.token);
    _watchInbox();
    touch();
  }

  Future<void> signOut() async {
    await _writeToken(null);
    _forgetSession();
  }

  void _forgetSession() {
    client.token = null;
    me = null;
    unread = 0;
    unawaited(_writeToken(null));
    _watchInbox();
    touch();
  }

  void setMe(Me value) {
    me = value;
    notifyListeners();
  }

  Future<void> reloadMe() async {
    if (client.token != null) setMe(await accounts.me());
  }

  /// Kayıt değişti: açık listeler yenilensin.
  void touch() {
    changes.value++;
    notifyListeners();
  }

  Future<void> setTheme(ThemeMode mode) async {
    themeMode = mode;
    notifyListeners();
    await _prefs.setString(_themeKey, mode.name);
  }

  /// Sunucu değişirse eski oturum o sunucuya ait olduğu için kapatılır.
  Future<void> setServer(String url) async {
    final clean = url.trim().replaceAll(RegExp(r'/+$'), '');
    if (clean == client.baseUrl) return refresh();
    await signOut();
    client.baseUrl = clean;
    await _prefs.setString(_urlKey, clean);
    meta = await community.meta();
    touch();
  }

  Future<void> reloadUnread() async {
    if (!signedIn) return;
    try {
      final count = await community.unreadCount();
      if (count != unread) {
        unread = count;
        touch();
      }
    } on ApiError {
      // Sayaç bir sonraki turda yeniden denenir.
    }
  }

  void _watchInbox() {
    _inboxTimer?.cancel();
    if (!signedIn) return;
    unawaited(reloadUnread());
    _inboxTimer = Timer.periodic(AppConfig.inboxInterval, (_) => reloadUnread());
  }

  // Güvenli depo bazı masaüstü kurulumlarında yoktur; o durumda oturum yalnızca uygulama açıkken sürer.
  Future<String?> _readToken() async {
    try {
      return await _secure.read(key: _tokenKey);
    } on Exception {
      return null;
    }
  }

  Future<void> _writeToken(String? token) async {
    try {
      token == null ? await _secure.delete(key: _tokenKey) : await _secure.write(key: _tokenKey, value: token);
    } on Exception {
      // Yukarıdaki açıklamaya bakın.
    }
  }

  @override
  void dispose() {
    _inboxTimer?.cancel();
    changes.dispose();
    super.dispose();
  }
}
