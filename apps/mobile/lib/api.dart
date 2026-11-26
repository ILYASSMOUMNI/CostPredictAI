import 'dart:convert';
import 'package:dio/dio.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';

final apiProvider = Provider((ref) => Api());

class SessionExpired implements Exception {
  const SessionExpired();
}

class Snapshot {
  final dynamic value;
  final String synced;
  final bool offline;
  Snapshot(this.value, this.synced, this.offline);
}

class Api {
  final store = const FlutterSecureStorage();
  Future<void>? _refreshing;
  CancelToken _session = CancelToken();
  final http = Dio(
    BaseOptions(
      baseUrl: const String.fromEnvironment(
        'API_URL',
        defaultValue: 'http://10.0.2.2:8000/api/v1',
      ),
      connectTimeout: const Duration(seconds: 8),
      receiveTimeout: const Duration(seconds: 40),
    ),
  );
  Future<void> saveTokens(dynamic data) async {
    await store.write(key: 'refresh', value: data['refresh_token']);
    await store.write(key: 'access', value: data['access_token']);
  }

  Future<void> login(String email, String password) async {
    final r = await http.post(
      '/auth/login',
      data: {'email': email, 'password': password},
    );
    await logout();
    await saveTokens(r.data);
  }

  Future<void> register(
    String organization,
    String email,
    String password,
  ) async {
    final response = await http.post(
      '/auth/register',
      data: {
        'organization': organization,
        'email': email,
        'password': password,
      },
    );
    await logout();
    await saveTokens(response.data);
  }

  Future<void> logout() async {
    _session.cancel();
    _session = CancelToken();
    final pending = _refreshing;
    if (pending != null) {
      try {
        await pending;
      } on DioException {
        // Clearing the local session also works when refresh is unavailable.
      } on SessionExpired {
        // Refresh already cleared the expired session.
      }
    }
    await store.deleteAll();
  }

  Future<void> _renew(String? expiredAccess) async {
    if (_refreshing case final pending?) return pending;
    final pending = _refresh(expiredAccess);
    _refreshing = pending;
    try {
      await pending;
    } finally {
      _refreshing = null;
    }
  }

  Future<void> _refresh(String? expiredAccess) async {
    final access = await store.read(key: 'access');
    if (access != null && access != expiredAccess) return;
    final token = await store.read(key: 'refresh');
    if (token == null) throw const SessionExpired();
    try {
      final response = await http.post(
        '/auth/refresh',
        data: {'refresh_token': token},
      );
      await saveTokens(response.data);
    } on DioException catch (error) {
      if (error.response?.statusCode != 401) rethrow;
      await store.deleteAll();
      throw const SessionExpired();
    }
  }

  Future<dynamic> call(
    String path, {
    Map<String, dynamic>? data,
    String? method,
  }) => _call(path, data: data, method: method, session: _session);

  Future<dynamic> _call(
    String path, {
    Map<String, dynamic>? data,
    String? method,
    required CancelToken session,
    bool retry = true,
  }) async {
    final token = await store.read(key: 'access');
    try {
      return (await http.request(
        path,
        data: data,
        cancelToken: session,
        options: Options(
          method: method ?? (data == null ? 'GET' : 'POST'),
          headers: {'Authorization': 'Bearer $token'},
        ),
      )).data;
    } on DioException catch (e) {
      if (e.response?.statusCode == 401 && retry) {
        if (session.isCancelled) throw session.cancelError!;
        await _renew(token);
        return _call(
          path,
          data: data,
          method: method,
          session: session,
          retry: false,
        );
      }
      if (e.response?.statusCode == 401) throw const SessionExpired();
      rethrow;
    }
  }

  Future<Snapshot> read(String path) async {
    final session = _session;
    final cache = 'cache-${base64Url.encode(utf8.encode(path))}';
    try {
      final value = await call(path);
      if (session.isCancelled) throw session.cancelError!;
      final date = DateTime.now().toUtc().toIso8601String();
      await store.write(
        key: cache,
        value: jsonEncode({'value': value, 'date': date}),
      );
      return Snapshot(value, date, false);
    } on DioException catch (e) {
      if (session.isCancelled || e.response != null) rethrow;
      final raw = await store.read(key: cache);
      if (session.isCancelled) throw session.cancelError!;
      if (raw == null) rethrow;
      final cached = jsonDecode(raw);
      return Snapshot(cached['value'], cached['date'], true);
    }
  }
}
