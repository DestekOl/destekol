import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:intl/date_symbol_data_local.dart';
import 'package:provider/provider.dart';

import 'config/strings.dart';
import 'core/app_state.dart';
import 'core/error_reporter.dart';
import 'core/router.dart';
import 'theme/app_theme.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await initializeDateFormatting('tr');
  final state = await AppState.start();
  ErrorReporter.install((body) => state.client.post('/client-errors', body));
  runApp(DestekolApp(state: state));
}

class DestekolApp extends StatefulWidget {
  const DestekolApp({super.key, required this.state});

  final AppState state;

  @override
  State<DestekolApp> createState() => _DestekolAppState();
}

class _DestekolAppState extends State<DestekolApp> {
  late final _router = buildRouter(widget.state);

  @override
  Widget build(BuildContext context) => ChangeNotifierProvider.value(
        value: widget.state,
        child: Selector<AppState, ThemeMode>(
          selector: (_, state) => state.themeMode,
          builder: (context, mode, _) => MaterialApp.router(
            title: S.appName,
            debugShowCheckedModeBanner: false,
            theme: AppTheme.build(Brightness.light),
            darkTheme: AppTheme.build(Brightness.dark),
            themeMode: mode,
            locale: const Locale('tr'),
            supportedLocales: const [Locale('tr')],
            localizationsDelegates: GlobalMaterialLocalizations.delegates,
            routerConfig: _router,
          ),
        ),
      );
}
