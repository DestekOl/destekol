import 'package:flutter/material.dart';
import 'package:flutter_svg/flutter_svg.dart';
import 'package:go_router/go_router.dart';
import 'package:provider/provider.dart';

import '../../config/app_config.dart';
import '../../config/strings.dart';
import '../../core/app_state.dart';
import '../../core/format.dart';
import '../../models/request.dart';
import '../../theme/app_theme.dart';
import '../../widgets/clasp.dart';
import '../../widgets/common.dart';
import '../../widgets/loader.dart';
import '../listings/report_panel.dart';
import 'chat_panel.dart';
import 'meeting_panel.dart';
import 'rating_panel.dart';
import 'request_tile.dart';
import 'requests_page.dart';
import 'scan_page.dart';

/// `/requests/:id`: geniş ekranda liste + ayrıntı, dar ekranda yalnız ayrıntı.
class RequestRoute extends StatelessWidget {
  const RequestRoute({super.key, required this.id});

  final int id;

  @override
  Widget build(BuildContext context) =>
      isTwoPane(context) ? RequestsPage(selectedId: id) : RequestPage(id: id, key: ValueKey(id));
}

/// Bir talebin bütün akışı: karar, buluşma, teslim kodu, mesaj, puan.
class RequestPage extends StatelessWidget {
  const RequestPage({super.key, required this.id, this.embedded = false});

  final int id;

  /// İki bölmeli görünümün sağ bölmesi mi?
  final bool embedded;

  @override
  Widget build(BuildContext context) {
    final state = context.read<AppState>();
    return Scaffold(
      // İki bölmeli görünümde sağ bölmenin üst çubuğu yoktur; başlık kartın içindedir.
      appBar: embedded
          ? null
          : AppBar(
              leading: BackButton(onPressed: () => context.canPop() ? context.pop() : context.go('/requests')),
              title: const Text(S.requests),
            ),
      body: Loader<SupportRequest>(
        load: () => state.requests.get(id),
        builder: (context, r, reload) => PageBody(
          width: AppConfig.formWidth,
          onRefresh: reload,
          children: [
            SizedBox(height: embedded ? 16 : 0),
            _Summary(r),
            const SizedBox(height: 16),
            if (r.isPending) _Decision(r),
            if (r.isApproved) ...[
              _HandoverCard(r),
              const SizedBox(height: 16),
            ],
            if (r.isApproved || r.meeting != null) MeetingCard(r),
            if (r.isDelivered) ...[
              const SizedBox(height: 16),
              RatingCard(requestId: r.id, otherName: r.other.name),
            ],
            const SectionTitle(S.messages),
            ChatPanel(request: r),
            const SizedBox(height: 24),
            _Footer(r),
          ],
        ),
      ),
    );
  }
}

class _Summary extends StatelessWidget {
  const _Summary(this.r);

  final SupportRequest r;

  @override
  Widget build(BuildContext context) => Card(
        child: Padding(
          padding: const EdgeInsets.all(20),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Expanded(
                    child: InkWell(
                      onTap: () => context.push('/listing/${r.listingId}'),
                      child: Text(r.listingTitle, style: context.text.headlineSmall),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Pill.request(context, r.status),
                ],
              ),
              const SizedBox(height: 4),
              Text(
                [
                  '${r.quantity} ${S.quantity.toLowerCase()}',
                  '${r.district}, ${r.city}',
                  if (r.statusReason != null) S.statusReason[r.statusReason] ?? r.statusReason!,
                ].join(' · '),
                style: TextStyle(color: context.tones.muted),
              ),
              if (r.note.isNotEmpty) ...[
                const SizedBox(height: 12),
                Text('"${r.note}"', style: context.text.bodyLarge?.copyWith(fontStyle: FontStyle.italic)),
              ],
              const SizedBox(height: 22),
              Row(
                children: [
                  Expanded(child: _PartyLabel(r.giver, role: S.giver, isMe: r.iGive)),
                  Expanded(child: _PartyLabel(r.receiver, role: S.receiver, isMe: !r.iGive, end: true)),
                ],
              ),
              const SizedBox(height: 10),
              HandshakeBar(
                progress: handshakeProgress(r),
                done: r.isDelivered,
                cancelled: r.isOver,
                height: 20,
              ),
              if (r.isDelivered) ...[
                const SizedBox(height: 12),
                Text(
                  S.deliveredText,
                  textAlign: TextAlign.center,
                  style: TextStyle(color: context.tones.done, fontWeight: FontWeight.w700),
                ),
              ],
            ],
          ),
        ),
      );
}

class _PartyLabel extends StatelessWidget {
  const _PartyLabel(this.party, {required this.role, required this.isMe, this.end = false});

  final Party party;
  final String role;
  final bool isMe, end;

  @override
  Widget build(BuildContext context) => InkWell(
        onTap: () => context.push('/user/${party.id}'),
        child: Column(
          crossAxisAlignment: end ? CrossAxisAlignment.end : CrossAxisAlignment.start,
          children: [
            Text(
              isMe ? '$role (${S.you})' : role,
              style: TextStyle(
                color: end ? context.tones.need : context.tones.give,
                fontWeight: FontWeight.w700,
                fontSize: 13,
              ),
            ),
            Text(
              party.name,
              maxLines: 1,
              overflow: TextOverflow.ellipsis,
              style: context.text.titleMedium,
            ),
          ],
        ),
      );
}

class _Decision extends StatelessWidget {
  const _Decision(this.r);

  final SupportRequest r;

  Future<void> _decide(BuildContext context, {required bool approve}) async {
    final state = context.read<AppState>();
    await attempt(context, () async {
      await state.requests.decide(r.id, approve: approve);
      state.touch();
    }, success: approve ? S.approved : S.rejected);
  }

  @override
  Widget build(BuildContext context) {
    if (!r.iOwnListing) return const SizedBox.shrink();
    return Row(
      children: [
        Expanded(
          child: BusyButton(
            label: S.approve,
            icon: Icons.check_rounded,
            onPressed: () => _decide(context, approve: true),
          ),
        ),
        const SizedBox(width: 12),
        Expanded(
          child: BusyButton(
            label: S.reject,
            outlined: true,
            onPressed: () => _decide(context, approve: false),
          ),
        ),
      ],
    );
  }
}

class _HandoverCard extends StatelessWidget {
  const _HandoverCard(this.r);

  final SupportRequest r;

  Future<void> _complete(BuildContext context, String code, {required bool isPin}) async {
    final state = context.read<AppState>();
    await attempt(context, () async {
      await state.requests.handOver(code, requestId: isPin ? r.id : null);
      state.touch();
      await state.reloadMe();
    }, success: S.delivered);
  }

  @override
  Widget build(BuildContext context) => Card(
        color: context.tones.giveSoft,
        child: Padding(
          padding: const EdgeInsets.all(20),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              Text(S.handover, style: context.text.headlineSmall),
              const SizedBox(height: 4),
              Text(r.iGive ? S.giverWaits : S.receiverWaits),
              const SizedBox(height: 16),
              if (!r.iGive)
                FilledButton.icon(
                  onPressed: () => showPanel<void>(
                    context,
                    title: S.codeTitle,
                    width: 420,
                    builder: (_) => _CodeView(r.id),
                  ),
                  icon: const Icon(Icons.qr_code_2_rounded),
                  label: const Text(S.showCode),
                )
              else
                Row(
                  children: [
                    if (AppConfig.canScan) ...[
                      Expanded(
                        child: FilledButton.icon(
                          onPressed: () async {
                            final code = await scanCode(context);
                            if (code != null && context.mounted) await _complete(context, code, isPin: false);
                          },
                          icon: const Icon(Icons.qr_code_scanner_rounded),
                          label: const Text(S.scan),
                        ),
                      ),
                      const SizedBox(width: 12),
                    ],
                    Expanded(
                      child: OutlinedButton.icon(
                        onPressed: () async {
                          final pin = await askText(
                            context,
                            title: S.complete,
                            label: S.pin,
                            help: S.pinHint,
                            minLength: 6,
                          );
                          if (pin != null && context.mounted) await _complete(context, pin, isPin: true);
                        },
                        icon: const Icon(Icons.pin_rounded),
                        label: const Text(S.enterPin),
                      ),
                    ),
                  ],
                ),
            ],
          ),
        ),
      );
}

/// Alanın QR kodu ve PIN'i. Koyu temada da okunabilsin diye zemin her zaman beyazdır.
class _CodeView extends StatelessWidget {
  const _CodeView(this.requestId);

  final int requestId;

  @override
  Widget build(BuildContext context) => Loader<HandoverCode>(
        load: () => context.read<AppState>().requests.code(requestId),
        builder: (context, code, _) => Column(
          children: [
            const Text(S.codeText, textAlign: TextAlign.center),
            const SizedBox(height: 18),
            Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(AppTheme.radius)),
              child: SvgPicture.string(code.svg, width: 230, height: 230),
            ),
            const SizedBox(height: 18),
            Text(S.pin, style: TextStyle(color: context.tones.muted)),
            SelectableText(
              '${code.pin.substring(0, 3)} ${code.pin.substring(3)}',
              style: context.text.displaySmall?.copyWith(letterSpacing: 4),
            ),
          ],
        ),
      );
}

class _Footer extends StatelessWidget {
  const _Footer(this.r);

  final SupportRequest r;

  @override
  Widget build(BuildContext context) {
    final state = context.read<AppState>();
    // Bekleyen talebi ilan sahibi "Reddet" ile yanıtlar, gönderen iptal eder.
    final canCancel = r.isApproved || (r.isPending && !r.iOwnListing);
    final at = r.meeting?.at;
    final canReportNoShow = r.isApproved && at != null && at.isBefore(DateTime.now());
    return Wrap(
      spacing: 8,
      runSpacing: 8,
      children: [
        if (canReportNoShow)
          BusyButton(
            label: S.noShow,
            outlined: true,
            icon: Icons.person_off_outlined,
            onPressed: () async {
              if (!await confirm(context, title: S.noShow, text: S.noShowAsk) || !context.mounted) return;
              await attempt(context, () async {
                await state.requests.noShow(r.id);
                state.touch();
              }, success: S.noShowDone);
            },
          ),
        if (canCancel)
          BusyButton(
            label: S.cancelRequest,
            outlined: true,
            color: context.colors.error,
            onPressed: () async {
              if (!await confirm(context, title: S.cancelRequest, text: S.cancelRequestAsk) || !context.mounted) return;
              await attempt(context, () async {
                await state.requests.cancel(r.id);
                state.touch();
              }, success: S.requestCancelled);
            },
          ),
        TextButton.icon(
          onPressed: () => showReport(context, type: 'USER', id: r.other.id),
          icon: const Icon(Icons.flag_outlined, size: 18),
          label: const Text(S.report),
        ),
        Padding(
          padding: const EdgeInsets.all(12),
          child: Text(Format.dayTime(r.createdAt), style: TextStyle(color: context.tones.muted)),
        ),
      ],
    );
  }
}
