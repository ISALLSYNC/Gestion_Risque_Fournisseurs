import pandas as pd
import pytest

from src.bronze import create_bronze, load_bronze
from src.gold import (CIBLE, CIBLE_REGRESSION, EXCLUSIONS, VARIABLES_MODELE, construire_gold,
                      joindre_referentiel, separer_train_test)
from src.silver import construire_silver
from tests.test_bronze import bronze_tmp  # noqa: F401


@pytest.fixture
def silver_reel(bronze_tmp):  # noqa: F811
    create_bronze()
    return construire_silver(load_bronze("fournisseurs"), load_bronze("referentiel"))


def test_jointure_complete(silver_reel):
    silver, ref = silver_reel
    joint = joindre_referentiel(silver, ref)
    assert len(joint) == len(silver) and joint["criticite"].notna().all()


def test_jointure_echoue_si_categorie_inconnue(silver_reel):
    silver, ref = silver_reel
    silver = silver.copy()
    silver.loc[0, "categorie_achat"] = "Catégorie inexistante"
    with pytest.raises(ValueError):
        joindre_referentiel(silver, ref)


def test_gold_sans_fuite_ni_cible_explicative(silver_reel):
    gold = construire_gold(*silver_reel)
    for interdite in list(EXCLUSIONS) + [CIBLE, CIBLE_REGRESSION, "fournisseur_id", "criticite"]:
        assert interdite not in VARIABLES_MODELE
    assert not set(EXCLUSIONS) & set(gold.columns)


def test_separation_stratifiee(silver_reel):
    train, test = separer_train_test(construire_gold(*silver_reel))
    assert len(train) == 4000 and len(test) == 1000
    assert abs(train[CIBLE].mean() - test[CIBLE].mean()) < 0.005
    assert not set(train["fournisseur_id"]) & set(test["fournisseur_id"])


def test_variables_creees():
    from src.gold import creer_variables
    df = pd.DataFrame({"volume_annuel_keur": [50.0], "chiffre_affaires_keur": [200.0],
                       "taux_defaut_qualite_pct": [7.0], "taux_defaut_ref_pct": [3.5],
                       "sante_financiere_note": [40.0]})
    r = creer_variables(df).iloc[0]
    assert r["ratio_volume_ca"] == 25.0 and r["ecart_defaut_ref"] == 3.5
    assert r["fragilite_dependance"] == 15.0
