import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'demo_api.dart';

const bool demoMode = bool.fromEnvironment('DEMO_MODE', defaultValue: false);

final apiProvider = Provider((ref) => Api());
final sessionProvider = StateProvider<Map<String, dynamic>?>((ref) => null);

class Api {
  final DemoApi demo = DemoApi();
  bool get isDemo => demoMode;
  final Dio dio = Dio(
    BaseOptions(
      baseUrl: const String.fromEnvironment(
        'API_BASE_URL',
        defaultValue: 'http://localhost:8080',
      ),
      connectTimeout: const Duration(seconds: 10),
      receiveTimeout: const Duration(seconds: 90),
    ),
  );
  final storage = const FlutterSecureStorage();
  String? token;
  Future<String?>? refreshing;
  Api() {
    dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (o, h) {
          if (token != null) o.headers['Authorization'] = 'Bearer $token';
          h.next(o);
        },
        onError: (error, handler) async {
          final request = error.requestOptions;
          if (error.response?.statusCode == 401 &&
              request.extra['retried'] != true &&
              !request.path.startsWith('/api/auth/')) {
            try {
              refreshing ??= refresh();
              final updated = await refreshing;
              refreshing = null;
              if (updated != null) {
                request.extra['retried'] = true;
                request.headers['Authorization'] = 'Bearer $updated';
                if (request.data is FormData) {
                  request.data = (request.data as FormData).clone();
                }
                return handler.resolve(await dio.fetch<dynamic>(request));
              }
            } catch (_) {
              refreshing = null;
            }
          }
          handler.next(error);
        },
      ),
    );
  }
  Future<dynamic> get(String path) async =>
      demoMode ? demo.get(path) : (await dio.get('/api$path')).data;
  Future<dynamic> post(String path, dynamic data) async =>
      demoMode ? demo.post(path, data) : (await dio.post('/api$path', data: data)).data;
  Future<dynamic> patch(String path, dynamic data) async =>
      demoMode ? demo.patch(path, data) : (await dio.patch('/api$path', data: data)).data;
  Future<void> logout() async {
    if (demoMode) {
      demo.user = null;
      return;
    }
    token = null;
    await storage.deleteAll();
  }

  Future<Map<String, dynamic>> login(String email, String password) async {
    if (demoMode) return demo.login(email, password);
    final response = Map<String, dynamic>.from(
      await post('/auth/login', {'email': email, 'password': password}),
    );
    token = (response['idToken'] ?? response['token']) as String?;
    if (token == null) {
      throw StateError('Authentication did not return a token.');
    }
    await storage.write(key: 'token', value: token);
    if (response['refreshToken'] != null) {
      await storage.write(
          key: 'refreshToken', value: '${response['refreshToken']}');
    }
    return Map<String, dynamic>.from(await get('/auth/profile'));
  }

  Future<String?> refresh() async {
    final saved = await storage.read(key: 'refreshToken');
    if (saved == null) return null;
    final response = Map<String, dynamic>.from(
        await post('/auth/refresh', {'refreshToken': saved}));
    token = (response['id_token'] ?? response['idToken']) as String?;
    if (token == null) throw StateError('Refresh did not return a token.');
    await storage.write(key: 'token', value: token);
    final next = response['refresh_token'] ?? response['refreshToken'];
    if (next != null) await storage.write(key: 'refreshToken', value: '$next');
    return token;
  }

  Future<Map<String, dynamic>?> restore() async {
    if (demoMode) return demo.user;
    token = await storage.read(key: 'token');
    if (token == null) return null;
    try {
      return Map<String, dynamic>.from(await get('/auth/profile'));
    } catch (_) {
      try {
        if (await refresh() != null) {
          return Map<String, dynamic>.from(await get('/auth/profile'));
        }
      } catch (_) {}
      await logout();
      return null;
    }
  }
}

String message(Object error) {
  if (error is DioException) {
    final data = error.response?.data;
    if (data is Map) {
      final nested = data['error'];
      return '${data['message'] ?? (nested is Map ? nested['message'] : nested) ?? error.message}';
    }
    return error.message ?? 'Connection failed';
  }
  return error.toString();
}

List<Map<String, dynamic>> records(dynamic value) {
  final raw = value is List
      ? value
      : value is Map
          ? (value['items'] ?? value['data'] ?? [])
          : [];
  return (raw as List)
      .whereType<Map>()
      .map((e) => Map<String, dynamic>.from(e))
      .toList();
}

bool canPublish(String role) =>
    ['faculty', 'admin', 'superadmin'].contains(role);
bool isAdmin(String role) => ['admin', 'superadmin'].contains(role);
