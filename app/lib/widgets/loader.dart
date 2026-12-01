import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../config/strings.dart';
import '../core/api_client.dart';
import '../core/app_state.dart';
import 'common.dart';

/// Veri yükler; bekleme, hata ve "tekrar dene" durumlarını her ekran için aynı biçimde gösterir.
/// Bir kayıt değiştiğinde ([AppState.changes]) eski veri ekranda kalırken arka planda yeniler.
class Loader<T> extends StatefulWidget {
  const Loader({super.key, required this.load, required this.builder});

  final Future<T> Function() load;
  final Widget Function(BuildContext context, T data, Future<void> Function() reload) builder;

  @override
  State<Loader<T>> createState() => _LoaderState<T>();
}

class _LoaderState<T> extends State<Loader<T>> {
  T? _data;
  ApiError? _error;
  late final ValueNotifier<int> _changes;

  @override
  void initState() {
    super.initState();
    _changes = context.read<AppState>().changes..addListener(_load);
    _load();
  }

  @override
  void dispose() {
    _changes.removeListener(_load);
    super.dispose();
  }

  Future<void> _load() async {
    try {
      final data = await widget.load();
      if (!mounted) return;
      setState(() {
        _data = data;
        _error = null;
      });
    } on ApiError catch (error) {
      if (mounted) setState(() => _error = error);
    }
  }

  @override
  Widget build(BuildContext context) {
    final data = _data;
    if (data != null && !(_error?.status == 404)) return widget.builder(context, data, _load);
    if (_error != null) {
      return Center(
        child: SingleChildScrollView(
          child: EmptyState(
            icon: _error!.isNetwork ? Icons.cloud_off_rounded : Icons.error_outline_rounded,
            title: _error!.message,
            action: S.retry,
            onAction: () async {
              final state = context.read<AppState>();
              setState(() => _error = null);
              if (state.meta.isEmpty) await state.refresh();
              await _load();
            },
          ),
        ),
      );
    }
    return const Center(child: Padding(padding: EdgeInsets.all(48), child: CircularProgressIndicator()));
  }
}
