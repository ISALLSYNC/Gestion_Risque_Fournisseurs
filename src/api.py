"""API de scoring de fournisseurs pour la revue de panel : esquisse avec un contrat d'interface explicite.

Contrat (version 1, préfixe /v1) :
- entrée : une liste de fournisseurs, au format des fichiers sources (valeurs brutes : texte ou nombre,
  unités et virgules acceptées) ; deux champs obligatoires (identifiant, catégorie d'achat), les autres
  facultatifs (une valeur absente est remplacée par la médiane et signalée sur la fiche) ;
- refus (code 422) : champ inconnu, champ interdit (résultat connu après coup, donnée personnelle),
  catégorie absente du référentiel, valeur non convertible en nombre, valeur hors de sa plage ;
- sortie : une fiche typée par fournisseur, triée par niveau puis par priorité.

Lancement local : uvicorn src.api:app (documentation interactive : http://127.0.0.1:8000/docs).
"""
from functools import lru_cache

import pandas as pd
from fastapi import APIRouter, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from src import config
from src.scoring import AVERTISSEMENT, VARIABLES_SOURCE, charger, preparer, scorer

VERSION_API = "1"
Valeur = str | float | int | None

# Champs que le contrat interdit, avec leur motif (refus explicite plutôt qu'ignorés)
CHAMPS_INTERDITS = {
    "risque_defaut": "cible du modèle, connue après coup",
    "incident_rupture_constate": "résultat connu après coup (fuite)",
    "mise_en_defaut_effective": "résultat connu après coup (fuite)",
    "delai_livraison_moyen_jours": "cible secondaire, connue après coup",
    "code_acheteur": "donnée personnelle, inutile au score (minimisation RGPD)",
    "commentaire_acheteur": "texte libre, donnée personnelle potentielle",
}
# Plages admises après conversion (dictionnaire des données) : (minimum, maximum)
PLAGES = {
    "sante_financiere_note": (0, 100), "note_audit_fournisseur": (0, 100), "capacite_production": (0, 100),
    "retards_livraison_passes_pct": (0, 100), "taux_defaut_qualite_pct": (0, 100), "nb_litiges_12m": (0, None),
    "nb_commandes_12m": (0, None), "anciennete_relation_ans": (0, None), "delai_paiement_convenu_jours": (0, None),
    "chiffre_affaires_keur": (0, None), "volume_annuel_keur": (0, None),
}
NUMERIQUES_SOURCE = list(PLAGES)


class FournisseurEntree(BaseModel):
    """Un fournisseur à scorer. Les valeurs brutes sont acceptées (« 54,2 % », « 1 200 k€ », « O », « oui »)."""
    model_config = ConfigDict(extra="forbid")

    fournisseur_id: str = Field(min_length=1, description="identifiant unique, ex. FOU-000001")
    categorie_achat: str = Field(min_length=1, description="catégorie du référentiel, ex. Matieres premieres")
    taille_fournisseur: Valeur = Field(None, description="TPE, PME, ETI ou GE")
    certifie_iso: Valeur = Field(None, description="Oui / Non (variantes acceptées : O, 1, oui…)")
    pays_siege: Valeur = Field(None, description="France, UE ou Hors-UE")
    region_siege: Valeur = Field(None, description="région française, si le siège est en France")
    sante_financiere_note: Valeur = Field(None, description="note de santé financière, de 0 à 100")
    chiffre_affaires_keur: Valeur = Field(None, description="chiffre d'affaires du fournisseur (k€)")
    anciennete_relation_ans: Valeur = Field(None, description="ancienneté de la relation (années)")
    retards_livraison_passes_pct: Valeur = Field(None, description="part des livraisons en retard (%)")
    taux_defaut_qualite_pct: Valeur = Field(None, description="taux de défauts qualité (%)")
    nb_litiges_12m: Valeur = Field(None, description="nombre de litiges sur 12 mois")
    note_audit_fournisseur: Valeur = Field(None, description="note d'audit, de 0 à 100")
    capacite_production: Valeur = Field(None, description="indice de capacité de production, de 0 à 100")
    nb_commandes_12m: Valeur = Field(None, description="nombre de commandes sur 12 mois")
    volume_annuel_keur: Valeur = Field(None, description="volume annuel d'achat (k€), au plus égal au CA")
    delai_paiement_convenu_jours: Valeur = Field(None, description="délai de paiement convenu (jours)")


CHAMPS_CONTRAT = list(FournisseurEntree.model_fields)


class DemandeScoring(BaseModel):
    """Fournisseurs à scorer (au moins un)."""
    fournisseurs: list[FournisseurEntree] = Field(min_length=1)


class FicheScoring(BaseModel):
    """Fiche de scoring d'un fournisseur (aide à la décision)."""
    rang: int = Field(description="ordre de traitement : niveau, puis priorité")
    fournisseur_id: str
    probabilite: float = Field(description="probabilité de risque de défaut, de 0 à 1")
    niveau: str = Field(description="Faible, Modéré (dès 0,25) ou Élevé (dès 0,50)")
    categorie_achat: str
    criticite: str = Field(description="criticité de la catégorie (référentiel)")
    priorite: float = Field(description="probabilité × poids de la criticité (1, 2, 3)")
    facteurs_principaux: str = Field(description="les variables qui augmentent le plus le score, avec leur valeur")
    donnees_manquantes: str = Field(description="variables absentes, remplacées par la médiane")
    version_modele: str
    version_parametres: str
    date_scoring: str = Field(description="date du scoring (AAAA-MM-JJ)")
    contestable_jusqu_au: str = Field(description="date limite de contestation par le fournisseur")


class ReponseScoring(BaseModel):
    avertissement: str
    version_api: str
    version_modele: str
    fiches: list[FicheScoring]


class Sante(BaseModel):
    statut: str
    version_api: str
    version_modele: str
    date_entrainement: str


app = FastAPI(title="Scoring du risque fournisseur", version=f"{VERSION_API}.0",
              description="Aide à la décision pour la revue de panel : la décision finale reste humaine.")
v1 = APIRouter(prefix="/v1")


@lru_cache
def artefact() -> dict:
    """Modèle chargé une seule fois, au premier appel."""
    return charger()


def erreurs_de_valeurs(brut: pd.DataFrame, prepare: pd.DataFrame) -> list[str]:
    """Valeurs présentes mais non convertibles en nombre, ou hors de leur plage (contrôle du contrat)."""
    erreurs = []
    prepare = prepare.set_index("fournisseur_id")
    for _, ligne in brut.iterrows():
        fid = ligne["fournisseur_id"]
        for champ in NUMERIQUES_SOURCE:
            brute, convertie = ligne.get(champ), prepare.at[fid, champ]
            if pd.notna(brute) and pd.isna(convertie):
                erreurs.append(f"{fid} : {champ} = « {brute} » n'est pas un nombre")
                continue
            mini, maxi = PLAGES[champ]
            if pd.notna(convertie) and ((mini is not None and convertie < mini) or (maxi is not None and convertie > maxi)):
                erreurs.append(f"{fid} : {champ} = {convertie} hors de la plage [{mini} ; {maxi if maxi is not None else '∞'}]")
        volume, ca = prepare.at[fid, "volume_annuel_keur"], prepare.at[fid, "chiffre_affaires_keur"]
        if pd.notna(volume) and pd.notna(ca) and volume > ca:
            erreurs.append(f"{fid} : volume d'achat supérieur au chiffre d'affaires")
    return erreurs


@v1.get("/sante", response_model=Sante)
def sante() -> Sante:
    """Vérifie que le service répond et indique les versions en service."""
    fiche = artefact()["fiche"]
    return Sante(statut="ok", version_api=VERSION_API, version_modele=fiche["version_modele"],
                 date_entrainement=fiche["date_entrainement"])


@app.exception_handler(RequestValidationError)
async def demande_hors_contrat(_: Request, erreur: RequestValidationError) -> JSONResponse:
    """Demande hors contrat : messages explicites (champ interdit avec son motif, champ inconnu, champ manquant)."""
    messages = []
    for e in erreur.errors():
        champ = str(e["loc"][-1])
        position = ".".join(map(str, e["loc"][1:-1]))
        if e["type"] == "extra_forbidden":
            motif = CHAMPS_INTERDITS.get(champ)
            messages.append(f"{position} : champ interdit : {champ} ({motif})" if motif else f"{position} : champ inconnu : {champ}")
        elif e["type"] == "missing":
            messages.append(f"{position} : champ obligatoire manquant : {champ}")
        else:
            messages.append(f"{position} : {champ} : {e['msg']}")
    return JSONResponse(status_code=422, content={"detail": messages})


@v1.post("/score", response_model=ReponseScoring)
def score(demande: DemandeScoring) -> ReponseScoring:
    """Score les fournisseurs reçus et renvoie leurs fiches, triées par niveau de risque puis par priorité."""
    brut = pd.DataFrame([f.model_dump() for f in demande.fournisseurs])
    if brut["fournisseur_id"].duplicated().any():
        raise HTTPException(status_code=422, detail=["identifiant fournisseur en double dans la demande"])
    try:
        erreurs = erreurs_de_valeurs(brut, preparer(brut, artefact()["referentiel"]))
        if erreurs:
            raise HTTPException(status_code=422, detail=erreurs)
        fiches = scorer(brut, artefact())
    except (KeyError, ValueError) as erreur:  # catégorie absente du référentiel…
        raise HTTPException(status_code=422, detail=[str(erreur)]) from erreur
    return ReponseScoring(avertissement=AVERTISSEMENT, version_api=VERSION_API,
                          version_modele=artefact()["fiche"]["version_modele"],
                          fiches=[FicheScoring(**f) for f in fiches.to_dict(orient="records")])


app.include_router(v1)

# Le contrat couvre toutes les variables sources utilisées par le modèle
assert set(VARIABLES_SOURCE) - {"localisation"} <= set(CHAMPS_CONTRAT), "contrat incomplet"
