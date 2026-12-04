"""Ajoute dans le notebook les liens vers le code utilisé (GitHub pour le projet, documentation pour les bibliothèques).

- Avant chaque cellule de code, la cellule Markdown reçoit une ligne « 🔗 Code utilisé » listant
  les fonctions, classes et constantes du projet (lien GitHub vers les lignes exactes) et les
  fonctions et classes de scikit-learn / SciPy (lien vers leur documentation officielle).
- Dans le texte, les mentions `fonction` ou `src/fichier.py` deviennent des liens.

Le script est idempotent : il retire les liens qu'il a posés avant de les recalculer. À relancer
après toute modification de `src/` (les numéros de ligne changent), avant chaque push.

Usage : python scripts/maj_liens_github.py
"""
import ast
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NOTEBOOK = ROOT / "notebooks" / "00_projet_IA_gestion_risque_fournisseur.ipynb"
DEPOT = "https://github.com/ISALLSYNC/Gestion_Risque_Fournisseurs"
BRANCHE = "main"
PREFIXE = "🔗 **Code utilisé** :"
DOCS = {
    "sklearn": "https://scikit-learn.org/stable/modules/generated/{chemin}.html",
    "scipy": "https://docs.scipy.org/doc/scipy/reference/generated/{chemin}.html",
}
# Fichiers du dépôt cités dans le texte (les données Bronze/Silver/Gold et l'énoncé ne sont pas versionnés).
FICHIERS = {
    "src/": f"{DEPOT}/tree/{BRANCHE}/src",
    "risque_fournisseur_complet.csv": f"{DEPOT}/blob/{BRANCHE}/data/raw/risque_fournisseur_complet.csv",
    "risque_fournisseur_echantillon.csv": f"{DEPOT}/blob/{BRANCHE}/data/raw/risque_fournisseur_echantillon.csv",
    "referentiel_categorie_achat.csv": f"{DEPOT}/blob/{BRANCHE}/data/raw/referentiel_categorie_achat.csv",
    "docs/dictionnaire_donnees.csv": f"{DEPOT}/blob/{BRANCHE}/docs/dictionnaire_donnees.csv",
    "models/model.joblib": f"{DEPOT}/blob/{BRANCHE}/models/model.joblib",
    "docs/schema_architecture_cible.py": f"{DEPOT}/blob/{BRANCHE}/docs/schema_architecture_cible.py",
    "docs/schema_livraison.py": f"{DEPOT}/blob/{BRANCHE}/docs/schema_livraison.py",
    "presentation/maquette/construire_maquette.py": f"{DEPOT}/blob/{BRANCHE}/presentation/maquette/construire_maquette.py",
    "docs/fiche_modele.md": f"{DEPOT}/blob/{BRANCHE}/docs/fiche_modele.md",
    "docs/guide_acheteur.md": f"{DEPOT}/blob/{BRANCHE}/docs/guide_acheteur.md",
    "pyproject.toml": f"{DEPOT}/blob/{BRANCHE}/pyproject.toml",
    "Dockerfile": f"{DEPOT}/blob/{BRANCHE}/Dockerfile",
    ".github/workflows/tests.yml": f"{DEPOT}/blob/{BRANCHE}/.github/workflows/tests.yml",
    ".python-version": f"{DEPOT}/blob/{BRANCHE}/.python-version",
    "requirements.txt": f"{DEPOT}/blob/{BRANCHE}/requirements.txt",
    "README.md": f"{DEPOT}/blob/{BRANCHE}/README.md",
}
# Classes de bibliothèques dont la documentation ne suit pas un modèle d'adresse commun
DOCS_PRECIS = {"fastapi.testclient.TestClient": "https://fastapi.tiangolo.com/tutorial/testing/"}
# Points d'accès de l'API cités dans le texte -> fonction qui les implémente (src/api.py)
ROUTES = {"GET /v1/sante": "sante", "POST /v1/score": "score"}


def index_du_projet() -> dict:
    """Nom -> (module, lien GitHub vers les lignes) pour les fonctions, classes et constantes de src/."""
    index = {}
    for f in sorted((ROOT / "src").glob("*.py")):
        FICHIERS[f"src/{f.name}"] = f"{DEPOT}/blob/{BRANCHE}/src/{f.name}"
        for n in ast.parse(f.read_text(encoding="utf-8")).body:
            noms = []
            if isinstance(n, (ast.FunctionDef, ast.ClassDef)):
                noms = [n.name]
            elif isinstance(n, ast.Assign):
                noms = [t.id for t in n.targets if isinstance(t, ast.Name)]
            for nom in noms:
                index[nom] = (f.stem, f"{DEPOT}/blob/{BRANCHE}/src/{f.name}#L{n.lineno}" + (f"-L{n.end_lineno}" if n.end_lineno > n.lineno else ""))
    return index


def retirer_liens(texte: str) -> str:
    """Retire la ligne « Code utilisé » et les liens posés par ce script (retour au texte d'origine)."""
    texte = re.sub(r"\n*" + re.escape(PREFIXE) + r"[^\n]*", "", texte)
    return re.sub(r"\[(`[^`\n]+`)\]\((?:" + re.escape(DEPOT) + r")[^)]*\)", r"\1", texte)


def noms_utilises(code: str) -> list:
    """Noms (variables et attributs du type config.X) apparaissant dans une cellule, dans l'ordre."""
    try:
        arbre = ast.parse(code)
    except SyntaxError:
        return re.findall(r"[A-Za-z_]\w*", code)
    noeuds = sorted((n for n in ast.walk(arbre) if isinstance(n, (ast.Name, ast.Attribute, ast.alias))),
                    key=lambda n: (getattr(n, "lineno", 0), getattr(n, "col_offset", 0)))
    noms = []
    for n in noeuds:
        if isinstance(n, ast.Name):
            noms.append(n.id)
        elif isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "config":
            noms.append(n.attr)
        elif isinstance(n, ast.alias):
            noms.append(n.asname or n.name)
    return noms


def main() -> None:
    projet = index_du_projet()
    nb = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
    importes = {}  # nom importé dans le notebook -> (libellé, lien)
    n_lignes = n_mentions = 0

    for i, cellule in enumerate(nb["cells"]):
        source = "".join(cellule["source"])
        if cellule["cell_type"] == "markdown":
            texte = retirer_liens(source)
            routes = {r: projet[f][1] for r, f in ROUTES.items() if f in projet}
            for nom, lien in sorted({**{k: v[1] for k, v in projet.items()}, **FICHIERS, **routes}.items(),
                                    key=lambda kv: -len(kv[0])):
                motif = r"(?<!\[)`" + re.escape(nom) + r"(\(\))?`(?!\])"
                texte, n = re.subn(motif, lambda m: f"[{m.group(0)}]({lien})", texte)
                n_mentions += n
            cellule["source"] = texte.splitlines(keepends=True)
            continue

        # Cellule de code : enregistrer les imports, puis lister ce qu'elle utilise.
        try:
            arbre = ast.parse(source)
        except SyntaxError:
            arbre = ast.Module(body=[], type_ignores=[])
        for n in ast.walk(arbre):
            if isinstance(n, ast.ImportFrom) and n.module:
                racine = n.module.split(".")[0]
                for a in n.names:
                    nom = a.asname or a.name
                    if n.module.startswith("src.") and a.name in projet:
                        importes[nom] = projet[a.name][1]
                    elif n.module == "src" and a.name == "config":
                        importes["config"] = FICHIERS["src/config.py"]
                    elif f"{n.module}.{a.name}" in DOCS_PRECIS:
                        importes[nom] = DOCS_PRECIS[f"{n.module}.{a.name}"]
                    elif racine in DOCS:
                        importes[nom] = DOCS[racine].format(chemin=f"{n.module}.{a.name}")
        liens = {}
        for nom in noms_utilises(source):
            if nom in importes:
                liens.setdefault(nom, importes[nom])
            elif nom in projet and "config" in importes and re.search(rf"\bconfig\.{nom}\b", source):
                liens.setdefault(f"config.{nom}", projet[nom][1])
        if any(k.startswith("config.") for k in liens):
            liens.pop("config", None)  # config.X suffit
        if liens and i > 0 and nb["cells"][i - 1]["cell_type"] == "markdown":
            precedente = nb["cells"][i - 1]
            ligne = PREFIXE + " " + ", ".join(f"[`{nom}`]({lien})" for nom, lien in liens.items())
            precedente["source"] = ("".join(precedente["source"]).rstrip("\n")
                                    + "\n\n" + ligne).splitlines(keepends=True)
            n_lignes += 1

    NOTEBOOK.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{n_lignes} lignes « Code utilisé », {n_mentions} mentions du texte transformées en liens")


if __name__ == "__main__":
    main()
