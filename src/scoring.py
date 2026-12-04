"""Mise en exploitation (section 10 du notebook) : sérialisation du modèle et scoring.

Le scoring part des données **brutes** d'un fournisseur (format des fichiers sources) et
leur applique exactement la même chaîne que pour l'entraînement : Silver (nettoyage
déterministe, ligne par ligne), jointure du référentiel et variables créées (Gold), puis
le modèle. Il renvoie une fiche par fournisseur : probabilité, niveau, priorité,
principaux facteurs, données manquantes et traçabilité.
"""
import platform
from datetime import date, datetime, timedelta

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.base import clone
from sklearn.model_selection import cross_validate

from src import config
from src.entrainement import niveau_de_risque, plis
from src.gold import (IDENTIFIANT, VARIABLES_CATEGORIELLES, VARIABLES_MODELE, VARIABLES_NUMERIQUES,
                      creer_variables, joindre_referentiel)
from src.modeles import METRIQUES, candidats
from src.silver import construire_silver

ORDRE_NIVEAUX = {"Élevé": 0, "Modéré": 1, "Faible": 2}  # files de travail, de la plus urgente à la moins urgente
C_RETENU = 0.01  # 9.5 « Choix du réglage final de la régression logistique »
AVERTISSEMENT = ("Aide à la décision : le score hiérarchise le panel, la décision finale revient à l'acheteur, "
                 "après examen du contexte et échange avec le fournisseur.")
# Colonnes connues seulement après la revue de panel : absentes lors d'un scoring réel.
COLONNES_A_POSTERIORI = ["mise_en_defaut_effective", "incident_rupture_constate",
                         "delai_livraison_moyen_jours", "risque_defaut"]
COLONNES_SOURCE = ["fournisseur_id", "date_referencement", "jour_referencement", "categorie_achat", "pays_siege",
                   "taille_fournisseur", "certifie_iso", "sante_financiere_note", "chiffre_affaires_keur",
                   "dependance_ca_pct", "anciennete_relation_ans", "retards_livraison_passes_pct",
                   "taux_defaut_qualite_pct", "nb_litiges_12m", "note_audit_fournisseur", "capacite_production",
                   "nb_commandes_12m", "volume_annuel_keur", "delai_paiement_convenu_jours", "couleur_logo",
                   "code_acheteur", "region_siege", "commentaire_acheteur"] + COLONNES_A_POSTERIORI
# Variables renseignées par la source (les variables créées et indicateurs en dépendent)
VARIABLES_SOURCE = [v for v in VARIABLES_MODELE if v not in
                    ("ratio_volume_ca", "ecart_defaut_ref", "fragilite_dependance",
                     "chiffre_affaires_keur_plafonne", "volume_annuel_keur_plafonne")]
LIBELLES = {
    "sante_financiere_note": "Santé financière", "note_audit_fournisseur": "Note d'audit",
    "capacite_production": "Capacité de production", "retards_livraison_passes_pct": "Retards de livraison (%)",
    "taux_defaut_qualite_pct": "Défauts qualité (%)", "nb_litiges_12m": "Litiges sur 12 mois",
    "anciennete_relation_ans": "Ancienneté de la relation (ans)", "delai_paiement_convenu_jours": "Délai de paiement (j)",
    "chiffre_affaires_keur": "Chiffre d'affaires (k€)", "volume_annuel_keur": "Volume d'achat (k€)",
    "nb_commandes_12m": "Commandes sur 12 mois", "ratio_volume_ca": "Dépendance : volume / CA (%)",
    "ecart_defaut_ref": "Défauts qualité vs référence de la catégorie (points)",
    "fragilite_dependance": "Fragilité financière x dépendance",
    "chiffre_affaires_keur_plafonne": "CA au plafond de la source", "volume_annuel_keur_plafonne": "Volume au plafond de la source",
    "certifie_iso": "Certification ISO", "taille_fournisseur": "Taille", "categorie_achat": "Catégorie d'achat",
    "localisation": "Localisation",
}


def entrainer_et_sauvegarder(X: pd.DataFrame, y: pd.Series, referentiel_brut: pd.DataFrame, version_donnees: str,
                             chemin=config.MODEL_FILE) -> dict:
    """Entraîne le modèle final sur tout le train et l'enregistre avec sa fiche d'identité.

    Le référentiel des catégories (format brut du Bronze) est enregistré avec le modèle : le
    scoring dispose ainsi de la criticité et du taux de défaut de référence de chaque catégorie.
    """
    modele = clone(candidats()["Régression logistique"]).set_params(modele__C=C_RETENU)
    validation = cross_validate(modele, X, y, cv=plis(), scoring=METRIQUES)
    modele.fit(X, y)
    # Profil du fournisseur moyen du train (espace transformé) : référence des contributions
    Z = modele.named_steps["prep"].transform(X)
    modele.named_steps["modele"].moyennes_train_ = np.asarray(Z.mean(axis=0)).ravel()
    fiche = {
        "version_modele": config.VERSION_MODELE,
        "date_entrainement": datetime.now().isoformat(timespec="seconds"),
        "algorithme": "Régression logistique (régularisation L2)", "C": C_RETENU,
        "version_donnees_bronze": version_donnees,
        "entrainement": {"fournisseurs": len(X), "part_a_risque": round(float(y.mean()), 4)},
        "validation_croisee_5_plis": {m: round(float(validation[f"test_{m}"].mean()), 3) for m in METRIQUES},
        "variables_numeriques": VARIABLES_NUMERIQUES, "variables_categorielles": VARIABLES_CATEGORIELLES,
        "seuils_reference": {"modere": config.SEUIL_MODERE, "eleve": config.SEUIL_ELEVE},
        "versions": {"python": platform.python_version(), "scikit-learn": sklearn.__version__,
                     "pandas": pd.__version__, "numpy": np.__version__},
    }
    chemin.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"modele": modele, "referentiel": referentiel_brut, "fiche": fiche}, chemin)
    return fiche


def charger(chemin=config.MODEL_FILE) -> dict:
    """Recharge le modèle sérialisé, son référentiel et sa fiche d'identité."""
    return joblib.load(chemin)


def preparer(brut: pd.DataFrame, referentiel_brut: pd.DataFrame) -> pd.DataFrame:
    """Données brutes (texte, format source) -> variables du modèle, par la chaîne Silver puis Gold."""
    brut = brut.copy()
    for col in COLONNES_SOURCE:  # colonnes absentes (ex. résultats a posteriori) : laissées vides
        if col not in brut.columns:
            brut[col] = np.nan
    brut = brut[COLONNES_SOURCE].astype("object").where(brut[COLONNES_SOURCE].notna(), np.nan)
    # même type texte que le Bronze, y compris pour une colonne entièrement absente
    brut = brut.map(lambda v: v if pd.isna(v) else str(v)).astype("str")
    silver, ref = construire_silver(brut, referentiel_brut)
    df = creer_variables(joindre_referentiel(silver, ref))
    for col in VARIABLES_NUMERIQUES:
        df[col] = df[col].astype("float64")
    return df[[IDENTIFIANT] + VARIABLES_MODELE + ["criticite"]]


def contributions(modele, X: pd.DataFrame) -> pd.DataFrame:
    """Contribution de chaque variable au score, par rapport au fournisseur moyen du train.

    Pour une régression logistique, le score (en log-cote) est une somme : poids x valeur. La
    contribution d'une variable est poids x (valeur - valeur moyenne du train) : positive, elle
    augmente le risque. Indicateurs de manque et modalités sont regroupés sous leur variable.
    """
    prep, lineaire = modele.named_steps["prep"], modele.named_steps["modele"]
    Z = prep.transform(X)
    Z = Z.toarray() if hasattr(Z, "toarray") else np.asarray(Z)
    noms = prep.get_feature_names_out()
    contrib = (Z - lineaire.moyennes_train_) * lineaire.coef_[0]

    def variable_source(nom: str) -> str:
        nom = nom.split("__", 1)[1].replace("missingindicator_", "")
        return next((v for v in VARIABLES_CATEGORIELLES if nom.startswith(v + "_")), nom)

    return pd.DataFrame(contrib, columns=noms, index=X.index).T.groupby(variable_source).sum().T


def formater_valeur(v) -> str:
    """Valeur lisible pour la fiche (une décimale, « manquante » si absente)."""
    if pd.isna(v):
        return "manquante"
    return f"{v:.1f}".rstrip("0").rstrip(".") if isinstance(v, float) else str(v)


def scorer(brut: pd.DataFrame, artefact: dict, date_scoring: date | None = None) -> pd.DataFrame:
    """Fiche de scoring par fournisseur, triée par niveau (Élevé, Modéré, Faible) puis par priorité.

    Chaque niveau correspond à une action différente (9.6) : on obtient une file de travail par
    niveau, ordonnée par la priorité (probabilité x gravité) à l'intérieur de chaque file.
    """
    date_scoring = date_scoring or date.today()
    modele = artefact["modele"]
    if not hasattr(modele.named_steps["modele"], "moyennes_train_"):
        raise ValueError("Modèle sans moyennes de référence : utiliser entrainer_et_sauvegarder")
    df = preparer(brut, artefact["referentiel"])
    X = df[VARIABLES_MODELE]
    proba = modele.predict_proba(X)[:, 1]
    contrib = contributions(modele, X)
    # Facteurs : les variables à contribution positive la plus forte (calcul vectorisé)
    noms_contrib, valeurs_contrib = contrib.columns.to_numpy(), contrib.to_numpy()
    tri = np.argsort(-valeurs_contrib, axis=1)[:, :config.NB_FACTEURS]
    valeurs_x = X[list(noms_contrib)].to_numpy(dtype=object)
    facteurs = []
    for r, colonnes in enumerate(tri):
        retenues = [c for c in colonnes if valeurs_contrib[r, c] > 0]
        facteurs.append("; ".join(f"{LIBELLES.get(noms_contrib[c], noms_contrib[c])} : {formater_valeur(valeurs_x[r, c])}"
                                  for c in retenues) or "aucun facteur aggravant")
    absentes = X[VARIABLES_SOURCE].isna().to_numpy()
    manquantes = [", ".join(LIBELLES.get(v, v) for v, a in zip(VARIABLES_SOURCE, ligne) if a) or "aucune"
                  for ligne in absentes]
    poids = df["criticite"].map(config.POIDS_CRITICITE)
    fiches = pd.DataFrame({
        "fournisseur_id": df[IDENTIFIANT].to_numpy(),
        "probabilite": proba.round(3),
        "niveau": niveau_de_risque(proba).astype(str).to_numpy(),
        "categorie_achat": df["categorie_achat"].to_numpy(),
        "criticite": df["criticite"].to_numpy(),
        "priorite": (proba * poids.to_numpy()).round(3),
        "facteurs_principaux": facteurs,
        "donnees_manquantes": manquantes,
        "version_modele": artefact["fiche"]["version_modele"],
        "version_parametres": config.VERSION_PARAMETRES,
        "date_scoring": date_scoring.isoformat(),
        "contestable_jusqu_au": (date_scoring + timedelta(days=config.DELAI_CONTESTATION_JOURS)).isoformat(),
    })
    ordre_niveau = fiches["niveau"].astype(object).map(ORDRE_NIVEAUX).astype("int64")
    fiches = fiches.assign(_ordre=ordre_niveau).sort_values(["_ordre", "priorite"], ascending=[True, False])
    fiches.insert(0, "rang", range(1, len(fiches) + 1))
    return fiches.drop(columns="_ordre").reset_index(drop=True)


def alertes_changement_niveau(precedentes: pd.DataFrame, actuelles: pd.DataFrame) -> pd.DataFrame:
    """Batch mensuel : fournisseurs dont le niveau a changé depuis le scoring précédent.

    Seuls ces fournisseurs donnent lieu à une alerte à leur acheteur : les autres attendent la
    revue de panel annuelle. Un fournisseur absent du scoring précédent est signalé « Nouveau ».
    """
    avant = precedentes.set_index("fournisseur_id")["niveau"].rename("niveau_precedent")
    joint = actuelles.set_index("fournisseur_id")[["niveau", "probabilite", "priorite"]].join(avant, how="left")
    joint["niveau_precedent"] = joint["niveau_precedent"].fillna("Nouveau")
    alertes = joint[joint["niveau"] != joint["niveau_precedent"]].copy()
    rang = {k: float(v) for k, v in ORDRE_NIVEAUX.items()}
    ecart = (alertes["niveau_precedent"].astype(object).map(rang).astype("float64")
             - alertes["niveau"].astype(object).map(rang).astype("float64"))
    alertes["evolution"] = np.select([alertes["niveau_precedent"] == "Nouveau", ecart > 0],
                                     ["nouveau fournisseur", "hausse du risque"], "baisse du risque")
    alertes = alertes.assign(_ordre=alertes["niveau"].astype(object).map(rang).astype("float64"))
    return (alertes.sort_values(["_ordre", "priorite"], ascending=[True, False]).drop(columns="_ordre")
            [["niveau_precedent", "niveau", "evolution", "probabilite", "priorite"]].reset_index())
