import 'dart:math';
import 'dart:io';
import 'package:flutter_test/flutter_test.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:costpredict_ai/api.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  HttpOverrides.global = null;
  test(
    'DEMO : session mobile, indices et simulation via FastAPI local',
    () async {
      FlutterSecureStorage.setMockInitialValues({});
      final api = Api();
      final id = DateTime.now().microsecondsSinceEpoch;
      final email = 'flutter-$id@example.test';
      final password = 'DEMO-${Random.secure().nextInt(1 << 30)}-$id';
      await api.register('DEMO · mobile', email, password);
      expect((await api.call('/auth/me'))['email'], email);
      await api.login(email, password);
      final sectors = await api.read('/sectors');
      expect(sectors.value, isNotEmpty);
      final sector = sectors.value.first as String;
      final history = await api.read(
        '/indices/history?sector=${Uri.encodeQueryComponent(sector)}',
      );
      expect(history.value.first['value'], isA<num>());
      await api.call('/watchlist', data: {'sector': sector});
      expect((await api.read('/watchlist')).value.first['sector'], sector);
      final rule = await api.call(
        '/alerts/rules',
        data: {'sector': sector, 'threshold': 1},
      );
      expect(rule['threshold'], 1);
      final result = await api.call(
        '/budget/simulate',
        data: {
          'budget': 1000,
          'exposure': 100,
          'price_change': 10,
          'quantity_change': 0,
          'horizon': 1,
        },
      );
      expect(result['total'], 1100);
    },
  );
}
