def test_verifier(moteur):
    r = moteur.reperage
    assert r.verifier("-K5") == []
    assert r.verifier("21K5")[0].regle == "reperage.syntaxe"
    assert r.verifier("-I1")[0].regle == "reperage.lettre"


def test_unicite(moteur):
    constats = moteur.reperage.verifier_unicite(["-K1", "-K2", "-K1"])
    assert [c.objet for c in constats] == ["-K1"]


def test_proposer_premier_libre(moteur):
    assert moteur.reperage.proposer("K", ["-K1", "-K3", "-F2", "21K2"]) == "-K2"
    assert moteur.reperage.proposer("X", []) == "-X1"


def test_lettre_categorie(moteur):
    r = moteur.reperage
    assert r.lettre_pour_categorie("alimentation") == "G"
    assert r.verifier_lettre_categorie("-K1", "relais") == []
    assert r.verifier_lettre_categorie("-K1", "alimentation")[0].regle == "reperage.lettre_categorie"


def test_designations(moteur):
    r = moteur.reperage
    assert r.designation_complete("-K5", "INST", "S01") == "=INST+S01-K5"
    assert r.designation_complete("-K5") == "-K5"
    assert r.designation_point("-A1", "X4", "I1") == "-A1:X4:I1"
    assert r.renvoi(41, 3) == "/41.3"


def test_conversion_avec_collision(moteur):
    correspondances, constats = moteur.reperage.convertir(["21K5", "41K5", "22F1", "31K1"], "folio-lettre-numero")
    assert correspondances == {"21K5": "-K5", "41K5": "-K2", "22F1": "-F1", "31K1": "-K1"}
    assert [c.regle for c in constats] == ["reperage.collision"]


def test_nom_potentiel(moteur):
    assert moteur.nom_potentiel("+24VDC", "-F1") == "+24VDC -F1"


def test_repere_demesure_hors_syntaxe(moteur):
    """Un repère démesuré est hors syntaxe (None), sans `ValueError` (entier de plus de 4300 chiffres) ni
    `RecursionError` (un niveau de sous-repère par appel) : numéro de 18 chiffres et 32 niveaux au plus."""
    from tableau.standard.reperage import CHIFFRES_MAX, NIVEAUX_MAX

    r = moteur.reperage
    assert r.lire("-K" + "9" * CHIFFRES_MAX).n == int("9" * CHIFFRES_MAX)
    assert r.lire("-K" + "1" * (CHIFFRES_MAX + 1)) is None
    assert r.lire("-K" + "1" * 4400) is None
    profond = r.lire("-K1" * NIVEAUX_MAX)
    assert profond is not None and profond.parent == "-K1" * (NIVEAUX_MAX - 1) and profond.n == 1
    assert r.lire("-W1-?X2").marque and r.lire("-W1-?X2").parent == "-W1"
    for texte in ("-K1" * (NIVEAUX_MAX + 1), "-K1" * 1100, "-K1-" + "1" * 30):
        assert r.lire(texte) is None
        assert r.verifier(texte)[0].regle == "reperage.syntaxe"
