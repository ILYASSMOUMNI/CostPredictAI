# Préparation mensuelle avec KNIME

L’exercice reconstruit les attributs et les deux partitions d’un secteur à partir des 364 observations d’IPP. Le mois d’origine désigne le dernier indice publié. Les retards se mesurent depuis ce mois et les variables de calendrier décrivent le mois prévu. La version du classeur définit la base de l’indice.

## Entrées et équivalent Python

Depuis la racine du projet, activer l’environnement Python du backend et lancer la commande suivante.

```shell
python -m workflows.knime.prepare prepare i_i4167_data.xlsx .runtime/knime
```

Le normaliseur lit l’onglet Data, extrait le titre en ligne 1, les libellés en ligne 2 et les quatre secteurs à partir de la ligne 3. Il transforme les colonnes de mois français en lignes et produit `ipp-long.csv`. Les sous-dossiers identifient chaque secteur par les 12 premiers caractères du SHA-256 de son libellé UTF-8 normalisé, puis par son horizon. Le fichier `source.json` associe ces identifiants au libellé original et à l’empreinte du classeur. Les fichiers `train.csv` et `validation.csv` de ces sous-dossiers sont les résultats de référence. Les nœuds KNIME ci-dessous recalculent les attributs à partir du fichier long. Seul `keys.csv` leur transmet l’appartenance des dates aux partitions.

## Reconstruction dans Analytics Platform

Créer un workflow **IPP mensuel**, choisir un secteur dans `source.json` et l’horizon h parmi 1, 3 et 6. Préparer deux dossiers distincts pour la référence Python et les sorties KNIME. Reproduire cette chaîne pour chaque couple à évaluer.

| Ordre | Nœud | Configuration |
|---|---|---|
| 1 | CSV Reader | Lire `ipp-long.csv`, UTF-8, virgule, en-tête, point décimal. Forcer `month` en String, `value` en Double et `sector` en String. |
| 2 | Column Filter puis Column Rename | Conserver les trois colonnes. Renommer `month` en `origin` et `value` en `current`. |
| 3 | Row Filter puis String to Date&Time | Filtrer `sector` par égalité exacte au secteur choisi. Convertir `origin` en Local Date avec le motif `yyyy-MM-dd`. |
| 4 | Missing Value | Pour `origin` et `current`, choisir Remove row. Enregistrer le nombre de lignes retirées. |
| 5 | GroupBy | Branche de contrôle. Regrouper par `origin`. Calculer Count, Minimum et Maximum de `current`. Toute ligne dont Minimum diffère de Maximum indique un conflit à résoudre dans la source. |
| 6 | Duplicate Row Filter puis Sorter | Sur la branche principale validée, garder la première ligne de chaque `origin`, puis trier `origin` par ordre croissant. |
| 7 | Lag Column puis Date&Time Difference | Décaler `origin` de 1 ligne sur une branche de contrôle. Calculer le nombre de mois entre ancien et nouveau mois. La première ligne n’a pas d’antécédent. Tous les autres écarts doivent être égaux à 1. En cas de trou, suspendre ce parcours par décalage de lignes. L’équivalent Python réindexe explicitement le calendrier mensuel. |
| 8 | Lag Column | Sur la table triée, décaler `current` de 1, 3, 6 et 12 lignes. Conserver les lignes initiales à valeurs manquantes et la même longueur de table. Renommer en `lag1`, `lag3`, `lag6`, `lag12`. Créer `seasonal` avec un retard de 12 − h. Réutiliser `lag6` pour h = 6. |
| 9 | Moving Aggregation | Fenêtre arrière incluant la ligne courante, colonne `current`. Moyenne pour des fenêtres de tailles 3, 6 et 12. Renommer en `mean3`, `mean6`, `mean12`. Pour `std3`, utiliser l’écart-type d’échantillon sur 3 valeurs (diviseur 2). Si la version propose seulement l’écart-type de population, multiplier celui-ci par sqrt(3/2). |
| 10 | Math Formula | Créer `mom` avec `$current$ / $lag1$ - 1` et `yoy` avec `$current$ / $lag12$ - 1`. Si le dénominateur vaut zéro, laisser la valeur manquante. |
| 11 | Date&Time Shift puis Extract Date&Time Fields | Ajouter h mois calendaires à `origin` dans une nouvelle colonne `target_month`. Extraire son année et son mois numériques en `year` et `month`. |
| 12 | Math Formula | Ajouter `quarter` avec ceil(month/3), `sin` avec sin(2 × π × month/12) et `cos` avec cos(2 × π × month/12). Utiliser 3.141592653589793 pour π. |
| 13 | Joiner | Brancher une copie de la sortie du Sorter sur le port droit, en renommant `origin` en `observed_month` et `current` en `target`. Jointure interne sur `target_month = observed_month`. Conserver `target` comme seule colonne droite. Elle devient la réponse supervisée. |
| 14 | CSV Reader, String to Date&Time, Joiner | Lire le `keys.csv` du couple secteur/horizon. Convertir ses deux dates au même type. Joindre en interne sur **origin et target_month**. La colonne droite `partition` donne les frontières exactes utilisées par Python. |
| 15 | Rule Engine puis Row Splitter | Créer `is_train` avec les règles `$partition$ = "train" => TRUE` puis `TRUE => FALSE`. Séparer sur ce booléen. La seconde sortie correspond à validation. |
| 16 | Column Filter, Sorter et CSV Writer sur chaque sortie | Conserver exactement les colonnes de la référence, trier par `origin`, exporter les dates ISO et les doubles avec précision complète. Écrire `train.csv` et `validation.csv` dans le dossier des sorties KNIME. |

Le décalage repose sur une seule série à la fois. Les observations IPC ont des dimensions et une base différentes. Elles suivent leur propre import et ne doivent pas entrer dans le champ `current` de ce parcours.

## Contrôle de parité et batch

```powershell
$reference = Get-ChildItem .runtime/knime -Directory | Select-Object -First 1
python -m workflows.knime.prepare verify (Join-Path $reference.FullName '1') .runtime/knime-native
```

Choisir le même sous-dossier de référence que dans le filtre du workflow. Le vérificateur compare chaque origine, cible et prédicteur avec la sortie Python. Enregistrer le workflow natif dans `workflows/knime/IPP-mensuel`. Pour une installation comprenant l’application batch, fermer le workflow dans le bureau puis exécuter sous PowerShell comme suit.

```powershell
$workflow = (Resolve-Path workflows/knime/IPP-mensuel).Path
& 'C:/Program Files/KNIME/knime.exe' -nosplash -consoleLog -reset -nosave -application org.knime.product.KNIME_BATCH_APPLICATION "-workflowDir=$workflow"
if ($LASTEXITCODE -ne 0) { throw "KNIME a renvoyé $LASTEXITCODE" }
```

Le lanceur et l’application batch doivent être disponibles dans la distribution locale. Le poste de développement ne disposait pas d’Analytics Platform au moment du contrôle. La validation locale porte sur l’équivalent Python. Le contrôle de parité doit être rejoué après une exécution native. [Guide de la plateforme](https://docs.knime.com/2024-12/analytics_platform_user_guide/index.pdf)
