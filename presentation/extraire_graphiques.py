"""Extrait du notebook exécuté les graphiques utilisés dans la présentation (presentation/img/).

Les graphiques sont repris tels que le notebook les a produits : la présentation montre exactement
les mêmes résultats. À relancer après toute réexécution du notebook.

Usage : python presentation/extraire_graphiques.py
"""
import base64
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "notebooks" / "00_projet_IA_gestion_risque_fournisseur.ipynb"
SORTIE = ROOT / "presentation" / "img"

# identifiant de cellule du notebook -> nom du fichier image
GRAPHIQUES = {
    "fuite_auc": "fuite_auc.png",
    "s8_comp": "comparaison_modeles.png",
    "s93_code": "resistance_manquants.png",
    "s96_cout": "cout_seuil.png",
    "s121b": "roc_pr_test.png",
    "s122": "matrices_confusion.png",
    "s123": "importance_permutation.png",
    "s102c": "contributions_fournisseur.png",
    "s124": "equite_taille.png",
    "s125": "ruptures_anticipees.png",
    "s126b": "delai_predit_reel.png",
    "s132": "derive_secteurs.png",
    "expl_num": "eda_numeriques.png",
    "expl_cat": "eda_categorielles.png",
    "s94_graphe": "homogeneite_groupes.png",
}
SCHEMAS = ["schema_mise_en_place.png", "schema_architecture_cible.png", "schema_livraison.png"]


def main() -> None:
    SORTIE.mkdir(parents=True, exist_ok=True)
    cellules = {c.get("id"): c for c in json.loads(NOTEBOOK.read_text(encoding="utf-8"))["cells"]}
    for cid, nom in GRAPHIQUES.items():
        images = [o["data"]["image/png"] for o in cellules[cid].get("outputs", []) if "image/png" in o.get("data", {})]
        if not images:
            raise ValueError(f"Aucun graphique dans la cellule {cid} : exécuter le notebook d'abord")
        (SORTIE / nom).write_bytes(base64.b64decode(images[-1]))
    for nom in SCHEMAS:
        shutil.copyfile(ROOT / "docs" / nom, SORTIE / nom)
    print(f"{len(GRAPHIQUES) + len(SCHEMAS)} images dans {SORTIE.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
