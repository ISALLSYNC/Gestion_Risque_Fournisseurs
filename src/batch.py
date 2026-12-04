"""Scoring batch du panel (section 11 du notebook) : la commande lancée chaque mois par le planificateur.

Elle lit une extraction des fournisseurs (format des fichiers sources), produit la fiche de chaque
fournisseur avec la même chaîne que l'API, compare les niveaux au scoring précédent et écrit :
- fiches_<date>.csv : toutes les fiches, triées par niveau puis par priorité ;
- alertes_<date>.csv : les seuls fournisseurs dont le niveau a changé (ou nouveaux), à envoyer aux acheteurs.

Usage :
    python -m src.batch extraction.csv --sortie resultats/ [--precedent resultats/fiches_2026-11-30.csv]
    risque-batch extraction.csv --sortie resultats/       (après « pip install -e . »)
"""
import argparse
from datetime import date
from pathlib import Path

import pandas as pd

from src import config
from src.scoring import alertes_changement_niveau, charger, scorer

COLONNES_IGNOREES = ["risque_defaut", "incident_rupture_constate", "mise_en_defaut_effective",
                     "delai_livraison_moyen_jours", "code_acheteur", "commentaire_acheteur"]


def lire_extraction(chemin: Path) -> pd.DataFrame:
    """Lecture sans interprétation, comme le Bronze : tout en texte, seule une cellule vide est manquante."""
    brut = pd.read_csv(chemin, dtype=str, encoding=config.SOURCE_ENCODING, keep_default_na=False, na_values=[""])
    if "fournisseur_id" not in brut.columns or "categorie_achat" not in brut.columns:
        raise ValueError("L'extraction doit contenir au moins fournisseur_id et categorie_achat")
    # Résultats connus après coup et données personnelles : jamais utilisés pour scorer (fuite, minimisation)
    return brut.drop(columns=[c for c in COLONNES_IGNOREES if c in brut.columns])


def executer(extraction: Path, sortie: Path, precedent: Path | None = None, jour: date | None = None) -> dict:
    """Score l'extraction, écrit les fiches et les alertes, et renvoie un résumé."""
    jour = jour or date.today()
    fiches = scorer(lire_extraction(extraction), charger(), date_scoring=jour)
    if precedent is not None:
        alertes = alertes_changement_niveau(pd.read_csv(precedent, encoding="utf-8"), fiches)
    else:  # premier scoring : tous les fournisseurs Élevé et Modéré sont signalés
        alertes = fiches[fiches["niveau"] != "Faible"][["fournisseur_id", "niveau", "probabilite", "priorite"]].assign(
            niveau_precedent="—", evolution="premier scoring")[
            ["fournisseur_id", "niveau_precedent", "niveau", "evolution", "probabilite", "priorite"]]
    sortie.mkdir(parents=True, exist_ok=True)
    chemin_fiches = sortie / f"fiches_{jour.isoformat()}.csv"
    chemin_alertes = sortie / f"alertes_{jour.isoformat()}.csv"
    fiches.to_csv(chemin_fiches, index=False, encoding="utf-8")
    alertes.to_csv(chemin_alertes, index=False, encoding="utf-8")
    return {"fournisseurs": len(fiches), "niveaux": fiches["niveau"].value_counts().to_dict(),
            "alertes": len(alertes), "fiches": chemin_fiches, "fichier_alertes": chemin_alertes}


def main(arguments: list[str] | None = None) -> None:
    analyse = argparse.ArgumentParser(description="Scoring batch du panel de fournisseurs (aide à la décision).")
    analyse.add_argument("extraction", type=Path, help="fichier CSV des fournisseurs (format des fichiers sources)")
    analyse.add_argument("--sortie", type=Path, default=Path("resultats"), help="dossier des fiches et alertes")
    analyse.add_argument("--precedent", type=Path, default=None, help="fiches du scoring précédent (alertes de changement)")
    args = analyse.parse_args(arguments)
    resume = executer(args.extraction, args.sortie, args.precedent)
    print(f"{resume['fournisseurs']} fournisseurs scorés · niveaux : {resume['niveaux']}")
    print(f"{resume['alertes']} alertes · fiches : {resume['fiches']} · alertes : {resume['fichier_alertes']}")


if __name__ == "__main__":
    main()
