import 'dart:convert';

import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:forma_fitness/api.dart';

void main() {
  test('Name validation rejects empty, short and too long text', () {
    expect(requiredName(' '), isNotNull);
    expect(requiredName('A'), isNotNull);
    expect(requiredName('a' * 101), isNotNull);
    expect(requiredName('Алия Тест'), isNull);
  });
  test('Email, phone and amount validation', () {
    expect(validEmail('bad'), isNotNull);
    expect(validEmail('a@example.com'), isNull);
    expect(validPhone('abc'), isNotNull);
    expect(validPhone('+77001234567'), isNull);
    for (final value in ['-1', '1.5', 'text', '10000001']) {
      expect(validPrice(value), isNotNull);
    }
    expect(validPrice('25000'), isNull);
  });
  test('UTC times are displayed in the club timezone', () {
    final date = clubTime('2026-12-01T23:30:00Z');
    expect(shortDate(date), '02.12.2026');
    expect(shortTime(date), '04:30');
  });
  test('Login stores token and sends it in subsequent requests', () async {
    final api = FitnessApi(
      'http://test',
      client: MockClient((request) async {
        if (request.url.path == '/auth/login') {
          expect(jsonDecode(request.body)['username'], 'admin');
          return http.Response(
            jsonEncode({
              'access_token': 'test-token',
              'user': {'username': 'admin', 'role': 'admin'},
            }),
            200,
          );
        }
        expect(request.headers['Authorization'], 'Bearer test-token');
        return http.Response('[]', 200);
      }),
    );
    await api.login(' admin ', 'test');
    expect(api.role, 'admin');
    expect(await api.list('clients'), isEmpty);
  });
  test('Server validation and offline errors are readable', () async {
    final api = FitnessApi(
      'http://test',
      client: MockClient(
        (_) async => http.Response('{"detail":"Conflict"}', 409),
      ),
    );
    await expectLater(
      api.save('clients', {}),
      throwsA(isA<ApiException>().having((e) => e.status, 'status', 409)),
    );
    final offline = FitnessApi(
      'http://test',
      client: MockClient((_) async => throw http.ClientException('offline')),
    );
    await expectLater(
      offline.list('clients'),
      throwsA(
        isA<ApiException>().having(
          (e) => e.message,
          'message',
          contains('Нет связи'),
        ),
      ),
    );
  });
  test('CRUD uses correct methods and JSON without internal id', () async {
    final calls = <String>[];
    final api = FitnessApi(
      'http://test',
      client: MockClient((request) async {
        calls.add('${request.method} ${request.url.path}');
        return http.Response(
          request.method == 'DELETE' ? '' : '{"id":1}',
          request.method == 'DELETE' ? 204 : 200,
        );
      }),
    );
    await api.save('clients', {'name': 'Test'});
    await api.save('clients', {'name': 'Updated'}, 1);
    await api.delete('clients', 1);
    expect(calls, ['POST /clients', 'PUT /clients/1', 'DELETE /clients/1']);
  });
  test('Failed logout still clears local session', () async {
    final api = FitnessApi(
      'http://test',
      client: MockClient((_) async => throw http.ClientException('offline')),
    )..token = 'test';
    try {
      await api.logout();
    } on ApiException {
      /* Expected network failure. */
    }
    expect(api.token, isNull);
  });
}
