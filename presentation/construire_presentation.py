"""Construit le support de soutenance (presentation/presentation_risque_fournisseur.pptx).

Chaque diapositive porte un message, le repère des compétences du référentiel qu'elle démontre,
son numéro et des notes d'orateur. Les graphiques viennent du notebook exécuté
(python presentation/extraire_graphiques.py).

Usage : python presentation/construire_presentation.py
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
SORTIE = ICI / "presentation_risque_fournisseur.pptx"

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
N_PRINCIPALES = 20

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


def diapo(titre, codes, num, notes):
    """Diapositive de contenu : repères de compétences, titre-message, numéro, pied de page, notes."""
    s = prs.slides.add_slide(VIDE)
    pastilles(s, codes)
    texte(s, 0.6, 0.85, LARGEUR - 1.2, 0.9, titre, taille=30, couleur=NUIT, gras=True, police=TITRE,
          ancre=MSO_ANCHOR.TOP)
    numero(s, f"{num} / {N_PRINCIPALES}" if isinstance(num, int) else num)
    s.notes_slide.notes_text_frame.text = notes
    return s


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

# ---------------------------------------------------------------- 1. Titre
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
    "Présentation du cas d'usage 09 : défaut / risque fournisseur. En une phrase : un outil qui hiérarchise le panel "
    "par niveau de risque pour que la direction des achats concentre sa surveillance là où elle compte, la décision "
    "restant humaine.")

# ---------------------------------------------------------------- 2. Besoin
s = diapo("Le besoin : prioriser la surveillance d'un panel de 5 000 fournisseurs", ["C1"], 2,
          "Partir du métier. Une rupture d'approvisionnement peut arrêter une ligne de production et faire manquer des "
          "livraisons clients. On ne peut pas surveiller finement 5 000 fournisseurs : il faut prioriser. L'outil ne "
          "décide pas : un déréférencement a des conséquences lourdes, la décision reste à l'acheteur (aide à la décision).")
etapes = [("Panel", "5 000 fournisseurs, revus périodiquement"),
          ("Outil", "probabilité de risque, niveau, facteurs explicatifs"),
          ("Acheteur", "examine, échange avec le fournisseur, décide")]
for i, (t, c) in enumerate(etapes):
    x = 0.6 + i * 4.1
    carte(s, x, 2.1, 3.6, 1.6, t, c, taille=15)
    if i < 2:
        fl = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x + 3.67), Inches(2.7), Inches(0.36), Inches(0.4))
        fl.fill.solid(); fl.fill.fore_color.rgb = AMBRE; fl.line.fill.background()
puces(s, 0.6, 4.2, 12.1, 2.5, [
    [G("Enjeu : "), N("une rupture peut arrêter une ligne de production et faire manquer des livraisons clients")],
    [G("Contrainte : "), N("impossible de surveiller finement tout le panel ; il faut concentrer l'effort")],
    [G("Objectif : "), N("hiérarchiser le panel par niveau de risque pour cibler surveillance et plans de mitigation "
                         "(audit, double sourcing, garanties)")],
    [G("Principe : "), N("un outil d'aide à la décision ; la décision finale reste humaine et contextualisée")]])

# ---------------------------------------------------------------- 3. Fil conducteur
s = diapo("Fil conducteur : les 9 compétences du référentiel", ["C1 → C9"], 3,
          "Annoncer le parcours : la présentation suit le référentiel de C1 à C9. Le repère en haut de chaque "
          "diapositive indique la compétence démontrée.")
lignes = [("C1", "Identifier un jeu de données pertinent", "besoin métier, sources, gouvernance, référentiel", "2, 4"),
          ("C2", "Risques éthiques, sociétaux et conformité", "déréférencement, équité, droit de réponse, RGPD", "5, 12, 13"),
          ("C3", "Préparer les données", "nettoyage, manquants, fuites, variables créées", "6, 7"),
          ("C4", "Choisir un modèle (démarche scientifique)", "baseline, deux familles, métriques, seuil", "7, 8, 10, 11"),
          ("C5", "Entraîner le modèle", "validation croisée, réglage, robustesse, coût", "9, 10, 12"),
          ("C6", "Implémenter la solution", "modèle sérialisé, API, fiche", "16"),
          ("C7", "Architecture cible et contraintes", "batch périodique, SRM, sécurité", "17"),
          ("C8", "Mesurer la performance et les impacts", "test, impacts métier, équité, délai", "11 à 15"),
          ("C9", "Amélioration continue", "dérive, réentraînement, versioning", "18")]
tableau = s.shapes.add_table(len(lignes) + 1, 4, Inches(0.6), Inches(1.85), Inches(12.1), Inches(4.9)).table
for j, (entete, larg) in enumerate([("Comp.", 0.9), ("Intitulé (énoncé)", 4.4), ("Dans le projet", 5.2), ("Diapositives", 1.6)]):
    tableau.columns[j].width = Inches(larg)
    tableau.cell(0, j).text = entete
for i, ligne in enumerate(lignes, start=1):
    for j, v in enumerate(ligne):
        tableau.cell(i, j).text = v
for i in range(len(lignes) + 1):
    for j in range(4):
        cel = tableau.cell(i, j)
        cel.fill.solid()
        cel.fill.fore_color.rgb = NUIT if i == 0 else (FOND_CARTE if i % 2 else BLANC)
        cel.margin_top = cel.margin_bottom = Inches(0.04)
        for p in cel.text_frame.paragraphs:
            for r in p.runs:
                r.font.name, r.font.size = CORPS, Pt(14)
                r.font.bold = i == 0 or j == 0
                r.font.color.rgb = BLANC if i == 0 else (AMBRE if j == 0 else ENCRE)

# ---------------------------------------------------------------- 4. Données
s = diapo("Des données riches, mais volontairement imparfaites", ["C1"], 4,
          "Trois fichiers fournis par l'école. Les défauts sont voulus par l'énoncé et font partie de l'évaluation. "
          "Point de gouvernance : en production, la santé financière viendrait d'un prestataire externe de données de "
          "solvabilité. Données complémentaires utiles : pays exact et indicateur de risque pays.")
carte(s, 0.6, 1.9, 5.8, 2.3, "Trois sources", [
    "Panel : 5 035 lignes × 27 colonnes", "Échantillon : 50 fournisseurs", "Référentiel : 9 catégories d'achat (criticité)"],
      taille=15)
carte(s, 0.6, 4.4, 5.8, 2.3, "Six familles de variables", [
    "Santé financière · Performance · Relation commerciale", "Profil · Contexte interne",
    "Constaté après coup (fuites) · Cibles"], taille=15)
chiffres = [("35", "doublons exacts supprimés"), ("39 %", "des fournisseurs ont au moins une donnée manquante"),
            ("3", "formats de date mêlés"), ("100 %", "de jointure avec le référentiel après harmonisation (56 % avant)")]
for i, (v, l) in enumerate(chiffres):
    chiffre(s, 7.0 + (i % 2) * 3.0, 1.95 + (i // 2) * 1.75, 2.8, v, l)
texte(s, 7.0, 5.65, 5.7, 1.0, [[G("Gouvernance : "), N("en production, santé financière et chiffre d'affaires "
                                                         "proviennent d'un prestataire externe ; le pays exact serait "
                                                         "une donnée complémentaire précieuse.")]], taille=14)

# ---------------------------------------------------------------- 5. Éthique
s = diapo("Un outil qui ne doit pas nuire", ["C2"], 5,
          "Chaque enjeu de l'énoncé reçoit une réponse concrète dans le projet. Insister sur le droit de réponse : "
          "facteurs explicatifs sur chaque fiche et procédure de contestation.")
enjeux = [("Déréférencement", "conséquences lourdes : décision humaine, actions graduées (surveillance, puis actions lourdes)"),
          ("Équité selon la taille", "contrôle chiffré : pas de pénalité selon la taille, pas de seuil par taille"),
          ("Dépendance mutuelle", "un fournisseur dépendant est fragile : prudence avant toute action lourde"),
          ("Transparence et droit de réponse", "facteurs sur chaque fiche, contestation possible pendant 30 jours"),
          ("RGPD", "code acheteur pseudonymisé, commentaire libre exclu, accès par portefeuille"),
          ("Variables écartées", "fuites, leurres, identifiant : décisions tracées et justifiées")]
for i, (t, c) in enumerate(enjeux):
    carte(s, 0.6 + (i % 3) * 4.1, 1.9 + (i // 3) * 2.45, 3.85, 2.2, t, c, taille=16)

# ---------------------------------------------------------------- 6. Bronze / Silver / Gold
s = diapo("Une chaîne de données traçable : Bronze → Silver → Gold", ["C3"], 6,
          "Bronze : copie brute, jamais modifiée, avec empreinte SHA-256. Silver : nettoyage déterministe, ligne par "
          "ligne, rejoué à l'identique en production, 12 contrôles bloquants. Gold : jointure du référentiel, variables "
          "créées, séparation 80/20 stratifiée. L'imputation est apprise dans le pipeline, sur le train uniquement.")
image(s, "schema_mise_en_place.png", 0.5, 1.8, 8.3, 4.9)
puces(s, 9.1, 1.95, 3.7, 4.8, [
    [G("Bronze : "), N("copie brute versionnée, empreinte SHA-256")],
    [G("Silver : "), N("formats, dates, doublons ; 12 contrôles bloquants")],
    [G("Gold : "), N("référentiel, variables créées (volume / CA, fragilité × dépendance)")],
    [G("Valeurs extrêmes : "), N("présumées justes, signalées, soumises au client")]], taille=15)

# ---------------------------------------------------------------- 7. Fuites et leurres
s = diapo("Deux pièges déjoués : la fuite de données et les leurres", ["C3", "C4"], 7,
          "La fuite : deux variables connues seulement après la revue. Contre-expérience : avec elles, AUC = 1,000, "
          "un modèle parfait et inutilisable. Les leurres : couleur du logo et jour de référencement, sans lien avec le "
          "risque, exclus ; leur importance est nulle sur le test.")
image(s, "fuite_auc.png", 0.5, 1.8, 6.8, 4.9)
carte(s, 7.6, 1.9, 5.1, 2.35, "Fuite : connue après coup", [
    "Montant de la défaillance : AUC seule = 1,0", "Rupture constatée : 753 sur 753 à risque",
    "→ exclues du modèle, utilisées pour évaluer"], taille=14)
carte(s, 7.6, 4.45, 5.1, 2.25, "Leurres : sans lien avec le risque", [
    "Couleur du logo (p = 0,54), jour de référencement", "→ exclus ; importance nulle confirmée sur le test"], taille=14)

# ---------------------------------------------------------------- 8. Choix du modèle
s = diapo("La robustesse avant la performance", ["C4"], 8,
          "Baseline puis deux familles de modèles. Les trois modèles sont à égalité statistique : on choisit sur les "
          "critères fixés à l'avance, et la direction des achats privilégie la robustesse. Métriques : PR-AUC car "
          "classes déséquilibrées ; pas d'accuracy (76 % en répondant toujours « sain ») ; pas de F1 (il suppose qu'une "
          "rupture coûte autant qu'une fausse alerte).")
image(s, "comparaison_modeles.png", 0.5, 1.9, 7.6, 2.9)
puces(s, 0.6, 5.0, 7.4, 1.8, [
    [G("Égalité statistique : "), N("écarts (0,006) inférieurs à la variation entre découpages (0,015 à 0,020)")],
    [G("Régression logistique retenue : "), N("explicable, stable, la plus rapide")]], taille=15)
carte(s, 8.5, 1.9, 4.2, 4.8, "Pourquoi la PR-AUC", [
    "24 % de fournisseurs à risque : classes déséquilibrées", "Accuracy trompeuse : 76 % en disant toujours « sain »",
    "F1 écarté : il suppose qu'une rupture coûte autant qu'une fausse alerte"], taille=14)

# ---------------------------------------------------------------- 9. Entraînement
s = diapo("Un modèle qui tient avec des données imparfaites", ["C5"], 9,
          "Validation croisée à 5 plis sur le train ; le test reste intact. Réglage de C : toutes les valeurs se valent "
          "en performance, C = 0,01 donne des probabilités fiables et un seuil stable. Avec 30 % de manques ajoutés, la "
          "logistique passe devant le gradient boosting.")
image(s, "resistance_manquants.png", 0.5, 1.8, 7.5, 4.9)
puces(s, 8.4, 1.95, 4.4, 4.8, [
    [G("Validation croisée "), N("à 5 plis sur le train ; test jamais utilisé")],
    [G("Réglage : "), N("C = 0,01, probabilités fiables et seuil stable")],
    [G("Stabilité : "), N("5 plis × 5 répétitions")],
    [G("30 % de manques ajoutés : "), N("logistique 0,686 contre 0,675 pour le boosting")]], taille=15)

# ---------------------------------------------------------------- 10. Seuils
s = diapo("Deux seuils, justifiés par le coût de l'erreur", ["C4", "C5"], 10,
          "Si une rupture coûte k fois plus qu'une action à tort, agir est rentable dès que la probabilité dépasse "
          "1 / (1 + k). Vérifié sur les données : le minimum de coût tombe là où la règle le prévoit. Deux niveaux : "
          "Modéré tourné vers le rappel, Élevé vers la précision. k = 3 et k = 1 sont des hypothèses à valider par le client.")
image(s, "cout_seuil.png", 0.5, 1.8, 7.3, 4.2)
texte(s, 0.6, 6.15, 7.2, 0.6, [[G("Règle : "), N("seuil = 1 / (1 + k), k = coût d'une rupture / coût d'une action à tort")]],
      taille=15)
carte(s, 8.2, 1.9, 4.5, 2.25, "Modéré : probabilité ≥ 0,25", [
    "k = 3 : surveillance légère", "privilégie le rappel (détection)"], taille=15, fond=AMBRE_CLAIR, couleur_titre=AMBRE)
carte(s, 8.2, 4.35, 4.5, 2.35, "Élevé : probabilité ≥ 0,50", [
    "k = 1 : audit, double sourcing", "privilégie la précision", "hypothèses à valider par le client"], taille=15)

# ---------------------------------------------------------------- 11. Résultats sur le test
s = diapo("Des résultats honnêtes, sur 1 000 fournisseurs jamais vus", ["C4", "C8"], 11,
          "Le jeu de test n'a servi à aucun choix ; on l'utilise une fois et on accepte le résultat. Léger recul par "
          "rapport à la validation croisée, à l'intérieur de l'intervalle de confiance : pas de surapprentissage. "
          "Ce sont ces chiffres-là qu'on annonce au client.")
for i, (v, l) in enumerate([("0,84", "ROC-AUC (hasard : 0,50)"), ("0,70", "PR-AUC, près de 3 fois la baseline"),
                            ("73 %", "des fournisseurs à risque repérés (seuil 0,25)"),
                            ("75 %", "des alertes justifiées au niveau Élevé")]):
    chiffre(s, 0.6 + i * 3.1, 1.85, 2.9, v, l)
image(s, "roc_pr_test.png", 0.5, 3.35, 12.3, 3.55)

# ---------------------------------------------------------------- 12. Explicabilité
s = diapo("Chaque score est expliqué", ["C2", "C5", "C8"], 12,
          "À gauche, l'importance globale : six variables portent la performance, les leurres sont au niveau zéro. À "
          "droite, un fournisseur : pourquoi il passe de 0,15 à 0,60 ; ses retards sont manquants, il faut demander la "
          "donnée avant d'agir. C'est le support de l'échange contradictoire avec le fournisseur.")
image(s, "importance_permutation.png", 0.5, 1.8, 6.2, 4.4)
image(s, "contributions_fournisseur.png", 6.9, 1.8, 5.95, 4.4)
texte(s, 0.6, 6.3, 6.0, 0.5, "Importance globale : 6 variables portent la performance ; leurres à zéro", taille=13,
      couleur=GRIS, italique=True)
texte(s, 6.9, 6.3, 5.9, 0.5, "Un fournisseur : ce qui augmente (rouge) ou diminue (bleu) son score", taille=13,
      couleur=GRIS, italique=True)

# ---------------------------------------------------------------- 13. Équité
s = diapo("Pas de pénalité selon la taille du fournisseur", ["C2", "C8"], 13,
          "Points pleins : test ; points vides : train, quatre fois plus grand. Les fausses alertes sont identiques "
          "quelle que soit la taille. Les grandes entreprises à risque sont moins bien détectées : trou de protection "
          "pour l'entreprise, compensé par un examen systématique, sans seuil par taille (égalité de traitement).")
image(s, "equite_taille.png", 0.5, 1.8, 12.3, 3.2)
carte(s, 0.6, 5.15, 5.9, 1.6, "Fausses alertes : équilibrées", [
    "environ 21 % (seuil 0,25) et 5 % (0,50) pour toutes les tailles"], taille=14)
carte(s, 6.8, 5.15, 5.9, 1.6, "Grandes entreprises : moins détectées", [
    "examen systématique des GE critiques ; pas de seuil par taille"], taille=14, fond=AMBRE_CLAIR, couleur_titre=AMBRE)

# ---------------------------------------------------------------- 14. Impacts métier
s = diapo("7 ruptures sur 10 anticipées, en surveillant un tiers du panel", ["C8"], 14,
          "On vérifie après coup avec les ruptures réellement survenues : 157 sur le test. 71 % avaient été signalées "
          "à l'avance, deux fois plus qu'une surveillance au hasard avec le même effort. Anticipées, pas évitées : "
          "c'est le plan d'action de l'acheteur qui évite la rupture.")
chiffre(s, 0.6, 1.9, 3.6, "71 %", "des ruptures réellement survenues signalées à l'avance")
chiffre(s, 0.6, 3.4, 3.6, "× 2", "par rapport à une surveillance au hasard, à effort égal")
chiffre(s, 0.6, 4.9, 3.6, "÷ 2", "coût total des erreurs par rapport à la meilleure stratégie sans outil")
image(s, "ruptures_anticipees.png", 4.5, 1.85, 8.3, 3.7)
forme(s, 4.6, 5.75, 8.1, 1.05, FOND_CARTE)
texte(s, 4.8, 5.85, 7.7, 0.9, "« En ne surveillant qu'un tiers de votre panel, l'outil vous aurait signalé à l'avance "
      "7 ruptures sur 10. Il vous donne le temps d'agir ; c'est votre plan d'action qui évitera la rupture. »",
      taille=14, couleur=NUIT, italique=True, ancre=MSO_ANCHOR.MIDDLE)

# ---------------------------------------------------------------- 15. Délai de livraison
s = diapo("En complément : estimer le délai de livraison", ["C8"], 15,
          "Cible secondaire, jamais utilisée pour prédire le risque. Ridge retenue. 12 jours d'erreur moyenne : "
          "utilisable avec une marge de sécurité selon la criticité, vérifiée sur le test. Surtout utile pour les "
          "nouveaux fournisseurs, sans historique. Jamais de sanction sur un délai prédit.")
image(s, "delai_predit_reel.png", 0.5, 1.8, 4.9, 4.95)
chiffre(s, 5.8, 1.9, 3.3, "11,8 j", "erreur moyenne (17,0 sans modèle)")
chiffre(s, 9.3, 1.9, 3.3, "R² 0,50", "la moitié des écarts expliquée")
carte(s, 5.8, 3.55, 6.9, 1.6, "Marge de sécurité selon la criticité", [
    "catégories critiques : + 19 jours → 90 % à temps ; autres : + 13 jours → 80 %"], taille=14)
puces(s, 5.8, 5.4, 6.9, 1.4, [
    [G("Utile : "), N("planifier stocks et commandes, surtout pour les nouveaux fournisseurs")],
    [G("Jamais : "), N("promettre une date au jour près ou sanctionner sur un délai prédit")]], taille=14)

# ---------------------------------------------------------------- 16. Implémentation
s = diapo("De la donnée brute à la fiche de l'acheteur", ["C6"], 16,
          "Le modèle sérialisé (11 Ko) contient le pipeline complet et sa fiche d'identité. Le scoring rejoue la même "
          "chaîne Silver → Gold : vérifié identique au Gold. L'API refuse une donnée inexploitable (code 422) plutôt que "
          "de renvoyer un score faux. Exemple réel : FOU-001840.")
forme(s, 0.6, 1.85, 6.2, 4.95, FOND_CARTE)
texte(s, 0.85, 2.0, 5.8, 0.4, "Fiche de scoring · FOU-001840", taille=17, couleur=NUIT, gras=True)
champs = [("Probabilité", "0,60"), ("Niveau", "Élevé"), ("Criticité", "Moyenne (Prestations IT)"),
          ("Priorité", "1,20"), ("Facteurs", "fragilité × dépendance ; capacité ; santé financière"),
          ("Données manquantes", "retards de livraison"), ("Versions", "modèle 1.0 · paramètres P1"),
          ("Contestable", "30 jours")]
for i, (k, v) in enumerate(champs):
    texte(s, 0.85, 2.55 + i * 0.5, 2.1, 0.45, k, taille=14, couleur=GRIS, gras=True)
    texte(s, 3.0, 2.55 + i * 0.5, 3.7, 0.45, v, taille=14, couleur=AMBRE if k == "Niveau" else ENCRE,
          gras=k == "Niveau")
puces(s, 7.2, 1.95, 5.6, 4.8, [
    [G("Modèle sérialisé : "), N("pipeline complet, 11 Ko, fiche d'identité")],
    [G("Même chaîne en production : "), N("données brutes → Silver → Gold, vérifiée identique")],
    [G("API : "), N("POST /score et GET /sante ; refus motivé (422) d'une donnée inexploitable")],
    [G("Fiche : "), N("triée par niveau puis par priorité (probabilité × criticité)")],
    [G("Aide à la décision : "), N("l'acheteur décide")]], taille=15)

# ---------------------------------------------------------------- 17. Architecture
s = diapo("Une architecture intégrée au SRM", ["C7"], 17,
          "Deux rythmes séparés : la machine (tout le panel en une seconde, chaque mois) et les acheteurs (revue "
          "annuelle). Alerte seulement si un fournisseur change de niveau. Scoring à la demande pour un nouveau "
          "fournisseur, un contrat, une contestation, un signal avant-coureur. Accès par portefeuille.")
image(s, "schema_architecture_cible.png", 0.5, 1.8, 8.6, 4.95)
puces(s, 9.4, 1.95, 3.4, 4.8, [
    [G("Batch mensuel : "), N("alerte si changement de niveau")],
    [G("Revue annuelle "), N("des files Élevé et Modéré")],
    [G("À la demande : "), N("API")],
    [G("Moindre privilège : "), N("chaque acheteur voit son portefeuille")],
    [G("Aucune action "), N("automatique")]], taille=15)

# ---------------------------------------------------------------- 18. Amélioration continue
s = diapo("Un modèle vieillit : il faut le surveiller", ["C9"], 18,
          "Crise sectorielle simulée : invisible sur tout le panel (PSI 0,02), évidente dans le secteur (3,11). D'où le "
          "suivi par segment. Dérive des données : on analyse ; baisse de la performance réelle : on réentraîne. Trois "
          "niveaux de réponse et un cycle de vie candidat, staging, production, archivage. Versioning : git, DVC, MLflow.")
image(s, "derive_secteurs.png", 0.5, 1.8, 7.0, 3.4)
puces(s, 0.6, 5.35, 7.0, 1.5, [
    [G("Règle : "), N("dérive des données → analyse ; baisse de performance réelle → réentraînement")]], taille=15)
carte(s, 7.9, 1.9, 4.8, 2.3, "Trois niveaux de réponse", [
    "recalibrer · réentraîner · refondre"], taille=15)
carte(s, 7.9, 4.4, 4.8, 2.35, "Cycle de vie et versioning", [
    "candidat → staging → production → archivage", "git (code) · DVC (données) · MLflow (modèle)"], taille=14)

# ---------------------------------------------------------------- 19. Conclusion
s = prs.slides.add_slide(VIDE)
fond_sombre(s)
pastilles(s, ["C1 → C9"])
texte(s, 0.6, 0.85, 12.1, 0.9, "Utile, fiable, juste", taille=34, couleur=BLANC, gras=True, police=TITRE)
messages = [("Utile", "7 ruptures sur 10 anticipées en surveillant un tiers du panel, avec les seules données "
                      "disponibles au moment de la revue"),
            ("Fiable", "mesuré sur des fournisseurs jamais vus, choisi pour sa robustesse, surveillé en continu"),
            ("Juste et transparent", "pas de pénalité selon la taille, scores expliqués et contestables ; l'acheteur décide")]
for i, (t, c) in enumerate(messages):
    x = 0.6 + i * 4.1
    forme(s, x, 1.9, 3.85, 2.45, RGBColor(0x26, 0x3A, 0x59))
    texte(s, x + 0.25, 2.05, 3.4, 0.5, t, taille=20, couleur=AMBRE_VIF, gras=True)
    texte(s, x + 0.25, 2.65, 3.4, 1.6, c, taille=14, couleur=BLANC)
texte(s, 0.6, 4.65, 5.9, 0.4, "Limites", taille=18, couleur=AMBRE_VIF, gras=True)
puces(s, 0.6, 5.1, 5.9, 1.9, [
    [("tenue dans le temps à vérifier en production (une seule période)", {"couleur": BLANC})],
    [("grandes entreprises moins bien détectées", {"couleur": BLANC})],
    [("hypothèses métier à valider par le client", {"couleur": BLANC})]], taille=14)
texte(s, 6.8, 4.65, 5.9, 0.4, "Recommandations", taille=18, couleur=AMBRE_VIF, gras=True)
puces(s, 6.8, 5.1, 5.9, 1.9, [
    [("atelier de validation des hypothèses avec les achats", {"couleur": BLANC})],
    [("pilote sur une ou deux catégories avant le déploiement", {"couleur": BLANC})],
    [("suivi dès la mise en service, version 2 préparée", {"couleur": BLANC})]], taille=14)
numero(s, f"19 / {N_PRINCIPALES}", sombre=True)
s.notes_slide.notes_text_frame.text = (
    "Les trois messages. Puis l'honnêteté : trois limites, chacune avec sa réponse. Enfin les prochaines étapes "
    "concrètes pour le client.")

# ---------------------------------------------------------------- 20. Questions
s = prs.slides.add_slide(VIDE)
fond_sombre(s)
texte(s, 0.9, 2.4, 11.5, 1.0, "Merci de votre attention", taille=44, couleur=BLANC, gras=True, police=TITRE)
texte(s, 0.9, 3.5, 11.5, 0.6, "Questions et échanges", taille=24, couleur=AMBRE_VIF, police=TITRE, italique=True)
texte(s, 0.9, 5.3, 11.5, 0.9, [[("Code, notebook, données et modèle : ", {"couleur": BLEU_GLACE}),
                                 ("github.com/ISALLSYNC/Gestion_Risque_Fournisseurs", {"couleur": BLANC, "gras": True})]],
      taille=16)
numero(s, f"20 / {N_PRINCIPALES}", sombre=True)
s.notes_slide.notes_text_frame.text = "Les diapositives de réserve (A1 à A5) répondent aux questions les plus probables."

# ---------------------------------------------------------------- Réserve
s = diapo("Réserve : pourquoi pas le score F1 ?", ["C4"], "A1",
          "Le F1 donne le même poids aux deux erreurs. Notre cadrage dit l'inverse : une rupture coûte plus cher qu'une "
          "fausse alerte. F1 et F2 sont affichés pour information sur le test ; le seuil vient de la règle de coût.")
carte(s, 0.6, 1.9, 5.9, 3.6, "Ce que suppose le F1", [
    "moyenne harmonique de la précision et du rappel", "même poids pour une rupture manquée et une fausse alerte",
    "F2 : rappel compté deux fois, mais « deux fois » est arbitraire"], taille=18)
carte(s, 6.8, 1.9, 5.9, 3.6, "Ce que fait le projet", [
    "comparer les modèles : PR-AUC, sans seuil", "choisir le seuil : règle de coût 1 / (1 + k), k validé par le client",
    "pour information sur le test : F1 0,60 / 0,57 ; F2 0,68 / 0,50"], taille=18, fond=AMBRE_CLAIR, couleur_titre=AMBRE)
texte(s, 0.6, 5.85, 12.1, 0.8, "« Le F1 suppose qu'une rupture coûte autant qu'une fausse alerte, alors que tout le cadrage "
      "dit l'inverse. »", taille=18, couleur=NUIT, italique=True)

s = diapo("Réserve : séparation aléatoire plutôt que temporelle", ["C4", "C9"], "A2",
          "Une seule période observée : la date de référencement est une date d'entrée au panel, pas une date "
          "d'observation. La fuite est traitée ; la tenue dans le temps sera mesurée en production, un an après.")
carte(s, 0.6, 1.9, 5.9, 3.6, "Pourquoi aléatoire", [
    "une seule période observée (photographie du panel)", "date de référencement = entrée au panel, AUC 0,51",
    "séparation stratifiée 80 / 20, graine fixe"], taille=18)
carte(s, 6.8, 1.9, 5.9, 3.6, "Ce qui est maîtrisé, ce qui reste", [
    "fuite traitée et prouvée (AUC 1,0 avec les variables connues après coup)",
    "reste : la stabilité dans le temps (dérive)", "validation temporelle en production : performance réelle à un an"],
      taille=18, fond=AMBRE_CLAIR, couleur_titre=AMBRE)
texte(s, 0.6, 5.85, 12.1, 0.8, "« La fuite, je l'ai traitée et prouvée. La stabilité dans le temps se mesure en production. »",
      taille=18, couleur=NUIT, italique=True)

s = diapo("Réserve : matrices de confusion sur le test", ["C4", "C8"], "A3",
          "VP détectés, FN manqués, FP fausses alertes, VN non signalés. Rappel = VP / (VP + FN) ; "
          "précision = VP / (VP + FP).")
image(s, "matrices_confusion.png", 0.5, 1.85, 12.3, 4.3)
texte(s, 0.6, 6.25, 12.1, 0.5, "Rappel = VP / (VP + FN) · Précision = VP / (VP + FP) · 1 000 fournisseurs dont 240 à risque",
      taille=14, couleur=GRIS, italique=True)

s = diapo("Réserve : versioning et reproductibilité d'un score", ["C9"], "A4",
          "Pour répondre à une contestation des mois plus tard, il faut retrouver exactement ce qui a produit le score : "
          "six éléments. MLflow fait le lien entre git, DVC et le modèle ; il est prévu dans l'architecture cible.")
elements = [("Données", "versions datées du Bronze, SHA-256 (équivalent DVC)"), ("Code", "git"),
            ("Modèle", "model.joblib 1.0, fiche d'identité (registre MLflow cible)"),
            ("Paramètres", "version P1 sur chaque fiche"), ("Fiche", "archivée, au moins 30 jours"),
            ("Environnement", "versions figées (requirements.txt)")]
for i, (t, c) in enumerate(elements):
    carte(s, 0.6 + (i % 3) * 4.1, 1.9 + (i // 3) * 2.45, 3.85, 2.2, t, c, taille=17)

s = diapo("Réserve : conformité aux exigences de l'énoncé", ["C1 → C9"], "A5",
          "Toutes les exigences du tableau de conformité du notebook sont satisfaites.")
conformite = [("C1", "cadrage, données, gouvernance, jointure"), ("C2", "déréférencement, équité, transparence, RGPD"),
              ("C3", "nettoyage, manquants, fuites, variables créées"), ("C4", "baseline, 2 familles, ROC, matrice, seuil"),
              ("C5", "validation croisée, seuil selon le coût, permutation"), ("C6", "modèle sérialisé, API, exemple d'usage"),
              ("C7", "batch périodique, intégration SRM"), ("C8", "AUC / PR, impacts métier, régression du délai"),
              ("C9", "dérive, réentraînement, équité, versioning")]
for i, (code, contenu) in enumerate(conformite):
    carte(s, 0.6 + (i % 3) * 4.1, 1.9 + (i // 3) * 1.65, 3.85, 1.45, f"✓ {code} · {COMPETENCES[code].replace('Mesurer performance et impacts', 'Performance et impacts')}", contenu, taille=14)

prs.save(SORTIE)
print(f"{len(prs.slides)} diapositives → {SORTIE.name}")
