"""Maquette de l'interface acheteur (portefeuille et fiche fournisseur), alimentée par le vrai modèle.

Les 50 fournisseurs du fichier échantillon sont scorés par le modèle sérialisé (models/model.joblib), avec
la même chaîne que l'API (src/scoring.py), et présentés comme le portefeuille d'un acheteur. Le délai de
livraison est estimé par le modèle Ridge de la section 12.6, avec la marge de sécurité selon la criticité.
Sortie : une page HTML autonome (presentation/maquette/interface_acheteur.html), puis des captures d'écran
pour la présentation (presentation/img/maquette_*.png), prises avec Microsoft Edge sans interface.

Usage (environnement du projet) : python presentation/maquette/construire_maquette.py
"""
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from src import config  # noqa: E402
from src.bronze import list_versions, load_bronze  # noqa: E402
from src.gold import CIBLE_REGRESSION, VARIABLES_MODELE, load_gold  # noqa: E402
from src.regression import marge_securite, predictions_hors_pli, regler_ridge  # noqa: E402
from src.scoring import LIBELLES, charger, contributions, formater_valeur, preparer, scorer  # noqa: E402

ICI = Path(__file__).resolve().parent
PAGE = ICI / "interface_acheteur.html"
EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")
CRITICITE = {"Elevee": "Élevée", "Moyenne": "Moyenne", "Faible": "Faible"}
FICHE_EXEMPLE = "FOU-001840"  # niveau Élevé, avec une donnée manquante : montre tous les éléments de la fiche


def donnees() -> dict:
    artefact = charger()
    echantillon = load_bronze("echantillon")
    jour = date.today()
    fiches = scorer(echantillon, artefact, date_scoring=jour)
    prepare = preparer(echantillon, artefact["referentiel"]).drop_duplicates("fournisseur_id").set_index("fournisseur_id")
    contrib = contributions(artefact["modele"], prepare[VARIABLES_MODELE])
    contrib.index = prepare.index

    # Délai de livraison : modèle Ridge (12.6) et marges de sécurité calculées sur le train (hors pli)
    train, _ = load_gold(list_versions()[-1].name)
    reglage = regler_ridge(train[VARIABLES_MODELE], train[CIBLE_REGRESSION])
    hors_pli = predictions_hors_pli(reglage["modele"], train[VARIABLES_MODELE], train[CIBLE_REGRESSION])
    marges = {c: marge_securite(train[CIBLE_REGRESSION], hors_pli, n) for c, n in config.NIVEAU_SECURITE_DELAI.items()}
    modele_delai = reglage["modele"].fit(train[VARIABLES_MODELE], train[CIBLE_REGRESSION])
    delais = dict(zip(prepare.index, np.clip(modele_delai.predict(prepare[VARIABLES_MODELE]), 1, 120)))

    lignes = []
    for f in fiches.to_dict(orient="records"):
        fid = f["fournisseur_id"]
        c = contrib.loc[fid]
        principales = c.reindex(c.abs().sort_values(ascending=False).index[:7])
        barres = [{"libelle": LIBELLES.get(v, v), "valeur": formater_valeur(prepare.at[fid, v]), "contribution": round(float(x), 3)}
                  for v, x in principales.items()]
        barres.append({"libelle": f"Autres variables ({len(c) - len(principales)})", "valeur": "",
                       "contribution": round(float(c.drop(principales.index).sum()), 3)})
        crit = f["criticite"]
        lignes.append({
            "id": fid, "rang": f["rang"], "probabilite": f["probabilite"], "niveau": f["niveau"],
            "categorie": f["categorie_achat"], "criticite": CRITICITE[crit], "priorite": f["priorite"],
            "facteurs": f["facteurs_principaux"], "manquantes": f["donnees_manquantes"],
            "taille": str(prepare.at[fid, "taille_fournisseur"]), "localisation": str(prepare.at[fid, "localisation"]),
            "contributions": barres, "delai": round(float(delais[fid])), "marge": round(marges[crit]),
            "securite": round(config.NIVEAU_SECURITE_DELAI[crit] * 100),
            "version_modele": f["version_modele"], "version_parametres": f["version_parametres"],
            "date": jour.strftime("%d/%m/%Y"),
            "contestable": date.fromisoformat(f["contestable_jusqu_au"]).strftime("%d/%m/%Y"),
        })
    return {"fournisseurs": lignes, "date": jour.strftime("%d/%m/%Y"),
            "seuils": {"modere": config.SEUIL_MODERE, "eleve": config.SEUIL_ELEVE}}


GABARIT = r"""<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>SRM · Risque fournisseurs</title>
<style>
  :root { --nuit:#1B2A41; --encre:#1F2937; --gris:#5B6575; --carte:#F1F4F8; --ligne:#E2E7EE; --ambre:#C25E00;
          --ambre-clair:#FDEBD3; --eleve:#B4232A; --eleve-clair:#FBE3E4; --modere:#B45309; --modere-clair:#FDEBD3;
          --faible:#2F7D57; --faible-clair:#DDF2E7; --bleu:#3F6FB5; --rouge:#C44E52; }
  * { box-sizing:border-box; }
  body { margin:0; font-family:Calibri, "Segoe UI", Arial, sans-serif; color:var(--encre); background:#F7F9FB; font-size:15px; }
  header { background:var(--nuit); color:#fff; padding:14px 28px; display:flex; align-items:center; gap:24px; }
  header .marque { font-weight:700; font-size:18px; }
  header nav { display:flex; gap:18px; color:#C9D6EA; font-size:14px; }
  header nav b { color:#fff; border-bottom:2px solid #F5A623; padding-bottom:2px; }
  header .utilisateur { margin-left:auto; color:#C9D6EA; font-size:14px; }
  .bandeau { background:var(--ambre-clair); color:#7A3B00; padding:8px 28px; font-size:13px; }
  main { padding:22px 28px 30px; max-width:1400px; margin:0 auto; }
  h1 { font-family:Cambria, Georgia, serif; color:var(--nuit); margin:0 0 4px; font-size:26px; }
  .sous-titre { color:var(--gris); margin-bottom:18px; font-size:14px; }
  .kpis { display:grid; grid-template-columns:repeat(4, 1fr); gap:16px; margin-bottom:20px; }
  .kpi { background:#fff; border:1px solid var(--ligne); border-radius:10px; padding:14px 18px; }
  .kpi .v { font-family:Cambria, Georgia, serif; font-size:32px; font-weight:700; color:var(--nuit); }
  .kpi .l { color:var(--gris); font-size:13px; }
  .kpi.eleve .v { color:var(--eleve); } .kpi.modere .v { color:var(--modere); } .kpi.manque .v { color:var(--ambre); }
  .files { display:grid; grid-template-columns:1fr 1fr; gap:18px; }
  .file { background:#fff; border:1px solid var(--ligne); border-radius:10px; overflow:hidden; }
  .file h2 { margin:0; padding:12px 16px; font-size:16px; display:flex; align-items:center; gap:10px; border-bottom:1px solid var(--ligne); }
  .file h2 small { color:var(--gris); font-weight:400; margin-left:auto; font-size:13px; }
  table { width:100%; border-collapse:collapse; }
  th { text-align:left; font-size:12px; color:var(--gris); font-weight:600; padding:8px 12px; background:var(--carte); }
  td { padding:9px 12px; border-top:1px solid var(--ligne); font-size:14px; }
  tbody tr { cursor:pointer; } tbody tr:hover { background:#F4F7FB; }
  .num { text-align:right; font-variant-numeric:tabular-nums; }
  .pastille { display:inline-block; padding:2px 10px; border-radius:999px; font-size:12px; font-weight:700; }
  .p-Élevé { background:var(--eleve-clair); color:var(--eleve); } .p-Modéré { background:var(--modere-clair); color:var(--modere); }
  .p-Faible { background:var(--faible-clair); color:var(--faible); }
  .manque { color:var(--ambre); font-weight:700; }
  .faibles { margin-top:18px; color:var(--gris); font-size:14px; }
  /* Fiche */
  #fiche { display:none; }
  .retour { color:var(--bleu); cursor:pointer; font-size:14px; margin-bottom:10px; display:inline-block; }
  .entete-fiche { display:flex; align-items:center; gap:16px; margin-bottom:6px; }
  .grille { display:grid; grid-template-columns:1.05fr 1fr; gap:18px; margin-top:16px; }
  .bloc { background:#fff; border:1px solid var(--ligne); border-radius:10px; padding:16px 18px; }
  .bloc h3 { margin:0 0 10px; font-size:15px; color:var(--nuit); }
  .score { display:flex; gap:24px; align-items:flex-end; }
  .score .grand { font-family:Cambria, Georgia, serif; font-size:44px; font-weight:700; line-height:1; }
  .jauge { height:10px; border-radius:5px; background:linear-gradient(90deg, var(--faible-clair) 0 25%, var(--modere-clair) 25% 50%, var(--eleve-clair) 50% 100%); position:relative; margin:14px 0 4px; }
  .jauge i { position:absolute; top:-5px; width:4px; height:20px; background:var(--nuit); border-radius:2px; }
  .reperes { display:flex; justify-content:space-between; font-size:11px; color:var(--gris); }
  .ligne-info { display:flex; justify-content:space-between; padding:5px 0; border-bottom:1px dashed var(--ligne); font-size:14px; }
  .ligne-info span:first-child { color:var(--gris); }
  .barre { display:grid; grid-template-columns:230px 1fr 52px; align-items:center; gap:8px; margin:5px 0; font-size:13px; }
  .barre .axe { position:relative; height:16px; }
  .barre .axe::before { content:""; position:absolute; left:50%; top:-3px; bottom:-3px; border-left:1px solid #9AA4B2; }
  .barre .axe b { position:absolute; top:2px; height:12px; border-radius:2px; }
  .aide { background:var(--carte); border-radius:8px; padding:10px 12px; font-size:13px; color:var(--gris); margin-top:10px; }
  .alerte { background:var(--ambre-clair); border-radius:8px; padding:10px 12px; font-size:14px; margin-top:8px; }
  .boutons { display:flex; flex-wrap:wrap; gap:8px; margin-top:8px; }
  .btn { border:1px solid var(--nuit); background:#fff; color:var(--nuit); padding:7px 12px; border-radius:6px; font-size:13px; font-family:inherit; }
  .btn.principal { background:var(--nuit); color:#fff; }
  .btn:disabled { opacity:.45; }
  label { display:block; font-size:13px; color:var(--gris); margin:8px 0 4px; }
  select, textarea { width:100%; font-family:inherit; font-size:13px; padding:6px; border:1px solid var(--ligne); border-radius:6px; }
  textarea { height:48px; resize:none; }
  .pied { font-size:12px; color:var(--gris); margin-top:14px; }
</style>
</head>
<body>
<header>
  <div class="marque">SRM · Achats</div>
  <nav><span>Fournisseurs</span><span>Contrats</span><span>Commandes</span><b>Risque fournisseurs</b></nav>
  <div class="utilisateur">Acheteur · portefeuille de démonstration</div>
</header>
<div class="bandeau">Maquette — données de démonstration : les 50 fournisseurs du fichier échantillon, scorés par le modèle du projet (version 1.0). Aide à la décision : la décision finale revient à l'acheteur.</div>
<main>
  <section id="portefeuille">
    <h1>Mon portefeuille</h1>
    <div class="sous-titre" id="st"></div>
    <div class="kpis" id="kpis"></div>
    <div class="files">
      <div class="file"><h2><span class="pastille p-Élevé">Élevé</span> Actions lourdes <small>audit, double sourcing, garanties</small></h2>
        <table><thead><tr><th>Fournisseur</th><th>Catégorie</th><th>Criticité</th><th class="num">Probabilité</th><th class="num">Priorité</th><th></th></tr></thead><tbody id="file-Élevé"></tbody></table></div>
      <div class="file"><h2><span class="pastille p-Modéré">Modéré</span> Surveillance légère <small>suivi, point à la revue</small></h2>
        <table><thead><tr><th>Fournisseur</th><th>Catégorie</th><th>Criticité</th><th class="num">Probabilité</th><th class="num">Priorité</th><th></th></tr></thead><tbody id="file-Modéré"></tbody></table></div>
    </div>
    <div class="faibles" id="faibles"></div>
  </section>

  <section id="fiche"></section>
</main>
<script>
const D = __DONNEES__;
const fmt = (x, d=2) => x.toLocaleString("fr-FR", {minimumFractionDigits:d, maximumFractionDigits:d});
const parId = Object.fromEntries(D.fournisseurs.map(f => [f.id, f]));

function portefeuille() {
  const F = D.fournisseurs, n = k => F.filter(f => f.niveau === k).length;
  document.getElementById("st").textContent = `Scoring du ${D.date} · ${F.length} fournisseurs · files triées par niveau puis par priorité (probabilité × criticité)`;
  const manque = F.filter(f => f.manquantes !== "aucune").length;
  document.getElementById("kpis").innerHTML = [
    ["", F.length, "fournisseurs suivis"], ["eleve", n("Élevé"), "en niveau Élevé : actions lourdes"],
    ["modere", n("Modéré"), "en niveau Modéré : surveillance"], ["manque", manque, "fiches avec des données à compléter"]]
    .map(([c, v, l]) => `<div class="kpi ${c}"><div class="v">${v}</div><div class="l">${l}</div></div>`).join("");
  for (const niv of ["Élevé", "Modéré"]) {
    document.getElementById("file-" + niv).innerHTML = F.filter(f => f.niveau === niv).map(f => `
      <tr onclick="location.hash='${f.id}'"><td><b>${f.id}</b></td><td>${f.categorie}</td><td>${f.criticite}</td>
      <td class="num">${fmt(f.probabilite)}</td><td class="num"><b>${fmt(f.priorite)}</b></td>
      <td>${f.manquantes !== "aucune" ? '<span class="manque" title="Données manquantes">⚠ données</span>' : ""}</td></tr>`).join("");
  }
  document.getElementById("faibles").textContent = `${n("Faible")} fournisseurs en niveau Faible : suivi normal, réexaminés à la revue annuelle (et signalés si leur niveau change au batch mensuel).`;
}

function fiche(f) {
  const max = Math.max(...f.contributions.map(c => Math.abs(c.contribution)));
  const barres = f.contributions.map(c => {
    const w = 50 * Math.abs(c.contribution) / max, pos = c.contribution > 0;
    return `<div class="barre"><span>${c.libelle}${c.valeur ? " : <b>" + c.valeur.replace(".", ",") + "</b>" : ""}</span>
      <span class="axe"><b style="${pos ? "left:50%" : "right:50%"};width:${w}%;background:${c.libelle.startsWith("Autres") ? "#BFBFBF" : pos ? "var(--rouge)" : "var(--bleu)"}"></b></span>
      <span class="num">${c.contribution > 0 ? "+" : ""}${fmt(c.contribution)}</span></div>`;
  }).join("");
  const actions = f.niveau === "Élevé" ? ["Planifier un audit", "Étudier un double sourcing", "Demander des garanties"]
                : f.niveau === "Modéré" ? ["Mettre sous surveillance", "Point à la prochaine revue"] : ["Suivi normal"];
  document.getElementById("fiche").innerHTML = `
    <span class="retour" onclick="location.hash=''">← Mon portefeuille</span>
    <div class="entete-fiche"><h1>${f.id}</h1><span class="pastille p-${f.niveau}">${f.niveau}</span></div>
    <div class="sous-titre">${f.categorie} · criticité ${f.criticite} · ${f.taille} · ${f.localisation}</div>
    <div class="grille">
      <div>
        <div class="bloc"><h3>Score de risque</h3>
          <div class="score"><div><div class="grand">${fmt(f.probabilite)}</div><div class="l">probabilité de risque</div></div>
            <div><div class="grand" style="font-size:30px">${fmt(f.priorite)}</div><div class="l">priorité (× criticité)</div></div></div>
          <div class="jauge"><i style="left:calc(${f.probabilite * 100}% - 2px)"></i></div>
          <div class="reperes"><span>0</span><span>Modéré dès 0,25</span><span>Élevé dès 0,50</span><span>1</span></div>
          <div class="aide">Aide à la décision : ce score hiérarchise le panel. Vous décidez, après examen du contexte et échange avec le fournisseur.</div>
        </div>
        <div class="bloc" style="margin-top:16px"><h3>Pourquoi ce score ?</h3>
          <div class="l" style="font-size:12px;color:var(--gris);margin-bottom:6px">Rouge : augmente le risque · bleu : le diminue (par rapport au fournisseur moyen)</div>
          ${barres}
          ${f.manquantes !== "aucune" ? `<div class="alerte"><b>Données manquantes :</b> ${f.manquantes} (remplacées par la médiane). Score moins fiable.
            <div class="boutons"><button class="btn principal">Demander la donnée au fournisseur</button></div></div>` : ""}
        </div>
      </div>
      <div>
        <div class="bloc"><h3>Actions possibles</h3>
          <div class="boutons">${actions.map(a => `<button class="btn">${a}</button>`).join("")}</div>
          <h3 style="margin-top:16px">Délai de livraison estimé</h3>
          <div class="ligne-info"><span>Délai estimé</span><span><b>${f.delai} jours</b></span></div>
          <div class="ligne-info"><span>À prévoir (sécurité ${f.securite} %, criticité ${f.criticite})</span><span><b>${f.delai + f.marge} jours</b> (+ ${f.marge})</span></div>
          <div class="aide">Estimation à ± 12 jours en moyenne : pour planifier, jamais pour sanctionner.</div>
        </div>
        <div class="bloc" style="margin-top:16px"><h3>Votre retour</h3>
          <label>Cette alerte vous paraît-elle justifiée ?</label>
          <select><option>— choisir —</option><option>Oui</option><option>Non : fournisseur rattaché à un groupe solide</option><option>Non : situation déjà connue et traitée</option><option>Non : donnée erronée (à corriger à la source)</option><option>Autre motif</option></select>
          <label>Action engagée</label>
          <select><option>— choisir —</option><option>Aucune</option><option>Surveillance</option><option>Audit</option><option>Double sourcing</option><option>Garanties</option></select>
          <label>Information complémentaire (pays exact, contexte, actualité…)</label><textarea></textarea>
          <div class="boutons"><button class="btn principal">Enregistrer le retour</button></div>
        </div>
        <div class="pied">Modèle ${f.version_modele} · paramètres ${f.version_parametres} · scoring du ${f.date} · contestable par le fournisseur jusqu'au ${f.contestable}</div>
      </div>
    </div>`;
}

function afficher() {
  const f = parId[decodeURIComponent(location.hash.slice(1))];
  document.getElementById("portefeuille").style.display = f ? "none" : "block";
  document.getElementById("fiche").style.display = f ? "block" : "none";
  if (f) fiche(f);
  window.scrollTo(0, 0);
}
portefeuille();
window.addEventListener("hashchange", afficher);
afficher();
</script>
</body>
</html>
"""


def captures() -> None:
    """Captures d'écran pour la présentation : portefeuille et fiche du fournisseur le plus prioritaire."""
    if not EDGE.exists():
        print("Edge introuvable : captures non réalisées")
        return
    for nom, ancre, hauteur in [("maquette_portefeuille.png", "", 720), ("maquette_fiche.png", "#" + FICHE_EXEMPLE, 800)]:
        sortie = ROOT / "presentation" / "img" / nom
        subprocess.run([str(EDGE), "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--screenshot={sortie}",
                        f"--window-size=1440,{hauteur}", "--force-device-scale-factor=1.5", PAGE.as_uri() + ancre],
                       check=True, capture_output=True, timeout=120)
        print("capture :", sortie.relative_to(ROOT))


if __name__ == "__main__":
    GABARIT_DONNEES = json.dumps(donnees(), ensure_ascii=False)
    PAGE.write_text(GABARIT.replace("__DONNEES__", GABARIT_DONNEES), encoding="utf-8")
    print("page :", PAGE.relative_to(ROOT))
    captures()
