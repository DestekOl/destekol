import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../../config/strings.dart';
import '../../core/app_state.dart';
import '../../models/trust.dart';
import '../../theme/app_theme.dart';
import '../../widgets/common.dart';
import '../../widgets/loader.dart';

/// Teslimden sonraki karşılıklı değerlendirme.
class RatingCard extends StatelessWidget {
  const RatingCard({super.key, required this.requestId, required this.otherName});

  final int requestId;
  final String otherName;

  @override
  Widget build(BuildContext context) => Card(
        child: Padding(
          padding: const EdgeInsets.all(20),
          child: Loader<RequestRatings>(
            load: () => context.read<AppState>().requests.ratings(requestId),
            builder: (context, data, _) => Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Text(S.ratings, style: context.text.headlineSmall),
                const SizedBox(height: 10),
                if (data.canRate)
                  _RateForm(requestId: requestId, otherName: otherName)
                else ...[
                  if (data.mine != null) _RatingRow(S.myRating, data.mine!),
                  if (data.theirs != null) ...[
                    const SizedBox(height: 14),
                    _RatingRow(S.theirRating, data.theirs!),
                  ],
                ],
              ],
            ),
          ),
        ),
      );
}

class _RatingRow extends StatelessWidget {
  const _RatingRow(this.label, this.rating);

  final String label;
  final Rating rating;

  @override
  Widget build(BuildContext context) => Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(label, style: TextStyle(color: context.tones.muted)),
          Stars(rating.score),
          if (rating.comment.isNotEmpty) Text(rating.comment),
        ],
      );
}

class _RateForm extends StatefulWidget {
  const _RateForm({required this.requestId, required this.otherName});

  final int requestId;
  final String otherName;

  @override
  State<_RateForm> createState() => _RateFormState();
}

class _RateFormState extends State<_RateForm> {
  final _comment = TextEditingController();
  int _score = 0;

  @override
  void dispose() {
    _comment.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final state = context.read<AppState>();
    await attempt(context, () async {
      await state.requests.rate(widget.requestId, _score, _comment.text.trim());
      state.touch();
    }, success: S.rated);
  }

  @override
  Widget build(BuildContext context) => Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Text('${widget.otherName}: ${S.rateAsk}'),
          Align(
            alignment: Alignment.centerLeft,
            child: Stars(_score, size: 32, onPick: (v) => setState(() => _score = v)),
          ),
          const SizedBox(height: 8),
          TextField(
            controller: _comment,
            maxLength: 400,
            decoration: const InputDecoration(labelText: '${S.rateComment} (${S.optional})'),
          ),
          Text(S.ratingHidden, style: TextStyle(color: context.tones.muted, fontSize: 13)),
          const SizedBox(height: 12),
          BusyButton(label: S.rate, onPressed: _score == 0 ? null : _submit),
        ],
      );
}
