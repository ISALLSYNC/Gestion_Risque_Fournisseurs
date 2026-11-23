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
TEST_SIZE = 0.2
RANDOM_STATE = 42
