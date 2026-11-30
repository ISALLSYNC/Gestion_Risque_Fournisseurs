"""Réglage des hyperparamètres et tests de robustesse (section 9 du notebook).

Principe directeur : la robustesse avant la performance. Toutes les évaluations
se font par validation croisée sur le train ; le jeu de test n'est jamais utilisé.
"""
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import (GridSearchCV, RepeatedStratifiedKFold, StratifiedKFold,
                                     cross_val_predict, cross_validate)

from src import config
from src.gold import VARIABLES_NUMERIQUES
from src.modeles import METRIQUES, candidats

# Grilles de réglage. Pour chaque modèle, `simplicite` classe les réglages du plus simple
# (plus régularisé) au plus complexe : la règle de l'écart-type choisit le plus simple.
GRILLES = {
    "Régression logistique": {
        "grille": {"modele__C": [0.001, 0.01, 0.1, 1.0, 10.0]},
        "simplicite": lambda p: p["modele__C"],                         # C petit = plus régularisé
    },
    "Forêt aléatoire": {
        "grille": {"modele__max_depth": [4, 8, 12], "modele__min_samples_leaf": [50, 20, 5]},
        "simplicite": lambda p: (p["modele__max_depth"], -p["modele__min_samples_leaf"]),
    },
    "Gradient boosting": {
        "grille": {"modele__max_depth": [2, 3, 5], "modele__learning_rate": [0.03, 0.1],
                   "modele__max_iter": [100, 300]},
        "simplicite": lambda p: (p["modele__max_depth"], p["modele__max_iter"], p["modele__learning_rate"]),
    },
}


def plis(n_plis: int = 5) -> StratifiedKFold:
    """Découpage de validation croisée stratifié (même part de fournisseurs à risque dans chaque pli), graine fixe."""
    return StratifiedKFold(n_splits=n_plis, shuffle=True, random_state=config.RANDOM_STATE)


def regler(nom: str, X: pd.DataFrame, y: pd.Series) -> dict:
    """Recherche sur grille (PR-AUC), puis règle de l'écart-type.

    Retourne le réglage au meilleur score, le réglage retenu (le plus simple parmi
    ceux à moins d'un écart-type du meilleur) et le tableau complet des résultats.
    """
    spec = GRILLES[nom]
    recherche = GridSearchCV(candidats()[nom], spec["grille"], scoring="average_precision", cv=plis(), n_jobs=-1)
    recherche.fit(X, y)
    res = pd.DataFrame(recherche.cv_results_)
    meilleur = res.loc[res["mean_test_score"].idxmax()]
    seuil = meilleur["mean_test_score"] - meilleur["std_test_score"]
    eligibles = res[res["mean_test_score"] >= seuil]
    retenu = min(eligibles.itertuples(), key=lambda r: spec["simplicite"](r.params))
    tableau = (pd.DataFrame({
        "réglage": res["params"].map(lambda p: ", ".join(f"{k.split('__')[1]}={v}" for k, v in p.items())),
        "PR-AUC moyenne": res["mean_test_score"], "PR-AUC écart-type": res["std_test_score"],
        "dans un écart-type du meilleur": res["mean_test_score"] >= seuil,
    }).sort_values("PR-AUC moyenne", ascending=False).round(3))
    return {"meilleur": meilleur["params"], "score_meilleur": meilleur["mean_test_score"],
            "retenu": retenu.params, "score_retenu": retenu.mean_test_score, "tableau": tableau,
            "modele": clone(candidats()[nom]).set_params(**retenu.params)}


def stabilite(modeles: dict, X: pd.DataFrame, y: pd.Series, n_repetitions: int = 5) -> pd.DataFrame:
    """Validation croisée répétée (5 plis x n graines) : moyenne, écart-type, pire et meilleur pli."""
    cv = RepeatedStratifiedKFold(n_splits=5, n_repeats=n_repetitions, random_state=config.RANDOM_STATE)
    lignes = []
    for nom, modele in modeles.items():
        res = cross_validate(modele, X, y, cv=cv, scoring=METRIQUES, n_jobs=-1)
        pr = res["test_PR-AUC"]
        lignes.append({"modèle": nom, "PR-AUC moyenne": pr.mean(), "PR-AUC écart-type": pr.std(),
                       "PR-AUC pire pli": pr.min(), "PR-AUC meilleur pli": pr.max(),
                       "ROC-AUC moyenne": res["test_ROC-AUC"].mean()})
    return pd.DataFrame(lignes).set_index("modèle").round(3)


def resistance_aux_manquants(modele, X: pd.DataFrame, y: pd.Series, taux=(0.0, 0.1, 0.2, 0.3)) -> pd.Series:
    """PR-AUC quand on retire aléatoirement une part supplémentaire des valeurs numériques
    des données d'évaluation (le modèle est entraîné sur des données non dégradées)."""
    rng = np.random.default_rng(config.RANDOM_STATE)
    scores = {t: [] for t in taux}
    for idx_app, idx_eval in plis().split(X, y):
        ajuste = clone(modele).fit(X.iloc[idx_app], y.iloc[idx_app])
        for t in taux:
            X_eval = X.iloc[idx_eval].copy()
            masque = rng.random((len(X_eval), len(VARIABLES_NUMERIQUES))) < t
            X_eval[VARIABLES_NUMERIQUES] = X_eval[VARIABLES_NUMERIQUES].mask(masque)
            scores[t].append(average_precision_score(y.iloc[idx_eval], ajuste.predict_proba(X_eval)[:, 1]))
    return pd.Series({f"{int(t * 100)} % de manques ajoutés": np.mean(s) for t, s in scores.items()}).round(3)


def probabilites_hors_pli(modele, X: pd.DataFrame, y: pd.Series) -> np.ndarray:
    """Probabilité de chaque fournisseur du train, prédite par un modèle qui ne l'a pas vu."""
    return cross_val_predict(modele, X, y, cv=plis(), method="predict_proba")[:, 1]


def performance_par_groupe(proba: np.ndarray, y: pd.Series, groupes: pd.Series) -> pd.DataFrame:
    """PR-AUC et ROC-AUC par groupe (taille, localisation…), à partir des probabilités hors pli."""
    lignes = []
    for g, idx in groupes.groupby(groupes).groups.items():
        yg, pg = y.loc[idx], pd.Series(proba, index=y.index).loc[idx]
        lignes.append({"groupe": g, "fournisseurs": len(idx), "part à risque (%)": yg.mean() * 100,
                       "PR-AUC": average_precision_score(yg, pg), "ROC-AUC": roc_auc_score(yg, pg)})
    return pd.DataFrame(lignes).set_index("groupe").round(3)


def cout_par_seuil(proba: np.ndarray, y: pd.Series, k: float, seuils=np.arange(0.05, 0.951, 0.01)) -> pd.Series:
    """Coût total pour 1 000 fournisseurs : k x (fournisseurs à risque manqués) + (alertes injustifiées).

    Unité : le coût d'une action engagée à tort ; une rupture subie coûte k unités.
    """
    y = np.asarray(y)
    cout = [(k * ((proba < s) & (y == 1)).sum() + ((proba >= s) & (y == 0)).sum()) * 1000 / len(y) for s in seuils]
    return pd.Series(cout, index=np.round(seuils, 2), name=f"coût (k={k})")


def niveau_de_risque(proba: np.ndarray) -> pd.Series:
    """Niveau de risque à partir de la probabilité et des seuils paramétrés dans config."""
    return pd.Series(pd.cut(proba, [-np.inf, config.SEUIL_MODERE, config.SEUIL_ELEVE, np.inf],
                            labels=["Faible", "Modéré", "Élevé"], right=False))


def table_des_seuils(proba: np.ndarray, y: pd.Series, seuils=np.arange(0.10, 0.71, 0.05)) -> pd.DataFrame:
    """Pour chaque seuil : rappel, précision, alertes et ruptures manquées pour 1 000 fournisseurs."""
    y = np.asarray(y)
    lignes = []
    for s in seuils:
        alerte = proba >= s
        vp = int((alerte & (y == 1)).sum())
        lignes.append({"seuil": round(float(s), 2),
                       "rappel (%)": 100 * vp / max(int((y == 1).sum()), 1),
                       "précision (%)": 100 * vp / max(int(alerte.sum()), 1),
                       "alertes pour 1 000 fournisseurs": 1000 * alerte.mean(),
                       "fournisseurs à risque manqués pour 1 000": 1000 * ((~alerte) & (y == 1)).mean()})
    return pd.DataFrame(lignes).set_index("seuil").round(1)
