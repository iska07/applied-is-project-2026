import 'dart:convert';

import 'package:http/http.dart' as http;

class ApiException implements Exception {
  final String message;
  final int? status;
  ApiException(this.message, [this.status]);
  @override
  String toString() => message;
}

class FitnessApi {
  String baseUrl;
  String? token;
  String username = '';
  String role = '';
  final http.Client client;
  FitnessApi(this.baseUrl, {http.Client? client})
    : client = client ?? http.Client();

  Future<dynamic> request(
    String method,
    String path, [
    Map<String, dynamic>? data,
  ]) async {
    try {
      final request = http.Request(method, Uri.parse('$baseUrl$path'));
      request.headers['Content-Type'] = 'application/json';
      if (token != null) request.headers['Authorization'] = 'Bearer $token';
      if (data != null) request.body = jsonEncode(data);
      final streamed = await client
          .send(request)
          .timeout(const Duration(seconds: 12));
      final response = await http.Response.fromStream(streamed)
          .timeout(const Duration(seconds: 12));
      if (response.statusCode >= 400) {
        String message = 'Сервер временно недоступен';
        try {
          final body = jsonDecode(utf8.decode(response.bodyBytes));
          if (body['detail'] is String) message = body['detail'];
        } catch (_) {
          /* A proxy may return an HTML error page. */
        }
        throw ApiException(message, response.statusCode);
      }
      if (response.statusCode == 204) return null;
      return jsonDecode(utf8.decode(response.bodyBytes));
    } on ApiException {
      rethrow;
    } catch (_) {
      throw ApiException(
        'Нет связи с сервером. Проверьте адрес и подключение.',
      );
    }
  }

  Future<void> login(String login, String password) async {
    final data = await request('POST', '/auth/login', {
      'username': login.trim(),
      'password': password,
    });
    token = data['access_token'];
    username = data['user']['username'];
    role = data['user']['role'];
  }

  Future<List<Map<String, dynamic>>> list(String resource) async {
    final result = <Map<String, dynamic>>[];
    for (var offset = 0; offset < 100000; offset += 500) {
      final data =
          await request('GET', '/$resource?limit=500&offset=$offset') as List;
      result.addAll(data.map((e) => Map<String, dynamic>.from(e)));
      if (data.length < 500) return result;
    }
    throw ApiException('Слишком большой список. Используйте веб-интерфейс.');
  }

  Future<void> save(
    String resource,
    Map<String, dynamic> data, [
    int? id,
  ]) async {
    await request(
      id == null ? 'POST' : 'PUT',
      '/$resource${id == null ? '' : '/$id'}',
      data,
    );
  }

  Future<void> delete(String resource, int id) async =>
      request('DELETE', '/$resource/$id');
  Future<void> logout() async {
    try {
      await request('POST', '/auth/logout');
    } finally {
      token = null;
    }
  }
}

String? requiredName(String? value) {
  final text = value?.trim() ?? '';
  if (text.length < 2) return 'Введите не менее 2 символов';
  if (text.length > 100) return 'Не более 100 символов';
  return null;
}

String? validEmail(String? value) =>
    RegExp(r'^[^\s@]+@[^\s@]+\.[^\s@]+$').hasMatch(value?.trim() ?? '')
    ? null
    : 'Проверьте email';
String? validPhone(String? value) =>
    RegExp(r'^\+?[0-9 ()-]{7,24}$').hasMatch(value?.trim() ?? '')
    ? null
    : 'Проверьте телефон';
String? validPrice(String? value) {
  final number = int.tryParse(value ?? '');
  return number != null && number >= 0 && number <= 10000000
      ? null
      : 'Введите целое число от 0 до 10 000 000';
}

DateTime clubTime(String value) =>
    DateTime.parse(value).toUtc().add(const Duration(hours: 5));
String shortDate(DateTime value) =>
    '${value.day.toString().padLeft(2, '0')}.${value.month.toString().padLeft(2, '0')}.${value.year}';
String shortTime(DateTime value) =>
    '${value.hour.toString().padLeft(2, '0')}:${value.minute.toString().padLeft(2, '0')}';
