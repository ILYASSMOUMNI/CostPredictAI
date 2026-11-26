# CostPredict AI · état de vérification

| Phase | Résultat vérifié | Preuve reproductible |
|---|---|---|
| 1. Sources | Deux fiches CKAN, quatre ressources XLSX. Les quatre empreintes concordent avec les copies fournies. | data/reference/resources.json, docs/donnees.md |
| 2. Infrastructure | Images web et Python construites, PostgreSQL initialisé, API prête, worker et MLflow démarrés avec Compose. | docker compose ps et GET /ready |
| 3. Ingestion | 364 observations IPP, 318 304 observations IPC. Les dimensions, bases, mois, valeurs manquantes et doublons sont contrôlés. | data/processed/4167 et data/processed/4166, un profil par empreinte |
| 4. KNIME | Équivalent Python exécuté. Pour la fabrication à un mois, les 54 lignes d’apprentissage et 12 de validation correspondent aux exports du benchmark. | workflows/knime/README.md et prepare.py |
| 4. Orange | Canevas natif de 13 widgets et 18 connexions, rechargé et exécuté avec Orange 3.39.0. Trois modèles évalués sur les 12 mois réservés. | workflows/orange/comparaison.ows, inputs, predictions.csv et register.py |
| 5. Modèles | Sept modèles évalués sur chacune des 12 paires secteur/horizon. La persistance remporte 11 sélections. Le gradient boosting remporte la fabrication à six mois. | data/processed/partitions, rapports benchmark.json |
| 6. H2O et MLflow | H2O AutoML a produit un classement de cinq modèles sur le cas manufacturier à un mois. Douze versions candidates sont enregistrées dans le registre PostgreSQL de Compose. | h2o-leaderboard.csv, expériences CostPredict-IPP, CostPredict-H2O et CostPredict-Orange |
| 7. API et base | Job asynchrone n° 2 terminé, promotion opérateur et réponse HTTP d’inférence avec version réelle. La première exécution a révélé une incompatibilité entre MLflow 2.22 et psycopg 3. Le serveur de suivi utilise désormais psycopg2, et FastAPI conserve psycopg 3. | docs/compose-verification.json |
| 8. Web | Compilation Next.js, lint, trois tests analytiques et un test Chrome de bout en bout réussis. Le parcours crée une organisation DEMO, affiche le graphique, simule 315 000 MAD et se déconnecte. | apps/web/tests et scripts/check_web.mjs |
| 9. Android | APK debug Android arm64 construit (84 824 625 octets). Deux tests Flutter réussis, dont renouvellement du jeton et lecture hors ligne avec horodatage. Un troisième test connecté a lu les indices réels et simulé un budget via Dio et FastAPI. | apps/mobile/test |
| 10. Exploitation | Surveillance des distributions, rapprochement des prévisions avec les valeurs observées, vérification CKAN périodique et configuration CI présentes. | backend/app/worker.py, ml/monitoring/report.py et .github/workflows/verify.yml |
| 11. Tests et documentation | Neuf tests Python réussis. Chargement du modèle contrôlé sur un registre isolé et dans Compose. Lint Python et analyse Dart réussis. Le lockfile web corrigé obtient zéro avis dans npm audit. TreeSHAP a vérifié la décomposition de la prévision du Champion à six mois et journalisé les contributions. | backend/tests, ml/tests, docs/verification.md |
| Notebook Colab | Toutes les cellules exécutées localement en CPU sur les classeurs officiels, jusqu’au chargement du modèle, à la prévision et à l’export ZIP. | notebooks/CostPredict_AI_Colab.ipynb et notebooks/CostPredict_AI_resultats.zip |

## Conditions des essais

Le registre PostgreSQL de démonstration contient un Champion pour la fabrication à six mois. Les autres paires restent candidates jusqu’à décision opérateur. Les alias du registre local SQLite sont indépendants de ceux du serveur Compose. Le test de bout en bout a créé des organisations DEMO pour les essais de navigation et de budget. Le compte temporairement autorisé à promouvoir le modèle a ensuite perdu le rôle opérateur.

Les tests sur le poste n’ont pas utilisé de GPU. Le noyau Google Colab hébergé n’a pas été ouvert. Le contrôle du notebook a réutilisé un interpréteur Python 3.11 et les dépendances installées. Le dépôt initial ne comportait aucun historique Git. Les premières expériences consignent cette absence.

## Vérifications restant à distinguer

- KNIME Analytics Platform était indisponible. Le guide permet de reconstruire et tester le workflow natif, puis de comparer ses exports à la référence Python.
- La CI GitHub est fournie. Une exécution sur les runners hébergés requiert un dépôt distant.
- La promotion de remplacement et la restauration de la version 1 ont été vérifiées sur une copie isolée du registre. Le journal Compose fourni couvre la première promotion.
- La mise à jour périodique consulte les ressources existantes. Une nouvelle publication réelle du HCP est nécessaire pour mesurer l’erreur prospective du Champion.





## Vérification du 25 novembre 2026

- Android 15 x86-64 a démarré sur l’émulateur dédié avec le rendu logiciel. Le nouvel APK debug a été installé et CostPredict AI a été ouvert.
- Le parcours sur l’émulateur a créé un compte dans une organisation DEMO, affiché l’historique manufacturier, enregistré un seuil d’alerte, calculé 1 100 MAD avec la quantité laissée vide, puis affiché le formulaire de connexion après déconnexion.
- Le client Flutter renouvelle une seule fois les jetons en cas de requêtes concurrentes, efface le cache de session lors d’une expiration confirmée, ouvre l’historique depuis la veille et propose l’inscription et la configuration d’alerte. Dart analyse sans erreur. Les quatre tests Flutter et le test connecté à FastAPI ont réussi.
- L’API retourne HTTP 401 sans jeton et ignore les comparaisons mensuelles entre deux observations séparées par un mois manquant. Les dix tests Python ont réussi. Un essai sur une copie du registre a vérifié HTTP 409 sans Challenger ainsi que la promotion et la restauration. Le serveur Compose a servi une prévision manufacturière à six mois avec le modèle version 1.
- Les trois tests web, le lint et le parcours Chrome ont réussi. Les services Compose et l’émulateur sont restés en fonctionnement à la fin du contrôle.

## Stress test et rapport de projet

- Le tableau de bord appelle POST /api/v1/budget/stress-test avec la session de l’organisation. Les trois scénarios et la réserve sont calculés depuis l’indice d’origine et la prévision Champion. Le stress test ne crée pas d’entrée dans l’historique des simulations simples.
- Le parcours Chrome valide le modèle réel, l’empreinte SHA-256 dans la fiche, le téléchargement CSV et l’affichage imprimable. Le contrôle direct de l’API a retrouvé les trois montants du rapport et la réserve de 5 924,73 MAD.
- Résultats des vérifications. Onze tests Python, trois tests web, deux parcours Chrome et le lint web ont réussi. Les cinq services Compose étaient prêts après la reconstruction.
- Le rapport PDF de sept pages a été contrôlé par extraction de texte et rendu de chaque page. Le générateur se lance avec python -m scripts.project_report dans un environnement disposant de ReportLab et openpyxl.
