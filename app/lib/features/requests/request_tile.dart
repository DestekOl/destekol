import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';

import '../../config/strings.dart';
import '../../core/format.dart';
import '../../models/request.dart';
import '../../theme/app_theme.dart';
import '../../widgets/clasp.dart';
import '../../widgets/common.dart';

/// Talebin el sıkışmaya ne kadar yaklaştığı (0..1).
double handshakeProgress(SupportRequest r) {
  if (r.isDelivered) return 1;
  if (r.isApproved) return r.meeting == null ? .62 : .84;
  return r.isPending ? .34 : .16;
}

class RequestTile extends StatelessWidget {
  const RequestTile(this.request, {super.key, this.selected = false, this.onTap});

  final SupportRequest request;
  final bool selected;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final r = request;
    return Card(
      color: selected ? context.tones.giveSoft : null,
      child: InkWell(
        onTap: onTap ?? () => context.push('/requests/${r.id}'),
        child: Padding(
          padding: const EdgeInsets.all(16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Row(
                children: [
                  Expanded(
                    child: Text(
                      r.listingTitle,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: context.text.titleMedium,
                    ),
                  ),
                  const SizedBox(width: 8),
                  if (r.unread > 0) ...[
                    Badge(label: Text('${r.unread}'), backgroundColor: Brand.orange),
                    const SizedBox(width: 8),
                  ],
                  Pill.request(context, r.status),
                ],
              ),
              const SizedBox(height: 4),
              Row(
                children: [
                  Expanded(
                    child: Text(
                      S.requestLine(r.quantity, r.other.name),
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: TextStyle(color: context.tones.muted),
                    ),
                  ),
                  Text(Format.ago(r.createdAt), style: TextStyle(color: context.tones.muted, fontSize: 13)),
                ],
              ),
              const SizedBox(height: 10),
              HandshakeBar(
                progress: handshakeProgress(r),
                done: r.isDelivered,
                cancelled: r.isOver,
                height: 8,
              ),
            ],
          ),
        ),
      ),
    );
  }
}
