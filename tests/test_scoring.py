from datetime import date

import numpy as np
import pytest
from fastapi.testclient import TestClient

from src import api, config
from src.bronze import create_bronze, load_bronze
from src.gold import CIBLE, VARIABLES_MODELE, construire_gold, separer_train_test
from src.scoring import COLONNES_A_POSTERIORI, alertes_changement_niveau, charger, contributions, entrainer_et_sauvegarder, preparer, scorer
from src.silver import construire_silver
from tests.test_bronze import bronze_tmp  # noqa: F401


@pytest.fixture
def contexte(bronze_tmp, tmp_path):  # noqa: F811
    """Modèle final entraîné sur le vrai train et sérialisé dans un dossier temporaire."""
    create_bronze()
    fournisseurs, referentiel = load_bronze("fournisseurs"), load_bronze("referentiel")
    gold = construire_gold(*construire_silver(fournisseurs, referentiel))
    train, _ = separer_train_test(gold)
    chemin = tmp_path / "model.joblib"
    entrainer_et_sauvegarder(train[VARIABLES_MODELE], train[CIBLE], referentiel, "test", chemin)
    return {"artefact": charger(chemin), "fournisseurs": fournisseurs, "gold": gold, "train": train,
            "echantillon": load_bronze("echantillon")}


def test_preparation_identique_au_gold(contexte):
    """Le scoring applique exactement la chaîne Silver -> Gold de l'entraînement."""
    X = preparer(contexte["fournisseurs"], contexte["artefact"]["referentiel"])
    X = X.drop_duplicates("fournisseur_id").set_index("fournisseur_id")[VARIABLES_MODELE]
    gold = contexte["gold"].set_index("fournisseur_id").loc[X.index, VARIABLES_MODELE]
    assert X.equals(gold)


def test_score_independant_des_colonnes_a_posteriori(contexte):
    """Un fournisseur se score sans ses résultats futurs (aucune fuite dans la chaîne)."""
    complet = scorer(contexte["echantillon"], contexte["artefact"])
    sans = scorer(contexte["echantillon"].drop(columns=COLONNES_A_POSTERIORI), contexte["artefact"])
    assert complet["probabilite"].equals(sans["probabilite"])


def test_contributions_reconstituent_le_score(contexte):
    modele = contexte["artefact"]["modele"]
    X = contexte["train"][VARIABLES_MODELE]
    lineaire = modele.named_steps["modele"]
    reference = lineaire.intercept_[0] + (lineaire.moyennes_train_ * lineaire.coef_[0]).sum()
    assert np.allclose(contributions(modele, X).sum(axis=1) + reference, modele.decision_function(X))


def test_fiche_priorite_niveau_contestation_manquants(contexte):
    brut = contexte["echantillon"].copy()
    brut.loc[0, "sante_financiere_note"] = None
    fiches = scorer(brut, contexte["artefact"], date_scoring=date(2026, 11, 24))
    ordre = fiches["niveau"].map({"Élevé": 0, "Modéré": 1, "Faible": 2})
    assert ordre.is_monotonic_increasing  # le niveau d'abord
    assert all(g["priorite"].is_monotonic_decreasing for _, g in fiches.groupby("niveau"))  # puis la priorité
    assert fiches["rang"].tolist() == list(range(1, len(fiches) + 1))
    eleve = fiches["probabilite"] >= config.SEUIL_ELEVE
    assert (fiches.loc[eleve, "niveau"] == "Élevé").all()
    assert (fiches["contestable_jusqu_au"] == "2026-12-24").all()
    assert (fiches["version_parametres"] == config.VERSION_PARAMETRES).all()
    ligne = fiches.set_index("fournisseur_id").loc[brut.loc[0, "fournisseur_id"]]
    assert "Santé financière" in ligne["donnees_manquantes"]


def test_api(contexte, monkeypatch):
    monkeypatch.setattr(api, "charger", lambda: contexte["artefact"])
    api.artefact.cache_clear()
    client = TestClient(api.app)
    assert client.get("/sante").json()["statut"] == "ok"
    corps = {"fournisseurs": contexte["echantillon"].head(3).astype(object)
             .where(contexte["echantillon"].head(3).notna(), None).to_dict(orient="records")}
    reponse = client.post("/score", json=corps)
    assert reponse.status_code == 200 and len(reponse.json()["fiches"]) == 3
    corps["fournisseurs"][0]["categorie_achat"] = "Catégorie inconnue"
    assert client.post("/score", json=corps).status_code == 422
    api.artefact.cache_clear()


def test_alertes_changement_niveau(contexte):
    avant = scorer(contexte["echantillon"], contexte["artefact"])
    apres_brut = contexte["echantillon"].copy()
    faible = avant.loc[avant["niveau"] == "Faible", "fournisseur_id"].iloc[0]
    ligne = apres_brut["fournisseur_id"] == faible
    apres_brut.loc[ligne, ["sante_financiere_note", "capacite_production", "retards_livraison_passes_pct"]] = ["2", "2", "80"]
    apres = scorer(apres_brut, contexte["artefact"])
    alertes = alertes_changement_niveau(avant[avant["fournisseur_id"] != avant["fournisseur_id"].iloc[-1]], apres)
    assert alertes.set_index("fournisseur_id").loc[faible, "evolution"] == "hausse du risque"
    assert (alertes["evolution"] == "nouveau fournisseur").sum() == 1
    assert len(alertes_changement_niveau(avant, avant)) == 0  # rien ne change : aucune alerte
