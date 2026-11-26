# Parcours utilisateur et soutenance

1. Présenter l’objectif achats et distinguer indice sectoriel, coût budgétaire simulé et prix fournisseur. Ouvrir la fiche HCP et comparer l’empreinte du classeur à celle du manifeste.
2. Créer une organisation, afficher la synthèse et sélectionner les industries manufacturières. Alterner les fenêtres historiques et comparer l’eau à la fabrication. Expliquer la portée des séries constantes.
3. Dans Simulation budgétaire, utiliser un scénario saisi par le présentateur. Avec 100 000 MAD par mois, une exposition de 50 %, une hausse des prix exposés de 10 %, des quantités stables et trois mois, le budget total est 315 000 MAD. C’est une hypothèse de démonstration. Le calcul applique les variations de prix et de volume à la partie exposée.
4. Ajouter un secteur à la veille. Dans Notifications, définir un seuil mensuel puis consulter les alertes. Une règle dont le seuil est franchi à la dernière observation génère une alerte. Une absence d’alerte est un résultat possible.
5. Montrer le flux KNIME et les deux fichiers Orange. Expliquer l’origine, la cible et l’écart entre apprentissage et validation. Dans MLflow, comparer les rapports du modèle naïf, du boosting et le classement H2O.
6. Dans Centre MLOps, démarrer un travail, consulter son état et inspecter le Challenger. Promouvoir la version souhaitée puis demander une prévision. Lire à voix haute le mois cible, l’intervalle et la version servie. Montrer la restauration après une seconde promotion.
7. Sur Android, se connecter avec le même compte, sélectionner un secteur, consulter le graphique, générer une prévision et revoir un historique déjà chargé hors ligne. L’horodatage indique l’instant de synchronisation UTC. Les notifications locales sont présentées après synchronisation des alertes et autorisation Android.
8. Conclure avec les limites : nombre d’observations, séries constantes, absence de prix clients et d’information sur les dates de première publication.

## Option Firebase Cloud Messaging

Le client livré utilise les notifications locales. Pour étendre le projet à FCM, créer un projet Firebase de l’organisation, enregistrer le paquet Android ma.costpredict.costpredict_ai, configurer FlutterFire avec les identifiants de ce projet puis ajouter firebase_core et firebase_messaging. Un service d’envoi doit associer les jetons FCM à un utilisateur authentifié, retirer cette association à la déconnexion et vérifier le périmètre de l’organisation avant tout envoi. Aucun compte Firebase ni identifiant cloud n’est requis pour la démonstration locale.

## Stress test budgétaire en soutenance

Dans le menu Décisions achats, ouvrir **Stress test budgétaire**. Conserver la fabrication et l’horizon de six mois. Saisir 100 000 MAD par mois, 60 % d’exposition et 0 % de variation des volumes. Avec le Champion de démonstration v1, le scénario central donne 598 576,81 MAD et la borne haute 604 501,54 MAD. La différence de 5 924,73 MAD exprime la réserve nécessaire pour passer du scénario central au scénario haut avec ces hypothèses.

Afficher la version du modèle et le SHA-256 du jeu d’inférence. Télécharger le CSV pour retracer les calculs ou choisir **Imprimer** pour enregistrer la fiche en PDF. Le calcul applique la variation de l’indice au mois cible à la part exposée sur toute la période. Chaque nouvelle saisie demande un nouveau calcul. Un secteur et un horizon dont le Champion est absent affichent un message explicite.

Le [rapport de projet](../output/pdf/CostPredict_AI_Rapport_de_projet.pdf) contient les métriques de validation, la méthode d’évaluation temporelle et ce cas d’usage.
