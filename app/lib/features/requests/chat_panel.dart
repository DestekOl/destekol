import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../config/app_config.dart';
import '../../config/strings.dart';
import '../../core/api_client.dart';
import '../../core/app_state.dart';
import '../../core/format.dart';
import '../../models/request.dart';
import '../../theme/app_theme.dart';
import '../../widgets/common.dart';

/// Talebin iki tarafı arasındaki mesajlar; açıkken birkaç saniyede bir yenilenir.
class ChatPanel extends StatefulWidget {
  const ChatPanel({super.key, required this.request});

  final SupportRequest request;

  @override
  State<ChatPanel> createState() => _ChatPanelState();
}

class _ChatPanelState extends State<ChatPanel> {
  final _text = TextEditingController();
  final _scroll = ScrollController();
  List<Message> _messages = const [];
  Timer? _timer;

  bool get _open => widget.request.isApproved;

  @override
  void initState() {
    super.initState();
    if (!widget.request.isPending) _load();
    _watch();
  }

  @override
  void didUpdateWidget(ChatPanel old) {
    super.didUpdateWidget(old);
    if (old.request.status != widget.request.status) {
      _load();
      _watch();
    }
  }

  @override
  void dispose() {
    _timer?.cancel();
    _text.dispose();
    _scroll.dispose();
    super.dispose();
  }

  void _watch() {
    _timer?.cancel();
    if (_open) _timer = Timer.periodic(AppConfig.chatInterval, (_) => _load());
  }

  Future<void> _load() async {
    try {
      final messages = await context.read<AppState>().requests.messages(widget.request.id);
      if (!mounted) return;
      final grew = messages.length > _messages.length;
      setState(() => _messages = messages);
      if (grew) _toEnd();
    } on ApiError {
      return; // Bir sonraki turda yeniden denenir.
    }
  }

  void _toEnd() => WidgetsBinding.instance.addPostFrameCallback((_) {
        if (_scroll.hasClients) _scroll.jumpTo(_scroll.position.maxScrollExtent);
      });

  Future<void> _send() async {
    final body = _text.text.trim();
    if (body.isEmpty) return;
    final state = context.read<AppState>();
    if (await attempt(context, () => state.requests.sendMessage(widget.request.id, body))) {
      _text.clear();
      await _load();
    }
  }

  @override
  Widget build(BuildContext context) {
    if (widget.request.isPending) {
      return Text(S.messagesLater, style: TextStyle(color: context.tones.muted));
    }
    return Card(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          ConstrainedBox(
            constraints: const BoxConstraints(maxHeight: 360),
            child: _messages.isEmpty
                ? Padding(
                    padding: const EdgeInsets.all(20),
                    child: Text(
                      _open ? S.noMessages : S.messagesClosed,
                      style: TextStyle(color: context.tones.muted),
                    ),
                  )
                : ListView(
                    controller: _scroll,
                    shrinkWrap: true,
                    padding: const EdgeInsets.all(16),
                    children: [for (final m in _messages) _Bubble(m)],
                  ),
          ),
          if (_open) ...[
            const Divider(),
            Padding(
              padding: const EdgeInsets.all(10),
              child: Row(
                children: [
                  Expanded(
                    child: TextField(
                      controller: _text,
                      maxLength: 1000,
                      onSubmitted: (_) => _send(),
                      decoration: const InputDecoration(hintText: S.messageHint, isDense: true, counterText: ''),
                    ),
                  ),
                  const SizedBox(width: 8),
                  IconButton.filled(tooltip: S.send, onPressed: _send, icon: const Icon(Icons.send_rounded)),
                ],
              ),
            ),
          ],
        ],
      ),
    );
  }
}

class _Bubble extends StatelessWidget {
  const _Bubble(this.message);

  final Message message;

  @override
  Widget build(BuildContext context) {
    final mine = message.mine;
    const corner = Radius.circular(16);
    return Align(
      alignment: mine ? Alignment.centerRight : Alignment.centerLeft,
      child: Container(
        constraints: const BoxConstraints(maxWidth: 420),
        margin: const EdgeInsets.only(bottom: 8),
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 9),
        decoration: BoxDecoration(
          color: mine ? context.tones.giveSoft : context.colors.surfaceContainer,
          borderRadius: BorderRadius.only(
            topLeft: corner,
            topRight: corner,
            bottomLeft: mine ? corner : const Radius.circular(4),
            bottomRight: mine ? const Radius.circular(4) : corner,
          ),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.end,
          children: [
            Text(message.body),
            const SizedBox(height: 2),
            Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(Format.clock(message.createdAt), style: TextStyle(fontSize: 11, color: context.tones.muted)),
                if (mine) ...[
                  const SizedBox(width: 4),
                  Icon(
                    message.read ? Icons.done_all_rounded : Icons.done_rounded,
                    size: 14,
                    color: message.read ? context.tones.done : context.tones.muted,
                  ),
                ],
              ],
            ),
          ],
        ),
      ),
    );
  }
}
