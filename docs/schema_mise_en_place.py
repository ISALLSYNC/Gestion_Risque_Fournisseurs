import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

out = sys.argv[1]

W, H = 16, 7.4
fig, ax = plt.subplots(figsize=(W, H), dpi=150)
ax.set_xlim(0, W)
ax.set_ylim(0, H)
ax.axis("off")
fig.patch.set_facecolor("white")

INK = "#1f2937"
MUTED = "#4b5563"


def box(x, y, w, h, title, lines, fill, edge):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.15",
                                fc=fill, ec=edge, lw=1.6))
    ax.text(x + w / 2, y + h - 0.32, title, ha="center", va="top", fontsize=12.5,
            fontweight="bold", color=INK)
    ax.text(x + 0.18, y + h - 0.85, "\n".join(("    " + l.strip()) if l.startswith("  ") else f"• {l}" for l in lines), ha="left", va="top",
            fontsize=9.3, color=MUTED, linespacing=1.45)


def arrow(p1, p2, style="-|>", ls="-", color=INK, rad=0.0):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle=style, mutation_scale=16, lw=1.6,
                                 color=color, linestyle=ls, connectionstyle=f"arc3,rad={rad}"))


# Bandeaux
ax.text(0.3, 7.05, "Étape 1 — Gestion des données", fontsize=13, fontweight="bold", color="#6b4f1d")

# Ligne 1 : données
y1, h1, w1 = 4.05, 2.8, 3.55
xs = [0.3, 4.2, 8.1, 12.0]
box(xs[0], y1, w1, h1, "Sources", [
    "risque_fournisseur_complet.csv",
    "risque_fournisseur_echantillon.csv",
    "referentiel_categorie_achat.csv",
], "#f3f4f6", "#9ca3af")
box(xs[1], y1, w1, h1, "Bronze", [
    "Données brutes, telles quelles",
    "Aucune transformation",
    "Versionnage / traçabilité",
], "#f6e7d3", "#b0793a")
box(xs[2], y1, w1, h1, "Silver", [
    "Suppression des doublons",
    "Nombres en texte → numériques",
    "  (%, k€, virgules)",
    "Casse / espaces / Oui-O-1",
    "Dates multi-formats",
    "Aberrations, incohérences",
    "Pseudonymisation (acheteurs)",
], "#e5e7eb", "#6b7280")
box(xs[3], y1, w1, h1, "Gold", [
    "Exclusion fuites + identifiant",
    "Exclusion leurres / sensibles",
    "Jointure référentiel catégorie",
    "Feature engineering",
    "  (volume/CA, santé × dépendance)",
    "Split train / test stratifié",
], "#fbefc4", "#c99a06")
for a, b in zip(xs[:-1], xs[1:]):
    arrow((a + w1, y1 + h1 / 2), (b, y1 + h1 / 2))

# Ligne 2 : modélisation
y2, h2, w2 = 0.55, 2.8, 4.9
xs2 = [10.8, 5.55, 0.3]
box(xs2[0], y2, w2, h2, "Étape 2 — Entraînement", [
    "Pipeline appris sur le train uniquement",
    "  (imputation, normalisation, encodage)",
    "Baseline + ≥ 2 familles de modèles",
    "Validation croisée",
    "Seuil selon coût métier",
    "  (faux négatif = rupture subie)",
], "#dbeafe", "#3b6fd4")
box(xs2[1], y2, w2, h2, "Étape 3 — Évaluation", [
    "ROC / AUC, PR-AUC",
    "Matrice de confusion",
    "Importance par permutation",
    "Régression délai de livraison :",
    "  MAE / RMSE, R²",
], "#dbeafe", "#3b6fd4")
box(xs2[2], y2, w2, h2, "Étape 4 — Exploitation et suivi", [
    "Sérialisation du modèle",
    "API de scoring (revue de panel)",
    "  fournisseur → score + niveau de risque",
    "Scoring périodique du panel",
    "Intégration SI achats / SRM",
    "Suivi de dérive, ré-entraînement",
    "Équité par taille de fournisseur",
], "#d1fae5", "#2f9e6e")
arrow((xs2[0], y2 + h2 / 2), (xs2[1] + w2, y2 + h2 / 2))
arrow((xs2[1], y2 + h2 / 2), (xs2[2] + w2, y2 + h2 / 2))

# Gold -> Entraînement
arrow((xs[3] + w1 / 2, y1), (xs[3] + w1 / 2, y2 + h2))
# Boucle ré-entraînement : suivi -> Bronze
arrow((xs2[2] + w2 * 0.8, y2 + h2), (xs[1] + w1 * 0.5, y1), ls="--", color="#2f9e6e", rad=-0.15)
ax.text(6.35, 3.6, "ré-entraînement\n(nouvelles données)", fontsize=9.5, color="#2f9e6e",
        style="italic", ha="left")

# Décision humaine
ax.text(W / 2, 0.12, "Le score hiérarchise le panel : la décision finale reste humaine.",
        ha="center", fontsize=10, style="italic", color=MUTED)

fig.savefig(out, bbox_inches="tight", facecolor="white")
print(out)
