"""Construit le support de soutenance (presentation/presentation_risque_fournisseur.pptx).

Chaque diapositive porte un message, le repère des compétences du référentiel qu'elle démontre,
son numéro et des notes d'orateur. Les graphiques viennent du notebook exécuté
(python presentation/extraire_graphiques.py).

Usage : python presentation/construire_presentation.py [chemin_de_sortie.pptx]
"""
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ICI = Path(__file__).resolve().parent
IMG = ICI / "img"
import sys

SORTIE = Path(sys.argv[1]) if len(sys.argv) > 1 else ICI / "presentation_risque_fournisseur.pptx"

# Palette : bleu nuit dominant, ambre (le risque) en accent
NUIT = RGBColor(0x1B, 0x2A, 0x41)
ENCRE = RGBColor(0x1F, 0x29, 0x37)
GRIS = RGBColor(0x5B, 0x65, 0x75)
FOND_CARTE = RGBColor(0xF1, 0xF4, 0xF8)
AMBRE = RGBColor(0xC2, 0x5E, 0x00)
AMBRE_CLAIR = RGBColor(0xFD, 0xEB, 0xD3)
AMBRE_VIF = RGBColor(0xF5, 0xA6, 0x23)
BLANC = RGBColor(0xFF, 0xFF, 0xFF)
BLEU_GLACE = RGBColor(0xC9, 0xD6, 0xEA)
TITRE, CORPS = "Cambria", "Calibri"
LARGEUR, HAUTEUR = 13.333, 7.5
N_PRINCIPALES = 27

COMPETENCES = {
    "C1": "Identifier les données", "C2": "Éthique et conformité", "C3": "Préparer les données",
    "C4": "Choisir un modèle", "C5": "Entraîner le modèle", "C6": "Implémenter la solution",
    "C7": "Architecture cible", "C8": "Mesurer performance et impacts", "C9": "Amélioration continue",
}

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(LARGEUR), Inches(HAUTEUR)
VIDE = prs.slide_layouts[6]


# ---------------------------------------------------------------- outils de mise en page
def texte(slide, x, y, w, h, contenu, taille=16, couleur=ENCRE, gras=False, police=CORPS, align=PP_ALIGN.LEFT,
          ancre=MSO_ANCHOR.TOP, italique=False, puces=False, espace_apres=6):
    """Zone de texte ; `contenu` est une chaîne ou une liste de paragraphes (chaîne ou liste de fragments
    (texte, {options}))."""
    zone = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    cadre = zone.text_frame
    cadre.word_wrap = True
    cadre.vertical_anchor = ancre
    for m in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(cadre, m, 0)
    paragraphes = contenu if isinstance(contenu, list) else [contenu]
    for i, para in enumerate(paragraphes):
        p = cadre.paragraphs[0] if i == 0 else cadre.add_paragraph()
        p.alignment = align
        p.space_after = Pt(espace_apres)
        if puces:
            pPr = p._p.get_or_add_pPr()
            pPr.set("marL", str(Inches(0.22)))
            pPr.set("indent", str(-Inches(0.22)))
            bu = pPr.makeelement(qn("a:buChar"), {"char": "•"})
            pPr.append(bu)
        fragments = para if isinstance(para, list) else [(para, {})]
        for frag, opts in fragments:
            r = p.add_run()
            r.text = frag
            f = r.font
            f.name = opts.get("police", police)
            f.size = Pt(opts.get("taille", taille))
            f.bold = opts.get("gras", gras)
            f.italic = opts.get("italique", italique)
            f.color.rgb = opts.get("couleur", couleur)
    return zone


def forme(slide, x, y, w, h, fond, arrondi=True, bord=None):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if arrondi else MSO_SHAPE.RECTANGLE,
                               Inches(x), Inches(y), Inches(w), Inches(h))
    if arrondi:
        s.adjustments[0] = 0.08
    s.fill.solid()
    s.fill.fore_color.rgb = fond
    if bord is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = bord
        s.line.width = Pt(1)
    s.shadow.inherit = False
    return s


def image(slide, nom, x, y, w, h):
    """Image centrée dans la zone (x, y, w, h), proportions conservées."""
    largeur, hauteur = Image.open(IMG / nom).size
    echelle = min(w / largeur, h / hauteur)
    lw, lh = largeur * echelle, hauteur * echelle
    return slide.shapes.add_picture(str(IMG / nom), Inches(x + (w - lw) / 2), Inches(y + (h - lh) / 2),
                                    Inches(lw), Inches(lh))


def fond_sombre(slide):
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = NUIT


def numero(slide, libelle, sombre=False):
    texte(slide, LARGEUR - 1.6, HAUTEUR - 0.45, 1.1, 0.3, libelle, taille=11, couleur=BLEU_GLACE if sombre else GRIS,
          align=PP_ALIGN.RIGHT)
    if not sombre:
        texte(slide, 0.6, HAUTEUR - 0.45, 6, 0.3, "Gestion du risque fournisseur · Ismael SALL", taille=10, couleur=GRIS)


def pastilles(slide, codes, sombre=False):
    """Repères de compétences (code et intitulé court), alignés à gauche au-dessus du titre."""
    x = 0.6
    for code in codes:
        libelle = f"{code} · {COMPETENCES[code]}" if code in COMPETENCES else code
        w = 0.25 + 0.083 * len(libelle)
        p = forme(slide, x, 0.35, w, 0.36, AMBRE_CLAIR)
        p.adjustments[0] = 0.5
        texte(slide, x, 0.35, w, 0.36, libelle, taille=11, couleur=AMBRE, gras=True, align=PP_ALIGN.CENTER,
              ancre=MSO_ANCHOR.MIDDLE)
        x += w + 0.15


COMPTEUR = {"principal": 0, "reserve": 0}
REPERES = {}   # compétence -> numéros des diapositives principales qui la démontrent
ETAPES = {}    # étape du plan annoncé (1 à 5) -> numéros des diapositives
ETAPE = {"courante": None}
RESERVES = []  # (libellé, position dans le fichier, titre)


def _contenu(titre, codes, libelle, notes):
    s = prs.slides.add_slide(VIDE)
    pastilles(s, codes)
    texte(s, 0.6, 0.85, LARGEUR - 1.2, 0.9, titre, taille=30, couleur=NUIT, gras=True, police=TITRE,
          ancre=MSO_ANCHOR.TOP)
    numero(s, libelle)
    s.notes_slide.notes_text_frame.text = notes
    return s


def diapo(titre, codes, notes):
    """Diapositive principale, numérotée automatiquement ; ses compétences alimentent le fil conducteur."""
    COMPTEUR["principal"] += 1
    n = COMPTEUR["principal"]
    for code in codes:
        if code in COMPETENCES:
            REPERES.setdefault(code, []).append(n)
    if ETAPE["courante"]:
        ETAPES.setdefault(ETAPE["courante"], []).append(n)
    return _contenu(titre, codes, f"{n} / {N_PRINCIPALES}", notes)


def reserve(titre, codes, notes):
    """Diapositive de réserve (A1, A2…), pour les questions du jury."""
    COMPTEUR["reserve"] += 1
    libelle = f"A{COMPTEUR['reserve']}"
    RESERVES.append((libelle, len(prs.slides) + 1, titre))
    return _contenu(f"Réserve : {titre}", codes, libelle, notes)


def carte(slide, x, y, w, h, titre, corps, taille=14, fond=FOND_CARTE, couleur_titre=NUIT):
    forme(slide, x, y, w, h, fond)
    texte(slide, x + 0.2, y + 0.15, w - 0.4, 0.4, titre, taille=16, couleur=couleur_titre, gras=True)
    texte(slide, x + 0.2, y + 0.6, w - 0.4, h - 0.7, corps, taille=taille, couleur=ENCRE, espace_apres=4)


def chiffre(slide, x, y, w, valeur, libelle, couleur=AMBRE):
    texte(slide, x, y, w, 0.75, valeur, taille=40, couleur=couleur, gras=True, police=TITRE)
    texte(slide, x, y + 0.8, w, 0.6, libelle, taille=13, couleur=GRIS)


def puces(slide, x, y, w, h, lignes, taille=16):
    return texte(slide, x, y, w, h, lignes, taille=taille, puces=True, espace_apres=8)


G = lambda t: (t, {"gras": True})  # fragment en gras
N = lambda t: (t, {})               # fragment normal
B = lambda t: (t, {"couleur": BLANC})  # fragment blanc (fond sombre)


def mon_choix(slide, choix, ecarte, pourquoi, y=6.1):
    """Encadré « Mon choix » : la décision personnelle du candidat, l'alternative écartée et la raison."""
    forme(slide, 0.6, y, 12.1, 0.72, AMBRE_CLAIR)
    texte(slide, 0.8, y, 11.7, 0.72, [[("Mon choix : ", {"gras": True, "couleur": AMBRE}), (choix, {"gras": True}),
                                       ("  ·  Écarté : ", {"gras": True, "couleur": AMBRE}), (ecarte, {}),
                                       ("  ·  Pourquoi : ", {"gras": True, "couleur": AMBRE}), (pourquoi, {})]],
          taille=13, ancre=MSO_ANCHOR.MIDDLE)


def fleche(slide, x, y, w=0.36, h=0.4):
    f = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(w), Inches(h))
    f.fill.solid()
    f.fill.fore_color.rgb = AMBRE
    f.line.fill.background()


def tableau(slide, x, y, w, h, entetes, largeurs, lignes, taille=13):
    t = slide.shapes.add_table(len(lignes) + 1, len(entetes), Inches(x), Inches(y), Inches(w), Inches(h)).table
    for j, (e, lw) in enumerate(zip(entetes, largeurs)):
        t.columns[j].width = Inches(lw)
        t.cell(0, j).text = e
    for i, ligne in enumerate(lignes, start=1):
        for j, v in enumerate(ligne):
            t.cell(i, j).text = v
    for i in range(len(lignes) + 1):
        for j in range(len(entetes)):
            cel = t.cell(i, j)
            cel.fill.solid()
            cel.fill.fore_color.rgb = NUIT if i == 0 else (FOND_CARTE if i % 2 else BLANC)
            cel.margin_top = cel.margin_bottom = Inches(0.04)
            for p in cel.text_frame.paragraphs:
                for r in p.runs:
                    r.font.name, r.font.size = CORPS, Pt(taille)
                    r.font.bold = i == 0 or j == 0
                    r.font.color.rgb = BLANC if i == 0 else (AMBRE if j == 0 else ENCRE)
    return t


# ================================================================ PRÉSENTATION PRINCIPALE
# ---------------------------------------------------------------- Titre
s = prs.slides.add_slide(VIDE)
fond_sombre(s)
texte(s, 0.9, 1.9, 11.5, 1.0, "Gestion du risque fournisseur", taille=48, couleur=BLANC, gras=True, police=TITRE)
texte(s, 0.9, 3.0, 11.5, 0.8, "Un outil d'aide à la décision pour anticiper les défauts fournisseurs",
      taille=24, couleur=AMBRE_VIF, police=TITRE, italique=True)
texte(s, 0.9, 5.2, 11.5, 1.2, [
    [("Ismael SALL", {"gras": True, "couleur": BLANC}), (" · Parcours Consultant BI", {"couleur": BLEU_GLACE})],
    [("Certification « Concevoir et implémenter une solution d'intelligence artificielle » · Session août – décembre 2026",
      {"couleur": BLEU_GLACE})]], taille=16)
numero(s, f"1 / {N_PRINCIPALES}", sombre=True)
s.notes_slide.notes_text_frame.text = (
    "Cas d'usage 09 : défaut / risque fournisseur. En une phrase : un outil qui hiérarchise le panel par niveau de "
    "risque pour que la direction des achats concentre sa surveillance là où elle compte, la décision restant humaine.")
COMPTEUR["principal"] = 1

# ---------------------------------------------------------------- Accroche et plan (étapes remplies à la fin)
s = diapo("La direction des achats constate :", [],
          "Commencer par la situation, lentement. Puis : « Comment y répondre ? J'ai suivi cinq étapes. » Présenter les 5 étapes en une phrase chacune. La réponse arrive à la diapositive des impacts : "
          "7 ruptures sur 10 auraient été signalées à l'avance. Préciser que le scénario est une situation type.")
forme(s, 0.6, 1.8, 12.1, 1.75, FOND_CARTE)
texte(s, 0.9, 1.95, 11.5, 1.5, [
    [("« Ce lundi matin, un fournisseur de composants électroniques n'a pas livré. ", {}),
     ("La ligne de production est à l'arrêt, des livraisons clients sont manquées. »", {})],
    [("Aurait-on pu le voir venir ?", {"gras": True, "couleur": AMBRE, "taille": 22})]],
      taille=19, couleur=NUIT, italique=True, police=TITRE, ancre=MSO_ANCHOR.MIDDLE)
texte(s, 0.6, 3.8, 12.1, 0.4, "Comment y répondre ?", taille=18, couleur=NUIT, gras=True)
PLAN = [("1", "Comprendre le besoin et les données", "C1 · C2 · C3"),
        ("2", "Construire et choisir le modèle", "C4 · C5"),
        ("3", "Mesurer ce qu'il apporte", "C8"),
        ("4", "Le mettre entre les mains des acheteurs", "C6 · C7"),
        ("5", "Le faire durer, puis conclure", "C9")]
CASES_PLAN = []
for i, (num, etape, comp) in enumerate(PLAN):
    x = 0.6 + i * 2.46
    forme(s, x, 4.3, 2.3, 2.45, FOND_CARTE if num != "3" else AMBRE_CLAIR)
    texte(s, x + 0.18, 4.4, 2.0, 0.6, num, taille=30, couleur=AMBRE, gras=True, police=TITRE)
    texte(s, x + 0.18, 5.05, 2.0, 0.9, etape, taille=14, couleur=NUIT, gras=True)
    CASES_PLAN.append(texte(s, x + 0.18, 5.95, 2.0, 0.7, comp, taille=12, couleur=GRIS))

# ---------------------------------------------------------------- Fil conducteur (rempli à la fin)
s = diapo("Fil conducteur : les 9 compétences du référentiel", ["C1 → C9"],
          "Annoncer le parcours : la présentation suit le référentiel de C1 à C9. Le repère en haut de chaque "
          "diapositive indique la compétence démontrée.")
INTITULES = [("C1", "Identifier un jeu de données pertinent", "besoin métier, sources, gouvernance, référentiel"),
             ("C2", "Risques éthiques, sociétaux et conformité", "déréférencement, équité, droit de réponse, RGPD"),
             ("C3", "Préparer les données", "analyse exploratoire, nettoyage, fuites, variables créées"),
             ("C4", "Choisir un modèle (démarche scientifique)", "baseline, deux familles, métriques, seuil"),
             ("C5", "Entraîner le modèle", "validation croisée, réglage, robustesse, coût"),
             ("C6", "Implémenter la solution", "modèle sérialisé, API, fiche"),
             ("C7", "Architecture cible et contraintes", "batch périodique, SRM, sécurité"),
             ("C8", "Mesurer la performance et les impacts", "test, impacts métier, équité, délai"),
             ("C9", "Amélioration continue", "dérive, réentraînement, versioning, MLOps")]
TABLE_FIL = tableau(s, 0.6, 1.85, 12.1, 4.9, ["Comp.", "Intitulé (énoncé)", "Dans le projet", "Diapositives"],
                    [0.9, 4.4, 5.2, 1.6], [(c, i, p, "") for c, i, p in INTITULES], taille=14)

ETAPE["courante"] = 1
# ---------------------------------------------------------------- Besoin
s = diapo("Le besoin : prioriser la surveillance d'un panel de 5 000 fournisseurs", ["C1"],
          "Partir du métier. Une rupture d'approvisionnement peut arrêter une ligne de production et faire manquer des "
          "livraisons clients. On ne peut pas surveiller finement 5 000 fournisseurs : il faut prioriser. L'outil ne "
          "décide pas : un déréférencement a des conséquences lourdes, la décision reste à l'acheteur.")
etapes = [("Panel", "5 000 fournisseurs, revus périodiquement"),
          ("Outil", "probabilité de risque, niveau, facteurs explicatifs"),
          ("Acheteur", "examine, échange avec le fournisseur, décide")]
for i, (t, c) in enumerate(etapes):
    x = 0.6 + i * 4.1
    carte(s, x, 2.1, 3.6, 1.6, t, c, taille=15)
    if i < 2:
        fleche(s, x + 3.67, 2.7)
puces(s, 0.6, 4.1, 12.1, 1.9, [
    [G("Enjeu : "), N("une rupture peut arrêter une ligne de production et faire manquer des livraisons clients")],
    [G("Contrainte : "), N("impossible de surveiller finement tout le panel ; il faut concentrer l'effort")],
    [G("Objectif : "), N("hiérarchiser le panel par niveau de risque pour cibler surveillance et plans de mitigation "
                         "(audit, double sourcing, garanties)")]])
mon_choix(s, "un outil d'aide à la décision, où l'acheteur décide", "un outil qui décide seul",
          "un déréférencement a des conséquences trop lourdes pour être automatisé")

# ---------------------------------------------------------------- Données
s = diapo("Des données riches, mais volontairement imparfaites", ["C1"],
          "Trois fichiers fournis par l'école. Les défauts sont voulus par l'énoncé et font partie de l'évaluation. "
          "Gouvernance : en production, la santé financière viendrait d'un prestataire externe de données de solvabilité. "
          "Donnée complémentaire utile : pays exact et indicateur de risque pays.")
carte(s, 0.6, 1.9, 5.8, 2.3, "Trois sources", [
    "Panel : 5 035 lignes × 27 colonnes", "Échantillon : 50 fournisseurs", "Référentiel : 9 catégories d'achat (criticité)"],
      taille=15)
carte(s, 0.6, 4.4, 5.8, 2.3, "Six familles de variables", [
    "Santé financière · Performance · Relation commerciale", "Profil · Contexte interne",
    "Constaté après coup (fuites) · Cibles"], taille=15)
for i, (v, l) in enumerate([("35", "doublons exacts supprimés"), ("39 %", "des fournisseurs ont au moins une donnée manquante"),
                            ("3", "formats de date mêlés"),
                            ("100 %", "de jointure avec le référentiel après harmonisation (56 % avant)")]):
    chiffre(s, 7.0 + (i % 2) * 3.0, 1.95 + (i // 2) * 1.75, 2.8, v, l)
texte(s, 7.0, 5.65, 5.7, 1.0, [[G("Gouvernance : "), N("en production, santé financière et chiffre d'affaires "
                                                         "proviennent d'un prestataire externe ; le pays exact serait "
                                                         "une donnée complémentaire précieuse.")]], taille=14)

# ---------------------------------------------------------------- Éthique
s = diapo("Un outil qui ne doit pas nuire", ["C2"],
          "Chaque enjeu de l'énoncé reçoit une réponse concrète dans le projet. Insister sur le droit de réponse : "
          "facteurs explicatifs sur chaque fiche et procédure de contestation.")
for i, (t, c) in enumerate([
        ("Déréférencement", "conséquences lourdes : décision humaine, actions graduées (surveillance, puis actions lourdes)"),
        ("Équité selon la taille", "contrôle chiffré : pas de pénalité selon la taille, pas de seuil par taille"),
        ("Dépendance mutuelle", "un fournisseur dépendant est fragile : prudence avant toute action lourde"),
        ("Transparence et droit de réponse", "facteurs sur chaque fiche, contestation possible pendant 30 jours"),
        ("RGPD", "code acheteur pseudonymisé, commentaire libre exclu, accès par portefeuille"),
        ("Variables écartées", "fuites, leurres, identifiant : décisions tracées et justifiées")]):
    carte(s, 0.6 + (i % 3) * 4.1, 1.9 + (i // 3) * 2.1, 3.85, 1.95, t, c, taille=15)
mon_choix(s, "pseudonymiser le code acheteur (pas dans le Bronze) ; un délai de contestation", "le supprimer ; "
          "un score sans recours", "le fournisseur doit pouvoir se justifier et apporter des preuves")

# ---------------------------------------------------------------- Analyse exploratoire
s = diapo("Ce que disent les données", ["C3"],
          "L'analyse exploratoire justifie chaque choix. Un fournisseur sur quatre est à risque : classes déséquilibrées "
          "de façon modérée. Six variables de performance et de santé financière sont fortement liées au risque, ainsi "
          "que la certification ISO. La catégorie d'achat et la localisation ne le sont pas seules. La dépendance "
          "déclarée est redondante avec le ratio volume / CA calculé.")
image(s, "eda_categorielles.png", 0.5, 1.8, 6.6, 4.2)
chiffre(s, 7.4, 1.85, 2.3, "24 %", "de fournisseurs à risque : classes déséquilibrées (modérément)")
chiffre(s, 10.0, 1.85, 2.8, "31,7 %", "de risque sans certification ISO, contre 15,0 % avec")
carte(s, 7.4, 3.45, 5.3, 1.2, "Fortement liées au risque", [
    "santé financière, audit, capacité, retards, défauts qualité, litiges (AUC seule 0,72 à 0,79)"], taille=13)
carte(s, 7.4, 4.75, 5.3, 1.2, "Pas de lien seul, ou redondantes", [
    "catégorie (p = 0,82), localisation (p = 0,44), délai de paiement ; dépendance déclarée ≈ ratio volume / CA (0,90)"],
      taille=12)
mon_choix(s, "créer « UE hors France » et « Hors UE », puis garder la localisation sous contrôle",
          "48 % de régions vides, ou supprimer la variable", "ne perdre ni l'information ni le suivi géographique")

# ---------------------------------------------------------------- Bronze / Silver / Gold
s = diapo("Une chaîne de données traçable : Bronze → Silver → Gold", ["C3"],
          "Bronze : copie brute, jamais modifiée, avec empreinte SHA-256. Silver : nettoyage déterministe, ligne par "
          "ligne, rejoué à l'identique en production, 12 contrôles bloquants. Gold : jointure du référentiel, variables "
          "créées, séparation 80/20 stratifiée.")
image(s, "schema_mise_en_place.png", 0.5, 1.8, 8.3, 4.15)
puces(s, 9.1, 1.95, 3.7, 4.8, [
    [G("Bronze : "), N("copie brute versionnée, empreinte SHA-256")],
    [G("Silver : "), N("formats, dates, doublons ; 12 contrôles bloquants")],
    [G("Gold : "), N("référentiel, variables créées, séparation 80 / 20")],
    [G("Valeurs extrêmes : "), N("présumées justes, signalées, soumises au client")]], taille=15)
mon_choix(s, "ne rien supprimer ni corriger sans la réponse du client", "corriger ou supprimer les valeurs extrêmes",
          "sans preuve d'erreur, une donnée est présumée juste")

# ---------------------------------------------------------------- Variables
s = diapo("Préparer pour le modèle : 20 variables, dont 3 créées", ["C3"],
          "Des 27 colonnes, on retire les 2 cibles et 11 colonnes (fuites, leurres, identifiant, données personnelles, "
          "mesures redondantes). On garde 14 variables sources, on construit la localisation, trois variables métier et "
          "deux indicateurs de plafond. L'imputation est apprise dans le pipeline, sur le train uniquement.")
for i, (t, c) in enumerate([("27 colonnes", "dans le fichier fourni"),
                            ("− 2 cibles, − 11 écartées", "fuites, leurres, identifiant, données personnelles, redondances"),
                            ("20 variables", "16 numériques, 4 catégorielles")]):
    x = 0.6 + i * 4.1
    carte(s, x, 1.9, 3.6, 1.55, t, c, taille=14, fond=AMBRE_CLAIR if i == 2 else FOND_CARTE,
          couleur_titre=AMBRE if i == 2 else NUIT)
    if i < 2:
        fleche(s, x + 3.67, 2.45)
for i, (t, c) in enumerate([("Ratio volume / CA", "dépendance calculée à partir de données factuelles ; remplace la "
                                                  "dépendance déclarée"),
                            ("Fragilité × dépendance", "un fournisseur à la fois fragile et dépendant (interaction "
                                                       "demandée par l'énoncé)"),
                            ("Écart au taux de référence", "défauts qualité comparés à la norme de la catégorie "
                                                           "(référentiel)")]):
    carte(s, 0.6 + i * 4.1, 3.7, 3.85, 1.85, t, c, taille=14)
puces(s, 0.6, 5.8, 12.1, 1.0, [
    [G("Aussi : "), N("localisation (0 % de vide, au lieu de 48 % pour la région) ; indicateurs « valeur plafonnée » ; "
                      "manquants remplacés par la médiane avec indicateur, appris sur le train")]], taille=14)

# ---------------------------------------------------------------- Fuites et leurres
s = diapo("Deux pièges déjoués : la fuite de données et les leurres", ["C3", "C4"],
          "La fuite : deux variables connues seulement après la revue. Contre-expérience : avec elles, AUC = 1,000, un "
          "modèle parfait et inutilisable. Les leurres : couleur du logo et jour de référencement, exclus ; leur "
          "importance est nulle sur le test.")
image(s, "fuite_auc.png", 0.5, 1.8, 6.8, 4.9)
carte(s, 7.6, 1.9, 5.1, 2.35, "Fuite : connue après coup", [
    "Montant de la défaillance : AUC seule = 1,0", "Rupture constatée : 753 sur 753 à risque",
    "→ exclues du modèle, utilisées pour évaluer"], taille=14)
carte(s, 7.6, 4.45, 5.1, 2.25, "Leurres : sans lien avec le risque", [
    "Couleur du logo (p = 0,54), jour de référencement", "→ exclus ; importance nulle confirmée sur le test"], taille=14)

ETAPE["courante"] = 2
# ---------------------------------------------------------------- Choix du modèle
s = diapo("La robustesse avant la performance", ["C4"],
          "Baseline puis deux familles de modèles. Les trois modèles sont à égalité statistique : on choisit sur les "
          "critères fixés à l'avance, et la direction des achats privilégie la robustesse. PR-AUC car classes "
          "déséquilibrées ; pas d'accuracy ; pas de F1 (réserve).")
image(s, "comparaison_modeles.png", 0.5, 1.85, 7.6, 2.6)
puces(s, 0.6, 4.6, 7.4, 1.4, [
    [G("Égalité statistique : "), N("écarts (0,006) inférieurs à la variation entre découpages (0,015 à 0,020)")],
    [G("Régression logistique retenue : "), N("explicable, stable, la plus rapide")]], taille=15)
carte(s, 8.5, 1.9, 4.2, 4.05, "Pourquoi la PR-AUC", [
    "24 % de fournisseurs à risque : classes déséquilibrées", "Accuracy trompeuse : 76 % en disant toujours « sain »",
    "F1 écarté : il suppose qu'une rupture coûte autant qu'une fausse alerte"], taille=14)
mon_choix(s, "la régression logistique", "la forêt aléatoire, au meilleur score",
          "écart non significatif ; la direction des achats privilégie la robustesse")

# ---------------------------------------------------------------- Entraînement
s = diapo("Un modèle qui tient avec des données imparfaites", ["C5"],
          "Validation croisée à 5 plis sur le train ; le test reste intact. Réglage de C : toutes les valeurs se valent, "
          "C = 0,01 donne des probabilités fiables et un seuil stable (réserve). Avec 30 % de manques ajoutés, la "
          "logistique passe devant le gradient boosting.")
image(s, "resistance_manquants.png", 0.5, 1.8, 7.5, 4.9)
puces(s, 8.4, 1.95, 4.4, 4.8, [
    [G("Validation croisée "), N("à 5 plis sur le train ; test jamais utilisé")],
    [G("Réglage : "), N("C = 0,01, probabilités fiables et seuil stable")],
    [G("Stabilité : "), N("5 plis × 5 répétitions")],
    [G("30 % de manques ajoutés : "), N("logistique 0,686 contre 0,675 pour le boosting")]], taille=15)

# ---------------------------------------------------------------- Seuils
s = diapo("Deux seuils, justifiés par le coût de l'erreur", ["C4", "C5"],
          "Si une rupture coûte k fois plus qu'une action à tort, agir est rentable dès que la probabilité dépasse "
          "1 / (1 + k). Vérifié sur les données. Deux niveaux : Modéré tourné vers le rappel, Élevé vers la précision. "
          "Répartition : environ 16 % Élevé, 19 % Modéré, 65 % Faible. k = 3 et k = 1 sont à valider par le client.")
image(s, "cout_seuil.png", 0.5, 1.8, 7.3, 3.3)
texte(s, 0.6, 5.2, 7.2, 0.8, [[G("Règle : "), N("seuil = 1 / (1 + k), k = coût d'une rupture / coût d'une action à tort")],
                                [G("Répartition du panel : "), N("≈ 16 % Élevé · 19 % Modéré · 65 % Faible")]], taille=15)
carte(s, 8.2, 1.9, 4.5, 1.95, "Modéré : probabilité ≥ 0,25", [
    "k = 3 : surveillance légère", "privilégie le rappel (détection)"], taille=15, fond=AMBRE_CLAIR, couleur_titre=AMBRE)
carte(s, 8.2, 4.0, 4.5, 1.95, "Élevé : probabilité ≥ 0,50", [
    "k = 1 : audit, double sourcing", "privilégie la précision"], taille=15)
mon_choix(s, "proposer et justifier les seuils, le client valide le rapport de coût", "fixer seul le seuil",
          "c'est le client qui connaît le coût réel d'une rupture")

ETAPE["courante"] = 3
# ---------------------------------------------------------------- Résultats sur le test
s = diapo("Des résultats honnêtes, sur 1 000 fournisseurs jamais vus", ["C4", "C8"],
          "Le test n'a servi à aucun choix ; on l'utilise une fois et on accepte le résultat. Léger recul par rapport à la "
          "validation croisée, à l'intérieur de l'intervalle de confiance : pas de surapprentissage. Ce sont ces "
          "chiffres-là qu'on annonce au client. Matrices de confusion en réserve.")
for i, (v, l) in enumerate([("0,84", "ROC-AUC (hasard : 0,50)"), ("0,70", "PR-AUC, près de 3 fois la baseline"),
                            ("73 %", "des fournisseurs à risque repérés (seuil 0,25)"),
                            ("75 %", "des alertes justifiées au niveau Élevé")]):
    chiffre(s, 0.6 + i * 3.1, 1.85, 2.9, v, l)
image(s, "roc_pr_test.png", 0.5, 3.35, 12.3, 3.55)

# ---------------------------------------------------------------- Explicabilité
s = diapo("Chaque score est expliqué", ["C2", "C5", "C8"],
          "À gauche, l'importance globale : six variables portent la performance, les leurres sont au niveau zéro. À "
          "droite, un fournisseur : pourquoi il passe de 0,15 à 0,60 ; ses retards sont manquants, il faut demander la "
          "donnée avant d'agir. C'est le support de l'échange contradictoire.")
image(s, "importance_permutation.png", 0.5, 1.8, 6.2, 4.4)
image(s, "contributions_fournisseur.png", 6.9, 1.8, 5.95, 4.4)
texte(s, 0.6, 6.3, 6.0, 0.5, "Importance globale : 6 variables portent la performance ; leurres à zéro", taille=13,
      couleur=GRIS, italique=True)
texte(s, 6.9, 6.3, 5.9, 0.5, "Un fournisseur : ce qui augmente (rouge) ou diminue (bleu) son score", taille=13,
      couleur=GRIS, italique=True)

# ---------------------------------------------------------------- Équité
s = diapo("Pas de pénalité selon la taille du fournisseur", ["C2", "C8"],
          "Points pleins : test ; points vides : train, quatre fois plus grand. Les fausses alertes sont identiques quelle "
          "que soit la taille. Les grandes entreprises à risque sont moins bien détectées : examen systématique, sans "
          "seuil par taille (égalité de traitement).")
image(s, "equite_taille.png", 0.5, 1.8, 12.3, 2.9)
carte(s, 0.6, 4.85, 5.9, 1.1, "Fausses alertes : équilibrées", [
    "environ 21 % (seuil 0,25) et 5 % (0,50) pour toutes les tailles"], taille=14)
carte(s, 6.8, 4.85, 5.9, 1.1, "Grandes entreprises : moins détectées", [
    "compensé par un examen systématique des GE critiques"], taille=14)
mon_choix(s, "pas de seuil propre aux grandes entreprises", "baisser leur seuil pour en détecter davantage",
          "à probabilité égale, deux fournisseurs doivent recevoir la même décision")

# ---------------------------------------------------------------- Impacts métier
s = diapo("7 ruptures sur 10 anticipées, en surveillant un tiers du panel", ["C8"],
          "Vérification après coup avec les ruptures réellement survenues : 157 sur le test. 71 % avaient été signalées "
          "à l'avance, deux fois plus qu'une surveillance au hasard à effort égal. Anticipées, pas évitées. Boucler avec "
          "l'accroche : « Aurait-on pu le voir venir ? Dans 7 cas sur 10, oui. »")
chiffre(s, 0.6, 1.9, 3.6, "71 %", "des ruptures réellement survenues signalées à l'avance")
chiffre(s, 0.6, 3.4, 3.6, "× 2", "par rapport à une surveillance au hasard, à effort égal")
chiffre(s, 0.6, 4.9, 3.6, "÷ 2", "coût total des erreurs par rapport à la meilleure stratégie sans outil")
image(s, "ruptures_anticipees.png", 4.5, 1.85, 8.3, 3.7)
forme(s, 4.6, 5.75, 8.1, 1.05, FOND_CARTE)
texte(s, 4.8, 5.85, 7.7, 0.9, "« En ne surveillant qu'un tiers de votre panel, l'outil vous aurait signalé à l'avance "
      "7 ruptures sur 10. Il vous donne le temps d'agir ; c'est votre plan d'action qui évitera la rupture. »",
      taille=14, couleur=NUIT, italique=True, ancre=MSO_ANCHOR.MIDDLE)

# ---------------------------------------------------------------- Délai
s = diapo("En complément : estimer le délai de livraison", ["C8"],
          "Cible secondaire, jamais utilisée pour prédire le risque. Ridge retenue. 12 jours d'erreur moyenne : utilisable "
          "avec une marge de sécurité selon la criticité. Surtout utile pour les nouveaux fournisseurs.")
image(s, "delai_predit_reel.png", 0.5, 1.8, 4.9, 4.15)
chiffre(s, 5.8, 1.9, 3.3, "11,8 j", "erreur moyenne (17,0 sans modèle)")
chiffre(s, 9.3, 1.9, 3.3, "R² 0,50", "la moitié des écarts expliquée")
carte(s, 5.8, 3.45, 6.9, 1.25, "Marge de sécurité selon la criticité", [
    "catégories critiques : + 19 jours → 90 % à temps ; autres : + 13 jours → 80 %"], taille=14)
puces(s, 5.8, 4.9, 6.9, 1.1, [
    [G("Utile : "), N("planifier stocks et commandes, surtout pour les nouveaux fournisseurs")],
    [G("Jamais : "), N("promettre une date au jour près ou sanctionner sur un délai prédit")]], taille=14)
mon_choix(s, "ajouter une marge de sécurité au délai prédit", "utiliser le délai prédit tel quel",
          "12 jours d'erreur moyenne : seul le retard menace l'approvisionnement")

ETAPE["courante"] = 4
# ---------------------------------------------------------------- Interface : portefeuille
s = diapo("Ce que voit l'acheteur : son portefeuille", ["C6"],
          "Maquette de l'écran du SRM, alimentée par le vrai modèle sur les 50 fournisseurs de l'échantillon. Deux files "
          "de travail : actions lourdes et surveillance, triées par priorité. Les données manquantes sont signalées. "
          "Démonstration possible en direct : ouvrir presentation/maquette/interface_acheteur.html dans le navigateur et "
          "cliquer sur un fournisseur.")
image(s, "maquette_portefeuille.png", 0.5, 1.75, 12.3, 4.25)
mon_choix(s, "une file de travail par niveau, puis par priorité", "un classement global par priorité",
          "un fournisseur à 0,88 ne doit pas passer derrière un fournisseur à 0,32")

# ---------------------------------------------------------------- Interface : fiche
s = diapo("La fiche fournisseur : comprendre, agir, répondre", ["C6", "C2"],
          "La fiche réelle de FOU-001840 : probabilité et niveau, facteurs du score, donnée manquante avec la demande au "
          "fournisseur, délai avec marge de sécurité, actions possibles, retour de l'acheteur, versions et date limite de "
          "contestation. Derrière : le modèle sérialisé, la même chaîne Silver → Gold, et l'API qui refuse une donnée "
          "inexploitable (422).")
image(s, "maquette_fiche.png", 0.5, 1.75, 8.3, 5.1)
puces(s, 9.05, 1.85, 3.75, 5.0, [
    [G("Comprendre : "), N("facteurs du score, données manquantes")],
    [G("Agir : "), N("actions selon le niveau, délai avec marge")],
    [G("Répondre : "), N("retour de l'acheteur, contestation du fournisseur")],
    [G("Tracer : "), N("versions du modèle et des paramètres, date")],
    [G("Derrière : "), N("modèle sérialisé, API /v1/score avec un contrat d'interface, conteneur Docker, même chaîne Silver → Gold")]], taille=14)

# ---------------------------------------------------------------- Architecture
s = diapo("Une architecture intégrée au SRM", ["C7"],
          "Deux rythmes : la machine (tout le panel en une seconde, chaque mois) et les acheteurs (revue annuelle). "
          "Démonstration : sur un mois simulé, 4 alertes sur 5 001 fournisseurs rescorés. Scoring à la demande pour un "
          "nouveau fournisseur, un contrat, une contestation, un signal avant-coureur. Accès par portefeuille.")
image(s, "schema_architecture_cible.png", 0.5, 1.8, 8.6, 4.15)
puces(s, 9.4, 1.95, 3.4, 2.6, [
    [G("Batch mensuel : "), N("alerte si changement de niveau")],
    [G("Revue annuelle "), N("des files Élevé et Modéré")],
    [G("À la demande : "), N("API")],
    [G("Moindre privilège : "), N("chaque acheteur voit son portefeuille")]], taille=15)
forme(s, 9.4, 4.65, 3.4, 1.3, FOND_CARTE)
texte(s, 9.55, 4.72, 3.1, 1.15, [[("Démonstration", {"gras": True, "couleur": AMBRE})],
                                [N("panel scoré en ≈ 1 s ; 4 alertes sur 5 001 fournisseurs rescorés")]], taille=13)
mon_choix(s, "revue annuelle, batch mensuel, scoring à la demande (contrat, contestation)", "une revue trimestrielle",
          "charge réaliste pour les acheteurs, sans laisser passer une dégradation")

# ---------------------------------------------------------------- Livrer
s = diapo("Livrer sans risque : la production reste une décision humaine", ["C6", "C7"],
          "Le modèle est empaqueté : contrat d'API, commande batch, paquet, conteneur, documentation. Tout ce qui précède la "
          "mise en production est automatique : à chaque push, 53 tests sur une machine vierge ; si c'est vert, l'image "
          "Docker est construite et publiée, étiquetée version et commit. La mise en production ne l'est pas : un nouveau "
          "modèle change les fiches des acheteurs ; elle passe par le staging en ombre et la validation de la direction "
          "des achats. Retour arrière : redéployer l'image précédente par son étiquette. Détail du packaging : réserve.")
image(s, "schema_livraison.png", 0.5, 1.75, 12.3, 3.8)
texte(s, 0.6, 5.55, 12.1, 0.45, [[G("Empaqueté : "), N("contrat d'API v1 · commande batch · paquet 1.0.0 · conteneur "
                                                       "Docker (mêmes scores que le notebook) · documentation")]], taille=14)
mon_choix(s, "livraison continue", "déploiement continu (mise en service automatique)",
          "un nouveau modèle change les fiches des acheteurs : sa mise en service est une décision métier")

ETAPE["courante"] = 5
# ---------------------------------------------------------------- Surveiller
s = diapo("Un modèle vieillit : le surveiller par segment", ["C9"],
          "Crise sectorielle simulée : invisible sur tout le panel (PSI 0,02), évidente dans le secteur (3,11). D'où le "
          "suivi par segment. Piège : à modèle identique, la PR-AUC monte avec la part de fournisseurs à risque ; on "
          "suit donc la ROC-AUC et le rappel. Dérive des données → analyse ; baisse de performance réelle → réentraînement.")
image(s, "derive_secteurs.png", 0.5, 1.8, 7.0, 3.0)
puces(s, 0.6, 4.95, 7.0, 1.0, [
    [G("Règle : "), N("dérive des données → analyse ; baisse de la performance réelle → réentraînement")]], taille=15)
carte(s, 7.9, 1.9, 4.8, 2.0, "Piège de la PR-AUC dans le temps", [
    "part à risque 15 % → 35 % : PR-AUC 0,59 → 0,77", "à modèle identique ; ROC-AUC stable (0,84)",
    "→ suivre ROC-AUC et rappel"], taille=13)
carte(s, 7.9, 4.05, 4.8, 1.9, "Déclencheurs (mesure annuelle)", [
    "ROC-AUC < 0,815 · rappel < 63 %", "Brier > 0,135 · > 40 % de ruptures non signalées", "écarts d'équité par taille"],
      taille=12)
mon_choix(s, "face à une dérive, comprendre d'abord pourquoi ce segment", "réentraîner dès qu'une dérive apparaît",
          "erreur de données ou crise réelle : la réponse n'est pas la même")

# ---------------------------------------------------------------- Faire évoluer
s = diapo("Faire évoluer le modèle sans risque", ["C9"],
          "Trois niveaux de réponse, du plus léger au plus lourd. Cycle de vie : un nouveau modèle passe par le staging, en "
          "ombre, avant la production ; l'ancien est archivé pour le retour arrière et les contestations. Versioning : "
          "git, DVC, MLflow. Retours du terrain : contestations, avis motivés, actions engagées, sondages.")
for i, (t, c) in enumerate([("Recalibrer", "probabilités décalées, classement intact"),
                            ("Réentraîner", "classement dégradé : mêmes variables, données récentes"),
                            ("Refondre", "nouvelle donnée ou besoin : version 2")]):
    carte(s, 0.6 + i * 4.1, 1.9, 3.85, 1.25, t, c, taille=13)
texte(s, 0.6, 3.3, 12.1, 0.4, "Cycle de vie d'un modèle", taille=16, couleur=NUIT, gras=True)
for i, (t, c) in enumerate([("Candidat", "meilleur sur la période récente"), ("Staging", "en ombre, quelques mois"),
                            ("Production", "champion, fiches dans le SRM"), ("Archivage", "conservé : retour arrière")]):
    x = 0.6 + i * 3.1
    carte(s, x, 3.75, 2.7, 1.2, t, c, taille=13)
    if i < 3:
        fleche(s, x + 2.72, 4.15)
puces(s, 0.6, 5.1, 12.1, 0.9, [
    [G("Versioning : "), N("git (code) · versions du Bronze (données, équivalent DVC) · registre MLflow (modèle, cible)")],
    [G("Retours du terrain : "), N("contestations, avis motivés, actions engagées et leur issue, sondages annuels")]],
      taille=13)
mon_choix(s, "un cycle candidat → staging → production → archivage, et des sondages", "remplacer le modèle directement ; "
          "des indicateurs chiffrés seuls", "changer sans risque et mesurer l'adhésion des utilisateurs")

# ---------------------------------------------------------------- Démarche
s = diapo("Une démarche traçable et vérifiable", ["C1 → C9"],
          "La méthode compte autant que le modèle. Chaque décision est tracée dans le journal de bord (constat, décision, "
          "justification). Le code est testé automatiquement, versionné dans git, et chaque fonction est reliée à son code. "
          "Tout est reproductible : données avec empreintes, versions figées, test utilisé une seule fois.")
for i, (v, l) in enumerate([("55", "décisions tracées dans le journal de bord"), ("53", "tests automatiques du code"),
                            ("41", "liens du notebook vers le code utilisé"), ("16 / 16", "bibliothèques aux versions figées")]):
    chiffre(s, 0.6 + i * 3.1, 1.95, 2.9, v, l)
for i, (t, c) in enumerate([("Reproductible", "données sources et empreintes SHA-256, graine fixe, environnement figé"),
                            ("Versionné", "version rendue figée (étiquette v1.0) ; structure vérifiée par un test ; image publiée par version"),
                            ("Honnête", "test utilisé une seule fois ; 12 limites reconnues, chacune avec sa réponse")]):
    carte(s, 0.6 + i * 4.1, 3.75, 3.85, 1.75, t, c, taille=14)
texte(s, 0.6, 5.8, 12.1, 0.9, [[G("Conformité : "), N("toutes les exigences de l'énoncé, de C1 à C9, sont couvertes "
                                                       "(tableau de conformité du notebook, réserve)")]], taille=15)

# ---------------------------------------------------------------- Conclusion
s = prs.slides.add_slide(VIDE)
COMPTEUR["principal"] += 1
fond_sombre(s)
pastilles(s, ["C1 → C9"])
texte(s, 0.6, 0.85, 12.1, 0.9, "Utile, fiable, juste", taille=34, couleur=BLANC, gras=True, police=TITRE)
for i, (t, c) in enumerate([
        ("Utile", "7 ruptures sur 10 anticipées en surveillant un tiers du panel, avec les seules données disponibles "
                  "au moment de la revue"),
        ("Fiable", "mesuré sur des fournisseurs jamais vus, choisi pour sa robustesse, surveillé en continu"),
        ("Juste et transparent", "pas de pénalité selon la taille, scores expliqués et contestables ; l'acheteur décide")]):
    x = 0.6 + i * 4.1
    forme(s, x, 1.9, 3.85, 2.45, RGBColor(0x26, 0x3A, 0x59))
    texte(s, x + 0.25, 2.05, 3.4, 0.5, t, taille=20, couleur=AMBRE_VIF, gras=True)
    texte(s, x + 0.25, 2.65, 3.4, 1.6, c, taille=14, couleur=BLANC)
texte(s, 0.6, 4.65, 5.9, 0.4, "Limites", taille=18, couleur=AMBRE_VIF, gras=True)
puces(s, 0.6, 5.1, 5.9, 1.9, [[B("tenue dans le temps à vérifier en production (une seule période)")],
                              [B("grandes entreprises moins bien détectées")],
                              [B("hypothèses métier à valider par le client")]], taille=14)
texte(s, 6.8, 4.65, 5.9, 0.4, "Recommandations", taille=18, couleur=AMBRE_VIF, gras=True)
puces(s, 6.8, 5.1, 5.9, 1.9, [[B("atelier de validation des hypothèses avec les achats")],
                              [B("pilote sur une ou deux catégories avant le déploiement")],
                              [B("suivi dès la mise en service, version 2 préparée")]], taille=14)
numero(s, f"{COMPTEUR['principal']} / {N_PRINCIPALES}", sombre=True)
ETAPES[5].append(COMPTEUR["principal"])
s.notes_slide.notes_text_frame.text = (
    "Les trois messages. Puis l'honnêteté : trois limites, chacune avec sa réponse (détail en réserve). Enfin les "
    "prochaines étapes concrètes pour le client.")

# ---------------------------------------------------------------- Questions
s = prs.slides.add_slide(VIDE)
COMPTEUR["principal"] += 1
fond_sombre(s)
texte(s, 0.9, 2.4, 11.5, 1.0, "Merci de votre attention", taille=44, couleur=BLANC, gras=True, police=TITRE)
texte(s, 0.9, 3.5, 11.5, 0.6, "Questions et échanges", taille=24, couleur=AMBRE_VIF, police=TITRE, italique=True)
texte(s, 0.9, 5.3, 11.5, 0.9, [[("Code, notebook, données et modèle : ", {"couleur": BLEU_GLACE}),
                                 ("github.com/ISALLSYNC/Gestion_Risque_Fournisseurs", {"couleur": BLANC, "gras": True})]],
      taille=16)
numero(s, f"{COMPTEUR['principal']} / {N_PRINCIPALES}", sombre=True)
ETAPES[5].append(COMPTEUR["principal"])
NOTES_MERCI = s.notes_slide.notes_text_frame

# ================================================================ RÉSERVE (questions)
s = reserve("Pourquoi pas le score F1 ?", ["C4"],
            "Le F1 donne le même poids aux deux erreurs ; notre cadrage dit l'inverse. F1 et F2 sont affichés pour "
            "information sur le test ; le seuil vient de la règle de coût.")
carte(s, 0.6, 1.9, 5.9, 3.6, "Ce que suppose le F1", [
    "moyenne harmonique de la précision et du rappel", "même poids pour une rupture manquée et une fausse alerte",
    "F2 : rappel compté deux fois, mais « deux fois » est arbitraire"], taille=18)
carte(s, 6.8, 1.9, 5.9, 3.6, "Ce que fait le projet", [
    "comparer les modèles : PR-AUC, sans seuil", "choisir le seuil : règle de coût 1 / (1 + k), k validé par le client",
    "pour information sur le test : F1 0,60 / 0,57 ; F2 0,68 / 0,50"], taille=18, fond=AMBRE_CLAIR, couleur_titre=AMBRE)
texte(s, 0.6, 5.85, 12.1, 0.8, "« Le F1 suppose qu'une rupture coûte autant qu'une fausse alerte, alors que tout le "
      "cadrage dit l'inverse. »", taille=18, couleur=NUIT, italique=True)

s = reserve("Réglage : pourquoi C = 0,01 ?", ["C5"],
            "Toutes les valeurs de C se valent en performance. La règle de l'écart-type désignait 0,001, mais un freinage "
            "aussi fort tasse les probabilités et rend le seuil instable. Le gradient boosting réglé gagne +0,011, sous le "
            "seuil de +0,02 fixé à l'avance, et ce gain fond en évaluation répétée.")
tableau(s, 0.6, 1.9, 7.4, 2.6, ["Critère", "C = 0,001 (règle de l'écart-type)", "C = 0,01 (retenu)"], [2.4, 2.6, 2.4], [
    ("PR-AUC", "0,726", "0,729"), ("Score de Brier", "0,125", "0,115"), ("Probabilité maximale", "0,91", "0,99"),
    ("Rappel pour 0,05 de seuil", "≈ 10 points", "≈ 5 points")], taille=14)
carte(s, 8.4, 1.9, 4.3, 4.85, "Pourquoi pas le gradient boosting", [
    "réglé : 0,740, soit + 0,011", "sous le seuil de + 0,02 fixé à l'avance", "en évaluation répétée : ≈ 0,734",
    "moins robuste aux données manquantes"], taille=15)
puces(s, 0.6, 4.8, 7.4, 2.0, [
    [G("Règle de l'écart-type : "), N("le réglage le plus simple parmi ceux à moins d'un écart-type du meilleur")],
    [G("Décision : "), N("même performance, probabilités plus fiables et seuil plus stable")]], taille=15)

s = reserve("Matrices de confusion sur le test", ["C4", "C8"],
            "VP détectés, FN manqués, FP fausses alertes, VN non signalés.")
image(s, "matrices_confusion.png", 0.5, 1.85, 12.3, 4.3)
texte(s, 0.6, 6.25, 12.1, 0.5, "Rappel = VP / (VP + FN) · Précision = VP / (VP + FP) · 1 000 fournisseurs dont 240 à risque",
      taille=14, couleur=GRIS, italique=True)

s = reserve("Séparation aléatoire plutôt que temporelle", ["C4", "C9"],
            "Une seule période observée. La fuite est traitée ; la tenue dans le temps sera mesurée en production.")
carte(s, 0.6, 1.9, 5.9, 3.6, "Pourquoi aléatoire", [
    "une seule période observée (photographie du panel)", "date de référencement = entrée au panel, AUC 0,51",
    "séparation stratifiée 80 / 20, graine fixe"], taille=18)
carte(s, 6.8, 1.9, 5.9, 3.6, "Ce qui est maîtrisé, ce qui reste", [
    "fuite traitée et prouvée (AUC 1,0 avec les variables connues après coup)", "reste : la stabilité dans le temps",
    "validation temporelle en production : performance réelle à un an"], taille=18, fond=AMBRE_CLAIR, couleur_titre=AMBRE)
texte(s, 0.6, 5.85, 12.1, 0.8, "« La fuite, je l'ai traitée et prouvée. La stabilité dans le temps se mesure en "
      "production. »", taille=18, couleur=NUIT, italique=True)

s = reserve("Homogénéité entre groupes (train, hors pli)", ["C2", "C5"],
            "ROC-AUC par taille et par zone, sur des prédictions hors pli du train. Tous les groupes sont proches de "
            "l'ensemble (0,87) ; les grandes entreprises sont le point le plus bas.")
image(s, "homogeneite_groupes.png", 0.5, 1.85, 12.3, 3.9)
puces(s, 0.6, 5.9, 12.1, 0.9, [
    [G("Lecture : "), N("ROC-AUC de 0,82 (GE) à 0,89 (TPE) ; par zone de 0,85 à 0,88 ; la localisation n'a pas de poids "
                        "propre dans le modèle (12.3)")]], taille=15)

s = reserve("La fiche et l'ordre de traitement", ["C6", "C2"],
            "Priorité = probabilité × poids de criticité. Un classement global reléguait un fournisseur à 0,88 derrière des "
            "fournisseurs à 0,32 : d'où une file de travail par niveau, triée par priorité.")
tableau(s, 0.6, 1.9, 7.2, 4.5, ["Champ", "Pourquoi"], [2.6, 4.6], [
    ("Probabilité, niveau", "estimation du risque, action à engager"), ("Criticité, priorité", "gravité, ordre de traitement"),
    ("3 facteurs principaux", "choisir l'action ; droit de réponse"),
    ("Données manquantes", "nuancer, demander la donnée"), ("Versions, date", "reproduire le score"),
    ("Contestable jusqu'au", "droit de réponse effectif")], taille=14)
carte(s, 8.2, 1.9, 4.5, 4.5, "Ordre : niveau, puis priorité", [
    "priorité = probabilité × poids (1, 2, 3)", "une file par niveau : actions lourdes / surveillance",
    "évite qu'un fournisseur à 0,88 passe derrière un fournisseur à 0,32"], taille=15)

s = reserve("Le contrat d'interface de l'API (v1)", ["C6", "C7"],
            "Le contrat dit à la DSI exactement quoi envoyer et quoi recevoir. Il protège le modèle : une entrée hors "
            "contrat est refusée (422, motif en clair) au lieu de produire un score faux. La fuite est bloquée dès l'entrée.")
tableau(s, 0.6, 1.85, 12.1, 4.3, ["Élément", "Règle"], [2.8, 9.3], [
    ("Points d'accès", "GET /v1/sante · POST /v1/score"),
    ("Obligatoires", "fournisseur_id, categorie_achat"),
    ("Facultatifs", "15 variables sources ; une absence est remplacée par la médiane et signalée"),
    ("Valeurs", "brutes acceptées (« 54,2 % », « 1 200 k€ », « oui ») : la chaîne Silver convertit"),
    ("Interdits", "résultats connus après coup (fuite) ; code acheteur et commentaire (RGPD)"),
    ("Refus (422)", "champ inconnu ou manquant, catégorie inconnue, valeur non numérique ou hors plage"),
    ("Sortie", "une fiche typée par fournisseur, triée par niveau puis par priorité"),
    ("Version", "/v1 : un changement de contrat crée une version 2 sans casser l'intégration")], taille=14)
texte(s, 0.6, 6.3, 12.1, 0.5, "Exemple de refus : « champ interdit : risque_defaut (cible du modèle, connue après coup) »",
      taille=14, couleur=GRIS, italique=True)

s = reserve("Du notebook à l'outil : le packaging", ["C6", "C9"],
            "Un modèle dans un notebook n'est pas encore un outil. Six éléments, tous réalisés et testés. Preuves : la CI "
            "réussit sur une machine Linux vierge ; le conteneur redonne exactement les scores du notebook ; l'image est "
            "publiée automatiquement après les tests. La mise en production reste validée par un humain.")
for i, (t, c) in enumerate([
        ("Contrat d'interface", "ce que l'API accepte et renvoie ; refus motivé (422) hors contrat"),
        ("Commande batch", "risque-batch : fiches du panel et alertes, chaque mois"),
        ("Paquet installable", "pyproject.toml, version 1.0.0, Python 3.12 figé"),
        ("Conteneur Docker", "le service identique sur tout serveur ; mêmes scores que le notebook"),
        ("CI et livraison continue", "53 tests à chaque push ; si vert, image publiée (ghcr.io)"),
        ("Documentation", "fiche du modèle, guide de l'acheteur, documentation de l'API")]):
    carte(s, 0.6 + (i % 3) * 4.1, 1.9 + (i // 3) * 2.2, 3.85, 1.95, t, c, taille=15,
          fond=AMBRE_CLAIR if t in ("Conteneur Docker", "CI et livraison continue") else FOND_CARTE,
          couleur_titre=AMBRE if t in ("Conteneur Docker", "CI et livraison continue") else NUIT)
texte(s, 0.6, 6.4, 12.1, 0.45, "Reproductible : données versionnées, dépendances et Python figés, graine unique, paramètres "
      "centralisés. Mise en production validée par un humain (chaîne de livraison).", taille=13, couleur=GRIS, italique=True)

s = reserve("Accès et sécurité : le moindre privilège", ["C7", "C2"],
            "Chacun ne voit que ce dont il a besoin. Une étiquette « risque élevé » qui circule peut nuire au fournisseur.")
tableau(s, 0.6, 1.9, 12.1, 4.3, ["Qui", "Accès", "Pourquoi"], [2.6, 4.5, 5.0], [
    ("Acheteur", "fiches de son portefeuille", "décider pour ses fournisseurs"),
    ("Direction des achats", "tout le panel, tableau de bord", "pilotage, arbitrage"),
    ("Juridique", "archive, sur demande", "contestations"),
    ("Fournisseur", "sa propre fiche, sur demande", "droit de réponse"),
    ("Équipe data", "données pseudonymisées, indicateurs", "surveiller, réentraîner"),
    ("Autres fournisseurs", "aucun", "information exploitable par un concurrent")], taille=14)
texte(s, 0.6, 6.35, 12.1, 0.5, "Sécurité : authentification, HTTPS, journal des accès ; RGPD : pseudonymisation, sel hors "
      "du code ; aucune action automatique", taille=14, couleur=GRIS, italique=True)

s = reserve("Délai de livraison : résultats et usage", ["C8"],
            "Marges calculées sur le train, vérifiées sur le test. Plancher de 1 jour (456 fournisseurs) à faire "
            "confirmer par le client.")
tableau(s, 0.6, 1.9, 6.4, 2.3, ["Mesure (test)", "Sans modèle", "Ridge"], [2.6, 1.9, 1.9], [
    ("MAE (jours)", "17,0", "11,8"), ("RMSE (jours)", "20,9", "14,8"), ("R²", "0,00", "0,50")], taille=14)
tableau(s, 7.3, 1.9, 5.4, 2.3, ["Criticité", "Marge", "À temps (test)"], [1.8, 1.6, 2.0], [
    ("Élevée", "+ 19 j", "90,1 %"), ("Moyenne", "+ 13 j", "80,7 %"), ("Faible", "+ 13 j", "80,6 %")], taille=14)
carte(s, 0.6, 4.5, 5.9, 2.25, "Peut servir à", ["planifier stocks et commandes", "comparer des fournisseurs",
                                                 "nouveaux fournisseurs sans historique"], taille=14)
carte(s, 6.8, 4.5, 5.9, 2.25, "Ne doit pas servir à", ["promettre une date au jour près",
                                                        "sanctionner sur un délai prédit", "prédire le risque (fuite)"],
      taille=14, fond=AMBRE_CLAIR, couleur_titre=AMBRE)

s = reserve("Versioning et reproductibilité d'un score", ["C9"],
            "Pour répondre à une contestation des mois plus tard : six éléments à conserver. MLflow fait le lien entre git, "
            "DVC et le modèle ; prévu dans l'architecture cible.")
for i, (t, c) in enumerate([("Données", "versions datées du Bronze, SHA-256 (équivalent DVC)"), ("Code", "git"),
                            ("Modèle", "model.joblib 1.0, fiche d'identité (registre MLflow cible)"),
                            ("Paramètres", "version P1 sur chaque fiche"), ("Fiche", "archivée, au moins 30 jours"),
                            ("Environnement", "versions figées (requirements.txt)")]):
    carte(s, 0.6 + (i % 3) * 4.1, 1.9 + (i // 3) * 2.45, 3.85, 2.2, t, c, taille=17)

s = reserve("MLOps : sept piliers, et les retours du terrain", ["C9"],
            "Le MLOps n'est pas un outil mais une démarche : déployer, surveiller et faire évoluer un modèle de façon fiable "
            "et traçable, parce qu'un modèle se dégrade quand le monde change.")
for i, (t, c) in enumerate([("Reproductibilité", "chaîne rejouable, versions figées"), ("Versioning", "git, Bronze, MLflow"),
                            ("Automatisation", "tests, batch mensuel"), ("Déploiement", "modèle sérialisé, API, SRM"),
                            ("Surveillance", "dérive par segment, performance"), ("Réentraînement", "déclencheurs, cycle de vie"),
                            ("Gouvernance", "validation achats, archive, droit de réponse")]):
    carte(s, 0.6 + (i % 4) * 3.05, 1.9 + (i // 4) * 1.7, 2.85, 1.5, t, c, taille=13)
carte(s, 9.75, 3.6, 2.95, 1.5, "Retours du terrain", "contestations, avis, actions, sondages", taille=13,
      fond=AMBRE_CLAIR, couleur_titre=AMBRE)
texte(s, 0.6, 5.5, 12.1, 1.2, [[G("Sondages : "), N("acheteurs une fois par an (utilité, compréhension, confiance, charge) ; "
                                                     "fournisseurs après une contestation (transparence, équité perçue) ; "
                                                     "croisés avec des mesures d'usage objectives.")]], taille=15)

s = reserve("Mes choix et les alternatives écartées", ["C1 → C9"],
            "Pour la question « Qu'avez-vous apporté personnellement ? ». Chaque ligne : ma décision, ce que j'ai écarté "
            "et pourquoi. Les choix techniques que j'ai retenus (règle de coût, PSI…) se justifient de la même façon.")
tableau(s, 0.6, 1.85, 12.1, 4.95, ["Mon choix", "Alternative écartée", "Pourquoi"], [4.2, 3.4, 4.5], [
    ("Aide à la décision, l'acheteur décide", "un outil qui décide seul", "conséquences lourdes d'un déréférencement"),
    ("Logistique plutôt que forêt aléatoire", "le meilleur score", "écart non significatif, robustesse"),
    ("Localisation créée, gardée sous contrôle", "48 % de vide, ou suppression", "information et suivi géographique"),
    ("Pseudonymiser, délai de contestation", "supprimer ; score sans recours", "droit de réponse du fournisseur"),
    ("Pas de seuil par taille", "baisser le seuil des GE", "égalité de traitement"),
    ("Rien modifier sans le client", "corriger les valeurs extrêmes", "donnée présumée juste"),
    ("Revue annuelle, batch mensuel", "revue trimestrielle", "charge des acheteurs"),
    ("Comprendre avant de réentraîner", "réentraîner à chaque dérive", "erreur de données ou crise réelle"),
    ("Marge de sécurité sur le délai", "délai prédit tel quel", "seul le retard menace"),
    ("Sondages acheteurs et fournisseurs", "indicateurs chiffrés seuls", "adhésion et équité perçue")], taille=12)

s = reserve("Biais, dérives, confidentialité et garde-fous", ["C2", "C9"],
            "Pour la question « quels sont vos garde-fous ? ». Chaque risque a une réponse dans le projet (notebook, 14.4). "
            "Le garde-fou principal reste la décision humaine.")
tableau(s, 0.6, 1.85, 12.1, 4.55, ["Risque", "Réponse dans le projet"], [3.0, 9.1], [
    ("Biais de taille", "équité mesurée sur les résultats ; pas de seuil par taille ; GE critiques examinées"),
    ("Biais d'automatisation", "facteurs affichés, « vous décidez », aucune action automatique, retour motivé"),
    ("Données historiques", "origine de la cible à documenter avec le client ; équité suivie en production"),
    ("Fuite de données", "variables connues après coup exclues, et refusées par l'API"),
    ("Dérive", "suivi mensuel par segment ; mesure réelle à un an ; déclencheurs chiffrés"),
    ("Confidentialité", "pseudonymisation, minimisation, accès par portefeuille, HTTPS"),
    ("Décision contestée", "facteurs, délai de contestation, archive, versions"),
    ("Mauvais modèle en service", "test unique, modèle en ombre, validation achats, retour arrière")], taille=13)
texte(s, 0.6, 6.45, 12.1, 0.4, "Garde-fou principal : l'outil hiérarchise et explique ; l'acheteur décide.",
      taille=14, couleur=NUIT, italique=True)

s = reserve("Les douze limites identifiées", ["C8", "C9"],
            "Chaque limite a son traitement actuel et une recommandation (notebook, 14.3).")
limites = ["1. Risque géographique : pas de pays exact", "2. Valeurs plafonnées, aux bornes ou très étalées",
           "3. Détection plus faible des grandes entreprises", "4. Validation non temporelle (une seule période)",
           "5. Données manquantes fréquentes", "6. Les explications sont des associations, pas des causes",
           "7. Hypothèses métier à valider par le client", "8. Dépendance à une source externe (solvabilité)",
           "9. Mise en exploitation à l'état d'esquisse", "10. Délai de livraison : précision limitée",
           "11. Biais d'automatisation", "12. Biais possible des données historiques"]
for col in range(2):
    texte(s, 0.6 + col * 6.2, 1.95, 5.9, 4.8, [[N(l)] for l in limites[col * 6:(col + 1) * 6]], taille=17,
          espace_apres=12)

s = reserve("Les sept recommandations", ["C8", "C9"],
            "Prochaines étapes pour le client, chacune reliée à une limite (notebook, 14.2).")
for i, (t, c) in enumerate([("1. Atelier de validation", "coûts, seuils, poids, délais, fréquences"),
                            ("2. Pilote", "une ou deux catégories, une revue"),
                            ("3. Sécuriser et intégrer", "DSI : authentification, SRM, archivage"),
                            ("4. Compléter les données", "pays exact, grands groupes, plafonds"),
                            ("5. Examiner les GE", "grandes entreprises critiques, à chaque revue annuelle"),
                            ("6. Suivre dès le départ", "dérive, archive, performance réelle à un an"),
                            ("7. Préparer la version 2", "risque pays, logarithme, interactions")]):
    carte(s, 0.6 + (i % 4) * 3.05, 1.9 + (i // 4) * 2.4, 2.85, 2.15, t, c, taille=14)

s = reserve("Conformité aux exigences de l'énoncé", ["C1 → C9"],
            "Toutes les exigences du tableau de conformité du notebook sont satisfaites.")
for i, (code, contenu) in enumerate([
        ("C1", "cadrage, données, gouvernance, jointure"), ("C2", "déréférencement, équité, transparence, RGPD"),
        ("C3", "nettoyage, manquants, fuites, variables créées"), ("C4", "baseline, 2 familles, ROC, matrice, seuil"),
        ("C5", "validation croisée, seuil selon le coût, permutation"), ("C6", "modèle sérialisé, API, exemple d'usage"),
        ("C7", "batch périodique, intégration SRM"), ("C8", "AUC / PR, impacts métier, régression du délai"),
        ("C9", "dérive, réentraînement, équité, versioning")]):
    titre_c = COMPETENCES[code].replace("Mesurer performance et impacts", "Performance et impacts")
    carte(s, 0.6 + (i % 3) * 4.1, 1.9 + (i // 3) * 1.65, 3.85, 1.45, f"✓ {code} · {titre_c}", contenu, taille=14)

# ================================================================ Compléments calculés
assert COMPTEUR["principal"] == N_PRINCIPALES, f"{COMPTEUR['principal']} diapositives principales, {N_PRINCIPALES} annoncées"
for (num, _, comp), case in zip(PLAN, CASES_PLAN):
    nums = ETAPES[int(num)]
    run = case.text_frame.paragraphs[0].runs[0]
    run.text = f"{comp} · diapos {nums[0]} à {nums[-1]}"
for i, (code, _, _) in enumerate(INTITULES, start=1):
    cel = TABLE_FIL.cell(i, 3)
    cel.text = ", ".join(map(str, REPERES.get(code, [])))
    for r in cel.text_frame.paragraphs[0].runs:
        r.font.name, r.font.size, r.font.color.rgb = CORPS, Pt(14), ENCRE
NOTES_MERCI.text = ("Diapositives de réserve, pour les questions (taper le numéro puis Entrée en mode présentation) : "
                    + " ; ".join(f"{lib} = diapositive {num} ({titre})" for lib, num, titre in RESERVES))

prs.save(SORTIE)
print(f"{len(prs.slides)} diapositives ({N_PRINCIPALES} principales, {len(RESERVES)} en réserve) → {SORTIE.name}")
for code, nums in REPERES.items():
    print(code, nums)
