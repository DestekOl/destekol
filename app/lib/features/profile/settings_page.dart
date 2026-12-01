import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';

import '../../config/app_config.dart';
import '../../config/strings.dart';
import '../../core/app_state.dart';
import '../../theme/app_theme.dart';
import '../../widgets/common.dart';

/// Görünüm ayarı. Geliştirme sürümünde sunucu adresi de değiştirilebilir.
class SettingsPage extends StatefulWidget {
  const SettingsPage({super.key});

  @override
  State<SettingsPage> createState() => _SettingsPageState();
}

class _SettingsPageState extends State<SettingsPage> {
  late final _url = TextEditingController(text: context.read<AppState>().client.baseUrl);

  @override
  void dispose() {
    _url.dispose();
    super.dispose();
  }

  Future<void> _connect() async {
    final uri = Uri.tryParse(_url.text.trim());
    if (uri == null || !uri.isScheme('http') && !uri.isScheme('https') || uri.host.isEmpty) {
      return toast(context, S.serverBad);
    }
    final state = context.read<AppState>();
    await attempt(context, () async {
      await state.setServer(_url.text);
      state.meta = await state.community.meta();
    }, success: S.serverOk);
  }

  @override
  Widget build(BuildContext context) {
    final state = context.watch<AppState>();
    return Scaffold(
      appBar: AppBar(
        leading: BackButton(onPressed: () => context.canPop() ? context.pop() : context.go('/')),
        title: const Text(S.settings),
      ),
      body: PageBody(
        width: AppConfig.formWidth,
        children: [
          const SectionTitle(S.theme),
          SegmentedButton<ThemeMode>(
            segments: const [
              ButtonSegment(value: ThemeMode.system, label: Text(S.themeSystem), icon: Icon(Icons.devices_rounded)),
              ButtonSegment(value: ThemeMode.light, label: Text(S.themeLight), icon: Icon(Icons.light_mode_rounded)),
              ButtonSegment(value: ThemeMode.dark, label: Text(S.themeDark), icon: Icon(Icons.dark_mode_rounded)),
            ],
            selected: {state.themeMode},
            onSelectionChanged: (v) => state.setTheme(v.first),
          ),
          if (AppConfig.canEditServer) ...[
            const SectionTitle(S.server),
            Text(S.serverText, style: TextStyle(color: context.tones.muted)),
            const SizedBox(height: 12),
            TextField(
              controller: _url,
              keyboardType: TextInputType.url,
              onSubmitted: (_) => _connect(),
              decoration: const InputDecoration(labelText: S.server, hintText: 'http://192.168.1.20:8000'),
            ),
            const SizedBox(height: 12),
            BusyButton(label: S.save, onPressed: _connect),
          ],
        ],
      ),
    );
  }
}
