"""Esquisse d'API de scoring de fournisseurs pour la revue de panel (section 10 du notebook).

Le SI achats envoie les données brutes d'un ou plusieurs fournisseurs ; l'API renvoie une fiche
par fournisseur, triée par niveau de risque puis par priorité. Lancement local : uvicorn src.api:app --reload
(documentation interactive générée automatiquement sur http://127.0.0.1:8000/docs).
"""
from functools import lru_cache

import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from src import config
from src.scoring import AVERTISSEMENT, charger, scorer

app = FastAPI(title="Scoring du risque fournisseur", version=config.VERSION_MODELE,
              description="Aide à la décision pour la revue de panel : la décision finale reste humaine.")


class DemandeScoring(BaseModel):
    """Fournisseurs à scorer, au format des fichiers sources (valeurs brutes, texte ou nombre)."""
    fournisseurs: list[dict[str, str | float | int | None]] = Field(min_length=1)


@lru_cache
def artefact() -> dict:
    """Modèle chargé une seule fois, au premier appel."""
    return charger()


@app.get("/sante")
def sante() -> dict:
    """Vérifie que le service répond et indique la version du modèle en service."""
    fiche = artefact()["fiche"]
    return {"statut": "ok", "version_modele": fiche["version_modele"], "date_entrainement": fiche["date_entrainement"]}


@app.post("/score")
def score(demande: DemandeScoring) -> dict:
    """Score les fournisseurs reçus et renvoie leurs fiches, triées par niveau de risque puis par priorité."""
    try:
        fiches = scorer(pd.DataFrame(demande.fournisseurs), artefact())
    except (KeyError, ValueError) as erreur:  # catégorie inconnue, identifiant manquant…
        raise HTTPException(status_code=422, detail=str(erreur)) from erreur
    return {"avertissement": AVERTISSEMENT, "version_modele": artefact()["fiche"]["version_modele"],
            "fiches": fiches.to_dict(orient="records")}
