# Données et faisabilité au 24 novembre 2026

Les deux paquets CKAN du Haut-Commissariat au Plan ont été téléchargés. Les quatre empreintes SHA-256 concordent avec les fichiers fournis. Le manifeste enregistre pour chaque ressource son identifiant, son URL de téléchargement et son horodatage UTC. Les métadonnées de chaque classeur donnent la périodicité mensuelle, l’unité « Indice » et la Division des Indices Statistiques du HCP comme source. Les deux fiches indiquent la licence Open Data Commons Open Database License (ODbL). Les tables longues et leurs extractions sont attribuées au HCP et distribuées sous cette licence. [IPP](https://www.data.gov.ma/data/fr/dataset/data_i4167) · [IPC](https://www.data.gov.ma/data/dataset/data_i4166) · [Manifeste](../data/reference/resources.json)

| Mesure | IPP | IPC |
|---|---:|---:|
| Base 100 | 2018 | 2017 |
| Début et fin observés | janvier 2019 – juillet 2026 | janvier 2017 – août 2026 |
| Séries × mois | 4 × 91 | 2 744 × 116 |
| Observations utilisables | 364 | 318 304 |
| Cellules manquantes | 0 | 0 |
| Doublons de clé | 0 | 0 |

La feuille Data contient le titre en première ligne et les dimensions suivies des mois en deuxième ligne. Les mois sont en ordre décroissant avec des libellés tels que « Juill-2026 » et « Févr-2026 ». Le classeur Metadata décrit l’indicateur dans cinq lignes. La table IPP normalisée contient sector (Secteurs), month (premier jour du mois) et value (points d’indice). La table IPC contient city (Villes), product (Divisions et groupes de produits), month et value. Les 19 territoires incluent National. Le code entre parenthèses fait partie du produit. Les 148 catégories ne sont pas toutes présentes pour chaque ville.

| Secteur IPP | Minimum | Maximum | Valeurs distinctes |
|---|---:|---:|---:|
| Industries extractives | 100 | 100,5 | 4 |
| Industries manufacturières hors cokéfaction et raffinage | 99 | 120 | 29 |
| Production et distribution d’eau | 100 | 100 | 1 |
| Production et distribution d’électricité | 100 | 100 | 1 |

Les 91 observations par secteur permettent un exercice de prévision directe à 1, 3 et 6 mois avec 12 origines de validation et 12 de test. Les deux séries constantes et les rares changements de l’extraction limitent fortement toute conclusion sur la capacité à anticiper un choc. L’IPC a une base et une couverture différentes. L’extrait fournit des périodes d’observation, sans calendrier de première publication ni historique des révisions. Les modèles exécutés utilisent uniquement l’historique IPP. Les résultats rétrospectifs supposent l’indice d’origine déjà publié.

## Import manuel

Télécharger les deux ressources de chaque fiche officielle depuis la section Données et ressources. Conserver le classeur XLSX intact. Pour une exportation CSV, conserver le titre, les libellés de mois et les dimensions de la feuille Data, encoder en UTF-8 et employer un séparateur virgule ou point-virgule. Dans Jeux de données, sélectionner 4167 ou 4166 et importer avec un compte opérateur. L’API compare le classeur au manifeste ou vérifie l’équivalence des cellules du CSV avec la ressource originale. Un nouveau millésime doit être enregistré depuis CKAN. La commande de profilage locale permet d’inspecter un nouveau fichier avant cette validation.
