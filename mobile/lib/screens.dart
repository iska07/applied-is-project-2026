import 'package:material_ui/material_ui.dart';

import 'api.dart';
import 'editor.dart';

const titles = {
  'clients': 'Клиенты',
  'trainers': 'Тренеры',
  'memberships': 'Абонементы',
  'sessions': 'Расписание',
};
const green = Color(0xFF176C54);

Widget messageBox(String message, VoidCallback retry) => Center(
  child: Padding(
    padding: const EdgeInsets.all(24),
    child: Column(
      mainAxisSize: MainAxisSize.min,
      children: [
        const Icon(Icons.cloud_off_outlined, size: 46, color: green),
        const SizedBox(height: 16),
        Text(message, textAlign: TextAlign.center),
        const SizedBox(height: 18),
        FilledButton(onPressed: retry, child: const Text('Повторить')),
      ],
    ),
  ),
);

class Dashboard extends StatefulWidget {
  final FitnessApi api;
  final VoidCallback onExpired;
  final ValueChanged<String> open;
  const Dashboard({
    super.key,
    required this.api,
    required this.onExpired,
    required this.open,
  });
  @override
  State<Dashboard> createState() => _DashboardState();
}

class _DashboardState extends State<Dashboard> {
  Map<String, dynamic>? stats;
  List<Map<String, dynamic>> sessions = [];
  String? error;
  @override
  void initState() {
    super.initState();
    load();
  }

  Future<void> load() async {
    try {
      final data = Map<String, dynamic>.from(
        await widget.api.request('GET', '/stats'),
      );
      final bookings = await widget.api.list('sessions');
      if (mounted) {
        setState(() {
          stats = data;
          sessions = bookings;
          error = null;
        });
      }
    } on ApiException catch (e) {
      if (!mounted) return;
      if (e.status == 401) {
        widget.onExpired();
        return;
      }
      setState(() => error = e.message);
    }
  }

  @override
  Widget build(BuildContext context) {
    if (error != null) return messageBox(error!, load);
    if (stats == null) return const Center(child: CircularProgressIndicator());
    final upcoming = sessions
        .where((r) => DateTime.parse(r['starts_at']).isAfter(DateTime.now()))
        .take(3)
        .toList();
    return RefreshIndicator(
      onRefresh: load,
      child: ListView(
        padding: const EdgeInsets.all(24),
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              const Text(
                'FORMA',
                style: TextStyle(
                  fontSize: 25,
                  fontWeight: FontWeight.w800,
                  letterSpacing: 3,
                ),
              ),
              CircleAvatar(
                backgroundColor: const Color(0xFFDFEADE),
                child: Text(
                  widget.api.username.isEmpty
                      ? 'F'
                      : widget.api.username[0].toUpperCase(),
                ),
              ),
            ],
          ),
          const SizedBox(height: 30),
          Text(
            'Хороший день\nначинается здесь.',
            style: Theme.of(context).textTheme.headlineLarge,
          ),
          const SizedBox(height: 12),
          const Text(
            'Всё важное о вашем клубе сегодня.',
            style: TextStyle(color: Color(0xFF6C7B70)),
          ),
          const SizedBox(height: 24),
          Container(
            padding: const EdgeInsets.all(22),
            decoration: BoxDecoration(
              color: const Color(0xFFDFEADE),
              borderRadius: BorderRadius.circular(22),
            ),
            child: Row(
              children: [
                const Icon(Icons.event_available, color: green, size: 40),
                const SizedBox(width: 16),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        '${stats!['upcoming_sessions']} тренировок впереди',
                        style: const TextStyle(
                          fontSize: 19,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                      const Text('Планируйте день в своём ритме'),
                    ],
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 20),
          Row(
            children: [
              Expanded(child: _metric('${stats!['clients']}', 'Клиентов')),
              const SizedBox(width: 12),
              Expanded(
                child: _metric(
                  '${stats!['active_memberships']}',
                  'Абонементов',
                ),
              ),
            ],
          ),
          const SizedBox(height: 28),
          const Text(
            'Управление клубом',
            style: TextStyle(fontSize: 21, fontWeight: FontWeight.bold),
          ),
          const SizedBox(height: 12),
          Wrap(
            spacing: 10,
            runSpacing: 10,
            children: [
              for (final resource in ['trainers', 'memberships'])
                ActionChip(
                  avatar: Icon(
                    resource == 'trainers'
                        ? Icons.sports_gymnastics
                        : Icons.credit_card,
                    size: 20,
                  ),
                  label: Text(titles[resource]!),
                  onPressed: () => widget.open(resource),
                ),
            ],
          ),
          const SizedBox(height: 26),
          const Text(
            'Ближайшие занятия',
            style: TextStyle(fontSize: 21, fontWeight: FontWeight.bold),
          ),
          const SizedBox(height: 12),
          if (upcoming.isEmpty)
            const Padding(
              padding: EdgeInsets.all(16),
              child: Text(
                'Пока нет предстоящих тренировок. Добавьте занятие в расписании.',
              ),
            ),
          for (final row in upcoming)
            Card(
              color: Colors.white,
              elevation: 0,
              child: ListTile(
                contentPadding: const EdgeInsets.all(16),
                leading: const Icon(Icons.fitness_center, color: green),
                title: Text(row['title']),
                subtitle: Text(
                  '${shortDate(clubTime(row['starts_at']))} · ${shortTime(clubTime(row['starts_at']))} · ${row['duration_minutes']} мин',
                ),
              ),
            ),
          const SizedBox(height: 20),
          const Text(
            'Время клуба: UTC+5',
            style: TextStyle(fontSize: 12, color: Colors.grey),
          ),
        ],
      ),
    );
  }

  Widget _metric(String value, String label) => Container(
    padding: const EdgeInsets.all(20),
    decoration: BoxDecoration(
      color: Colors.white,
      borderRadius: BorderRadius.circular(18),
      border: Border.all(color: const Color(0xFFE1E7DF)),
    ),
    child: Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          value,
          style: const TextStyle(fontSize: 34, fontWeight: FontWeight.w700),
        ),
        Text(label, style: const TextStyle(color: Color(0xFF6C7B70))),
      ],
    ),
  );
}

class ResourceScreen extends StatefulWidget {
  final FitnessApi api;
  final String resource;
  final VoidCallback onExpired;
  final bool embedded;
  const ResourceScreen({
    super.key,
    required this.api,
    required this.resource,
    required this.onExpired,
    this.embedded = false,
  });
  @override
  State<ResourceScreen> createState() => _ResourceScreenState();
}

class _ResourceScreenState extends State<ResourceScreen> {
  List<Map<String, dynamic>>? records;
  Map<int, String> clients = {}, trainers = {};
  String query = '';
  bool reverse = false, busy = false;
  String? error;
  @override
  void initState() {
    super.initState();
    load();
  }

  Future<void> load() async {
    try {
      final data = await widget.api.list(widget.resource);
      Map<int, String> c = {}, t = {};
      if (['memberships', 'sessions'].contains(widget.resource)) {
        c = {
          for (final row in await widget.api.list('clients'))
            row['id'] as int: row['name'] as String,
        };
      }
      if (widget.resource == 'sessions') {
        t = {
          for (final row in await widget.api.list('trainers'))
            row['id'] as int: row['name'] as String,
        };
      }
      if (mounted) {
        setState(() {
          records = data;
          clients = c;
          trainers = t;
          error = null;
        });
      }
    } on ApiException catch (e) {
      handle(e);
    }
  }

  void handle(ApiException e) {
    if (!mounted) return;
    if (e.status == 401) {
      Navigator.of(context).popUntil((route) => route.isFirst);
      widget.onExpired();
      return;
    }
    setState(() => error = e.message);
  }

  String title(Map<String, dynamic> row) =>
      row['name'] ?? row['title'] ?? row['plan'] ?? '';
  String subtitle(Map<String, dynamic> row) {
    switch (widget.resource) {
      case 'clients':
        return '${row['email']}\n${row['phone']}';
      case 'trainers':
        return '${row['specialty']}\n${row['email']}';
      case 'memberships':
        return '${clients[row['client_id']] ?? 'Клиент'}\n${shortDate(DateTime.parse(row['start_date']))} — ${shortDate(DateTime.parse(row['end_date']))}\n${row['price']} ₸';
      default:
        return '${shortDate(clubTime(row['starts_at']))} · ${shortTime(clubTime(row['starts_at']))} · ${row['duration_minutes']} мин\n${clients[row['client_id']] ?? ''} · ${trainers[row['trainer_id']] ?? ''}';
    }
  }

  Future<void> edit([Map<String, dynamic>? row]) async {
    final result = await Navigator.push<bool>(
      context,
      MaterialPageRoute(
        builder: (_) => RecordEditor(
          api: widget.api,
          resource: widget.resource,
          record: row,
        ),
      ),
    );
    if (result == true && mounted) {
      ScaffoldMessenger.of(context)
          .showSnackBar(const SnackBar(content: Text('Запись сохранена')));
      await load();
    }
  }

  Future<void> remove(Map<String, dynamic> row) async {
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Удалить запись?'),
        content: Text('${title(row)}\nЭто действие нельзя отменить.'),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Отмена'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Удалить'),
          ),
        ],
      ),
    );
    if (confirmed != true || !mounted) return;
    setState(() => busy = true);
    try {
      await widget.api.delete(widget.resource, row['id']);
      if (mounted) {
        ScaffoldMessenger.of(context)
            .showSnackBar(const SnackBar(content: Text('Запись удалена')));
      }
      await load();
    } on ApiException catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text(e.message)));
      }
      if (e.status == 401) handle(e);
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final rows = (records ?? [])
        .where(
          (r) => '${title(r)} ${subtitle(r)}'.toLowerCase().contains(
            query.trim().toLowerCase(),
          ),
        )
        .toList();
    rows.sort(
      (a, b) =>
          (widget.resource == 'sessions'
              ? (a['starts_at'] as String).compareTo(b['starts_at'])
              : title(a).toLowerCase().compareTo(title(b).toLowerCase())) *
          (reverse ? -1 : 1),
    );
    return Scaffold(
      appBar: AppBar(
        title: Text(titles[widget.resource]!),
        automaticallyImplyLeading: !widget.embedded,
        actions: [
          IconButton(
            onPressed: load,
            tooltip: 'Обновить',
            icon: const Icon(Icons.refresh),
          ),
        ],
      ),
      floatingActionButton: widget.api.role == 'admin'
          ? FloatingActionButton.extended(
              onPressed: busy ? null : () => edit(),
              icon: const Icon(Icons.add),
              label: const Text('Добавить'),
            )
          : null,
      body: Column(
        children: [
          Padding(
            padding: const EdgeInsets.fromLTRB(20, 8, 20, 12),
            child: Row(
              children: [
                Expanded(
                  child: TextField(
                    decoration: const InputDecoration(
                      hintText: 'Поиск',
                      prefixIcon: Icon(Icons.search),
                    ),
                    onChanged: (value) => setState(() => query = value),
                  ),
                ),
                IconButton(
                  tooltip: reverse ? 'По возрастанию' : 'По убыванию',
                  onPressed: () => setState(() => reverse = !reverse),
                  icon: const Icon(Icons.sort_by_alpha),
                ),
              ],
            ),
          ),
          if (busy) const LinearProgressIndicator(),
          Expanded(
            child: error != null
                ? messageBox(error!, load)
                : records == null
                ? const Center(child: CircularProgressIndicator())
                : RefreshIndicator(
                    onRefresh: load,
                    child: ListView(
                      padding: const EdgeInsets.fromLTRB(20, 0, 20, 100),
                      physics: const AlwaysScrollableScrollPhysics(),
                      children: [
                        if (rows.isEmpty)
                          const Padding(
                            padding: EdgeInsets.only(top: 70),
                            child: Column(
                              children: [
                                Icon(Icons.search_off, size: 52, color: green),
                                SizedBox(height: 16),
                                Text(
                                  'Здесь пока пусто',
                                  style: TextStyle(
                                    fontSize: 22,
                                    fontWeight: FontWeight.bold,
                                  ),
                                ),
                                SizedBox(height: 8),
                                Text('Измените поиск или добавьте запись.'),
                              ],
                            ),
                          )
                        else
                          Padding(
                            padding: const EdgeInsets.symmetric(vertical: 8),
                            child: Text(
                              '${rows.length} записей',
                              style: const TextStyle(color: Colors.grey),
                            ),
                          ),
                        for (final row in rows)
                          Card(
                            color: Colors.white,
                            elevation: 0,
                            margin: const EdgeInsets.only(bottom: 12),
                            shape: RoundedRectangleBorder(
                              borderRadius: BorderRadius.circular(18),
                              side: const BorderSide(color: Color(0xFFE1E7DF)),
                            ),
                            child: ListTile(
                              contentPadding: const EdgeInsets.symmetric(
                                horizontal: 18,
                                vertical: 12,
                              ),
                              leading: CircleAvatar(
                                backgroundColor: const Color(0xFFDFEADE),
                                child: Text(
                                  title(row).isEmpty
                                      ? '?'
                                      : title(row)[0].toUpperCase(),
                                  style: const TextStyle(color: green),
                                ),
                              ),
                              title: Text(
                                title(row),
                                style: const TextStyle(
                                  fontWeight: FontWeight.w600,
                                ),
                              ),
                              subtitle: Padding(
                                padding: const EdgeInsets.only(top: 6),
                                child: Text(subtitle(row)),
                              ),
                              isThreeLine: true,
                              onTap: widget.api.role == 'admin' && !busy
                                  ? () => edit(row)
                                  : null,
                              trailing: widget.api.role == 'admin'
                                  ? PopupMenuButton<String>(
                                      enabled: !busy,
                                      tooltip: 'Действия',
                                      onSelected: (action) => action == 'edit'
                                          ? edit(row)
                                          : remove(row),
                                      itemBuilder: (_) => [
                                        const PopupMenuItem(
                                          value: 'edit',
                                          child: Text('Редактировать'),
                                        ),
                                        const PopupMenuItem(
                                          value: 'delete',
                                          child: Text('Удалить'),
                                        ),
                                      ],
                                    )
                                  : null,
                            ),
                          ),
                      ],
                    ),
                  ),
          ),
        ],
      ),
    );
  }
}

class ProfileScreen extends StatefulWidget {
  final FitnessApi api;
  final VoidCallback onExit;
  const ProfileScreen({super.key, required this.api, required this.onExit});
  @override
  State<ProfileScreen> createState() => _ProfileScreenState();
}

class _ProfileScreenState extends State<ProfileScreen> {
  final key = GlobalKey<FormState>();
  final old = TextEditingController(),
      password = TextEditingController(),
      repeat = TextEditingController();
  bool busy = false;
  String? error;
  @override
  void dispose() {
    old.dispose();
    password.dispose();
    repeat.dispose();
    super.dispose();
  }

  Future<void> changePassword() async {
    if (!key.currentState!.validate()) return;
    setState(() {
      busy = true;
      error = null;
    });
    try {
      await widget.api.request('POST', '/auth/password', {
        'current_password': old.text,
        'new_password': password.text,
      });
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Пароль изменён. Войдите заново.')),
        );
        widget.onExit();
      }
    } catch (e) {
      if (mounted) setState(() => error = e.toString());
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  @override
  Widget build(BuildContext context) => ListView(
    padding: const EdgeInsets.all(24),
    children: [
      Text('Мой профиль', style: Theme.of(context).textTheme.headlineLarge),
      const SizedBox(height: 24),
      const CircleAvatar(
        radius: 38,
        backgroundColor: Color(0xFFDFEADE),
        child: Icon(Icons.person_outline, size: 40, color: green),
      ),
      const SizedBox(height: 18),
      Text(
        widget.api.username,
        textAlign: TextAlign.center,
        style: const TextStyle(fontSize: 24, fontWeight: FontWeight.bold),
      ),
      Text(
        widget.api.role == 'admin'
            ? 'Администратор'
            : 'Наблюдатель · только просмотр',
        textAlign: TextAlign.center,
      ),
      const SizedBox(height: 28),
      Card(
        color: Colors.white,
        elevation: 0,
        child: Column(
          children: [
            for (final resource in ['trainers', 'memberships'])
              ListTile(
                leading: Icon(
                  resource == 'trainers'
                      ? Icons.sports_gymnastics
                      : Icons.credit_card,
                ),
                title: Text(titles[resource]!),
                trailing: const Icon(Icons.chevron_right),
                onTap: () => Navigator.push(
                  context,
                  MaterialPageRoute(
                    builder: (_) => ResourceScreen(
                      api: widget.api,
                      resource: resource,
                      onExpired: widget.onExit,
                    ),
                  ),
                ),
              ),
          ],
        ),
      ),
      const SizedBox(height: 24),
      ExpansionTile(
        title: const Text('Сменить пароль'),
        children: [
          Form(
            key: key,
            child: Column(
              children: [
                TextFormField(
                  controller: old,
                  obscureText: true,
                  decoration: const InputDecoration(
                    labelText: 'Текущий пароль',
                  ),
                  validator: (v) =>
                      v == null || v.isEmpty ? 'Введите пароль' : null,
                ),
                const SizedBox(height: 12),
                TextFormField(
                  controller: password,
                  obscureText: true,
                  decoration: const InputDecoration(labelText: 'Новый пароль'),
                  validator: (v) => v == null || v.length < 12
                      ? 'Не менее 12 символов'
                      : null,
                ),
                const SizedBox(height: 12),
                TextFormField(
                  controller: repeat,
                  obscureText: true,
                  decoration: const InputDecoration(
                    labelText: 'Повторите пароль',
                  ),
                  validator: (v) =>
                      v != password.text ? 'Пароли не совпадают' : null,
                ),
                if (error != null)
                  Text(error!, style: const TextStyle(color: Colors.red)),
                const SizedBox(height: 12),
                FilledButton(
                  onPressed: busy ? null : changePassword,
                  child: const Text('Сохранить пароль'),
                ),
              ],
            ),
          ),
        ],
      ),
      const SizedBox(height: 24),
      OutlinedButton.icon(
        onPressed: busy
            ? null
            : () async {
                setState(() => busy = true);
                try {
                  await widget.api.logout();
                } catch (_) {
                  /* Local session is still cleared. */
                }
                if (mounted) widget.onExit();
              },
        icon: const Icon(Icons.logout),
        label: const Text('Выйти из аккаунта'),
      ),
      const SizedBox(height: 28),
      const Text(
        'FORMA 1.0\nЖалгасов Искандер · Ис24А1\nУчебная информационная система',
        textAlign: TextAlign.center,
        style: TextStyle(color: Colors.grey, fontSize: 12),
      ),
    ],
  );
}
