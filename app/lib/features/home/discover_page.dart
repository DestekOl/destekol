import 'dart:async';

import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:latlong2/latlong.dart';
import 'package:provider/provider.dart';

import '../../config/app_config.dart';
import '../../config/strings.dart';
import '../../core/api_client.dart';
import '../../core/app_state.dart';
import '../../core/icons.dart';
import '../../core/location.dart';
import '../../models/listing.dart';
import '../../theme/app_theme.dart';
import '../../widgets/common.dart';
import '../../widgets/map_box.dart';
import '../listings/listing_card.dart';
import '../shell/app_shell.dart';
import 'hero_panel.dart';

/// Ana sayfa: arama, süzgeç, liste ve harita.
class DiscoverPage extends StatefulWidget {
  const DiscoverPage({super.key});

  @override
  State<DiscoverPage> createState() => _DiscoverPageState();
}

class _DiscoverPageState extends State<DiscoverPage> {
  final _search = TextEditingController();
  late final AppState _state;
  Timer? _delay;
  ListingFilter _filter = const ListingFilter();
  List<Listing>? _items;
  int _total = 0;
  ApiError? _error;
  bool _map = false;

  /// Yavaş gelen eski yanıt yenisinin üzerine yazmasın diye her aramaya numara verilir.
  int _query = 0;

  @override
  void initState() {
    super.initState();
    _state = context.read<AppState>();
    _state.changes.addListener(_reload);
    _reload();
  }

  @override
  void dispose() {
    _state.changes.removeListener(_reload);
    _delay?.cancel();
    _search.dispose();
    super.dispose();
  }

  Future<void> _reload() => _load(0);

  Future<void> _load(int offset) async {
    final query = ++_query;
    try {
      final page = await _state.listings.search(_filter, limit: AppConfig.pageSize, offset: offset);
      if (!mounted || query != _query) return;
      setState(() {
        _items = offset == 0 ? page.items : [...?_items, ...page.items];
        _total = page.total;
        _error = null;
      });
    } on ApiError catch (error) {
      if (mounted && query == _query) setState(() => _error = error);
    }
  }

  void _apply(ListingFilter filter) {
    setState(() => _filter = filter);
    _reload();
  }

  void _onText(String text) {
    _delay?.cancel();
    _delay = Timer(AppConfig.searchDelay, () => _apply(_filter.copy(text: () => text.trim())));
  }

  Future<void> _nearMe(double? radius) async {
    if (radius == null) return _apply(_filter.copy(near: () => null));
    final place = _filter.nearby ? LatLng(_filter.lat!, _filter.lon!) : await currentLocation();
    if (!mounted) return;
    if (place == null) return toast(context, S.locationDenied);
    _apply(_filter.copy(near: () => (place.latitude, place.longitude, radius)));
  }

  @override
  Widget build(BuildContext context) {
    final items = _items;
    final phone = MediaQuery.sizeOf(context).width < AppConfig.railFrom;
    return Scaffold(
      appBar: phone ? AppBar(title: const Wordmark(size: 22), actions: const [InboxButton(), SizedBox(width: 8)]) : null,
      body: PageBody(
        onRefresh: () async {
          if (_state.meta.isEmpty) await _state.refresh();
          await _reload();
        },
        children: [
          SizedBox(height: phone ? 4 : 24),
          if (_filter.isEmpty && !_map) ...[const HeroPanel(), const SizedBox(height: 24)],
          _searchRow(context),
          const SizedBox(height: 12),
          _categories(context),
          const SizedBox(height: 16),
          if (items == null && _error == null)
            const Padding(padding: EdgeInsets.all(48), child: Center(child: CircularProgressIndicator()))
          else if (items == null || (_error != null && items.isEmpty))
            EmptyState(
              icon: Icons.cloud_off_rounded,
              title: _error?.message ?? S.networkError,
              action: S.retry,
              onAction: () async {
                await _state.refresh();
                await _reload();
              },
            )
          else ...[
            _resultsRow(context),
            const SizedBox(height: 12),
            if (_map)
              _mapView(items)
            else if (items.isEmpty)
              EmptyState(
                icon: Icons.search_off_rounded,
                title: S.noListings,
                text: S.noListingsHint,
                action: _filter.isEmpty ? S.navNew : S.clearFilters,
                onAction: () {
                  if (_filter.isEmpty) return context.go('/new');
                  _search.clear();
                  _apply(const ListingFilter());
                },
              )
            else
              ListingGrid(items),
            if (items.length < _total)
              Padding(
                padding: const EdgeInsets.only(top: 20),
                child: Center(
                  child: BusyButton(label: S.loadMore, outlined: true, onPressed: () => _load(items.length)),
                ),
              ),
          ],
        ],
      ),
    );
  }

  Widget _searchRow(BuildContext context) {
    final meta = context.watch<AppState>().meta;
    return Wrap(
      spacing: 10,
      runSpacing: 10,
      crossAxisAlignment: WrapCrossAlignment.center,
      children: [
        SizedBox(
          width: 340,
          child: TextField(
            controller: _search,
            onChanged: _onText,
            textInputAction: TextInputAction.search,
            decoration: const InputDecoration(
              hintText: S.searchHint,
              prefixIcon: Icon(Icons.search_rounded),
              isDense: true,
            ),
          ),
        ),
        SegmentedButton<String?>(
          showSelectedIcon: false,
          segments: const [
            ButtonSegment(value: null, label: Text(S.all)),
            ButtonSegment(value: 'OFFER', label: Text(S.offers)),
            ButtonSegment(value: 'NEED', label: Text(S.needs)),
          ],
          selected: {_filter.kind},
          onSelectionChanged: (v) => _apply(_filter.copy(kind: () => v.first)),
        ),
        MenuAnchor(
          menuChildren: [
            SizedBox(
              height: 360,
              width: 220,
              child: ListView(
                children: [
                  MenuItemButton(
                    onPressed: () => _apply(_filter.copy(city: () => null)),
                    child: const Text(S.allCities),
                  ),
                  for (final city in meta.provinces)
                    MenuItemButton(
                      onPressed: () => _apply(_filter.copy(city: () => city)),
                      child: Text(city),
                    ),
                ],
              ),
            ),
          ],
          builder: (_, menu, _) => ActionChip(
            avatar: const Icon(Icons.location_city_rounded, size: 18),
            label: Text(_filter.city ?? S.allCities),
            onPressed: () => menu.isOpen ? menu.close() : menu.open(),
          ),
        ),
        MenuAnchor(
          menuChildren: [
            MenuItemButton(onPressed: () => _nearMe(null), child: const Text(S.all)),
            for (final km in AppConfig.radiusChoices)
              MenuItemButton(onPressed: () => _nearMe(km), child: Text(S.within(km))),
          ],
          builder: (_, menu, _) => ActionChip(
            avatar: const Icon(Icons.my_location_rounded, size: 18),
            label: Text(_filter.nearby ? S.within(_filter.radiusKm!) : S.nearMe),
            onPressed: () => menu.isOpen ? menu.close() : menu.open(),
          ),
        ),
        for (final tag in _filter.tags)
          InputChip(
            label: Text(tag.query),
            onDeleted: () => _apply(_filter.copy(tags: [..._filter.tags]..remove(tag))),
          ),
      ],
    );
  }

  Widget _categories(BuildContext context) {
    final meta = context.watch<AppState>().meta;
    return SingleChildScrollView(
      scrollDirection: Axis.horizontal,
      child: Row(
        children: [
          for (final c in meta.categories)
            Padding(
              padding: const EdgeInsets.only(right: 8),
              child: FilterChip(
                avatar: Icon(iconFor(c.icon), size: 18, color: context.tones.give),
                label: Text(c.name),
                selected: _filter.category == c.code,
                onSelected: (on) => _apply(_filter.copy(category: () => on ? c.code : null)),
              ),
            ),
          // Projenin sonraki adımları (Burs, Fidan): görünür ama seçilemez.
          for (final u in meta.upcoming.values)
            Padding(
              padding: const EdgeInsets.only(right: 8),
              child: Tooltip(
                message: u.text,
                child: FilterChip(
                  avatar: Icon(iconFor(u.icon), size: 18, color: context.tones.muted),
                  label: Text('${u.label} · ${S.about}'),
                  onSelected: null,
                ),
              ),
            ),
        ],
      ),
    );
  }

  Widget _resultsRow(BuildContext context) => Row(
        children: [
          Expanded(child: Text(S.results(_total), style: context.text.titleLarge)),
          SegmentedButton<bool>(
            showSelectedIcon: false,
            segments: const [
              ButtonSegment(value: false, icon: Icon(Icons.grid_view_rounded), tooltip: S.listView),
              ButtonSegment(value: true, icon: Icon(Icons.map_rounded), tooltip: S.mapView),
            ],
            selected: {_map},
            onSelectionChanged: (v) => setState(() => _map = v.first),
          ),
        ],
      );

  Widget _mapView(List<Listing> items) {
    final center = _filter.nearby
        ? LatLng(_filter.lat!, _filter.lon!)
        : items.isNotEmpty
            ? LatLng(items.first.latitude, items.first.longitude)
            : LatLng(_state.meta.latitude, _state.meta.longitude);
    return SizedBox(
      height: 520,
      child: MapBox(
        key: ValueKey(center),
        center: center,
        zoom: 12,
        pins: [
          for (final l in items)
            MapPin(
              LatLng(l.latitude, l.longitude),
              icon: iconFor(_state.meta.category(l.category)?.icon),
              color: l.isOffer ? Brand.navy : Brand.orange,
              label: l.title,
              onTap: () => context.push('/listing/${l.id}'),
            ),
        ],
      ),
    );
  }
}
