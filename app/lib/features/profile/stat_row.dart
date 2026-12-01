import 'package:flutter/material.dart';

import '../../theme/app_theme.dart';

/// Yan yana sayılar (puan, verilen, alınan...).
class StatRow extends StatelessWidget {
  const StatRow(this.items, {super.key});

  final List<(String label, String value)> items;

  @override
  Widget build(BuildContext context) => Card(
        child: Padding(
          padding: const EdgeInsets.symmetric(vertical: 16, horizontal: 8),
          child: Row(
            children: [
              for (final (label, value) in items)
                Expanded(
                  child: Column(
                    children: [
                      Text(value, style: context.text.headlineSmall),
                      Text(
                        label,
                        textAlign: TextAlign.center,
                        style: TextStyle(color: context.tones.muted, fontSize: 13),
                      ),
                    ],
                  ),
                ),
            ],
          ),
        ),
      );
}
