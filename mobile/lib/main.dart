import 'package:flutter/foundation.dart';
import 'package:material_ui/material_ui.dart';
import 'package:shared_preferences/shared_preferences.dart';

import 'api.dart';
import 'screens.dart';

const forest = Color(0xFF176C54);
const ink = Color(0xFF142D29);
const paper = Color(0xFFF6F7F3);

void main() => runApp(const FormaApp());

class FormaApp extends StatefulWidget {
  final FitnessApi? api;
  const FormaApp({super.key, this.api});
  @override
  State<FormaApp> createState() => _FormaAppState();
}

class _FormaAppState extends State<FormaApp> {
  late FitnessApi api;
  bool loggedIn = false;
  @override
  void initState() {
    super.initState();
    api =
        widget.api ??
        FitnessApi(
          const String.fromEnvironment(
            'API_URL',
            defaultValue: kIsWeb
                ? 'http://localhost:8000'
                : 'http://10.0.2.2:8000',
          ),
        );
    if (widget.api == null) _restoreAddress();
  }

  Future<void> _restoreAddress() async {
    final prefs = await SharedPreferences.getInstance();
    final address = prefs.getString('server_url');
    if (mounted && address != null && !loggedIn) {
      setState(() => api.baseUrl = address);
    }
  }

  @override
  void dispose() {
    api.client.close();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => MaterialApp(
    title: 'FORMA',
    debugShowCheckedModeBanner: false,
    locale: const Locale('ru'),
    supportedLocales: const [Locale('ru')],
    localizationsDelegates: GlobalMaterialLocalizations.delegates,
    theme: ThemeData(
      useMaterial3: true,
      scaffoldBackgroundColor: paper,
      colorScheme: ColorScheme.fromSeed(
        seedColor: forest,
        primary: forest,
        surface: paper,
      ),
      appBarTheme: const AppBarTheme(
        backgroundColor: paper,
        foregroundColor: ink,
        centerTitle: false,
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: Colors.white,
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(14),
          borderSide: const BorderSide(color: Color(0xFFD9E2D9)),
        ),
        contentPadding: const EdgeInsets.all(17),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          minimumSize: const Size(0, 52),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(14),
          ),
        ),
      ),
      textTheme: const TextTheme(
        headlineLarge: TextStyle(
          fontSize: 34,
          fontWeight: FontWeight.w700,
          color: ink,
          letterSpacing: -1.4,
        ),
        headlineSmall: TextStyle(
          fontWeight: FontWeight.w700,
          color: ink,
          letterSpacing: -.6,
        ),
      ),
    ),
    home: loggedIn
        ? ClubShell(
            api: api,
            onExit: () {
              api.token = null;
              setState(() => loggedIn = false);
            },
          )
        : LoginScreen(api: api, onLogin: () => setState(() => loggedIn = true)),
  );
}

class LoginScreen extends StatefulWidget {
  final FitnessApi api;
  final VoidCallback onLogin;
  const LoginScreen({super.key, required this.api, required this.onLogin});
  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final form = GlobalKey<FormState>();
  final username = TextEditingController();
  final password = TextEditingController();
  bool busy = false;
  String? error;
  @override
  void dispose() {
    username.dispose();
    password.dispose();
    super.dispose();
  }

  Future<void> login() async {
    if (!form.currentState!.validate()) return;
    setState(() {
      busy = true;
      error = null;
    });
    try {
      await widget.api.login(username.text, password.text);
      if (mounted) widget.onLogin();
    } catch (e) {
      if (mounted) setState(() => error = e.toString());
    } finally {
      if (mounted) setState(() => busy = false);
    }
  }

  Future<void> configure() async {
    final controller = TextEditingController(text: widget.api.baseUrl);
    final key = GlobalKey<FormState>();
    final value = await showDialog<String>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Адрес сервера'),
        content: Form(
          key: key,
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Text(
                'На Android-эмуляторе: http://10.0.2.2:8000. На телефоне укажите адрес компьютера в вашей сети.',
              ),
              const SizedBox(height: 16),
              TextFormField(
                controller: controller,
                keyboardType: TextInputType.url,
                decoration: const InputDecoration(labelText: 'URL API'),
                validator: (value) {
                  final uri = Uri.tryParse(value?.trim() ?? '');
                  return uri != null &&
                          ['http', 'https'].contains(uri.scheme) &&
                          uri.host.isNotEmpty &&
                          uri.userInfo.isEmpty &&
                          uri.query.isEmpty &&
                          uri.fragment.isEmpty
                      ? null
                      : 'Введите корректный http(s) адрес';
                },
              ),
            ],
          ),
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context),
            child: const Text('Отмена'),
          ),
          FilledButton(
            onPressed: () {
              if (key.currentState!.validate()) {
                Navigator.pop(
                  context,
                  controller.text.trim().replaceAll(RegExp(r'/+$'), ''),
                );
              }
            },
            child: const Text('Сохранить'),
          ),
        ],
      ),
    );
    // The controller remains alive until the dialog's reverse animation finishes.
    if (value != null) {
      widget.api.baseUrl = value;
      final prefs = await SharedPreferences.getInstance();
      await prefs.setString('server_url', value);
      if (mounted) setState(() {});
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    body: SafeArea(
      child: Center(
        child: SingleChildScrollView(
          padding: const EdgeInsets.symmetric(horizontal: 28, vertical: 36),
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxWidth: 440),
            child: Form(
              key: form,
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Container(
                        padding: const EdgeInsets.all(12),
                        decoration: BoxDecoration(
                          color: forest,
                          borderRadius: BorderRadius.circular(16),
                        ),
                        child: const Icon(
                          Icons.fitness_center_rounded,
                          color: Colors.white,
                          size: 28,
                        ),
                      ),
                      const SizedBox(width: 14),
                      const Text(
                        'FORMA',
                        style: TextStyle(
                          fontSize: 32,
                          letterSpacing: 4,
                          fontWeight: FontWeight.w800,
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 44),
                  Text(
                    'Ваш клуб.\nВ вашем ритме.',
                    style: Theme.of(context).textTheme.headlineLarge,
                  ),
                  const SizedBox(height: 14),
                  const Text(
                    'Клиенты, тренировки и команда —\nв одном пространстве.',
                    style: TextStyle(
                      fontSize: 16,
                      color: Color(0xFF6C7B70),
                      height: 1.5,
                    ),
                  ),
                  const SizedBox(height: 34),
                  TextFormField(
                    controller: username,
                    decoration: const InputDecoration(
                      labelText: 'Логин',
                      prefixIcon: Icon(Icons.person_outline),
                    ),
                    autofillHints: const [AutofillHints.username],
                    validator: (v) =>
                        (v?.trim().isEmpty ?? true) ? 'Введите логин' : null,
                  ),
                  const SizedBox(height: 16),
                  TextFormField(
                    controller: password,
                    obscureText: true,
                    decoration: const InputDecoration(
                      labelText: 'Пароль',
                      prefixIcon: Icon(Icons.lock_outline),
                    ),
                    onFieldSubmitted: (_) {
                      if (!busy) login();
                    },
                    validator: (v) =>
                        (v?.isEmpty ?? true) ? 'Введите пароль' : null,
                  ),
                  if (error != null)
                    Padding(
                      padding: const EdgeInsets.only(top: 14),
                      child: Text(
                        error!,
                        style: const TextStyle(color: Colors.red),
                      ),
                    ),
                  const SizedBox(height: 24),
                  SizedBox(
                    width: double.infinity,
                    child: FilledButton(
                      onPressed: busy ? null : login,
                      child: busy
                          ? const SizedBox(
                              width: 22,
                              height: 22,
                              child: CircularProgressIndicator(strokeWidth: 2),
                            )
                          : const Text('Войти в клуб'),
                    ),
                  ),
                  const SizedBox(height: 16),
                  Center(
                    child: TextButton.icon(
                      onPressed: busy ? null : configure,
                      icon: const Icon(Icons.dns_outlined, size: 18),
                      label: const Text('Настроить подключение'),
                    ),
                  ),
                  const SizedBox(height: 24),
                  const Center(
                    child: Text(
                      'Жалгасов Искандер · Ис24А1\nУчебный проект',
                      textAlign: TextAlign.center,
                      style: TextStyle(fontSize: 12, color: Color(0xFF6C7B70)),
                    ),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    ),
  );
}

class ClubShell extends StatefulWidget {
  final FitnessApi api;
  final VoidCallback onExit;
  const ClubShell({super.key, required this.api, required this.onExit});
  @override
  State<ClubShell> createState() => _ClubShellState();
}

class _ClubShellState extends State<ClubShell> {
  int index = 0;
  @override
  Widget build(BuildContext context) {
    final pages = <Widget>[
      Dashboard(
        api: widget.api,
        onExpired: widget.onExit,
        open: (resource) => Navigator.push(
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
      ResourceScreen(
        key: const ValueKey('clients'),
        api: widget.api,
        resource: 'clients',
        onExpired: widget.onExit,
        embedded: true,
      ),
      ResourceScreen(
        key: const ValueKey('sessions'),
        api: widget.api,
        resource: 'sessions',
        onExpired: widget.onExit,
        embedded: true,
      ),
      ProfileScreen(api: widget.api, onExit: widget.onExit),
    ];
    return Scaffold(
      body: SafeArea(child: pages[index]),
      bottomNavigationBar: NavigationBar(
        selectedIndex: index,
        onDestinationSelected: (value) => setState(() => index = value),
        destinations: const [
          NavigationDestination(
            icon: Icon(Icons.grid_view_outlined),
            selectedIcon: Icon(Icons.grid_view_rounded),
            label: 'Обзор',
          ),
          NavigationDestination(
            icon: Icon(Icons.people_outline),
            selectedIcon: Icon(Icons.people),
            label: 'Клиенты',
          ),
          NavigationDestination(
            icon: Icon(Icons.calendar_month_outlined),
            selectedIcon: Icon(Icons.calendar_month),
            label: 'Занятия',
          ),
          NavigationDestination(
            icon: Icon(Icons.person_outline),
            selectedIcon: Icon(Icons.person),
            label: 'Профиль',
          ),
        ],
      ),
    );
  }
}
