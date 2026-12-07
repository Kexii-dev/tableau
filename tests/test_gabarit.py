import pytest

from tableau.standard.gabarit import ErreurGabarit, Gabarit

HOTE = "{fonction}-{reseau}-{site}[_{complement}]-{nr:02}[_{iface}]"


def test_formater_parties_optionnelles():
    g = Gabarit(HOTE)
    assert g.formater({"fonction": "rtr", "reseau": "net", "site": "abc", "nr": 1}) == "rtr-net-abc-01"
    assert (
        g.formater({"fonction": "rtr", "reseau": "net", "site": "abc", "complement": "x", "nr": 7, "iface": "m"})
        == "rtr-net-abc_x-07_m"
    )


def test_formater_valeur_manquante():
    with pytest.raises(ErreurGabarit, match="manquante"):
        Gabarit(HOTE).formater({"fonction": "rtr"})


def test_largeur_ne_tronque_pas():
    assert Gabarit("{n:02}").formater({"n": 123}) == "123"
    assert Gabarit("{n:03}").formater({"n": "7"}) == "007"
    with pytest.raises(ErreurGabarit):
        Gabarit("{n:02}").formater({"n": "ab"})


def test_lire_aller_retour():
    g = Gabarit(HOTE)
    motifs = {"fonction": "[a-z]{3}", "reseau": "[a-z]{3}", "site": "[a-z]{3}", "complement": "[a-z]+", "iface": "[a-z]+"}
    assert g.lire("rtr-net-abc-01", motifs) == {"fonction": "rtr", "reseau": "net", "site": "abc", "nr": "01"}
    assert g.lire("rtr-net-abc_x-01_m", motifs)["complement"] == "x"
    assert g.lire("rtr-net-abc-1", motifs) is None


def test_echappements_et_litteraux():
    g = Gabarit(r"\[{a}\]")
    assert g.formater({"a": "x"}) == "[x]"
    assert g.lire("[x]", {}) == {"a": "x"}


@pytest.mark.parametrize("source", ["{a", "a}", "[{a}", "{a}]", "[abc]", "{A}", "{a:2}", "{a}{a}", "x\\"])
def test_gabarits_invalides(source):
    with pytest.raises(ErreurGabarit):
        Gabarit(source)


def test_jetons():
    g = Gabarit(HOTE)
    assert set(g.jetons) == {"fonction", "reseau", "site", "complement", "nr", "iface"}
    assert g.jetons_obligatoires == {"fonction", "reseau", "site", "nr"}
