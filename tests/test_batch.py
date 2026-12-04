from datetime import date

import pandas as pd

from src import batch, config


def test_batch_fiches_et_alertes(tmp_path):
    """Premier scoring puis scoring suivant : seules les évolutions de niveau sont signalées."""
    echantillon = config.SAMPLE_FILE
    premier = batch.executer(echantillon, tmp_path, jour=date(2026, 12, 1))
    fiches = pd.read_csv(premier["fiches"])
    assert premier["fournisseurs"] == len(fiches) == 50
    assert "risque_defaut" not in fiches.columns
    assert premier["alertes"] == (fiches["niveau"] != "Faible").sum()  # premier scoring : Élevé et Modéré
    colonnes = list(pd.read_csv(premier["fichier_alertes"]).columns)
    assert colonnes == ["fournisseur_id", "niveau_precedent", "niveau", "evolution", "probabilite", "priorite"]

    suivant = batch.executer(echantillon, tmp_path, precedent=premier["fiches"], jour=date(2027, 1, 1))
    assert suivant["alertes"] == 0  # mêmes données : aucun changement de niveau


def test_lire_extraction_ignore_fuites_et_donnees_personnelles(tmp_path):
    extraction = batch.lire_extraction(config.SAMPLE_FILE)
    assert not set(batch.COLONNES_IGNOREES) & set(extraction.columns)
    assert len(extraction) == 50
