"""Couche Bronze : copie fidèle et tracée des fichiers sources.

Principe : aucune transformation. Chaque fichier source est copié à l'identique
(octet par octet) dans un dossier de version, et un manifeste décrit l'ingestion
(source, date, empreinte SHA-256, dimensions). Une nouvelle version n'est créée
que si le contenu d'au moins une source a changé.
"""
import hashlib
import json
import shutil
from datetime import datetime
from pathlib import Path

import pandas as pd

from src import config

MANIFEST = "manifest.json"


def sha256(path: Path) -> str:
    """Empreinte SHA-256 d'un fichier : prouve que son contenu n'a pas changé."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for bloc in iter(lambda: f.read(1 << 20), b""):
            h.update(bloc)
    return h.hexdigest()


def list_versions() -> list[Path]:
    """Versions existantes du Bronze, de la plus ancienne à la plus récente."""
    if not config.BRONZE_DIR.exists():
        return []
    return sorted(p for p in config.BRONZE_DIR.iterdir() if (p / MANIFEST).exists())


def read_manifest(version: Path) -> dict:
    """Lit le manifeste d'une version du Bronze (fichiers, empreintes, date d'ingestion)."""
    return json.loads((version / MANIFEST).read_text(encoding="utf-8"))


def _read_raw(path: Path) -> pd.DataFrame:
    """Lecture sans interprétation : tout en texte, seule une cellule vide devient manquante."""
    return pd.read_csv(path, dtype=str, encoding=config.SOURCE_ENCODING,
                       keep_default_na=False, na_values=[""])


def create_bronze() -> dict:
    """Ingère les sources dans une nouvelle version du Bronze si elles ont changé.

    Retourne le manifeste de la version utilisée (nouvelle ou existante).
    """
    manquants = [str(p) for p in config.SOURCE_FILES.values() if not p.exists()]
    if manquants:
        raise FileNotFoundError(f"Fichiers sources introuvables : {manquants}")

    empreintes = {nom: sha256(p) for nom, p in config.SOURCE_FILES.items()}

    versions = list_versions()
    if versions:
        dernier = read_manifest(versions[-1])
        if {f["nom"]: f["sha256"] for f in dernier["fichiers"]} == empreintes:
            return dernier  # sources inchangées : on réutilise la dernière version

    horodatage = datetime.now()
    version = config.BRONZE_DIR / horodatage.strftime("%Y%m%d_%H%M%S")
    version.mkdir(parents=True)

    fichiers = []
    for nom, source in config.SOURCE_FILES.items():
        cible = version / source.name
        shutil.copy2(source, cible)
        if sha256(cible) != empreintes[nom]:
            raise IOError(f"Copie corrompue : {cible}")
        df = _read_raw(cible)
        fichiers.append({
            "nom": nom,
            "fichier": source.name,
            "source": source.relative_to(config.ROOT).as_posix(),
            "sha256": empreintes[nom],
            "taille_octets": cible.stat().st_size,
            "nb_lignes": len(df),
            "nb_colonnes": df.shape[1],
        })

    manifeste = {
        "version": version.name,
        "date_ingestion": horodatage.isoformat(timespec="seconds"),
        "encodage": config.SOURCE_ENCODING,
        "fichiers": fichiers,
    }
    (version / MANIFEST).write_text(json.dumps(manifeste, ensure_ascii=False, indent=2),
                                    encoding="utf-8")
    return manifeste


def load_bronze(nom: str, version: str | None = None) -> pd.DataFrame:
    """Charge un fichier du Bronze (dernière version par défaut), tout en texte."""
    versions = list_versions()
    if not versions:
        raise FileNotFoundError("Bronze vide : exécuter create_bronze() d'abord.")
    dossier = config.BRONZE_DIR / version if version else versions[-1]
    entree = next((f for f in read_manifest(dossier)["fichiers"] if f["nom"] == nom), None)
    if entree is None:
        raise KeyError(f"'{nom}' absent du Bronze {dossier.name}")
    return _read_raw(dossier / entree["fichier"])
