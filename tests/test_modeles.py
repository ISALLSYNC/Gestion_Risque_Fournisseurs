import numpy as np
import pandas as pd

from src.gold import VARIABLES_CATEGORIELLES, VARIABLES_NUMERIQUES
from src.modeles import candidats, validation_croisee


def jeu_synthetique(n=200, graine=0):
    """Petit jeu au format Gold, avec valeurs manquantes, pour tester les pipelines."""
    rng = np.random.default_rng(graine)
    X = pd.DataFrame(rng.normal(size=(n, len(VARIABLES_NUMERIQUES))), columns=VARIABLES_NUMERIQUES)
    X.iloc[::7, 0] = np.nan
    for col in VARIABLES_CATEGORIELLES:
        X[col] = rng.choice(["A", "B", "C"], size=n)
    X.loc[::11, VARIABLES_CATEGORIELLES[0]] = None
    y = pd.Series((X[VARIABLES_NUMERIQUES[0]].fillna(0) + rng.normal(size=n) > 0.5).astype(int))
    return X, y


def test_baseline_et_deux_familles():
    noms = list(candidats())
    assert noms[0].startswith("Baseline") and len(noms) >= 3


def test_pipelines_gerent_les_manquants_et_predisent_des_probabilites():
    X, y = jeu_synthetique()
    for modele in candidats().values():
        proba = modele.fit(X, y).predict_proba(X)[:, 1]
        assert proba.shape == (len(X),) and ((proba >= 0) & (proba <= 1)).all()


def test_validation_croisee_baseline_au_niveau_du_hasard():
    X, y = jeu_synthetique()
    res = validation_croisee(candidats(), X, y, n_plis=3)
    assert abs(res.iloc[0]["ROC-AUC moyenne"] - 0.5) < 1e-9
    assert res.iloc[1]["ROC-AUC moyenne"] > 0.6  # la régression logistique apprend le signal


def test_seuils_issus_de_la_regle_de_cout():
    from src import config
    assert config.SEUIL_MODERE == 0.25 and config.SEUIL_ELEVE == 0.5


def test_niveau_de_risque_et_cout():
    from src.entrainement import cout_par_seuil, niveau_de_risque
    niveaux = niveau_de_risque(np.array([0.10, 0.25, 0.49, 0.50, 0.90]))
    assert niveaux.astype(str).tolist() == ["Faible", "Modéré", "Modéré", "Élevé", "Élevé"]
    y = pd.Series([0, 1, 1, 0])
    proba = np.array([0.1, 0.9, 0.2, 0.6])
    # seuil 0,50 : 1 rupture manquée (proba 0,2) x k=3 + 1 alerte injustifiée (proba 0,6) = 4 pour 4 fournisseurs
    assert cout_par_seuil(proba, y, k=3, seuils=np.array([0.5])).iloc[0] == 1000.0
