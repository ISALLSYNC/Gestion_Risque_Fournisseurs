# Fiche du modèle : risque de défaut fournisseur

*Fiche d'identité du modèle (« model card ») : ce qu'il fait, comment il a été construit et évalué, ses limites et ses conditions d'usage. Détail et preuves : notebook `notebooks/00_projet_IA_gestion_risque_fournisseur.ipynb`.*

## Identité

| | |
|---|---|
| Nom | Scoring du risque de défaut fournisseur |
| Version du modèle | 1.0 (paramètres métier P1) |
| Algorithme | régression logistique, régularisation L2, C = 0,01, dans un pipeline scikit-learn (imputation par la médiane avec indicateur de manque, normalisation, encodage) |
| Fichier | `models/model.joblib` (pipeline, référentiel des catégories, fiche d'identité technique) |
| Auteur | Ismael SALL, certification « Concevoir et implémenter une solution d'intelligence artificielle » (2026) |

## Usage prévu

- **Aide à la décision** pour la direction des achats : estimer, pour chaque fournisseur du panel, la probabilité d'un risque de défaut (rupture, défaillance) et **hiérarchiser** le panel par niveau de risque et par priorité.
- Utilisateurs : les acheteurs (fiche de leur portefeuille), la direction des achats (pilotage).
- Modes : scoring mensuel de tout le panel (`risque-batch`), scoring à la demande d'un fournisseur (API `POST /v1/score`).

## Usages exclus

- **Décider seul** d'un déréférencement, d'une pénalité ou de toute action : la décision revient à l'acheteur, après examen du contexte et échange avec le fournisseur.
- Évaluer des personnes : le modèle porte sur des entreprises ; les données personnelles (code acheteur, commentaire libre) sont exclues.
- Prédire un délai de livraison au jour près (le modèle de délai, distinct, est indicatif : ± 12 jours en moyenne).

## Données

| | |
|---|---|
| Source | fichiers fournis pour la certification : 5 035 lignes (5 000 fournisseurs après suppression de 35 doublons), 27 colonnes ; référentiel de 9 catégories d'achat |
| Période | une seule photographie du panel |
| Cible | `risque_defaut` (0 / 1), 24 % de fournisseurs à risque |
| Séparation | 80 % entraînement (4 000), 20 % test (1 000), stratifiée, graine 42 |
| Variables du modèle | 20 : 16 numériques (dont 3 créées : ratio volume / CA, fragilité × dépendance, écart au taux de défaut de référence ; 2 indicateurs de valeur plafonnée) et 4 catégorielles (certification ISO, taille, catégorie, localisation) |
| Variables exclues | résultats connus après coup (fuite), leurres (couleur du logo, jour de référencement), identifiant, données personnelles, mesures redondantes ou déclaratives |

## Performance (jeu de test, 1 000 fournisseurs jamais vus, utilisé une seule fois)

| Mesure | Valeur | Intervalle de confiance à 95 % |
|---|---|---|
| ROC-AUC | 0,843 | 0,815 à 0,872 |
| PR-AUC | 0,695 (baseline : 0,24) | 0,643 à 0,756 |
| Score de Brier | 0,122 | 0,109 à 0,135 |

| Seuil | Niveau | Rappel | Précision |
|---|---|---|---|
| 0,25 | Modéré et Élevé (surveillance) | 73 % | 51 % |
| 0,50 | Élevé (actions lourdes) | 46 % | 75 % |

**Impact métier** : 71 % des ruptures réellement survenues avaient été signalées à l'avance, en signalant 34 % du panel (deux fois mieux qu'une surveillance au hasard à effort égal) ; coût total des erreurs environ divisé par deux. Les seuils découlent de la règle de coût seuil = 1 / (1 + k) (k = 3 pour la surveillance, k = 1 pour les actions lourdes), hypothèses à valider par le client.

## Équité

- **Fausses alertes** : identiques quelle que soit la taille du fournisseur (environ 21 % au seuil 0,25 et 5 % au seuil 0,50).
- **Détection** : plus faible pour les grandes entreprises (environ 2 sur 3, contre plus de 4 sur 5 pour les TPE) ; compensée par l'examen systématique des grandes entreprises de catégorie critique ; **pas de seuil propre à une taille** (égalité de traitement).
- La taille et la localisation n'ont pas de poids propre dans le modèle.

## Explicabilité

Chaque score se décompose exactement en contributions des variables (régression logistique) ; la fiche affiche les trois facteurs qui augmentent le plus le score. Six variables portent l'essentiel de la performance : retards de livraison, capacité de production, note d'audit, fragilité financière × dépendance, défauts qualité, litiges. Une contribution indique une **association**, pas une cause.

## Limites

1. Pas de pays exact : risque géographique non pris en compte.
2. Valeurs plafonnées, aux bornes ou très étalées.
3. Détection plus faible des grandes entreprises.
4. Validation non temporelle (une seule période observée).
5. Données manquantes fréquentes (39 % des fournisseurs ont au moins une donnée manquante).
6. Les explications sont des associations, pas des causes.
7. Hypothèses métier (coûts, seuils, poids, délais, fréquences) à valider par le client.
8. Dépendance à une source externe (données de solvabilité).
9. Mise en exploitation à l'état d'esquisse (API non sécurisée, maquette d'interface).
10. Délai de livraison : précision limitée.
11. Biais d'automatisation (suivre le score sans réfléchir).
12. Biais possible des données historiques (origine de la cible).

## Garde-fous et suivi

- Décision humaine, aucune action automatique ; deux niveaux d'alerte gradués ; données manquantes signalées ; droit de réponse du fournisseur (contestation pendant 30 jours) ; contrat d'interface qui refuse les entrées invalides, les champs de fuite et les données personnelles.
- Suivi mensuel de la dérive des données et des scores, **par segment** (catégorie, taille, localisation) ; mesure de la performance réelle un an après ; réentraînement sur déclencheur (ROC-AUC < 0,815, rappel < 63 %, Brier > 0,135, plus de 40 % de ruptures non signalées, écart d'équité).
- Cycle de vie : candidat → staging (en ombre) → production → archivage ; validation de la mise en service par la direction des achats ; retour arrière par redéploiement de l'image précédente.

## Reproductibilité

Python 3.12 (`.python-version`) ; dépendances figées (`requirements.txt`, `pyproject.toml`) ; graine unique 42 (`src/config.py`) ; données sources versionnées avec empreintes SHA-256 ; jeux d'entraînement et de test livrés (`data/gold/`) ; 53 tests automatiques (`pytest`, dont un test de structure), lancés à chaque modification par l'intégration continue ; conteneur Docker du service (`Dockerfile`), qui redonne exactement les scores du notebook, construit et publié automatiquement après les tests (livraison continue : `ghcr.io/isallsync/risque-fournisseur`, étiqueté version et commit).
