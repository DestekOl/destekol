import 'dart:math' as math;

import 'package:flutter/material.dart';

import '../theme/app_theme.dart';

/// Logodaki tokalaşma: lacivert ve turuncu iki yüzey, birbirine geçen yuvarlak parmaklarla buluşur.
class ClaspPainter extends CustomPainter {
  const ClaspPainter({required this.left, required this.right, required this.gap, this.fingers = 4, this.reach = 22});

  final Color left, right, gap;
  final int fingers;

  /// Parmakların orta çizgiyi ne kadar geçtiği.
  final double reach;

  @override
  void paint(Canvas canvas, Size size) {
    final center = size.width / 2;
    final height = size.height / fingers;
    final corner = math.min(height / 2, reach);
    final radius = Radius.circular(corner);
    // Tek kesintisiz dalga çizgisi: çift parmaklar sağa, tek parmaklar sola uzanır.
    final seam = Path()..moveTo(center, 0);
    for (var i = 0; i < fingers; i++) {
      final top = i * height, bottom = top + height;
      final side = i.isEven ? 1 : -1;
      final tip = center + side * reach, bend = tip - side * corner;
      seam
        ..lineTo(bend, top)
        ..arcToPoint(Offset(tip, top + corner), radius: radius, clockwise: i.isEven)
        ..lineTo(tip, bottom - corner)
        ..arcToPoint(Offset(bend, bottom), radius: radius, clockwise: i.isEven)
        ..lineTo(center, bottom);
    }
    final leftSide = Path.from(seam)
      ..lineTo(0, size.height)
      ..lineTo(0, 0)
      ..close();
    canvas
      ..drawRect(Offset.zero & size, Paint()..color = right)
      ..drawPath(leftSide, Paint()..color = left)
      ..drawPath(
        seam,
        Paint()
          ..color = gap
          ..style = PaintingStyle.stroke
          ..strokeWidth = 2.5,
      );
  }

  @override
  bool shouldRepaint(ClaspPainter old) => old.left != left || old.right != right || old.gap != gap;
}

/// Teslim ilerlemesi: verenin eli soldan, alanınki sağdan yaklaşır; teslimde buluşup yeşile döner.
class HandshakeBar extends StatelessWidget {
  const HandshakeBar({
    super.key,
    required this.progress,
    this.done = false,
    this.cancelled = false,
    this.height = 14,
  });

  /// 0: yeni talep, 1: eller buluştu.
  final double progress;
  final bool done, cancelled;
  final double height;

  @override
  Widget build(BuildContext context) {
    final reduceMotion = MediaQuery.disableAnimationsOf(context);
    return Semantics(
      label: 'Teslim ilerlemesi yüzde ${(progress * 100).round()}',
      child: TweenAnimationBuilder<double>(
        tween: Tween(end: progress),
        duration: reduceMotion ? Duration.zero : const Duration(milliseconds: 700),
        curve: Curves.easeOutCubic,
        builder: (context, value, _) => SizedBox(
          height: height,
          width: double.infinity,
          child: CustomPaint(
            painter: _HandshakePainter(
              value: value,
              left: cancelled ? context.tones.line : done ? Brand.green : Brand.navy,
              right: cancelled ? context.tones.line : done ? Brand.green : Brand.orange,
              track: context.colors.surfaceContainerHighest,
            ),
          ),
        ),
      ),
    );
  }
}

class _HandshakePainter extends CustomPainter {
  const _HandshakePainter({required this.value, required this.left, required this.right, required this.track});

  final double value;
  final Color left, right, track;

  @override
  void paint(Canvas canvas, Size size) {
    final radius = Radius.circular(size.height / 2);
    canvas.drawRRect(RRect.fromRectAndRadius(Offset.zero & size, radius), Paint()..color = track);
    final reach = size.width / 2 * value;
    canvas
      ..drawRRect(RRect.fromRectAndRadius(Rect.fromLTWH(0, 0, reach, size.height), radius), Paint()..color = left)
      ..drawRRect(
        RRect.fromRectAndRadius(Rect.fromLTWH(size.width - reach, 0, reach, size.height), radius),
        Paint()..color = right,
      );
    if (value >= .999) canvas.drawRRect(RRect.fromRectAndRadius(Offset.zero & size, radius), Paint()..color = left);
  }

  @override
  bool shouldRepaint(_HandshakePainter old) => old.value != value || old.left != left || old.track != track;
}
