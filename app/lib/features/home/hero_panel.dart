import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../config/strings.dart';
import '../../theme/app_theme.dart';
import '../../widgets/clasp.dart';

/// Keşfetin girişi: iki el. Sol yüzey bağış, sağ yüzey ihtiyaç ilanı açar; ortada parmaklar kenetlenir.
class HeroPanel extends StatelessWidget {
  const HeroPanel({super.key});

  @override
  Widget build(BuildContext context) {
    final narrow = MediaQuery.sizeOf(context).width < 560;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Text(S.heroTitle, style: narrow ? context.text.headlineMedium : context.text.displaySmall),
        const SizedBox(height: 6),
        Text(S.heroText, style: context.text.bodyLarge?.copyWith(color: context.tones.muted)),
        const SizedBox(height: 18),
        ClipRRect(
          borderRadius: BorderRadius.circular(22),
          child: SizedBox(
            height: MediaQuery.textScalerOf(context).scale(narrow ? 146 : 150),
            child: CustomPaint(
              painter: ClaspPainter(
                left: Brand.navy,
                right: Brand.orange,
                gap: context.colors.surface,
                reach: narrow ? 14 : 34,
              ),
              child: Row(
                children: [
                  Expanded(
                    child: _Half(
                      title: S.giveTitle,
                      text: S.giveText,
                      icon: Icons.volunteer_activism_rounded,
                      color: Colors.white,
                      inset: narrow ? 18 : 48,
                      onTap: () => context.go('/new?kind=OFFER'),
                    ),
                  ),
                  Expanded(
                    child: _Half(
                      title: S.needTitle,
                      text: S.needText,
                      icon: Icons.back_hand_rounded,
                      color: const Color(0xFF2B1603),
                      inset: narrow ? 18 : 48,
                      alignEnd: true,
                      onTap: () => context.go('/new?kind=NEED'),
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ],
    );
  }
}

class _Half extends StatelessWidget {
  const _Half({
    required this.title,
    required this.text,
    required this.icon,
    required this.color,
    required this.inset,
    required this.onTap,
    this.alignEnd = false,
  });

  final String title, text;
  final IconData icon;
  final Color color;
  final double inset;
  final bool alignEnd;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final side = alignEnd ? CrossAxisAlignment.end : CrossAxisAlignment.start;
    return Material(
      type: MaterialType.transparency,
      child: InkWell(
        onTap: onTap,
        child: Padding(
          // İç kenarda parmakların ucuna yazı gelmesin.
          padding: EdgeInsets.only(left: alignEnd ? inset : 20, right: alignEnd ? 20 : inset, top: 16, bottom: 16),
          child: Column(
            crossAxisAlignment: side,
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Icon(icon, color: color, size: 30),
              const SizedBox(height: 8),
              Text(
                title,
                textAlign: alignEnd ? TextAlign.end : TextAlign.start,
                style: context.text.headlineSmall?.copyWith(color: color),
              ),
              Text(text, textAlign: alignEnd ? TextAlign.end : TextAlign.start, style: TextStyle(color: color)),
            ],
          ),
        ),
      ),
    );
  }
}
