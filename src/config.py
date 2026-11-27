"""Chemins et paramètres du projet."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
BRONZE_DIR = ROOT / "data" / "bronze"
SILVER_DIR = ROOT / "data" / "silver"
GOLD_DIR = ROOT / "data" / "gold"
PROCESSED_DIR = ROOT / "data" / "processed"
MODELS_DIR = ROOT / "models"

RAW_FILE = RAW_DIR / "risque_fournisseur_complet.csv"
SAMPLE_FILE = RAW_DIR / "risque_fournisseur_echantillon.csv"
REFERENTIEL_FILE = RAW_DIR / "referentiel_categorie_achat.csv"
# Fichiers sources ingérés dans le Bronze (nom logique -> chemin)
SOURCE_FILES = {
    "fournisseurs": RAW_FILE,
    "echantillon": SAMPLE_FILE,
    "referentiel": REFERENTIEL_FILE,
}
SOURCE_ENCODING = "utf-8-sig"  # UTF-8 avec BOM

# Sel de pseudonymisation des codes acheteur. Valeur de démonstration :
# en production, secret conservé hors du code (variable d'environnement, coffre-fort).
SEL_PSEUDONYMISATION = "demo-certification-2026"
MODEL_FILE = MODELS_DIR / "model.joblib"

TARGET = "risque_defaut"

# Seuils de décision (paramétrables, à valider avec la direction des achats).
# Règle de coût : seuil = 1 / (1 + k), k = coût d'une rupture subie / coût de l'action engagée à tort.
RAPPORT_COUT_SURVEILLANCE = 3   # k pour une surveillance légère -> seuil 0,25
RAPPORT_COUT_ACTION_LOURDE = 1  # k pour une action lourde (audit, double sourcing) -> seuil 0,50
SEUIL_MODERE = 1 / (1 + RAPPORT_COUT_SURVEILLANCE)
SEUIL_ELEVE = 1 / (1 + RAPPORT_COUT_ACTION_LOURDE)

# Mise en exploitation (section 10). Hypothèses de départ, à valider par la direction des achats.
VERSION_MODELE = "1.0"
# Version des paramètres métier (seuils, poids de criticité, délai de contestation, niveaux de sécurité) :
# à incrémenter à chaque modification de ces paramètres, indépendamment du modèle. Inscrite sur chaque fiche.
VERSION_PARAMETRES = "P1"
# Gravité d'un défaut selon la criticité de la catégorie (référentiel) : priorité = probabilité x poids.
POIDS_CRITICITE = {"Faible": 1, "Moyenne": 2, "Elevee": 3}
# Délai pendant lequel un fournisseur peut contester son score ; les fiches sont conservées au moins
# pendant ce délai (à fixer par le client avec son service juridique).
DELAI_CONTESTATION_JOURS = 30
NB_FACTEURS = 3  # nombre de facteurs principaux affichés sur la fiche
# Délai de livraison (12.6) : part des livraisons qui doivent arriver à temps, selon la criticité de la
# catégorie ; détermine la marge de sécurité ajoutée au délai prédit. Hypothèse à valider par le client.
NIVEAU_SECURITE_DELAI = {"Elevee": 0.90, "Moyenne": 0.80, "Faible": 0.80}

TEST_SIZE = 0.2
RANDOM_STATE = 42
