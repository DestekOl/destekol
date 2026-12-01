import 'package:flutter/material.dart';

/// Renkler logodan alınmıştır: lacivert el verir, turuncu el alır, buluşunca yeşil olur.
/// Uygulamada lacivert her zaman "bağış/veren", turuncu "ihtiyaç/alan", yeşil "teslim edildi" demektir.
abstract final class Brand {
  static const navy = Color(0xFF154472);
  static const navyDeep = Color(0xFF0E2F52);
  static const orange = Color(0xFFF28A2C);
  static const green = Color(0xFF4F8F43);
  static const red = Color(0xFFB93A2B);
}

/// Açık ve koyu temada değişen anlam renkleri.
class Tones extends ThemeExtension<Tones> {
  const Tones({
    required this.give,
    required this.giveSoft,
    required this.need,
    required this.needSoft,
    required this.done,
    required this.doneSoft,
    required this.muted,
    required this.line,
  });

  final Color give, giveSoft, need, needSoft, done, doneSoft, muted, line;

  static const light = Tones(
    give: Brand.navy,
    giveSoft: Color(0xFFE3EDF7),
    need: Color(0xFFB85A0E),
    needSoft: Color(0xFFFFEBD8),
    done: Color(0xFF3C7431),
    doneSoft: Color(0xFFE4F1E0),
    muted: Color(0xFF56677A),
    line: Color(0xFFD7E0E9),
  );
  static const dark = Tones(
    give: Color(0xFF9CC4EC),
    giveSoft: Color(0xFF173656),
    need: Color(0xFFFFB777),
    needSoft: Color(0xFF4A2E13),
    done: Color(0xFF9FD291),
    doneSoft: Color(0xFF1F3C1B),
    muted: Color(0xFF9DB0C3),
    line: Color(0xFF29405A),
  );

  Color kind({required bool offer}) => offer ? give : need;
  Color kindSoft({required bool offer}) => offer ? giveSoft : needSoft;

  @override
  Tones copyWith() => this;
  @override
  Tones lerp(Tones? other, double t) => t < .5 ? this : other ?? this;
}

extension ToneContext on BuildContext {
  Tones get tones => Theme.of(this).extension<Tones>()!;
  TextTheme get text => Theme.of(this).textTheme;
  ColorScheme get colors => Theme.of(this).colorScheme;
}

abstract final class AppTheme {
  static const radius = 16.0;

  static ThemeData build(Brightness brightness) {
    final dark = brightness == Brightness.dark;
    final tones = dark ? Tones.dark : Tones.light;
    final colors = ColorScheme.fromSeed(seedColor: Brand.navy, brightness: brightness).copyWith(
      primary: dark ? const Color(0xFF9CC4EC) : Brand.navy,
      onPrimary: dark ? Brand.navyDeep : Colors.white,
      primaryContainer: tones.giveSoft,
      onPrimaryContainer: tones.give,
      secondary: dark ? const Color(0xFFFFB777) : Brand.orange,
      onSecondary: dark ? const Color(0xFF3A1F05) : const Color(0xFF2B1603),
      secondaryContainer: tones.giveSoft,
      onSecondaryContainer: tones.give,
      surface: dark ? const Color(0xFF0D1C2E) : const Color(0xFFF3F7FA),
      onSurface: dark ? const Color(0xFFE6EEF6) : const Color(0xFF10233A),
      surfaceContainerLowest: dark ? const Color(0xFF14273D) : Colors.white,
      surfaceContainerLow: dark ? const Color(0xFF14273D) : Colors.white,
      surfaceContainer: dark ? const Color(0xFF172C45) : const Color(0xFFEAF0F6),
      surfaceContainerHigh: dark ? const Color(0xFF1B334F) : Colors.white,
      surfaceContainerHighest: dark ? const Color(0xFF213B5A) : const Color(0xFFE2EAF2),
      onSurfaceVariant: tones.muted,
      outline: tones.muted,
      outlineVariant: tones.line,
      error: dark ? const Color(0xFFFF9C8E) : Brand.red,
    );
    final base = ThemeData(useMaterial3: true, colorScheme: colors, fontFamily: 'Roboto', brightness: brightness);
    final shape = RoundedRectangleBorder(borderRadius: BorderRadius.circular(radius));
    TextStyle? heavy(TextStyle? s, double size) =>
        s?.copyWith(fontSize: size, fontWeight: FontWeight.w900, letterSpacing: -.4, height: 1.15);
    return base.copyWith(
      extensions: [tones],
      scaffoldBackgroundColor: colors.surface,
      textTheme: base.textTheme.copyWith(
        displaySmall: heavy(base.textTheme.displaySmall, 34),
        headlineMedium: heavy(base.textTheme.headlineMedium, 26),
        headlineSmall: heavy(base.textTheme.headlineSmall, 21),
        titleLarge: base.textTheme.titleLarge?.copyWith(fontSize: 18, fontWeight: FontWeight.w700),
        titleMedium: base.textTheme.titleMedium?.copyWith(fontWeight: FontWeight.w700),
        bodyLarge: base.textTheme.bodyLarge?.copyWith(height: 1.5),
        bodyMedium: base.textTheme.bodyMedium?.copyWith(height: 1.45),
      ),
      appBarTheme: AppBarTheme(
        backgroundColor: colors.surface,
        surfaceTintColor: Colors.transparent,
        scrolledUnderElevation: 0,
        centerTitle: false,
        titleTextStyle: heavy(base.textTheme.titleLarge, 21)?.copyWith(color: colors.onSurface),
      ),
      cardTheme: CardThemeData(
        color: colors.surfaceContainerLowest,
        elevation: 0,
        margin: EdgeInsets.zero,
        clipBehavior: Clip.antiAlias,
        shape: shape.copyWith(side: BorderSide(color: tones.line)),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: colors.surfaceContainerLowest,
        border: OutlineInputBorder(borderRadius: BorderRadius.circular(12)),
        enabledBorder:
            OutlineInputBorder(borderRadius: BorderRadius.circular(12), borderSide: BorderSide(color: tones.line)),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          minimumSize: const Size(64, 48),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
          textStyle: const TextStyle(fontFamily: 'Roboto', fontWeight: FontWeight.w700, fontSize: 15),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          minimumSize: const Size(64, 48),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
          side: BorderSide(color: tones.line),
        ),
      ),
      chipTheme: ChipThemeData(
        side: BorderSide(color: tones.line),
        backgroundColor: colors.surfaceContainerLowest,
        selectedColor: tones.giveSoft,
        showCheckmark: false,
        shape: const StadiumBorder(),
      ),
      navigationBarTheme: NavigationBarThemeData(
        backgroundColor: colors.surfaceContainerLowest,
        indicatorColor: tones.giveSoft,
        height: 68,
      ),
      snackBarTheme: SnackBarThemeData(
        behavior: SnackBarBehavior.floating,
        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
      ),
      dialogTheme: DialogThemeData(shape: shape, backgroundColor: colors.surfaceContainerLowest),
      dividerTheme: DividerThemeData(color: tones.line, space: 1),
      listTileTheme: const ListTileThemeData(contentPadding: EdgeInsets.symmetric(horizontal: 16)),
    );
  }
}
