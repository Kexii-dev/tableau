import pytest

from tableau.standard.conducteurs import ErreurSection, ceil_norm


def test_couleurs_et_ordre(moteur):
    c = moteur.conducteurs
    assert c.couleur("AC", "PE") == "GNYE"
    assert c.trier("AC", ["PE", "N", "L1"]) == ["L1", "N", "PE"]
    assert c.verifier_ordre("AC", ["L1", "N", "PE"]) == []
    assert c.verifier_ordre("AC", ["N", "L1", "PE"], "symbole")[0].regle == "conducteurs.ordre"


def test_section_table(moteur):
    c = moteur.conducteurs
    assert c.section("AC", 6) == 1.5
    assert c.section("AC", 10) == 1.5
    assert c.section("AC", 10.5) == 2.5
    with pytest.raises(ErreurSection, match="au-delà"):
        c.section("AC", 20)


def test_section_formule(moteur):
    c = moteur.conducteurs
    assert c.section("DC", 4) == 1
    assert c.section("DC", 5) == 1.5
    assert c.section("DC", 2) == 0.5


def test_ceil_norm():
    assert ceil_norm(1.0) == 1
    assert ceil_norm(1.01) == 1.5
    with pytest.raises(ErreurSection):
        ceil_norm(1000)
