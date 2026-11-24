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
TEST_SIZE = 0.2
RANDOM_STATE = 42
