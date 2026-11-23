# Gestion_Risque_Fournisseur-ml

Projet de machine learning (classification du risque de défaut fournisseur) avec scikit-learn.

## Structure

```
Gestion_Risque_Fournisseur-ml/
├── data/
│   ├── raw/          # données brutes
│   │   ├── risque_fournisseur_complet.csv
│   │   ├── risque_fournisseur_echantillon.csv
│   │   └── referentiel_categorie_achat.csv
│   ├── bronze/       # copies versionnées et tracées des sources (manifest.json)
│   ├── silver/       # données nettoyées (Parquet), rattachées à leur version de Bronze
│   ├── gold/         # jeu prêt pour le modèle : train / test (Parquet) + manifeste
│   └── processed/    # données préparées
├── docs/             # documentation du projet
├── notebooks/        # exploration et expérimentation (cellules Markdown commentées)
├── src/              # code réutilisable
│   ├── config.py
│   ├── preprocessing.py
│   ├── train.py
│   └── evaluate.py
├── models/           # modèles sauvegardés (.joblib)
├── tests/            # tests pytest
└── requirements.txt
```

## Installation

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Utilisation

Le jeu de données est lu depuis `data/raw/risque_fournisseur_complet.csv`, colonne cible `risque_defaut`
(chemins et cible modifiables dans `src/config.py`). Si ce fichier est absent, le jeu d'exemple *breast cancer*
de scikit-learn est utilisé à la place.

```powershell
python -m src.train      # entraîne et sauvegarde le meilleur modèle
python -m src.evaluate   # évalue sur le jeu de test
pytest                   # lance les tests
```

## Notebooks

1. `01_exploration.ipynb` — analyse exploratoire
2. `02_preprocessing.ipynb` — essais de préparation
3. `03_modelisation.ipynb` — comparaison de modèles
4. `04_evaluation.ipynb` — évaluation et interprétation

`00_projet_IA_gestion_risque_fournisseur.ipynb` — livrable : synthèse du projet, complétée au fur et à mesure.
