import pandas as pd

import math

from src.bronze import load_bronze
from src.silver import (construire_localisation, construire_silver, controler_silver, convertir_nombre,
                        normaliser_modalite, parser_date, pseudonymiser, recoder_oui_non)
from tests.test_bronze import bronze_tmp  # noqa: F401  (fixture réutilisée)


def test_parser_date_trois_formats():
    r = parser_date(pd.Series(["2021-09-25", "03/02/2019", "08 Aug 2021", "n'importe quoi"]))
    assert r[:3].dt.strftime("%Y-%m-%d").tolist() == ["2021-09-25", "2019-02-03", "2021-08-08"]
    assert pd.isna(r[3])


def test_pseudonymiser_stable_et_sans_code_clair():
    r = pseudonymiser(pd.Series(["ACH-01", "ACH-01", " ACH-01 ", "ACH-02", None]))
    assert r[0] == r[1] == r[2] != r[3]
    assert not any(str(v).startswith("ACH") for v in r[:4])
    assert pd.isna(r[4])


def test_construire_silver_controles_a_zero(bronze_tmp):  # noqa: F811
    from src.bronze import create_bronze
    create_bronze()
    f, r = load_bronze("fournisseurs"), load_bronze("referentiel")
    silver, ref = construire_silver(f, r)
    assert len(silver) == 5000 and "commentaire_acheteur" not in silver
    assert silver["chiffre_affaires_keur_plafonne"].sum() == (silver["chiffre_affaires_keur"] == 500_000).sum() > 0
    assert controler_silver(silver, ref, f)["écarts"].sum() == 0


def test_normaliser_modalite_sans_reference():
    assert normaliser_modalite(pd.Series([" pme ", "PME", "Tpe"])).tolist() == ["PME", "PME", "TPE"]


def test_normaliser_modalite_avec_reference():
    ref = ["Emballages", "Prestations IT"]
    r = normaliser_modalite(pd.Series(["EMBALLAGES", " prestations it", "Inconnu"]), ref).tolist()
    assert r[:2] == ["Emballages", "Prestations IT"]
    assert pd.isna(r[2])


def test_recoder_oui_non():
    r = recoder_oui_non(pd.Series(["Oui", "OUI", "O", "1", "non", "N", "0", " Non "]))
    assert r.tolist() == ["Oui"] * 4 + ["Non"] * 4


def test_convertir_nombre():
    s = pd.Series(["47.3", "47,3%", "2171.5 k€", " 12 ", None, "abc"])
    r = convertir_nombre(s).tolist()
    assert r[:4] == [47.3, 47.3, 2171.5, 12.0]
    assert math.isnan(r[4]) and math.isnan(r[5])


def test_localisation():
    df = pd.DataFrame({
        "pays_siege":   ["France", " FRANCE ", "ue", "Hors-UE", None,       None,  "France"],
        "region_siege": ["Bretagne", "Occitanie", None, None,  "Grand Est", None,  None],
    })
    attendu = ["Bretagne", "Occitanie", "UE hors France", "Hors UE", "Grand Est", "Inconnue",
               "France (région inconnue)"]
    assert construire_localisation(df).tolist() == attendu


def test_localisation_ne_modifie_pas_l_entree():
    df = pd.DataFrame({"pays_siege": [" ue "], "region_siege": [None]})
    copie = df.copy()
    construire_localisation(df)
    pd.testing.assert_frame_equal(df, copie)
