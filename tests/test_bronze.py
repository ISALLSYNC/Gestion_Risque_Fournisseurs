import pytest

from src import bronze, config


@pytest.fixture
def bronze_tmp(tmp_path, monkeypatch):
    """Bronze isolé dans un dossier temporaire, à partir de copies des vraies sources."""
    sources = {}
    for nom, chemin in config.SOURCE_FILES.items():
        copie = tmp_path / "raw" / chemin.name
        copie.parent.mkdir(exist_ok=True)
        copie.write_bytes(chemin.read_bytes())
        sources[nom] = copie
    monkeypatch.setattr(config, "ROOT", tmp_path)
    monkeypatch.setattr(config, "BRONZE_DIR", tmp_path / "bronze")
    monkeypatch.setattr(config, "SOURCE_FILES", sources)
    return sources


def test_copie_identique(bronze_tmp):
    manifeste = bronze.create_bronze()
    for f in manifeste["fichiers"]:
        assert f["sha256"] == bronze.sha256(bronze_tmp[f["nom"]])


def test_pas_de_nouvelle_version_si_sources_inchangees(bronze_tmp):
    v1 = bronze.create_bronze()["version"]
    v2 = bronze.create_bronze()["version"]
    assert v1 == v2
    assert len(bronze.list_versions()) == 1


def test_nouvelle_version_si_source_modifiee(bronze_tmp, monkeypatch):
    v1 = bronze.create_bronze()["version"]
    bronze_tmp["referentiel"].write_bytes(bronze_tmp["referentiel"].read_bytes() + b"X,Y,1,1,Non\n")
    # horodatage différent garanti pour la nouvelle version
    monkeypatch.setattr(bronze, "datetime", type("D", (), {"now": staticmethod(
        lambda: __import__("datetime").datetime(2099, 1, 1))}))
    v2 = bronze.create_bronze()["version"]
    assert v1 != v2
    assert len(bronze.list_versions()) == 2


def test_lecture_sans_transformation(bronze_tmp):
    bronze.create_bronze()
    df = bronze.load_bronze("fournisseurs")
    assert df.shape == (5035, 27)
    assert df.columns[0] == "fournisseur_id"  # BOM retiré
    assert df["volume_annuel_keur"].str.contains("k€", na=False).any()  # format brut conservé


def test_source_absente(bronze_tmp, monkeypatch):
    monkeypatch.setitem(config.SOURCE_FILES, "fournisseurs", config.ROOT / "absent.csv")
    with pytest.raises(FileNotFoundError):
        bronze.create_bronze()
