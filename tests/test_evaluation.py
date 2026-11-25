import numpy as np
import pandas as pd

from src.evaluation import equite_par_groupe, matrice_confusion, metriques_avec_intervalle


def donnees(n=400, graine=0):
    rng = np.random.default_rng(graine)
    y = rng.integers(0, 2, n)
    proba = np.clip(0.3 * y + rng.uniform(0, 0.7, n), 0, 1)
    return y, proba


def test_matrice_confusion_compte_toutes_les_issues():
    y = np.array([1, 1, 0, 0, 0])
    proba = np.array([0.9, 0.1, 0.8, 0.2, 0.3])
    mc = matrice_confusion(y, proba, 0.5)
    assert mc.loc["réellement à risque", "alerte"] == 1 and mc.loc["réellement à risque", "pas d'alerte"] == 1
    assert mc.loc["réellement sain", "alerte"] == 1 and mc.loc["réellement sain", "pas d'alerte"] == 2


def test_intervalle_contient_la_valeur_mesuree():
    y, proba = donnees()
    res = metriques_avec_intervalle(y, proba, n_tirages=200)
    assert ((res["IC 95 % bas"] <= res["test"]) & (res["test"] <= res["IC 95 % haut"])).all()


def test_equite_par_groupe():
    y = np.array([1, 0, 0, 1, 0, 0])
    proba = np.array([0.9, 0.6, 0.1, 0.1, 0.1, 0.1])
    res = equite_par_groupe(y, proba, ["A", "A", "A", "B", "B", "B"], seuils=(0.5,))
    assert res.loc["A", "détection 0.50 (%)"] == 100 and res.loc["A", "fausses alertes 0.50 (%)"] == 50
    assert res.loc["B", "détection 0.50 (%)"] == 0 and res.loc["B", "fausses alertes 0.50 (%)"] == 0
    assert isinstance(res, pd.DataFrame)


def test_anticipation_ruptures():
    from src.evaluation import anticipation_ruptures
    niveaux = ["Élevé", "Modéré", "Faible", "Faible"]
    res = anticipation_ruptures(niveaux, rupture=[1, 1, 0, 0], gravite=[3, 1, 0, 0])
    assert res.loc["Élevé", "ruptures anticipées (%)"] == 50 and res.loc["Élevé", "gravité couverte (%)"] == 75
    assert res.loc["Élevé + Modéré", "ruptures anticipées (%)"] == 100 and res.loc["Élevé + Modéré", "gain sur le hasard (x)"] == 2
