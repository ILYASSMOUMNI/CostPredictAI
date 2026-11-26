# CostPredict AI

Plateforme achats pour suivre les indices de prix marocains du HCP, prévoir l’IPP sectoriel et simuler des budgets en MAD. Les classeurs fournis et les copies récupérées sur data.gov.ma ont les mêmes empreintes. L’historique IPP comporte quatre séries de 91 mois. Le détail des données et les limites d’utilisation figurent dans le rapport de faisabilité. [Données et dictionnaire](docs/donnees.md)

## Exécution dans Google Colab

Ouvrir [le notebook autonome](notebooks/CostPredict_AI_Colab.ipynb) dans Colab, garder un runtime CPU puis choisir Exécution → Tout exécuter. Le notebook vérifie les classeurs, entraîne les candidats, exécute H2O et archive le registre et les rapports. Il propose le téléversement des quatre fichiers lorsque le portail est indisponible.

## Démarrage local

Prérequis pour la pile conteneurisée : Docker Compose, un moteur Linux actif et de l’espace pour Java, H2O et XGBoost. Depuis ce dossier, générer les secrets locaux une seule fois puis démarrer les services.

```sh
python scripts/setup_env.py
docker compose up --build -d
docker compose ps
```

Si Python est indisponible, copier .env.example en .env et renseigner deux chaînes aléatoires distinctes d’au moins 32 caractères. Pour le mot de passe PostgreSQL, utiliser des caractères hexadécimaux compatibles avec l’URI de connexion. L’initialisation crée deux bases séparées pour l’application et MLflow. Le premier lancement vérifie les empreintes et importe les observations. La pile conserve les données, le registre et les artefacts dans des volumes Docker. La fenêtre d’import peut prendre plusieurs minutes.

- [Application web](http://localhost:3000) — créer un compte et une organisation.
- [API interactive et schémas](http://localhost:8000/docs) — authentification Bearer, filtres, corps de requêtes et codes de retour. [OpenAPI JSON](http://localhost:8000/openapi.json)
- [MLflow local](http://localhost:5000) — interface réservée au poste d’administration.
- [Disponibilité de l’API](http://localhost:8000/ready) — attend la présence de l’IPP.

Un nouveau compte possède les droits de gestion de sa propre organisation. Depuis un terminal d’administration, attribuer séparément les opérations MLOps à une adresse existante.

```sh
docker compose exec api python -m scripts.manage_operator utilisateur@entreprise.ma
```

Ouvrir le Centre MLOps, lancer un entraînement, puis consulter le travail jusqu’à son succès. Choisir une série et un horizon, consulter les métriques et promouvoir explicitement sa version Challenger. La prévision charge le Champion par numéro de version. Un registre neuf doit être entraîné et validé. Les rapports historiques présents dans le dépôt proviennent du benchmark local. [Cycle MLflow](docs/exploitation.md)

## Exécution hors Docker

Installer Python 3.11 et Java 17. Créer un environnement virtuel et installer les dépendances. Depuis la racine :

```sh
python -m venv .venv
# PowerShell : .venv/Scripts/Activate.ps1
# Linux ou macOS : source .venv/bin/activate
pip install -r requirements.lock
python scripts/fetch.py
python -m ml.ingestion.profile 4167 i_i4167_data.xlsx
python -m ml.ingestion.profile 4166 i_i4166_data.xlsx
```

Configurer JWT_SECRET avec une valeur aléatoire. Définir MLFLOW_TRACKING_URI sur sqlite:///costpredict-tracking.db pour les essais locaux et DATABASE_URL sur une URI PostgreSQL pour une instance partagée. En développement, DATABASE_URL utilise par défaut une base SQLite locale. Les commandes Python hors Compose lisent les variables du processus. Appliquer la migration puis lancer l’API et le worker dans deux terminaux avec le même environnement.

```sh
alembic upgrade head
uvicorn backend.app.main:app --port 8000
python -m backend.app.worker
```

Dans apps/web, exécuter npm ci puis npm run dev. Dans apps/mobile, exécuter flutter pub get puis flutter run sur un émulateur Android. L’émulateur utilise 10.0.2.2:8000. Pour un appareil réel, fournir une URL HTTPS accessible avec --dart-define=API_URL=https://votre-domaine/api/v1.

## Parcours académique

- [Architecture, ER et séquence](docs/architecture.md)
- [Provenance, dictionnaire et import manuel](docs/donnees.md)
- [Reconstruction KNIME et lancement batch](workflows/knime/README.md)
- [Benchmark Orange et export MLflow](workflows/orange/README.md)
- [Modèles, H2O, promotion et surveillance](docs/exploitation.md)
- [Guide utilisateur et scénario de soutenance](docs/demonstration.md)
- [Rapport de projet PDF](output/pdf/CostPredict_AI_Rapport_de_projet.pdf)
- [État, preuves et vérifications](IMPLEMENTATION_STATUS.md)

## Versionnement des tables

Le manifeste officiel et les répertoires Parquet identifiés par le SHA-256 fournissent le versionnement par défaut. Pour suivre les sorties avec DVC 3 dans un nouveau dossier de travail sans Git, exécuter les commandes suivantes depuis la racine.

```sh
dvc init --no-scm
dvc repro
```

Avec un dépôt Git existant, utiliser dvc init. Les commandes de construction des partitions et du benchmark restent celles du guide d’exploitation.
