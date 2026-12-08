"""Structure figée du dépôt : chaque brique nécessaire pour reproduire le projet est présente et cohérente.

Données, code, dépendances, version de Python, graine, paramètres, modèle, notebook, documentation, tests.
Si une brique disparaît ou devient incohérente, ce test échoue (localement et en intégration continue).
"""
import json
import re
import tomllib

from src import config

ROOT = config.ROOT

BRIQUES = [
    # Données sources fournies et jeux préparés (entraînement / test) avec leur manifeste
    "data/raw/risque_fournisseur_complet.csv",
    "data/raw/risque_fournisseur_echantillon.csv",
    "data/raw/referentiel_categorie_achat.csv",
    # Code
    "src/config.py", "src/bronze.py", "src/silver.py", "src/scoring.py", "src/api.py", "src/batch.py",
    # Dépendances et environnement
    "requirements.txt", "pyproject.toml", ".python-version", "Dockerfile",
    # Modèle sérialisé
    "models/model.joblib",
    # Notebook certifiant et présentation
    "notebooks/00_projet_IA_gestion_risque_fournisseur.ipynb",
    "presentation/presentation_risque_fournisseur.pdf",
    # Documentation
    "README.md", "docs/fiche_modele.md", "docs/guide_acheteur.md", "docs/dictionnaire_donnees.csv",
    # Intégration et livraison continues
    ".github/workflows/tests.yml",
]


def test_briques_presentes():
    manquantes = [b for b in BRIQUES if not (ROOT / b).is_file()]
    assert not manquantes, f"briques manquantes : {manquantes}"


def test_jeux_gold_et_manifeste():
    versions = sorted(p for p in config.GOLD_DIR.iterdir() if p.is_dir())
    assert versions, "aucune version du Gold"
    dernier = versions[-1]
    for f in ("train.parquet", "test.parquet", "manifest.json"):
        assert (dernier / f).is_file(), f"{dernier.name}/{f} manquant"
    manifeste = json.loads((dernier / "manifest.json").read_text(encoding="utf-8"))
    # Même graine que la configuration ; variables de fuite exclues
    assert manifeste["separation"]["random_state"] == config.RANDOM_STATE
    for fuite in ("mise_en_defaut_effective", "incident_rupture_constate"):
        assert fuite in manifeste["exclusions"]


def test_graine_unique():
    assert config.RANDOM_STATE == 42


def test_dependances_figees():
    lignes = [l.strip() for l in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()]
    paquets = [l for l in lignes if l and not l.startswith("#")]
    non_figees = [l for l in paquets if "==" not in l]
    assert paquets and not non_figees, f"versions non figées : {non_figees}"


def test_version_python_coherente():
    version = (ROOT / ".python-version").read_text(encoding="utf-8").strip()
    projet = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert version == "3.12"
    assert projet["requires-python"] == ">=3.12,<3.13"


def test_plan_impose_du_notebook():
    """Le notebook suit le plan imposé de l'énoncé : sections 0 à 15, dans l'ordre."""
    nb = json.loads((ROOT / "notebooks/00_projet_IA_gestion_risque_fournisseur.ipynb").read_text(encoding="utf-8"))
    titres = [int(m.group(1)) for c in nb["cells"] if c["cell_type"] == "markdown"
              for m in re.finditer(r"^## (\d+)\. ", "".join(c["source"]), re.M)]
    assert titres == list(range(16)), titres


def test_notebook_execute_sans_erreur():
    nb = json.loads((ROOT / "notebooks/00_projet_IA_gestion_risque_fournisseur.ipynb").read_text(encoding="utf-8"))
    code = [c for c in nb["cells"] if c["cell_type"] == "code"]
    assert all(c.get("execution_count") for c in code), "cellule non exécutée"
    assert not any(o.get("output_type") == "error" for c in code for o in c.get("outputs", []))


def test_enonce_exclu_du_depot():
    assert "docs/Enonce*.pdf" in (ROOT / ".gitignore").read_text(encoding="utf-8")
