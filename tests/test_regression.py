import numpy as np
import pandas as pd

from src.gold import CIBLE, CIBLE_REGRESSION, VARIABLES_CATEGORIELLES, VARIABLES_MODELE, VARIABLES_NUMERIQUES
from src.regression import candidats_regression, evaluer_regression, part_a_moins_de, regler_ridge


def jeu_regression(n=300, graine=0):
    rng = np.random.default_rng(graine)
    X = pd.DataFrame(rng.normal(size=(n, len(VARIABLES_NUMERIQUES))), columns=VARIABLES_NUMERIQUES)
    X.iloc[::9, 1] = np.nan
    for col in VARIABLES_CATEGORIELLES:
        X[col] = rng.choice(["A", "B"], size=n)
    y = pd.Series(30 + 10 * X[VARIABLES_NUMERIQUES[0]] + rng.normal(scale=3, size=n))
    return X[VARIABLES_MODELE], y


def test_aucune_cible_parmi_les_variables():
    assert CIBLE not in VARIABLES_MODELE and CIBLE_REGRESSION not in VARIABLES_MODELE


def test_ridge_bat_la_baseline():
    X, y = jeu_regression()
    modeles = candidats_regression()
    base = evaluer_regression(y, modeles["Baseline (toujours la moyenne)"].fit(X, y).predict(X))
    ridge = evaluer_regression(y, regler_ridge(X, y)["modele"].fit(X, y).predict(X))
    assert ridge["MAE (jours)"] < base["MAE (jours)"] and ridge["R²"] > 0.8


def test_part_a_moins_de():
    assert part_a_moins_de([10, 20, 30], [12, 20, 40], 5) == 2 / 3


def test_marge_et_couverture():
    from src.regression import couverture, marge_securite
    rng = np.random.default_rng(0)
    y_predit = np.full(1000, 30.0)
    y_vrai = y_predit + rng.normal(scale=10, size=1000)
    marge = marge_securite(y_vrai, y_predit, 0.9)
    assert 10 < marge < 16  # quantile 90 % d'une loi normale d'écart-type 10 : environ 12,8
    assert abs(couverture(y_vrai, y_predit, marge) - 0.9) < 0.01
