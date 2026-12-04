"""Schéma d'architecture cible (section 11 du notebook).

Usage : python docs/schema_architecture_cible.py docs/schema_architecture_cible.png
"""
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

out = sys.argv[1]
W, H = 17, 9.2
fig, ax = plt.subplots(figsize=(W, H), dpi=150)
ax.set_xlim(0, W)
ax.set_ylim(0, H)
ax.axis("off")
fig.patch.set_facecolor("white")
INK, MUTED = "#1f2937", "#4b5563"


def box(x, y, w, h, titre, lignes, fond, bord, taille=9.0):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12", fc=fond, ec=bord, lw=1.5))
    ax.text(x + w / 2, y + h - 0.22, titre, ha="center", va="top", fontsize=10.5, fontweight="bold", color=INK)
    if lignes:
        ax.text(x + 0.15, y + h - 0.62, "\n".join(("    " + l.strip()) if l.startswith("  ") else f"• {l}"
                                                  for l in lignes),
                ha="left", va="top", fontsize=taille, color=MUTED, linespacing=1.4)


def fleche(p1, p2, ls="-", couleur=INK, rad=0.0):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle="-|>", mutation_scale=15, lw=1.5, color=couleur,
                                 linestyle=ls, connectionstyle=f"arc3,rad={rad}"))


def bandeau(x, texte, couleur):
    ax.text(x, 8.85, texte, fontsize=12, fontweight="bold", color=couleur, ha="left")


# Colonne 1 : sources
bandeau(0.2, "Sources (extractions mensuelles)", "#4b5563")
sources = [
    ("SRM / ERP achats", ["catégorie, taille, ISO, commandes…"]),
    ("ERP comptabilité", ["volume annuel d'achat"]),
    ("ERP / WMS logistique", ["retards de livraison"]),
    ("Outil qualité", ["défauts qualité, note d'audit"]),
    ("Suivi des litiges", ["litiges sur 12 mois"]),
    ("Solvabilité (source externe)", ["santé financière, chiffre d'affaires"]),
    ("Référentiel des catégories", ["criticité, taux de référence"]),
]
ys = [7.55 - i * 1.13 for i in range(len(sources))]
for (titre, lignes), y in zip(sources, ys):
    externe = "externe" in titre
    box(0.2, y, 3.5, 0.98, titre, lignes, "#fde8e8" if externe else "#f3f4f6", "#c44e52" if externe else "#9ca3af",
        taille=8.5)
    fleche((3.7, y + 0.49), (4.45, 7.05))

# Colonne 2 : plateforme data
bandeau(4.4, "Plateforme de données", "#6b4f1d")
box(4.45, 6.2, 3.3, 1.75, "Bronze", ["copie brute versionnée", "empreinte SHA-256"], "#f6e7d3", "#b0793a")
box(4.45, 3.65, 3.3, 2.2, "Silver", ["nettoyage déterministe", "pseudonymisation acheteurs", "  (sel hors du code)",
                                     "contrôles qualité bloquants"], "#e5e7eb", "#6b7280")
box(4.45, 1.55, 3.3, 1.75, "Gold", ["jointure référentiel", "variables créées"], "#fbefc4", "#c99a06")
fleche((6.1, 6.2), (6.1, 5.85))
fleche((6.1, 3.65), (6.1, 3.3))

# Colonne 3 : service de scoring
bandeau(8.4, "Service de scoring", "#1e4fa3")
box(8.45, 5.9, 3.6, 2.05, "Batch mensuel", ["tout le panel (≈ 5 000 en ~1 s)", "alerte si changement", "  de niveau"],
    "#dbeafe", "#3b6fd4")
box(8.45, 3.55, 3.6, 1.95, "Modèle sérialisé", ["model.joblib, v1.0, paramètres P1", "image Docker versionnée (ghcr.io)", "registre cible : MLflow", "  (champion / challenger)"],
    "#eef2ff", "#3b6fd4")
box(8.45, 1.0, 3.6, 2.15, "API à la demande", ["POST /v1/score", "nouveau fournisseur, contrat,", "  contestation, signal",
                                               "  avant-coureur"], "#dbeafe", "#3b6fd4")
# Gold -> batch et API (barre de distribution)
ax.plot([7.75, 8.1], [2.4, 2.4], color=INK, lw=1.5)
ax.plot([8.1, 8.1], [2.1, 6.9], color=INK, lw=1.5)
fleche((8.1, 6.9), (8.45, 6.9))
fleche((8.1, 2.1), (8.45, 2.1))
fleche((10.25, 5.5), (10.25, 5.9))
fleche((10.25, 3.55), (10.25, 3.15))

# Colonne 4 : destinations
bandeau(12.75, "Utilisation", "#2f7d57")
dest = [
    ("SRM : fiche fournisseur", ["acheteur : son portefeuille", "niveau, priorité, facteurs"]),
    ("Alertes", ["changement de niveau", "  → acheteur responsable"]),
    ("Archive des fiches", ["≥ délai de contestation", "version du modèle"]),
    ("Tableau de bord", ["direction des achats", "suivi du modèle (section 13)"]),
]
yd = [7.0 - i * 1.75 for i in range(len(dest))]
for (titre, lignes), y in zip(dest, yd):
    box(12.8, y, 3.95, 1.45, titre, lignes, "#d1fae5", "#2f9e6e")
# Batch et API -> destinations (barre de distribution)
ax.plot([12.05, 12.4], [6.9, 6.9], color=INK, lw=1.5)
ax.plot([12.05, 12.4], [2.1, 2.1], color=INK, lw=1.5)
ax.plot([12.4, 12.4], [2.1, yd[0] + 0.72], color=INK, lw=1.5)
for y in yd:
    fleche((12.4, y + 0.72), (12.8, y + 0.72))

# Boucle de suivi
ax.plot([14.8, 14.8, 6.1], [1.75, 0.55, 0.55], color="#2f9e6e", lw=1.5, linestyle="--")
fleche((6.1, 0.55), (6.1, 1.55), ls="--", couleur="#2f9e6e")
ax.text(10.45, 0.22, "défauts réels constatés → mesure de la performance, réentraînement si nécessaire (section 13)",
        fontsize=9, color="#2f9e6e", style="italic", ha="center")

# Bandeau sécurité
ax.text(W / 2, -0.35, "Sécurité et conformité : authentification, droits par portefeuille, HTTPS, journal des accès, "
        "RGPD (pseudonymisation), aucune action automatique : l'acheteur décide.",
        ha="center", fontsize=9.5, color=MUTED, style="italic")

fig.savefig(out, bbox_inches="tight", facecolor="white")
print(out)
