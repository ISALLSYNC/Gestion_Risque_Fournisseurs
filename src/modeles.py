"""Modèles de classification du risque fournisseur et leur comparaison.

Chaque modèle est un pipeline complet : préparation (imputation, normalisation,
encodage) puis estimateur. La préparation est donc apprise sur les données
d'entraînement de chaque découpage, jamais sur les données d'évaluation.
"""
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_validate
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src import config
from src.gold import VARIABLES_CATEGORIELLES, VARIABLES_NUMERIQUES

METRIQUES = {"PR-AUC": "average_precision", "ROC-AUC": "roc_auc"}


def preparation(normaliser: bool = True) -> ColumnTransformer:
    """Numériques : médiane + indicateur de manque (+ normalisation) ; catégorielles : mode + one-hot."""
    etapes_num = [("imputation", SimpleImputer(strategy="median", add_indicator=True))]
    if normaliser:
        etapes_num.append(("normalisation", StandardScaler()))
    categorielles = Pipeline([
        ("imputation", SimpleImputer(strategy="most_frequent")),
        ("encodage", OneHotEncoder(handle_unknown="ignore")),
    ])
    return ColumnTransformer([
        ("num", Pipeline(etapes_num), VARIABLES_NUMERIQUES),
        ("cat", categorielles, VARIABLES_CATEGORIELLES),
    ])


def candidats() -> dict[str, Pipeline]:
    """Baseline + deux familles de modèles (linéaire, ensembles d'arbres)."""
    rs = config.RANDOM_STATE
    return {
        "Baseline (toujours la classe majoritaire)": Pipeline([
            ("prep", preparation()), ("modele", DummyClassifier(strategy="prior"))]),
        "Régression logistique": Pipeline([
            ("prep", preparation()), ("modele", LogisticRegression(max_iter=2000))]),
        "Forêt aléatoire": Pipeline([
            ("prep", preparation(normaliser=False)),
            ("modele", RandomForestClassifier(n_estimators=300, min_samples_leaf=5, n_jobs=-1, random_state=rs))]),
        "Gradient boosting": Pipeline([
            ("prep", preparation(normaliser=False)),
            ("modele", HistGradientBoostingClassifier(random_state=rs))]),
    }


def validation_croisee(modeles: dict[str, Pipeline], X: pd.DataFrame, y: pd.Series, n_plis: int = 5) -> pd.DataFrame:
    """Validation croisée stratifiée : moyenne et écart-type de chaque métrique par modèle."""
    plis = StratifiedKFold(n_splits=n_plis, shuffle=True, random_state=config.RANDOM_STATE)
    lignes = []
    for nom, modele in modeles.items():
        res = cross_validate(modele, X, y, cv=plis, scoring=METRIQUES)
        ligne = {"modèle": nom}
        for m in METRIQUES:
            ligne[f"{m} moyenne"] = res[f"test_{m}"].mean()
            ligne[f"{m} écart-type"] = res[f"test_{m}"].std()
        ligne["temps d'entraînement (s)"] = res["fit_time"].mean()
        lignes.append(ligne)
    return pd.DataFrame(lignes).set_index("modèle").round(3)
