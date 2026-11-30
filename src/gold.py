"""Couche Gold : jeu prêt pour la modélisation.

À partir du Silver : jointure avec le référentiel des catégories, variables créées,
sélection des variables du modèle (exclusion des fuites, leurres, données
personnelles, mesures redondantes), puis séparation train / test stratifiée.
Aucune statistique n'est apprise ici : l'imputation et la normalisation relèvent
du pipeline du modèle, ajusté sur le train uniquement.
"""
import json
from datetime import datetime

import pandas as pd
from sklearn.model_selection import train_test_split

from src import config

IDENTIFIANT = "fournisseur_id"
CIBLE = "risque_defaut"                          # classification (cible principale)
CIBLE_REGRESSION = "delai_livraison_moyen_jours"  # régression (cible secondaire, jamais explicative)
COLONNES_METIER = ["criticite"]                  # hors modèle : hiérarchisation des alertes

VARIABLES_NUMERIQUES = [
    "sante_financiere_note", "note_audit_fournisseur", "capacite_production",
    "retards_livraison_passes_pct", "taux_defaut_qualite_pct", "nb_litiges_12m",
    "anciennete_relation_ans", "delai_paiement_convenu_jours",
    "chiffre_affaires_keur", "volume_annuel_keur", "nb_commandes_12m",
    "ratio_volume_ca", "ecart_defaut_ref", "fragilite_dependance",          # variables créées
    "chiffre_affaires_keur_plafonne", "volume_annuel_keur_plafonne",        # indicateurs de plafond
]
VARIABLES_CATEGORIELLES = ["certifie_iso", "taille_fournisseur", "categorie_achat", "localisation"]
VARIABLES_MODELE = VARIABLES_NUMERIQUES + VARIABLES_CATEGORIELLES

# Variables du Silver volontairement absentes du modèle, avec leur motif (cf. notebook, 4.4 et section 6)
EXCLUSIONS = {
    "mise_en_defaut_effective": "fuite (constatée a posteriori)",
    "incident_rupture_constate": "fuite (constatée sur la période suivante)",
    "couleur_logo": "leurre",
    "jour_referencement": "leurre",
    "code_acheteur": "donnée personnelle, portefeuille (facteur de confusion)",
    "dependance_ca_pct": "déclarative, remplacée par ratio_volume_ca",
    "pays_siege": "remplacée par localisation",
    "region_siege": "remplacée par localisation",
    "date_referencement": "aucun lien avec le risque, redondante avec l'ancienneté",
}


def joindre_referentiel(silver: pd.DataFrame, referentiel: pd.DataFrame) -> pd.DataFrame:
    """Jointure gauche sur la catégorie d'achat ; échoue si une ligne reste sans correspondance."""
    if referentiel["categorie_achat"].duplicated().any():
        raise ValueError("Clé de jointure non unique dans le référentiel")
    ref = referentiel.rename(columns={"exigence_certif": "exigence_certif_categorie"})
    joint = silver.merge(ref, on="categorie_achat", how="left", validate="many_to_one")
    sans_correspondance = int(joint["criticite"].isna().sum())
    if sans_correspondance:
        raise ValueError(f"{sans_correspondance} fournisseurs sans catégorie dans le référentiel")
    return joint


def creer_variables(df: pd.DataFrame) -> pd.DataFrame:
    """Variables créées (feature engineering), calculées ligne par ligne."""
    df = df.copy()
    df["ratio_volume_ca"] = df["volume_annuel_keur"] / df["chiffre_affaires_keur"] * 100
    df["ecart_defaut_ref"] = df["taux_defaut_qualite_pct"] - df["taux_defaut_ref_pct"]
    df["fragilite_dependance"] = (100 - df["sante_financiere_note"]) * df["ratio_volume_ca"] / 100
    return df


def construire_gold(silver: pd.DataFrame, referentiel: pd.DataFrame) -> pd.DataFrame:
    """Table Gold : identifiant, variables du modèle, cibles et colonnes métier."""
    df = creer_variables(joindre_referentiel(silver, referentiel))
    gold = df[[IDENTIFIANT] + VARIABLES_MODELE + [CIBLE, CIBLE_REGRESSION] + COLONNES_METIER].copy()
    for col in VARIABLES_NUMERIQUES + [CIBLE, CIBLE_REGRESSION]:
        gold[col] = gold[col].astype("float64")
    gold[CIBLE] = gold[CIBLE].astype("int64")
    return gold


def separer_train_test(gold: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Séparation stratifiée sur la cible principale (même part de fournisseurs à risque)."""
    return train_test_split(gold, test_size=config.TEST_SIZE, random_state=config.RANDOM_STATE,
                            stratify=gold[CIBLE])


def enregistrer_gold(train: pd.DataFrame, test: pd.DataFrame, version_bronze: str) -> dict:
    """Enregistre train et test (Parquet) avec un manifeste : version du Bronze, séparation, variables, exclusions."""
    dossier = config.GOLD_DIR / version_bronze
    dossier.mkdir(parents=True, exist_ok=True)
    train.to_parquet(dossier / "train.parquet", index=False)
    test.to_parquet(dossier / "test.parquet", index=False)
    manifeste = {
        "version_bronze_source": version_bronze,
        "date_construction": datetime.now().isoformat(timespec="seconds"),
        "separation": {"test_size": config.TEST_SIZE, "random_state": config.RANDOM_STATE,
                       "stratification": CIBLE},
        "train": {"lignes": len(train), "part_a_risque": round(float(train[CIBLE].mean()), 4)},
        "test": {"lignes": len(test), "part_a_risque": round(float(test[CIBLE].mean()), 4)},
        "variables_numeriques": VARIABLES_NUMERIQUES,
        "variables_categorielles": VARIABLES_CATEGORIELLES,
        "cibles": {"classification": CIBLE, "regression": CIBLE_REGRESSION},
        "exclusions": EXCLUSIONS,
    }
    (dossier / "manifest.json").write_text(json.dumps(manifeste, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifeste


def load_gold(version_bronze: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Recharge le train et le test du Gold rattachés à une version du Bronze."""
    dossier = config.GOLD_DIR / version_bronze
    return pd.read_parquet(dossier / "train.parquet"), pd.read_parquet(dossier / "test.parquet")
