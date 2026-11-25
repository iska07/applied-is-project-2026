import 'package:material_ui/material_ui.dart';

import 'api.dart';

class RecordEditor extends StatefulWidget {
  final FitnessApi api;
  final String resource;
  final Map<String, dynamic>? record;
  const RecordEditor({
    super.key,
    required this.api,
    required this.resource,
    this.record,
  });
  @override
  State<RecordEditor> createState() => _RecordEditorState();
}

class _RecordEditorState extends State<RecordEditor> {
  final form = GlobalKey<FormState>();
  final fields = <String, TextEditingController>{};
  List<Map<String, dynamic>> clients = [], trainers = [];
  int? clientId, trainerId;
  DateTime start = DateTime.now(),
      end = DateTime.now().add(const Duration(days: 30));
  TimeOfDay clock = const TimeOfDay(hour: 10, minute: 0);
  int duration = 60;
  bool loading = true, busy = false;
  String? error;
  @override
  void initState() {
    super.initState();
    final row = widget.record ?? {};
    for (final key in [
      'name',
      'email',
      'phone',
      'specialty',
      'plan',
      'price',
      'title',
    ]) {
      fields[key] = TextEditingController(
        text:
            row[key]?.toString() ??
            (key == 'price'
                ? '25000'
                : key == 'plan'
                ? 'Полный доступ'
                : key == 'title'
                ? 'Персональная тренировка'
                : ''),
      );
    }
    clientId = row['client_id'];
    trainerId = row['trainer_id'];
    duration = row['duration_minutes'] ?? 60;
    if (row['start_date'] != null) start = DateTime.parse(row['start_date']);
    if (row['end_date'] != null) end = DateTime.parse(row['end_date']);
    if (row['starts_at'] != null) {
      start = clubTime(row['starts_at']);
      clock = TimeOfDay.fromDateTime(start);
    }
    loadOptions();
  }

  @override
  void dispose() {
    for (final controller in fields.values) {
      controller.dispose();
    }
    super.dispose();
  }

  Future<void> loadOptions() async {
    setState(() {
      loading = true;
      error = null;
    });
    try {
      if (['memberships', 'sessions'].contains(widget.resource)) {
        clients = await widget.api.list('clients');
      }
      if (widget.resource == 'sessions') {
        trainers = await widget.api.list('trainers');
      }
      if (clientId != null && !clients.any((r) => r['id'] == clientId)) {
        clientId = null;
      }
      if (trainerId != null && !trainers.any((r) => r['id'] == trainerId)) {
        trainerId = null;
      }
      clientId ??= clients.isEmpty ? null : clients.first['id'];
      trainerId ??= trainers.isEmpty ? null : trainers.first['id'];
    } catch (e) {
      error = e.toString();
    } finally {
      if (mounted) setState(() => loading = false);
    }
  }

  Widget input(
    String key,
    String label,
    String? Function(String?) validator, {
    TextInputType? keyboard,
  }) => Padding(
    padding: const EdgeInsets.only(bottom: 16),
    child: TextFormField(
      controller: fields[key],
      validator: validator,
      maxLength: key == 'email'
          ? 254
          : key == 'phone'
          ? 24
          : key == 'price'
          ? 8
          : 100,
      keyboardType: keyboard,
      decoration: InputDecoration(labelText: label, counterText: ''),
    ),
  );
  Widget selectPerson(
    String label,
    List<Map<String, dynamic>> people,
    int? value,
    ValueChanged<int?> change,
  ) => Padding(
    padding: const EdgeInsets.only(bottom: 16),
    child: DropdownButtonFormField<int>(
      initialValue: value,
      isExpanded: true,
      decoration: InputDecoration(labelText: label),
      items: people
          .map(
            (r) => DropdownMenuItem<int>(
              value: r['id'],
              child: Text(r['name'], overflow: TextOverflow.ellipsis),
            ),
          )
          .toList(),
      onChanged: change,
      validator: (v) =>
          v == null ? 'Сначала добавьте запись в справочник' : null,
    ),
  );
  Future<void> pickDate(bool ending) async {
    final selected = await showDatePicker(
      context: context,
      initialDate: ending ? end : start,
      firstDate: DateTime(2000),
      lastDate: DateTime(2100),
    );
    if (selected != null && mounted) {
      setState(() {
        if (ending) {
          end = selected;
        } else {
          start = selected;
        }
      });
    }
  }

  Future<void> save() async {
    if (!form.currentState!.validate()) return;
    if (widget.resource == 'memberships' &&
        end.isBefore(DateTime(start.year, start.month, start.day))) {
      setState(() => error = 'Дата окончания раньше даты начала');
      return;
    }
    final Map<String, dynamic> data;
    switch (widget.resource) {
      case 'clients':
        data = {
          for (final key in ['name', 'email', 'phone'])
            key: fields[key]!.text.trim(),
        };
      case 'trainers':
        data = {
          for (final key in ['name', 'email', 'specialty'])
            key: fields[key]!.text.trim(),
        };
      case 'memberships':
        data = {
          'client_id': clientId,
          'plan': fields['plan']!.text.trim(),
          'price': int.parse(fields['price']!.text),
          'start_date': start.toIso8601String().substring(0, 10),
          'end_date': end.toIso8601String().substring(0, 10),
        };
      default:
        data = {
          'client_id': clientId,
          'trainer_id': trainerId,
          'title': fields['title']!.text.trim(),
          'duration_minutes': duration,
          'starts_at': DateTime.utc(
            start.year,
            start.month,
            start.day,
            clock.hour,
            clock.minute,
          ).subtract(const Duration(hours: 5)).toIso8601String(),
        };
    }
    setState(() {
      busy = true;
      error = null;
    });
    try {
      await widget.api.save(widget.resource, data, widget.record?['id']);
      if (mounted) Navigator.pop(context, true);
    } catch (e) {
      if (mounted) setState(() => error = e.toString());
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(
      title: Text(widget.record == null ? 'Новая запись' : 'Редактирование'),
    ),
    body: loading
        ? const Center(child: CircularProgressIndicator())
        : Form(
            key: form,
            child: ListView(
              padding: const EdgeInsets.all(24),
              children: [
                const Text(
                  'Детали записи',
                  style: TextStyle(fontSize: 28, fontWeight: FontWeight.w700),
                ),
                const SizedBox(height: 8),
                const Text(
                  'Все поля обязательны',
                  style: TextStyle(color: Colors.grey),
                ),
                const SizedBox(height: 24),
                if (['clients', 'trainers'].contains(widget.resource)) ...[
                  input('name', 'ФИО', requiredName),
                  input(
                    'email',
                    'Email',
                    validEmail,
                    keyboard: TextInputType.emailAddress,
                  ),
                  if (widget.resource == 'clients')
                    input(
                      'phone',
                      'Телефон',
                      validPhone,
                      keyboard: TextInputType.phone,
                    )
                  else
                    input('specialty', 'Специализация', requiredName),
                ] else ...[
                  selectPerson(
                    'Клиент',
                    clients,
                    clientId,
                    (value) => setState(() => clientId = value),
                  ),
                  if (widget.resource == 'sessions') ...[
                    selectPerson(
                      'Тренер',
                      trainers,
                      trainerId,
                      (value) => setState(() => trainerId = value),
                    ),
                    input('title', 'Название занятия', requiredName),
                  ] else ...[
                    input(
                      'plan',
                      'Тариф',
                      (v) => (v?.trim().length ?? 0) > 80
                          ? 'Не более 80 символов'
                          : requiredName(v),
                    ),
                    input(
                      'price',
                      'Стоимость, ₸',
                      validPrice,
                      keyboard: TextInputType.number,
                    ),
                  ],
                  Card(
                    elevation: 0,
                    color: Colors.white,
                    child: Column(
                      children: [
                        ListTile(
                          leading: const Icon(Icons.calendar_today_outlined),
                          title: Text(
                            widget.resource == 'sessions'
                                ? 'Дата занятия'
                                : 'Начало абонемента',
                          ),
                          subtitle: Text(shortDate(start)),
                          onTap: () => pickDate(false),
                        ),
                        if (widget.resource == 'memberships')
                          ListTile(
                            leading: const Icon(Icons.event_available_outlined),
                            title: const Text('Окончание'),
                            subtitle: Text(shortDate(end)),
                            onTap: () => pickDate(true),
                          )
                        else
                          ListTile(
                            leading: const Icon(Icons.schedule),
                            title: const Text('Начало · UTC+5'),
                            subtitle: Text(
                              '${clock.hour.toString().padLeft(2, '0')}:${clock.minute.toString().padLeft(2, '0')}',
                            ),
                            onTap: () async {
                              final value = await showTimePicker(
                                context: context,
                                initialTime: clock,
                              );
                              if (value != null && mounted) {
                                setState(() => clock = value);
                              }
                            },
                          ),
                      ],
                    ),
                  ),
                  if (widget.resource == 'sessions')
                    Padding(
                      padding: const EdgeInsets.only(top: 16),
                      child: DropdownButtonFormField<int>(
                        initialValue: duration,
                        decoration: const InputDecoration(
                          labelText: 'Длительность',
                        ),
                        items: {15, 30, 45, 60, 90, 120, 150, 180, duration}
                            .toList()
                            .map(
                              (v) => DropdownMenuItem(
                                value: v,
                                child: Text('$v мин'),
                              ),
                            )
                            .toList(),
                        onChanged: (v) => setState(() => duration = v!),
                      ),
                    ),
                ],
                if (error != null)
                  Padding(
                    padding: const EdgeInsets.symmetric(vertical: 16),
                    child: Text(
                      error!,
                      style: const TextStyle(color: Colors.red),
                    ),
                  ),
                const SizedBox(height: 24),
                FilledButton(
                  onPressed: busy ? null : save,
                  child: Text(busy ? 'Сохраняем…' : 'Сохранить'),
                ),
                if (clients.isEmpty &&
                    ['sessions', 'memberships'].contains(widget.resource))
                  const Padding(
                    padding: EdgeInsets.only(top: 16),
                    child: Text(
                      'Вернитесь в раздел «Клиенты» и добавьте клиента.',
                    ),
                  ),
                const SizedBox(height: 24),
              ],
            ),
          ),
  );
}
