import 'package:flutter/material.dart';
import 'package:latlong2/latlong.dart';
import 'package:provider/provider.dart';

import '../../config/strings.dart';
import '../../core/app_state.dart';
import '../../core/format.dart';
import '../../core/icons.dart';
import '../../models/request.dart';
import '../../theme/app_theme.dart';
import '../../widgets/common.dart';
import '../../widgets/loader.dart';
import '../../widgets/map_box.dart';

/// Talebin buluşma noktası ve zamanı.
class MeetingCard extends StatelessWidget {
  const MeetingCard(this.r, {super.key});

  final SupportRequest r;

  @override
  Widget build(BuildContext context) {
    final meeting = r.meeting;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Text(S.meeting, style: context.text.headlineSmall),
            const SizedBox(height: 10),
            if (meeting == null)
              Text(S.noMeeting, style: TextStyle(color: context.tones.muted))
            else ...[
              Row(
                children: [
                  Icon(iconFor(meeting.point.type), color: context.tones.give),
                  const SizedBox(width: 12),
                  Expanded(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(meeting.point.name, style: context.text.titleMedium),
                        Text(
                          '${meeting.point.address}, ${meeting.point.district}',
                          style: TextStyle(color: context.tones.muted),
                        ),
                        Text(meeting.at == null ? S.noTime : Format.dayTime(meeting.at!)),
                      ],
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 14),
              SizedBox(
                height: 180,
                child: MapBox(
                  key: ValueKey(meeting.point.id),
                  center: LatLng(meeting.point.latitude, meeting.point.longitude),
                  zoom: 15,
                  pins: [
                    MapPin(
                      LatLng(meeting.point.latitude, meeting.point.longitude),
                      icon: iconFor(meeting.point.type),
                      color: Brand.green,
                      label: meeting.point.name,
                    ),
                  ],
                ),
              ),
            ],
            if (r.isApproved) ...[
              const SizedBox(height: 14),
              OutlinedButton.icon(
                onPressed: () => showPanel<void>(
                  context,
                  title: S.planMeeting,
                  builder: (_) => _PlanForm(r),
                ),
                icon: const Icon(Icons.event_rounded),
                label: Text(meeting == null ? S.planMeeting : S.changeMeeting),
              ),
            ],
          ],
        ),
      ),
    );
  }
}

class _PlanForm extends StatefulWidget {
  const _PlanForm(this.r);

  final SupportRequest r;

  @override
  State<_PlanForm> createState() => _PlanFormState();
}

class _PlanFormState extends State<_PlanForm> {
  late int? _point = widget.r.meeting?.point.id;
  late DateTime? _at = widget.r.meeting?.at?.toLocal();

  Future<void> _pickTime() async {
    final now = DateTime.now();
    final start = _at != null && _at!.isAfter(now) ? _at! : now.add(const Duration(hours: 1));
    final day = await showDatePicker(
      context: context,
      initialDate: start,
      firstDate: now,
      lastDate: now.add(const Duration(days: 60)),
    );
    if (day == null || !mounted) return;
    final time = await showTimePicker(context: context, initialTime: TimeOfDay.fromDateTime(start));
    if (time == null || !mounted) return;
    setState(() => _at = DateTime(day.year, day.month, day.day, time.hour, time.minute));
  }

  Future<void> _save() async {
    final state = context.read<AppState>();
    final done = await attempt(
      context,
      () => state.requests.plan(widget.r.id, _point!, _at),
      success: S.meetingSaved,
    );
    if (!done || !mounted) return;
    Navigator.pop(context);
    state.touch();
  }

  @override
  Widget build(BuildContext context) => Loader<List<SafePoint>>(
        load: () => context.read<AppState>().requests.safePoints(widget.r.id),
        builder: (context, points, _) {
          if (points.isEmpty) return const EmptyState(icon: Icons.wrong_location_outlined, title: S.noSafePoints);
          return Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              for (final p in points)
                Padding(
                  padding: const EdgeInsets.only(bottom: 8),
                  child: Card(
                    color: _point == p.id ? context.tones.giveSoft : null,
                    child: ListTile(
                      onTap: () => setState(() => _point = p.id),
                      selected: _point == p.id,
                      leading: Icon(iconFor(p.type)),
                      title: Text(p.name),
                      subtitle: Text(p.address),
                      trailing: p.distanceKm == null ? null : Text(S.kmAway(p.distanceKm!)),
                    ),
                  ),
                ),
              const SizedBox(height: 8),
              OutlinedButton.icon(
                onPressed: _pickTime,
                icon: const Icon(Icons.schedule_rounded),
                label: Text(_at == null ? '${S.pickTime} (${S.optional})' : Format.dayTime(_at!)),
              ),
              const SizedBox(height: 16),
              BusyButton(label: S.planMeeting, onPressed: _point == null ? null : _save),
            ],
          );
        },
      );
}
