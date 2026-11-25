import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:forma_fitness/api.dart';
import 'package:forma_fitness/main.dart';

void main() {
  testWidgets('Empty login validates fields without a network call', (
    tester,
  ) async {
    var calls = 0;
    final api = FitnessApi(
      'http://test',
      client: MockClient((_) async {
        calls++;
        return http.Response('{}', 200);
      }),
    );
    await tester.pumpWidget(FormaApp(api: api));
    await tester.tap(find.text('Войти в клуб'));
    await tester.pumpAndSettle();
    expect(find.text('Введите логин'), findsOneWidget);
    expect(find.text('Введите пароль'), findsOneWidget);
    expect(calls, 0);
    expect(tester.takeException(), isNull);
  });
  testWidgets('Login, navigation, search, editor validation and logout', (
    tester,
  ) async {
    final api = FitnessApi(
      'http://test',
      client: MockClient((request) async {
        Object body = [];
        switch (request.url.path) {
          case '/auth/login':
            body = {
              'access_token': 'test',
              'user': {'username': 'admin', 'role': 'admin'},
            };
          case '/stats':
            body = {
              'clients': 1,
              'active_memberships': 1,
              'upcoming_sessions': 0,
            };
          case '/clients':
            body = [
              {
                'id': 1,
                'name': 'Алия Тест',
                'email': 'a@example.com',
                'phone': '+77000000000',
              },
            ];
          case '/auth/logout':
            return http.Response('', 204);
        }
        return http.Response(
          jsonEncode(body),
          200,
          headers: {'content-type': 'application/json; charset=utf-8'},
        );
      }),
    );
    await tester.pumpWidget(FormaApp(api: api));
    await tester.enterText(find.byType(TextFormField).at(0), 'admin');
    await tester.enterText(find.byType(TextFormField).at(1), 'test-password');
    await tester.tap(find.text('Войти в клуб'));
    await tester.pumpAndSettle();
    expect(find.text('Хороший день\nначинается здесь.'), findsOneWidget);
    await tester.tap(find.byIcon(Icons.people_outline));
    await tester.pumpAndSettle();
    expect(find.text('Алия Тест'), findsOneWidget);
    await tester.tap(find.byIcon(Icons.calendar_month_outlined));
    await tester.pumpAndSettle();
    expect(find.text('Здесь пока пусто'), findsOneWidget);
    expect(tester.takeException(), isNull);
    await tester.tap(find.byIcon(Icons.people_outline));
    await tester.pumpAndSettle();
    expect(find.text('Алия Тест'), findsOneWidget);
    await tester.enterText(find.byType(TextField).first, 'absent');
    await tester.pumpAndSettle();
    expect(find.text('Здесь пока пусто'), findsOneWidget);
    await tester.tap(find.text('Добавить'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Сохранить'));
    await tester.pumpAndSettle();
    expect(find.text('Введите не менее 2 символов'), findsOneWidget);
    await tester.tap(find.byType(BackButton));
    await tester.pumpAndSettle();
    await tester.tap(find.byIcon(Icons.person_outline));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Выйти из аккаунта'));
    await tester.pumpAndSettle();
    expect(find.text('Войти в клуб'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
}
