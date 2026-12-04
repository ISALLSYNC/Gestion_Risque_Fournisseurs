"""Schéma de la chaîne de livraison du modèle : CI, livraison continue, puis mise en production validée.

Usage : python docs/schema_livraison.py docs/schema_livraison.png
"""
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

out = sys.argv[1]
W, H = 17, 6.0
fig, ax = plt.subplots(figsize=(W, H), dpi=150)
ax.set_xlim(0, W)
ax.set_ylim(0, H)
ax.axis("off")
fig.patch.set_facecolor("white")
INK, MUTED = "#1f2937", "#4b5563"


def box(x, y, w, h, titre, lignes, fond, bord):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12", fc=fond, ec=bord, lw=1.6))
    ax.text(x + w / 2, y + h - 0.25, titre, ha="center", va="top", fontsize=11.5, fontweight="bold", color=INK)
    ax.text(x + 0.15, y + h - 0.75, "\n".join(("    " + l.strip()) if l.startswith("  ") else f"• {l}" for l in lignes),
            ha="left", va="top", fontsize=9, color=MUTED, linespacing=1.4)


def fleche(p1, p2, couleur=INK, ls="-", rad=0.0):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=16, lw=1.6, color=couleur, linestyle=ls,
                                 connectionstyle=f"arc3,rad={rad}"))


def bandeau(x, w, texte, couleur):
    ax.text(x + w / 2, 5.55, texte, ha="center", fontsize=12, fontweight="bold", color=couleur)


# Bandeaux
bandeau(0.2, 6.6, "Automatique (CI / livraison continue)", "#1e4fa3")
bandeau(7.3, 9.0, "Contrôlé par des humains (mise en production)", "#2f7d57")
ax.plot([7.05, 7.05], [1.0, 5.75], color="#9ca3af", lw=1.2, linestyle=":")

y, h, w = 2.4, 2.0, 2.1
etapes = [
    (0.2, "1. Code", ["push sur git", "(GitHub)"], "#f3f4f6", "#9ca3af"),
    (2.45, "2. Tests (CI)", ["45 tests", "machine vierge", "échec : arrêt"], "#dbeafe", "#3b6fd4"),
    (4.7, "3. Image publiée", ["image Docker", "registre ghcr.io", "version + commit"], "#dbeafe", "#3b6fd4"),
    (7.3, "4. Staging", ["en ombre :", "scores non affichés", "alertes comparées"], "#fef3c7", "#c99a06"),
    (9.55, "5. Validation", ["direction", "des achats", "équité, performance"], "#fde8e8", "#c44e52"),
    (11.8, "6. Production", ["champion", "fiches dans le SRM", "suivi mensuel"], "#d1fae5", "#2f9e6e"),
    (14.05, "7. Archivage", ["version conservée", "contestations", "retour arrière"], "#f3f4f6", "#9ca3af"),
]
for x, titre, lignes, fond, bord in etapes:
    box(x, y, w, h, titre, lignes, fond, bord)
for (x1, *_), (x2, *_) in zip(etapes[:-1], etapes[1:]):
    fleche((x1 + w, y + h / 2), (x2, y + h / 2))

# Déclencheur : de la production vers un nouveau candidat (au-dessus des cases)
xp, xc = 11.8 + w / 2, 0.2 + w / 2
ax.plot([xp, xp, xc], [y + h, 4.95, 4.95], color="#2f9e6e", lw=1.6, linestyle="--")
fleche((xc, 4.95), (xc, y + h), couleur="#2f9e6e", ls="--")
ax.text((xp + xc) / 2, 5.05, "déclencheur (13.3) : dérive, baisse de performance, changement métier → nouveau candidat",
        ha="center", fontsize=9.5, color="#2f9e6e", style="italic")
# Retour arrière : de la production vers l'image précédente (sous les cases)
xi = 4.7 + w / 2
ax.plot([xp, xp, xi], [y, 1.75, 1.75], color="#c44e52", lw=1.6, linestyle="--")
fleche((xi, 1.75), (xi, y), couleur="#c44e52", ls="--")
ax.text((xp + xi) / 2, 1.38, "retour arrière : remettre en service l'image précédente (étiquette de version)",
        ha="center", fontsize=9.5, color="#c44e52", style="italic")
ax.text(W / 2, 0.55, "Livraison automatique, mise en production validée par un humain : un nouveau modèle change les "
        "fiches des acheteurs.", ha="center", fontsize=10, color=MUTED, style="italic")

fig.savefig(out, bbox_inches="tight", facecolor="white")
print(out)
