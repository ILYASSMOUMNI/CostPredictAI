# Vérification locale reproductible

| Contrôle | Commande depuis la racine |
|---|---|
| Python, données et API | python -m pytest -q backend/tests ml/tests |
| Chargement réel du registre | python -m scripts.verify_registry |
| Parité KNIME | python -m workflows.knime.prepare verify DOSSIER_REFERENCE DOSSIER_SORTIE_NATIVE |
| Échange Orange | python -m workflows.orange.exchange data/processed/partitions/488966dec428/1 .runtime/orange |
| Interface web | Dans apps/web, npm test puis npm run lint et npm run build |
| Passerelle web et FastAPI | Avec Compose actif, node scripts/check_web.mjs |
| Mobile | Dans apps/mobile, flutter analyze puis flutter test et flutter build apk --debug |
| Disponibilité | docker compose ps puis ouvrir /ready et /docs sur le port 8000 |

Le contrôle du registre demande un benchmark enregistré dans la base locale costpredict-tracking.db avec ses artefacts mlruns. Il copie le registre dans un dossier temporaire, démarre une base applicative isolée, teste la réponse sans Champion, promeut une version validée dans la copie et vérifie son numéro dans la réponse FastAPI. La vérification web crée une organisation clairement nommée DEMO dans l’instance locale et enregistre un scénario de budget de test.
Le test Flutter connecté se lance depuis apps/mobile avec `flutter test --dart-define=API_URL=http://127.0.0.1:8000/api/v1 test/live_api.dart`. Cette vérification a créé une session mobile et un budget test dans une organisation DEMO dédiée.
