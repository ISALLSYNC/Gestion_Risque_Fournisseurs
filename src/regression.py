"""Cible secondaire : délai de livraison moyen attendu (section 12.6 du notebook).

Régression sur les mêmes variables que le modèle principal. Le délai n'est jamais utilisé pour
prédire le risque (c'est un résultat, inconnu au moment de la revue), et `risque_defaut` n'est
pas utilisé pour prédire le délai, pour la même raison.
"""
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import GridSearchCV, KFold, cross_validate
from sklearn.pipeline import Pipeline

from src import config
from src.modeles import preparation

METRIQUES_REGRESSION = {"MAE": "neg_mean_absolute_error", "RMSE": "neg_root_mean_squared_error", "R2": "r2"}
ALPHAS = [0.1, 1.0, 10.0, 100.0]  # force de la régularisation de Ridge (grand = plus régularisé)


def plis_regression(n_plis: int = 5) -> KFold:
    """Découpage de validation croisée pour la régression (5 plis mélangés, graine fixe)."""
    return KFold(n_splits=n_plis, shuffle=True, random_state=config.RANDOM_STATE)


def candidats_regression() -> dict[str, Pipeline]:
    """Baseline + deux familles : linéaire (Ridge) et ensembles d'arbres (gradient boosting)."""
    return {
        "Baseline (toujours la moyenne)": Pipeline([("prep", preparation()), ("modele", DummyRegressor())]),
        "Ridge (linéaire régularisée)": Pipeline([("prep", preparation()), ("modele", Ridge())]),
        "Gradient boosting": Pipeline([("prep", preparation(normaliser=False)),
                                       ("modele", HistGradientBoostingRegressor(random_state=config.RANDOM_STATE))]),
    }


def comparer_regression(X: pd.DataFrame, y: pd.Series) -> pd.DataFrame:
    """Validation croisée à 5 plis sur le train : MAE, RMSE (en jours) et R², moyenne et écart-type."""
    lignes = []
    for nom, modele in candidats_regression().items():
        res = cross_validate(modele, X, y, cv=plis_regression(), scoring=METRIQUES_REGRESSION, n_jobs=-1)
        lignes.append({"modèle": nom, "MAE (jours)": -res["test_MAE"].mean(), "MAE écart-type": res["test_MAE"].std(),
                       "RMSE (jours)": -res["test_RMSE"].mean(), "R²": res["test_R2"].mean(),
                       "R² écart-type": res["test_R2"].std(), "temps d'entraînement (s)": res["fit_time"].mean()})
    return pd.DataFrame(lignes).set_index("modèle").round(3)


def regler_ridge(X: pd.DataFrame, y: pd.Series) -> dict:
    """Réglage de alpha par validation croisée (MAE), puis règle de l'écart-type : le plus régularisé
    parmi les réglages à moins d'un écart-type du meilleur (même principe qu'en section 9)."""
    recherche = GridSearchCV(candidats_regression()["Ridge (linéaire régularisée)"], {"modele__alpha": ALPHAS},
                             scoring="neg_mean_absolute_error", cv=plis_regression(), n_jobs=-1).fit(X, y)
    res = pd.DataFrame(recherche.cv_results_)
    meilleur = res.loc[res["mean_test_score"].idxmax()]
    eligibles = res[res["mean_test_score"] >= meilleur["mean_test_score"] - meilleur["std_test_score"]]
    alpha = float(eligibles["param_modele__alpha"].astype(float).max())
    tableau = pd.DataFrame({"alpha": res["param_modele__alpha"].astype(float), "MAE (jours)": -res["mean_test_score"],
                            "écart-type": res["std_test_score"]}).set_index("alpha").round(3)
    return {"alpha": alpha, "tableau": tableau,
            "modele": clone(candidats_regression()["Ridge (linéaire régularisée)"]).set_params(modele__alpha=alpha)}


def evaluer_regression(y_vrai, y_predit) -> pd.Series:
    """MAE et RMSE en jours, R² (part de la variabilité du délai expliquée par le modèle)."""
    return pd.Series({"MAE (jours)": mean_absolute_error(y_vrai, y_predit),
                      "RMSE (jours)": root_mean_squared_error(y_vrai, y_predit),
                      "R²": r2_score(y_vrai, y_predit)}).round(3)


def part_a_moins_de(y_vrai, y_predit, jours: float) -> float:
    """Part des fournisseurs dont le délai est prédit à moins de `jours` près."""
    return float(np.mean(np.abs(np.asarray(y_vrai) - np.asarray(y_predit)) <= jours))


def predictions_hors_pli(modele, X: pd.DataFrame, y: pd.Series) -> np.ndarray:
    """Délai prédit pour chaque fournisseur du train par un modèle qui ne l'a pas vu."""
    from sklearn.model_selection import cross_val_predict
    return cross_val_predict(modele, X, y, cv=plis_regression())


def marge_securite(y_vrai, y_predit, niveau: float) -> float:
    """Marge (en jours) à ajouter au délai prédit pour qu'une part `niveau` des livraisons arrive à temps.

    Seul le retard compte : la marge est le quantile `niveau` de l'écart (délai réel - délai prédit).
    À calculer sur le train (prédictions hors pli), jamais sur le test.
    """
    return float(np.quantile(np.asarray(y_vrai) - np.asarray(y_predit), niveau))


def couverture(y_vrai, y_predit, marge: float) -> float:
    """Part des livraisons arrivées au plus tard à la date prévue (délai prédit + marge)."""
    return float(np.mean(np.asarray(y_vrai) <= np.asarray(y_predit) + marge))
