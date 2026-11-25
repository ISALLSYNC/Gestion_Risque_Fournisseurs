"""Mesure de performance sur le jeu de test (section 12 du notebook).

Le jeu de test n'a servi à aucun choix (modèle, réglage, seuil) : il est utilisé ici une
seule fois, pour estimer la performance sur de nouveaux fournisseurs.
"""
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.metrics import average_precision_score, brier_score_loss, confusion_matrix, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from src import config
from src.modeles import candidats

METRIQUES_PROBA = {"ROC-AUC": roc_auc_score, "PR-AUC": average_precision_score, "score de Brier": brier_score_loss}


def metriques_avec_intervalle(y, proba, n_tirages: int = 1000) -> pd.DataFrame:
    """Métriques sur le test, avec un intervalle de confiance à 95 % par bootstrap.

    Le bootstrap retire au hasard, avec remise, des échantillons de même taille que le test :
    la dispersion des métriques obtenues indique la précision de la mesure (1 000 fournisseurs).
    """
    y, proba = np.asarray(y), np.asarray(proba)
    rng = np.random.default_rng(config.RANDOM_STATE)
    tirages = {nom: [] for nom in METRIQUES_PROBA}
    for _ in range(n_tirages):
        idx = rng.integers(0, len(y), len(y))
        if y[idx].min() == y[idx].max():
            continue
        for nom, f in METRIQUES_PROBA.items():
            tirages[nom].append(f(y[idx], proba[idx]))
    return pd.DataFrame({
        "test": {nom: f(y, proba) for nom, f in METRIQUES_PROBA.items()},
        "IC 95 % bas": {nom: np.percentile(v, 2.5) for nom, v in tirages.items()},
        "IC 95 % haut": {nom: np.percentile(v, 97.5) for nom, v in tirages.items()},
    }).round(3)


def matrice_confusion(y, proba, seuil: float) -> pd.DataFrame:
    """Matrice de confusion au seuil donné, avec des libellés métier."""
    (vn, fp), (fn, vp) = confusion_matrix(np.asarray(y), (np.asarray(proba) >= seuil).astype(int), labels=[0, 1])
    return pd.DataFrame([[vp, fn], [fp, vn]], index=["réellement à risque", "réellement sain"],
                        columns=["alerte", "pas d'alerte"])


LEURRES = ["couleur_logo", "jour_referencement"]  # variables sans pouvoir prédictif (6.6 « Variables leurres »)


def importance_permutation(modele, X: pd.DataFrame, y, n_repetitions: int = 30) -> pd.DataFrame:
    """Importance de chaque variable : perte de PR-AUC quand on mélange ses valeurs au hasard.

    Mélanger une variable casse son lien avec le risque ; si la PR-AUC baisse beaucoup, le modèle
    s'appuie sur elle. Une importance proche de 0 (ou négative) signifie que la variable n'apporte rien.
    """
    res = permutation_importance(modele, X, y, scoring="average_precision", n_repeats=n_repetitions,
                                 random_state=config.RANDOM_STATE, n_jobs=-1)
    return (pd.DataFrame({"perte de PR-AUC (moyenne)": res.importances_mean,
                          "écart-type": res.importances_std}, index=X.columns)
            .sort_values("perte de PR-AUC (moyenne)", ascending=False).round(4))


def modele_temoin_avec_leurres():
    """Modèle final auquel on ajoute les leurres : sert uniquement de contrôle (jamais mis en service)."""
    modele = clone(candidats()["Régression logistique"]).set_params(modele__C=0.01)
    encodage = Pipeline([("imputation", SimpleImputer(strategy="most_frequent")),
                         ("encodage", OneHotEncoder(handle_unknown="ignore"))])
    modele.named_steps["prep"].transformers.append(("leurres", encodage, LEURRES))
    return modele


def equite_par_groupe(y, proba, groupes, seuils=(config.SEUIL_MODERE, config.SEUIL_ELEVE)) -> pd.DataFrame:
    """Par groupe (ex. taille) : les deux erreurs à comparer, à chaque seuil.

    - taux de fausses alertes : part des fournisseurs SAINS qui reçoivent une alerte (injuste pour le fournisseur) ;
    - taux de détection (rappel) : part des fournisseurs À RISQUE repérés (protection de l'entreprise).
    """
    df = pd.DataFrame({"y": np.asarray(y), "proba": np.asarray(proba), "groupe": np.asarray(groupes)})
    lignes = []
    for g, d in df.groupby("groupe", sort=False):
        ligne = {"groupe": g, "fournisseurs": len(d), "dont à risque": int(d["y"].sum()),
                 "part à risque (%)": 100 * d["y"].mean()}
        for s in seuils:
            alerte = d["proba"] >= s
            ligne[f"fausses alertes {s:.2f} (%)"] = 100 * (alerte & (d["y"] == 0)).sum() / max((d["y"] == 0).sum(), 1)
            ligne[f"détection {s:.2f} (%)"] = 100 * (alerte & (d["y"] == 1)).sum() / max((d["y"] == 1).sum(), 1)
        lignes.append(ligne)
    return pd.DataFrame(lignes).set_index("groupe").round(1)


def anticipation_ruptures(niveaux, rupture, gravite) -> pd.DataFrame:
    """Ruptures réellement survenues que l'outil avait signalées AVANT qu'elles se produisent.

    Pour chaque périmètre d'alerte (niveau Élevé seul ; niveaux Élevé et Modéré), compare la part des
    ruptures anticipées à celle qu'obtiendrait une sélection au hasard du même nombre de fournisseurs.
    La gravité (montant de la défaillance constatée) mesure la part du préjudice couverte.
    """
    df = pd.DataFrame({"niveau": np.asarray(niveaux), "rupture": np.asarray(rupture, dtype=float),
                       "gravite": np.asarray(gravite, dtype=float)})
    lignes = []
    for nom, perimetre in [("Élevé", ["Élevé"]), ("Élevé + Modéré", ["Élevé", "Modéré"])]:
        alerte = df["niveau"].isin(perimetre)
        part_panel = 100 * alerte.mean()
        anticipees = 100 * df.loc[alerte, "rupture"].sum() / df["rupture"].sum()
        lignes.append({"alertes": nom, "part du panel signalée (%)": part_panel,
                       "ruptures anticipées (%)": anticipees,
                       "au hasard, même effectif (%)": part_panel,
                       "gravité couverte (%)": 100 * df.loc[alerte, "gravite"].sum() / df["gravite"].sum(),
                       "gain sur le hasard (x)": anticipees / part_panel})
    return pd.DataFrame(lignes).set_index("alertes").round(1)
