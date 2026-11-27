import numpy as np
import pandas as pd

from src.suivi import derive_par_segment, psi, rapport_derive, statut_psi


def test_psi_nul_si_meme_repartition_et_fort_si_decalage():
    rng = np.random.default_rng(0)
    ref = pd.Series(rng.normal(size=5000))
    assert psi(ref, pd.Series(rng.normal(size=5000))) < 0.02
    assert statut_psi(psi(ref, pd.Series(rng.normal(loc=1.5, size=5000)))) == "dérive forte"


def test_psi_categoriel_et_manquants():
    ref = pd.Series(["A"] * 50 + ["B"] * 50)
    assert psi(ref, ref) < 1e-6
    assert psi(ref, pd.Series(["A"] * 50 + [None] * 50)) > 0.25  # une panne de source est une dérive


def test_derive_visible_par_segment_et_rapport():
    rng = np.random.default_rng(1)
    ref = pd.DataFrame({"x": rng.normal(size=4000), "secteur": rng.choice(list("ABCDEFGHI"), 4000)})
    act = ref.copy()
    act.loc[act["secteur"] == "A", "x"] += 3
    assert rapport_derive(ref, act, ["x"]).loc["x", "statut"] != "dérive forte"
    assert statut_psi(derive_par_segment(ref, act, "x", "secteur")["A"]) == "dérive forte"


def test_changer_part_a_risque():
    from src.suivi import changer_part_a_risque
    y = np.array([1] * 20 + [0] * 80)
    proba = np.linspace(0, 1, 100)
    y2, p2 = changer_part_a_risque(y, proba, 0.4)
    assert len(y2) == 100 and abs(y2.mean() - 0.4) < 1e-9 and len(p2) == 100
