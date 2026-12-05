import 'dart:async';
import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../config/app_config.dart';

/// Ana gezinme simgelerinin ara sıra oynayan küçük hareketleri.
/// Hepsi tetiklenince bir kez oynar ve durur, sürekli dönen bir şey yoktur.
/// Sistemde hareket azaltma açıksa (`MediaQuery.disableAnimations`) hiçbiri oynamaz, simge durağan kalır.

/// Simgenin boyu ve rengi verilmediyse çevredeki `IconTheme`den (alt çubuk, yan menü) alınır.
({double size, Color? color}) _resolve(BuildContext context, double? size, Color? color) {
  final theme = IconTheme.of(context);
  return (size: size ?? theme.size ?? 24, color: color ?? theme.color);
}

/// Bir kez oynayan hareketin ortak iskeleti: [active] false'tan true'ya geçince (sayfa açılışı),
/// uygulama ilk açıldığında zaten true ise ve [pulse] değişince (dokunma) 0..1 arası ilerler.
class _OneShot extends StatefulWidget {
  const _OneShot({required this.duration, required this.active, required this.pulse, required this.builder});

  final Duration duration;
  final bool active;
  final int pulse;

  /// `t` hareketin ilerlemesidir (0 = duruş, 1 = bitiş); ikisinde de simge duruştaki görünümündedir.
  final Widget Function(BuildContext context, double t) builder;

  @override
  State<_OneShot> createState() => _OneShotState();
}

class _OneShotState extends State<_OneShot> with SingleTickerProviderStateMixin {
  late final AnimationController _controller = AnimationController(vsync: this, duration: widget.duration);
  bool _started = false;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    // MediaQuery initState içinde okunamaz; ilk açılışta zaten açık olan sayfa burada bir kez oynatılır.
    if (_started) return;
    _started = true;
    if (widget.active) _play();
  }

  @override
  void didUpdateWidget(_OneShot old) {
    super.didUpdateWidget(old);
    if ((widget.active && !old.active) || widget.pulse != old.pulse) _play();
  }

  void _play() {
    if (MediaQuery.disableAnimationsOf(context)) return;
    _controller.forward(from: 0);
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) =>
      AnimatedBuilder(animation: _controller, builder: (context, _) => widget.builder(context, _controller.value));
}

/// Keşfet simgesi: halka sabit, ibre dokunmada ve sayfa açılışında dönüp esneyerek yerine oturur.
/// Duruşta Material `explore` simgesiyle aynı çizilir; [filled] seçili (dolu) halidir.
class CompassIcon extends StatelessWidget {
  const CompassIcon({super.key, required this.filled, this.active = false, this.pulse = 0, this.size, this.color});

  final bool filled, active;
  final int pulse;
  final double? size;
  final Color? color;

  @override
  Widget build(BuildContext context) {
    final r = _resolve(context, size, color);
    return _OneShot(
      duration: AppConfig.navCompassDuration,
      active: active,
      pulse: pulse,
      builder: (context, t) => CustomPaint(
        size: Size.square(r.size),
        painter: _CompassPainter(
          color: r.color ?? Colors.black,
          filled: filled,
          // elasticOut tam tura varınca durur; fazlalığı ibrenin yaylanması olarak görünür.
          angle: 2 * math.pi * AppConfig.navCompassTurns * Curves.elasticOut.transform(t),
        ),
      ),
    );
  }
}

class _CompassPainter extends CustomPainter {
  const _CompassPainter({required this.color, required this.filled, required this.angle});

  final Color color;
  final bool filled;
  final double angle;

  /// İbre: eğik bir eşkenar dörtgen ve ortasında küçük bir delik (24x24 simge ızgarasında).
  static Path _needle() => Path()
    ..fillType = PathFillType.evenOdd
    ..moveTo(6.5, 17.5)
    ..lineTo(13.5, 13.5)
    ..lineTo(17.5, 6.5)
    ..lineTo(10.5, 10.5)
    ..close()
    ..addOval(Rect.fromCircle(center: const Offset(12, 12), radius: 1));

  @override
  void paint(Canvas canvas, Size size) {
    canvas.scale(size.width / 24);
    final paint = Paint()..color = color;
    if (filled) {
      // Dolu halde ibre diskten oyulur; ayrı katman oyma modunun alttaki sayfayı silmesini önler.
      canvas.saveLayer(const Rect.fromLTWH(0, 0, 24, 24), Paint());
      canvas.drawCircle(const Offset(12, 12), 10, paint);
      _drawNeedle(canvas, Paint()..blendMode = BlendMode.clear);
      canvas.restore();
    } else {
      canvas.drawCircle(
        const Offset(12, 12),
        9,
        paint
          ..style = PaintingStyle.stroke
          ..strokeWidth = 2,
      );
      _drawNeedle(canvas, Paint()..color = color);
    }
  }

  void _drawNeedle(Canvas canvas, Paint paint) {
    canvas
      ..save()
      ..translate(12, 12)
      ..rotate(angle)
      ..translate(-12, -12)
      ..drawPath(_needle(), paint)
      ..restore();
  }

  @override
  bool shouldRepaint(_CompassPainter old) => old.color != color || old.filled != filled || old.angle != angle;
}

/// İlanlarım simgesi: gövde sabit, kapak dokunmada ve sayfa açılışında zıplayıp sekerek iner.
/// Duruşta Material `inventory_2` simgesiyle aynı çizilir; [filled] seçili (dolu) halidir.
class BoxIcon extends StatelessWidget {
  const BoxIcon({super.key, required this.filled, this.active = false, this.pulse = 0, this.size, this.color});

  final bool filled, active;
  final int pulse;
  final double? size;
  final Color? color;

  /// Kapağın yükselmesi: önce hızla çıkar, sonra sekerek iner (0 = kapalı, 1 = en yukarıda).
  static double lift(double t) {
    const rise = 0.4;
    if (t < rise) return Curves.easeOut.transform(t / rise);
    return 1 - Curves.bounceOut.transform((t - rise) / (1 - rise));
  }

  @override
  Widget build(BuildContext context) {
    final r = _resolve(context, size, color);
    return _OneShot(
      duration: AppConfig.navBoxDuration,
      active: active,
      pulse: pulse,
      builder: (context, t) => CustomPaint(
        size: Size.square(r.size),
        painter: _BoxPainter(color: r.color ?? Colors.black, filled: filled, lift: lift(t)),
      ),
    );
  }
}

class _BoxPainter extends CustomPainter {
  const _BoxPainter({required this.color, required this.filled, required this.lift});

  final Color color;
  final bool filled;
  final double lift;

  static const _handle = Rect.fromLTRB(9, 11, 15, 13);

  @override
  void paint(Canvas canvas, Size size) {
    canvas.scale(size.width / 24);
    final paint = Paint()..color = color;
    final stroke = Paint()
      ..color = color
      ..style = PaintingStyle.stroke
      ..strokeWidth = 2
      ..strokeJoin = StrokeJoin.round;

    // Gövde (kapak sonra çizilir; zıplarken altından boşluk görünür).
    if (filled) {
      canvas.saveLayer(const Rect.fromLTWH(0, 0, 24, 24), Paint());
      canvas.drawRRect(RRect.fromLTRBR(3, 8.5, 21, 22, const Radius.circular(1.5)), paint);
      canvas.drawRect(_handle, Paint()..blendMode = BlendMode.clear);
      canvas.restore();
    } else {
      canvas.drawPath(
        Path()
          ..moveTo(4, 9)
          ..lineTo(4, 21)
          ..lineTo(20, 21)
          ..lineTo(20, 9),
        stroke,
      );
      canvas.drawRect(_handle, paint);
    }

    // Kapak: sol alt köşesi etrafında hafifçe eğilerek yukarı çıkar.
    canvas
      ..save()
      ..translate(0, -lift * AppConfig.navBoxHop * 24)
      ..translate(2, 9)
      ..rotate(-lift * AppConfig.navBoxTilt)
      ..translate(-2, -9);
    if (filled) {
      canvas.drawRRect(RRect.fromLTRBR(2, 2, 22, 9, const Radius.circular(1.5)), paint);
    } else {
      canvas.drawRRect(RRect.fromLTRBR(3, 3, 21, 8, const Radius.circular(1)), stroke);
    }
    canvas.restore();
  }

  @override
  bool shouldRepaint(_BoxPainter old) => old.color != color || old.filled != filled || old.lift != lift;
}

/// Bildirim çanı: okunmamış varken üst noktasından asılı gibi sönümlü sallanır.
/// Sayı artınca hemen, sonra [AppConfig.navBellInterval] aralıkla bir kez sallanır; sayı 0 olunca durur.
class BellIcon extends StatefulWidget {
  const BellIcon({super.key, required this.icon, required this.unread, this.size, this.color});

  final IconData icon;
  final int unread;
  final double? size;
  final Color? color;

  /// Sönümlü salınım: genlik süre boyunca azalır, başta ve sonda çan dik durur.
  static double angle(double t) =>
      AppConfig.navBellAngle * math.pow(1 - t, 2) * math.sin(2 * math.pi * AppConfig.navBellSwings * t);

  @override
  State<BellIcon> createState() => _BellIconState();
}

class _BellIconState extends State<BellIcon> with SingleTickerProviderStateMixin {
  late final AnimationController _controller = AnimationController(vsync: this, duration: AppConfig.navBellDuration);
  Timer? _timer;
  bool _started = false;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (_started) return;
    _started = true;
    _syncTimer();
    if (widget.unread > 0) _swing();
  }

  @override
  void didUpdateWidget(BellIcon old) {
    super.didUpdateWidget(old);
    _syncTimer();
    if (widget.unread > old.unread) _swing();
  }

  /// Zamanlayıcı yalnız okunmamış varken çalışır; sayı 0 olunca iptal edilir.
  void _syncTimer() {
    if (widget.unread > 0) {
      _timer ??= Timer.periodic(AppConfig.navBellInterval, (_) => _swing());
    } else {
      _timer?.cancel();
      _timer = null;
    }
  }

  void _swing() {
    if (!mounted || widget.unread == 0 || MediaQuery.disableAnimationsOf(context)) return;
    _controller.forward(from: 0);
  }

  @override
  void dispose() {
    _timer?.cancel();
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final icon = Icon(widget.icon, size: widget.size, color: widget.color);
    return AnimatedBuilder(
      animation: _controller,
      child: icon,
      builder: (context, child) =>
          Transform.rotate(angle: BellIcon.angle(_controller.value), alignment: Alignment.topCenter, child: child),
    );
  }
}
