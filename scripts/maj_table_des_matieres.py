"""Génère la table des matières du notebook à partir de ses titres (sections ## et sous-parties ###).

- Chaque titre numéroté (et chaque sous-partie ###) reçoit une ancre explicite (<a id="..."></a>),
  placée sur la ligne précédente et suivie d'une ligne vide, pour que les liens fonctionnent dans
  Jupyter et VS Code sans altérer l'affichage du titre.
- La table est écrite dans la cellule d'identifiant `table_des_matieres`, créée si besoin juste
  avant la section 1. Le script est idempotent : à relancer après tout ajout ou changement de titre.

Usage : python scripts/maj_table_des_matieres.py
"""
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "notebooks" / "00_projet_IA_gestion_risque_fournisseur.ipynb"
ID_CELLULE = "table_des_matieres"
ANCRE = re.compile(r'^<a id="[^"]*"></a>\n\n?', re.M)
TITRE = re.compile(r"^(##|###) (.+)$")


def ancre(titre: str) -> str:
    """Identifiant stable : numéro de section s'il existe (s6-3), sinon titre simplifié."""
    numero = re.match(r"(\d+)(?:\.(\d+))?", titre)
    if numero:
        return "s" + numero.group(1) + (f"-{numero.group(2)}" if numero.group(2) else "")
    simple = unicodedata.normalize("NFKD", titre).encode("ascii", "ignore").decode()
    return "s-" + re.sub(r"[^a-z0-9]+", "-", simple.lower()).strip("-")


def main() -> None:
    nb = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
    nb["cells"] = [c for c in nb["cells"] if c.get("id") != ID_CELLULE]
    entrees, dans_plan = [], False
    for cellule in nb["cells"]:
        if cellule["cell_type"] != "markdown":
            continue
        lignes = ANCRE.sub("", "".join(cellule["source"])).split("\n")
        sortie = []
        for ligne in lignes:
            m = TITRE.match(ligne)
            if m:
                niveau, titre = len(m.group(1)), m.group(2).strip()
                numerote = re.match(r"\d+\.", titre)
                if niveau == 2 and numerote:
                    dans_plan = True
                # titres retenus : sections numérotées et sous-parties ; pas les titres décoratifs de la page de garde
                if dans_plan and (numerote or niveau == 3):
                    identifiant = ancre(titre)
                    sortie += [f'<a id="{identifiant}"></a>', ""]
                    titre_court = re.sub(r"\s*\[C\d\]$", "", titre)  # retire le repère de compétence [C3]
                    entrees.append(("" if niveau == 2 else "    ") + f"- [{titre_court}](#{identifiant})")
            sortie.append(ligne)
        cellule["source"] = "\n".join(sortie).splitlines(keepends=True)

    table = ("**Table des matières**\n\n*Cliquer sur un titre pour y accéder. Les sections 2 à 13 se terminent "
             "par leur journal de bord.*\n\n" + "\n".join(entrees))
    position = next(i for i, c in enumerate(nb["cells"])
                    if c["cell_type"] == "markdown" and re.search(r"^## 1\. ", "".join(c["source"]), re.M))
    nb["cells"].insert(position, {"cell_type": "markdown", "id": ID_CELLULE, "metadata": {},
                                  "source": table.splitlines(keepends=True)})
    NOTEBOOK.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"Table des matières : {len(entrees)} entrées")


if __name__ == "__main__":
    main()
