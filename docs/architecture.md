# Architecture

## Services

```mermaid
flowchart LR
 W[Next.js] -->|cookies HTTP-only| G[Passerelle Next]
 G --> API[FastAPI]
 F[Flutter] -->|JWT| API
 API --> P[(PostgreSQL)]
 API --> R[MLflow Registry]
 J[Worker] --> P
 J --> R
 R --> A[(Volume artefacts)]
```

## Données

```mermaid
flowchart LR
 CKAN --> XLSX --> SHA256 --> Validation --> Parquet
 Validation --> Profils
 Parquet --> IPP
 Parquet --> IPC
 IPP --> Features
```

## Apprentissage

```mermaid
flowchart LR
 Features --> Origines
 Origines --> Train --> Validation
 Validation --> Choix --> Test
 Choix --> Refit --> Registry
 Train --> Orange
 Train --> H2O
 KNIME --> Features
```

## Cycle du modèle

```mermaid
stateDiagram-v2
 [*] --> Entrainement
 Entrainement --> Challenger: validation temporelle
 Challenger --> Champion: décision opérateur
 Champion --> Archive: remplacement
 Archive --> Champion: restauration autorisée
```

## Relations principales

```mermaid
erDiagram
 ORGANIZATION ||--o{ USER : emploie
 ROLE ||--o{ USER : autorise
 ORGANIZATION ||--o{ FORECAST : conserve
 ORGANIZATION ||--o{ BUDGET_SIMULATION : simule
 ORGANIZATION ||--o{ WATCHLIST : suit
 ORGANIZATION ||--o{ ALERT_RULE : definit
 ORGANIZATION ||--o{ ALERT : recoit
 FORECAST ||--o{ FORECAST_INTERVAL : borne
 DATASET ||--o{ DATASET_VERSION : versionne
 DATASET_VERSION ||--o{ ECONOMIC_INDEX : contient
 SECTOR ||--o{ ECONOMIC_INDEX : mesure
 ORGANIZATION ||--o{ TRAINING_JOB : demande
 ORGANIZATION ||--o{ MODEL_DEPLOYMENT_HISTORY : journalise
 ORGANIZATION ||--o{ AUDIT_LOG : trace
```

## Cas d’utilisation

```mermaid
flowchart LR
 Acheteur --> Historique
 Acheteur --> Simulation
 Acheteur --> Alertes
 Acheteur --> Prevision
 Operateur --> Import
 Operateur --> Entrainement
 Operateur --> Promotion
 Operateur --> Restauration
```

## Prévision

```mermaid
sequenceDiagram
 Client->>API: POST forecasts avec JWT
 API->>PostgreSQL: secteur et version active
 API->>MLflow: résoudre Champion et version
 MLflow-->>API: artefact versionné et schéma des entrées
 API->>API: calcul des variables et prédiction
 API->>PostgreSQL: prévision et intervalle pour organisation
 API-->>Client: indice, mois cible, bornes et version
```

