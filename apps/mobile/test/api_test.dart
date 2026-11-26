import 'dart:typed_data';
import 'package:dio/dio.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:costpredict_ai/api.dart';

class DemoAdapter implements HttpClientAdapter {
  bool offline = false;
  bool rejectRefresh = false;
  final calls = <String>[];
  @override
  Future<ResponseBody> fetch(
    RequestOptions options,
    Stream<Uint8List>? requestStream,
    Future<void>? cancelFuture,
  ) async {
    calls.add(options.path);
    if (offline) {
      throw DioException.connectionError(
        requestOptions: options,
        reason: 'DEMO offline',
      );
    }
    final refresh = options.path == '/auth/refresh';
    final accepted = options.headers['Authorization'] == 'Bearer refreshed';
    return ResponseBody.fromString(
      refresh && !rejectRefresh
          ? '{"access_token":"refreshed","refresh_token":"refresh"}'
          : accepted
          ? '["DEMO secteur"]'
          : '{"detail":"expiré"}',
      (refresh && !rejectRefresh) || accepted ? 200 : 401,
      headers: {
        Headers.contentTypeHeader: [Headers.jsonContentType],
      },
    );
  }

  @override
  void close({bool force = false}) {}
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  test(
    'DEMO : renouvellement puis consultation hors ligne horodatée',
    () async {
      FlutterSecureStorage.setMockInitialValues({
        'access': 'expired',
        'refresh': 'refresh',
      });
      final api = Api();
      final transport = DemoAdapter();
      api.http.httpClientAdapter = transport;
      final first = await api.read('/sectors');
      expect(first.value, ['DEMO secteur']);
      expect(transport.calls, ['/sectors', '/auth/refresh', '/sectors']);
      transport.offline = true;
      final cached = await api.read('/sectors');
      expect(cached.offline, isTrue);
      expect(cached.synced, first.synced);
    },
  );
  test(
    'DEMO : renouvellement unique pour deux requêtes concurrentes',
    () async {
      FlutterSecureStorage.setMockInitialValues({
        'access': 'expired',
        'refresh': 'refresh',
      });
      final api = Api();
      final transport = DemoAdapter();
      api.http.httpClientAdapter = transport;
      await Future.wait([api.read('/sectors'), api.read('/sectors')]);
      expect(
        transport.calls.where((path) => path == '/auth/refresh'),
        hasLength(1),
      );
    },
  );

  test('DEMO : expiration efface les données privées enregistrées', () async {
    FlutterSecureStorage.setMockInitialValues({
      'access': 'expired',
      'refresh': 'refresh',
      'cache-test': 'private',
    });
    final api = Api();
    api.http.httpClientAdapter = DemoAdapter()..rejectRefresh = true;
    await expectLater(api.read('/sectors'), throwsA(isA<SessionExpired>()));
    expect(await api.store.readAll(), isEmpty);
  });
}
