"""Couche Silver : nettoyage déterministe (ligne par ligne, sans statistique apprise).

Chaque fonction prend un DataFrame et renvoie une copie transformée : le Bronze
n'est jamais modifié. Les valeurs manquantes restent vides (aucune imputation :
elle relève du pipeline du modèle, appris sur le train).
"""
import hashlib
import json
from datetime import datetime

import pandas as pd

from src import config

LOCALISATION_INCONNUE = "Inconnue"

COLONNES_DECIMALES = [
    "sante_financiere_note", "chiffre_affaires_keur", "dependance_ca_pct", "anciennete_relation_ans",
    "retards_livraison_passes_pct", "taux_defaut_qualite_pct", "note_audit_fournisseur",
    "capacite_production", "volume_annuel_keur", "mise_en_defaut_effective",
]
COLONNES_ENTIERES = [
    "nb_litiges_12m", "nb_commandes_12m", "delai_paiement_convenu_jours",
    "incident_rupture_constate", "delai_livraison_moyen_jours", "risque_defaut",
]
FORMATS_DATE = ["%Y-%m-%d", "%d/%m/%Y", "%d %b %Y"]  # AAAA-MM-JJ, JJ/MM/AAAA, JJ mois AAAA

# Plafonds constatés dans la source (valeurs maximales atteintes par de nombreux fournisseurs) :
# la valeur réelle est supérieure ou égale, mais inconnue.
PLAFONDS = {"chiffre_affaires_keur": 500_000.0, "volume_annuel_keur": 50_000.0}


def convertir_nombre(serie: pd.Series) -> pd.Series:
    """Convertit en nombre une colonne stockée en texte.

    Retire les unités (`%`, `k€`) et les espaces, remplace la virgule décimale
    par un point. Une valeur non convertible devient manquante (NaN) : elle est
    signalée, jamais inventée.
    """
    texte = (serie.astype("string")
             .str.replace("k€", "", regex=False)
             .str.replace("%", "", regex=False)
             .str.replace(r"\s", "", regex=True)
             .str.replace(",", ".", regex=False))
    return pd.to_numeric(texte, errors="coerce").astype("float64")


def normaliser_modalite(serie: pd.Series, reference: list[str] | None = None) -> pd.Series:
    """Harmonise casse et espaces d'une variable catégorielle.

    Avec `reference` (ex. les catégories du référentiel), chaque valeur est ramenée
    à l'orthographe de la référence, sans tenir compte de la casse ; une valeur
    absente de la référence devient manquante (à contrôler). Sans référence, la
    valeur est mise en majuscules.
    """
    propre = serie.astype("string").str.strip()
    if reference is None:
        return propre.str.upper().astype("object")
    correspondance = {r.strip().lower(): r.strip() for r in reference}
    return propre.str.lower().map(correspondance).astype("object")


def recoder_oui_non(serie: pd.Series) -> pd.Series:
    """Ramène les codages multiples (Oui, OUI, O, 1, non, N, 0…) à « Oui » / « Non »."""
    codes = {"oui": "Oui", "o": "Oui", "1": "Oui", "non": "Non", "n": "Non", "0": "Non"}
    return serie.astype("string").str.strip().str.lower().map(codes).astype("object")


def construire_localisation(df: pd.DataFrame) -> pd.Series:
    """Fusionne `pays_siege` et `region_siege` en une variable `localisation`.

    - France : la région (Bretagne, Occitanie…) ; « France (région inconnue) » si absente ;
    - UE : « UE hors France » ; Hors-UE : « Hors UE » ;
    - pays manquant mais région renseignée : la région (les régions sont françaises) ;
    - pays et région manquants : « Inconnue ».

    La région vide d'un fournisseur étranger n'est pas une donnée manquante mais
    une valeur sans objet : elle est remplacée par une modalité explicite.
    """
    pays = df["pays_siege"].str.strip().str.upper()
    region = df["region_siege"].str.strip()

    localisation = pd.Series(LOCALISATION_INCONNUE, index=df.index, dtype="object")
    localisation[pays == "UE"] = "UE hors France"
    localisation[pays == "HORS-UE"] = "Hors UE"
    france = pays == "FRANCE"
    localisation[france] = region[france].fillna("France (région inconnue)")
    region_seule = pays.isna() & region.notna()
    localisation[region_seule] = region[region_seule]
    return localisation


def parser_date(serie: pd.Series) -> pd.Series:
    """Convertit des dates en formats mêlés (AAAA-MM-JJ, JJ/MM/AAAA, JJ mois AAAA).

    Chaque format est essayé explicitement : aucune date n'est devinée.
    Une date non reconnue reste manquante.
    """
    texte = serie.astype("string").str.strip()
    resultat = pd.Series(pd.NaT, index=serie.index, dtype="datetime64[ns]")
    for fmt in FORMATS_DATE:
        resultat = resultat.fillna(pd.to_datetime(texte, format=fmt, errors="coerce"))
    return resultat


def pseudonymiser(serie: pd.Series, prefixe: str = "acheteur") -> pd.Series:
    """Remplace un identifiant de personne par un pseudonyme stable (empreinte salée).

    Le même code donne toujours le même pseudonyme, ce qui permet les analyses par
    portefeuille sans exposer l'identité. Sans le sel, la correspondance ne peut pas
    être retrouvée. En production, le sel est un secret conservé hors du code.
    """
    def code(valeur):
        if pd.isna(valeur):
            return None
        empreinte = hashlib.sha256((config.SEL_PSEUDONYMISATION + str(valeur).strip()).encode("utf-8"))
        return f"{prefixe}_{empreinte.hexdigest()[:8]}"
    return serie.map(code).astype("object")


def harmoniser_pays(serie: pd.Series) -> pd.Series:
    """Ramène les variantes d'écriture du pays aux trois modalités de l'énoncé."""
    codes = {"FRANCE": "France", "UE": "UE", "HORS-UE": "Hors-UE"}
    return serie.astype("string").str.strip().str.upper().map(codes).astype("object")


def construire_silver(fournisseurs: pd.DataFrame, referentiel: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Applique les décisions de l'EDA aux données du Bronze (lues en texte).

    Retourne (fournisseurs_silver, referentiel_silver), sur des copies.
    """
    ref = referentiel.copy()
    ref["categorie_achat"] = ref["categorie_achat"].str.strip()
    for col in ["delai_ref_jours", "taux_defaut_ref_pct"]:
        ref[col] = convertir_nombre(ref[col])
    ref["exigence_certif"] = recoder_oui_non(ref["exigence_certif"])
    ref["criticite"] = ref["criticite"].str.strip()

    df = fournisseurs.drop_duplicates().reset_index(drop=True)          # 6.1 Doublons

    for col in COLONNES_DECIMALES:                                       # nombres stockés en texte
        df[col] = convertir_nombre(df[col])
    for col in COLONNES_ENTIERES:
        df[col] = convertir_nombre(df[col]).astype("Int64")

    for col, plafond in PLAFONDS.items():                                # valeurs plafonnées par la source
        df[f"{col}_plafonne"] = (df[col] == plafond).astype("Int64")

    df["date_referencement"] = parser_date(df["date_referencement"])    # dates multi-formats
    df["categorie_achat"] = normaliser_modalite(df["categorie_achat"], ref["categorie_achat"].tolist())
    df["taille_fournisseur"] = normaliser_modalite(df["taille_fournisseur"])
    df["certifie_iso"] = recoder_oui_non(df["certifie_iso"])
    df["jour_referencement"] = df["jour_referencement"].str.strip().str.lower()

    df["localisation"] = construire_localisation(df)                     # 6.2 Valeurs manquantes
    df["pays_siege"] = harmoniser_pays(df["pays_siege"])
    df.loc[df["pays_siege"].isna() & df["region_siege"].notna(), "pays_siege"] = "France"  # région française => France
    df["region_siege"] = df["region_siege"].str.strip()

    df["code_acheteur"] = pseudonymiser(df["code_acheteur"])             # 4.4 Variables à écarter
    df = df.drop(columns=["commentaire_acheteur"])
    return df, ref


def controler_silver(df: pd.DataFrame, ref: pd.DataFrame, fournisseurs_bronze: pd.DataFrame) -> pd.DataFrame:
    """Contrôles de qualité : chaque ligne doit être conforme (« écart » = 0)."""
    bronze = fournisseurs_bronze.drop_duplicates()
    non_convertis = sum(int((df[c].isna() & bronze[c].reset_index(drop=True).notna()).sum())
                        for c in COLONNES_DECIMALES + COLONNES_ENTIERES)
    jours = {0: "lundi", 1: "mardi", 2: "mercredi", 3: "jeudi", 4: "vendredi", 5: "samedi", 6: "dimanche"}
    controles = [
        ("Doublons restants", int(df.duplicated().sum())),
        ("Identifiants fournisseur en double", int(df["fournisseur_id"].duplicated().sum())),
        ("Nombres non convertibles (valeur présente devenue vide)", non_convertis),
        ("Dates non reconnues", int(df["date_referencement"].isna().sum())),
        ("Jour de semaine incohérent avec la date", int((df["date_referencement"].dt.day_of_week.map(jours)
                                                        != df["jour_referencement"]).sum())),
        ("Catégories absentes du référentiel", int(df["categorie_achat"].isna().sum())),
        ("Tailles hors TPE/PME/ETI/GE", int((~df["taille_fournisseur"].isin(["TPE", "PME", "ETI", "GE"])).sum())),
        ("Certification ISO hors Oui/Non", int((~df["certifie_iso"].isin(["Oui", "Non"])).sum())),
        ("Volume d'achat supérieur au chiffre d'affaires", int((df["volume_annuel_keur"] > df["chiffre_affaires_keur"]).sum())),
        ("Notes /100 hors de 0-100", int(sum(((df[c] < 0) | (df[c] > 100)).sum()
                                             for c in ["sante_financiere_note", "note_audit_fournisseur",
                                                       "capacite_production", "dependance_ca_pct"]))),
        ("Codes acheteur non pseudonymisés", int(df["code_acheteur"].astype(str).str.startswith("ACH").sum())),
        ("Catégories du référentiel en double", int(ref["categorie_achat"].duplicated().sum())),
    ]
    return pd.DataFrame(controles, columns=["contrôle", "écarts"])


def enregistrer_silver(df: pd.DataFrame, ref: pd.DataFrame, version_bronze: str) -> dict:
    """Enregistre le Silver (Parquet, types conservés) avec un manifeste qui cite sa source Bronze."""
    dossier = config.SILVER_DIR / version_bronze
    dossier.mkdir(parents=True, exist_ok=True)
    df.to_parquet(dossier / "fournisseurs.parquet", index=False)
    ref.to_parquet(dossier / "referentiel.parquet", index=False)
    manifeste = {
        "version_bronze_source": version_bronze,
        "date_construction": datetime.now().isoformat(timespec="seconds"),
        "fichiers": {"fournisseurs": {"lignes": len(df), "colonnes": df.shape[1]},
                     "referentiel": {"lignes": len(ref), "colonnes": ref.shape[1]}},
    }
    (dossier / "manifest.json").write_text(json.dumps(manifeste, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifeste


def load_silver(version_bronze: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Recharge le Silver (fournisseurs et référentiel) rattaché à une version du Bronze."""
    dossier = config.SILVER_DIR / version_bronze
    return pd.read_parquet(dossier / "fournisseurs.parquet"), pd.read_parquet(dossier / "referentiel.parquet")
