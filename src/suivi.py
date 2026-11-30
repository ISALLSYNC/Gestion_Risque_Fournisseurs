"""Suivi du modèle en production (section 13 du notebook) : dérive des données et des scores.

La vérité (défaut réel) n'arrive qu'une période plus tard ; en attendant, on surveille chaque mois
que les fournisseurs et les scores ressemblent encore à ceux de l'entraînement.
"""
import numpy as np
import pandas as pd

# Conventions usuelles pour l'indice de stabilité de population (PSI)
SEUIL_PSI_SURVEILLANCE = 0.10
SEUIL_PSI_DERIVE = 0.25


def psi(reference: pd.Series, actuel: pd.Series, n_classes: int = 10) -> float:
    """Indice de stabilité de population : compare la répartition d'une variable entre deux périodes.

    Variable numérique : classes définies par les déciles de la référence. Variable catégorielle :
    une classe par modalité. Les valeurs manquantes forment une classe à part (une hausse des
    manques est aussi une dérive). PSI = somme de (part actuelle - part référence) x ln(actuelle / référence).
    """
    reference, actuel = pd.Series(reference), pd.Series(actuel)
    if pd.api.types.is_numeric_dtype(reference):
        bornes = np.unique(np.nanquantile(reference.dropna(), np.linspace(0, 1, n_classes + 1)))
        bornes[0], bornes[-1] = -np.inf, np.inf
        classer = lambda s: pd.cut(s, bornes, include_lowest=True).astype(str).where(s.notna(), "manquant")
    else:
        classer = lambda s: s.astype(str).where(s.notna(), "manquant")
    parts_ref = classer(reference).value_counts(normalize=True)
    parts_act = classer(actuel).value_counts(normalize=True)
    classes = parts_ref.index.union(parts_act.index)
    eps = 1e-4
    r = parts_ref.reindex(classes, fill_value=0).to_numpy() + eps
    a = parts_act.reindex(classes, fill_value=0).to_numpy() + eps
    return float(np.sum((a - r) * np.log(a / r)))


def statut_psi(valeur: float) -> str:
    """Traduit un PSI en statut : stable, à surveiller ou dérive forte."""
    if valeur >= SEUIL_PSI_DERIVE:
        return "dérive forte"
    if valeur >= SEUIL_PSI_SURVEILLANCE:
        return "à surveiller"
    return "stable"


def rapport_derive(reference: pd.DataFrame, actuel: pd.DataFrame, variables: list) -> pd.DataFrame:
    """PSI de chaque variable, statut et taux de valeurs manquantes (qualité des sources)."""
    lignes = []
    for v in variables:
        valeur = psi(reference[v], actuel[v])
        lignes.append({"variable": v, "PSI": round(valeur, 3), "statut": statut_psi(valeur),
                       "manquants référence (%)": round(100 * reference[v].isna().mean(), 1),
                       "manquants actuel (%)": round(100 * actuel[v].isna().mean(), 1)})
    return pd.DataFrame(lignes).set_index("variable").sort_values("PSI", ascending=False)


def derive_par_segment(reference: pd.DataFrame, actuel: pd.DataFrame, variable: str, segment: str) -> pd.Series:
    """PSI d'une variable calculé segment par segment (ex. par catégorie d'achat).

    Une crise sectorielle touche un segment ; noyée dans la moyenne du panel, elle peut passer
    inaperçue au niveau global : le suivi se fait donc aussi par segment.
    """
    return pd.Series({g: psi(reference.loc[reference[segment] == g, variable], actuel.loc[actuel[segment] == g, variable])
                      for g in sorted(actuel[segment].dropna().unique())}, name=f"PSI {variable}").round(3)


def changer_part_a_risque(y, proba, part_cible: float, graine: int = 0) -> tuple[np.ndarray, np.ndarray]:
    """Rééchantillonne un jeu évalué pour simuler une autre part de fournisseurs à risque.

    Les fournisseurs (et leurs scores) sont tirés avec remise : à modèle identique, seule la part de
    fournisseurs à risque change. Sert à montrer quelles métriques en dépendent.
    """
    y, proba = np.asarray(y), np.asarray(proba)
    rng = np.random.default_rng(graine)
    n = len(y)
    n_pos = int(round(part_cible * n))
    pos = rng.choice(np.flatnonzero(y == 1), n_pos, replace=True)
    neg = rng.choice(np.flatnonzero(y == 0), n - n_pos, replace=True)
    idx = np.concatenate([pos, neg])
    return y[idx], proba[idx]
