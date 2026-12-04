# Gestion du risque fournisseur : aide à la décision par apprentissage automatique

Projet de certification **« Concevoir et implémenter une solution d'intelligence artificielle »** (cas d'usage 09 : défaut / risque fournisseur).

L'outil estime, pour chaque fournisseur d'un panel, la probabilité d'un risque de défaut, et la traduit en une **fiche** pour l'acheteur : niveau de risque (Faible, Modéré, Élevé), priorité selon la criticité de la catégorie d'achat, principaux facteurs, données manquantes, versions et date limite de contestation. **La décision reste à l'acheteur.**

## Livrables

| Livrable | Emplacement |
|---|---|
| Notebook exécuté (texte, code, résultats, journal de bord) | [`notebooks/00_projet_IA_gestion_risque_fournisseur.ipynb`](notebooks/00_projet_IA_gestion_risque_fournisseur.ipynb) |
| Jeux de données utilisés | [`data/raw/`](data/raw) (sources fournies) ; [`data/gold/`](data/gold) (train et test utilisés par le modèle, avec leur manifeste) ; Bronze et Silver régénérés par le notebook |
| Modèle sérialisé | [`models/model.joblib`](models/model.joblib) (régression logistique, version 1.0, avec sa fiche d'identité) |
| Support de présentation | *(ajouté au rendu)* |

## Résultats clés (jeu de test, 1 000 fournisseurs jamais vus par le modèle)

- **7 ruptures sur 10** signalées à l'avance en ne surveillant qu'un tiers du panel, soit 2 fois mieux qu'au hasard ;
- **3 fournisseurs à risque sur 4** repérés ; **3 alertes sur 4** justifiées au niveau Élevé ;
- ROC-AUC 0,84 ; PR-AUC 0,70 (baseline 0,24) ;
- pas de pénalité selon la taille du fournisseur (fausses alertes équilibrées).

## Structure

```
├── data/
│   ├── raw/        sources fournies (CSV)
│   ├── bronze/     copies datées des sources + empreintes SHA-256 (régénérées)
│   ├── silver/     données nettoyées, Parquet (régénérées)
│   └── gold/       train / test utilisés par le modèle, Parquet + manifeste (versionnés)
├── docs/           dictionnaire des données, schémas
├── models/         modèle sérialisé
├── notebooks/      notebook livrable
├── scripts/        mise à jour des liens vers le code dans le notebook
├── src/            modules : bronze, silver, gold, modeles, entrainement, scoring, api,
│                   evaluation, regression, suivi, config
├── tests/          tests automatiques (pytest)
└── requirements.txt  versions figées
```

## Installation et exécution

Python 3.12.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

| Objectif | Commande |
|---|---|
| Exécuter tout le notebook | `jupyter nbconvert --to notebook --execute --inplace notebooks/00_projet_IA_gestion_risque_fournisseur.ipynb` |
| Lancer les tests | `pytest` |
| Démarrer l'API de scoring (contrat v1 : `GET /v1/sante`, `POST /v1/score`) | `uvicorn src.api:app` (documentation sur http://127.0.0.1:8000/docs) |
| Mettre à jour les liens vers le code | `python scripts/maj_liens_github.py` |
| Mettre à jour la table des matières | `python scripts/maj_table_des_matieres.py` |

Les paramètres métier (seuils, poids de criticité, délai de contestation…) sont regroupés dans [`src/config.py`](src/config.py) : ce sont des hypothèses à valider par la direction des achats, modifiables sans réentraîner le modèle.
