# Comparaison chronologique dans Orange

Le [workflow natif](comparaison.ows) a été rechargé et exécuté avec Orange 3.39.0, PyQt5 5.15.11 et NumPy 2.2.6. Ouvrir comparaison.ows en conservant le dossier inputs adjacent. Les trois modèles ont produit des prévisions pour les 12 observations de validation. Le fichier predictions.csv contient les sorties réelles. Les MAE de la régression linéaire, de la forêt et de l’arbre valent respectivement 0,4583, 0,1587 et 0,2765 point. Pour régénérer le workflow, exécuter python -m workflows.orange.native dans un environnement Orange isolé.

1. Générer les échanges depuis la racine avec `python -m workflows.orange.exchange data/processed/partitions/488966dec428/1 .runtime/orange`. Le dossier choisi représente les industries manufacturières à un mois. Chaque fichier .tab encode le type des prédicteurs, le rôle de target et les métadonnées origin et target_month.
2. Créer deux widgets File et ouvrir respectivement train.tab et validation.tab. Relier le premier à Data Table puis à Select Columns. Conserver target comme cible continue, les deux dates comme métadonnées et toutes les colonnes numériques restantes comme attributs. Appliquer le même réglage sur un second Select Columns pour la validation.
3. Depuis la sortie d’apprentissage, alimenter Distributions, Box Plot, Scatter Plot et Correlations. Explorer current par rapport à target et examiner la corrélation entre les moyennes mobiles. Les variables saisonnières utilisent le mois cible connu.
4. Créer Linear Regression, Random Forest (30 arbres, profondeur 4, graine reproductible) et Tree (profondeur 4). Brancher leurs sorties Learner sur Test & Score, le train sur Data et la validation sur Test Data. Sélectionner **Test on test data**. Lire MAE et RMSE. Le benchmark Orange ajuste chaque modèle une fois par partition. Le benchmark Python réajuste à chaque origine.
5. Connecter aussi le train à chaque apprenant, ses sorties Model à Predictions et la validation au port Data de Predictions. Activer la conservation des données d’origine. Relier la sortie Predictions à Save Data et exporter en CSV avec les dates, target et les trois colonnes de prévision. Enregistrer le canevas dans ce dossier.
6. Depuis la racine, enregistrer les résultats dans MLflow, en adaptant les noms aux colonnes exportées.

```sh
python -m workflows.orange.register data/processed/partitions/488966dec428/1 predictions.csv --model-column "Linear Regression" --model-column "Random Forest" --model-column "Tree" --workflow workflows/orange/comparaison.ows
```

L’importeur vérifie chaque mois et chaque cible, calcule les erreurs puis archive le CSV, les empreintes des partitions et le workflow. Les résultats exécutés sont enregistrés dans l’expérience CostPredict-Orange du registre local.
