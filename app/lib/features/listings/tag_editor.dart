import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../config/strings.dart';
import '../../core/api_client.dart';
import '../../core/app_state.dart';
import '../../models/listing.dart';
import '../../theme/app_theme.dart';

/// Çok değerli etiket girişi: özellik + değer çifti eklenir, aynı özellik yinelenebilir.
class TagEditor extends StatefulWidget {
  const TagEditor({super.key, required this.tags, required this.category, required this.limit, required this.onChanged});

  final List<Tag> tags;
  final String? category;
  final int limit;
  final ValueChanged<List<Tag>> onChanged;

  @override
  State<TagEditor> createState() => _TagEditorState();
}

class _TagEditorState extends State<TagEditor> {
  final _key = TextEditingController();
  final _value = TextEditingController();
  final _keyFocus = FocusNode();
  List<Tag> _popular = const [];

  @override
  void initState() {
    super.initState();
    _loadPopular();
  }

  @override
  void didUpdateWidget(TagEditor old) {
    super.didUpdateWidget(old);
    if (old.category != widget.category) _loadPopular();
  }

  @override
  void dispose() {
    _key.dispose();
    _value.dispose();
    _keyFocus.dispose();
    super.dispose();
  }

  /// Öneriler yalnızca kolaylıktır; yüklenemezse form çalışmaya devam eder.
  Future<void> _loadPopular() async {
    try {
      final tags = await context.read<AppState>().listings.popularTags(widget.category);
      if (mounted) setState(() => _popular = tags.take(8).toList());
    } on ApiError {
      return;
    }
  }

  void _add(Tag tag) {
    if (tag.key.isEmpty || tag.value.isEmpty || widget.tags.contains(tag)) return;
    widget.onChanged([...widget.tags, tag]);
  }

  void _addTyped() {
    // İki nokta, aramada anahtar ile değeri ayırdığı için anahtarda kullanılamaz.
    _add(Tag(_key.text.replaceAll(':', ' ').trim().toLowerCase(), _value.text.trim().toLowerCase()));
    _value.clear();
    _keyFocus.requestFocus();
  }

  @override
  Widget build(BuildContext context) {
    final full = widget.tags.length >= widget.limit;
    final suggestions = [for (final t in _popular) if (!widget.tags.contains(t)) t];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text('${S.tags} (${S.optional})', style: context.text.titleMedium),
        Text(S.tagsHint, style: TextStyle(color: context.tones.muted)),
        const SizedBox(height: 10),
        if (widget.tags.isNotEmpty)
          Padding(
            padding: const EdgeInsets.only(bottom: 10),
            child: Wrap(
              spacing: 8,
              runSpacing: 8,
              children: [
                for (final t in widget.tags)
                  InputChip(
                    label: Text('${t.key}: ${t.value}'),
                    onDeleted: () => widget.onChanged([...widget.tags]..remove(t)),
                  ),
              ],
            ),
          ),
        Row(
          children: [
            Expanded(
              child: TextField(
                controller: _key,
                focusNode: _keyFocus,
                maxLength: 30,
                enabled: !full,
                decoration: const InputDecoration(
                  labelText: S.tagKey,
                  hintText: S.tagKeyHint,
                  isDense: true,
                  counterText: '',
                ),
              ),
            ),
            const SizedBox(width: 8),
            Expanded(
              child: TextField(
                controller: _value,
                maxLength: 60,
                enabled: !full,
                onSubmitted: (_) => _addTyped(),
                decoration: const InputDecoration(
                  labelText: S.tagValue,
                  hintText: S.tagValueHint,
                  isDense: true,
                  counterText: '',
                ),
              ),
            ),
            const SizedBox(width: 8),
            IconButton.filledTonal(
              tooltip: S.add,
              onPressed: full ? null : _addTyped,
              icon: const Icon(Icons.add_rounded),
            ),
          ],
        ),
        if (suggestions.isNotEmpty && !full) ...[
          const SizedBox(height: 10),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: [
              for (final t in suggestions)
                ActionChip(
                  avatar: const Icon(Icons.add_rounded, size: 16),
                  label: Text('${t.key}: ${t.value}'),
                  onPressed: () => _add(t),
                ),
            ],
          ),
        ],
      ],
    );
  }
}
