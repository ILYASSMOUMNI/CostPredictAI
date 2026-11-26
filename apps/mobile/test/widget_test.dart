import 'package:flutter_test/flutter_test.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:costpredict_ai/main.dart';

void main() {
  testWidgets('DEMO : accueil puis formulaire de connexion', (tester) async {
    FlutterSecureStorage.setMockInitialValues({});
    await tester.pumpWidget(const ProviderScope(child: CostPredict()));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Accéder à mon espace'));
    await tester.pumpAndSettle();
    expect(find.text('Adresse e-mail'), findsOneWidget);
    expect(find.text('Se connecter'), findsOneWidget);
  });
}
