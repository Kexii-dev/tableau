import time

import pytest

from tableau.expressions import ErreurExpression, evaluer, evaluer_valeur, verifier


def test_evaluer():
    assert evaluer("ceil(n/3)", {"n": 7}) == 3
    assert evaluer("2*x + 1", {"x": 4}) == 9
    assert evaluer("f(2)", {}, {"f": lambda v: v * 10}) == 20


@pytest.mark.parametrize(
    "source",
    ["__import__('os')", "x.y", "[1]", "open('f')", "(lambda: 1)()", "1 if x else 2", "x == 1"],
)
def test_refus(source):
    with pytest.raises(ErreurExpression):
        evaluer(source, {"x": 1})


def test_division_par_zero():
    with pytest.raises(ErreurExpression, match="zéro"):
        evaluer("1/x", {"x": 0})


def test_verifier():
    assert verifier("ceil_norm(I/3)", {"I"}, {"ceil_norm"}) == []
    assert verifier("ceil_norm(J/3)", {"I"}, {"ceil_norm"})
    assert verifier("system(I)", {"I"})
    assert verifier("I +", {"I"})


def test_logique():
    v = {"nb_bornes": 12, "nb_ponts": 0}
    assert evaluer("nb_bornes > 10 and nb_ponts == 0", v, logique=True) is True
    assert evaluer("not (0 < nb_bornes <= 10)", v, logique=True) is True
    assert evaluer("2 if nb_bornes > 10 else 1", v, logique=True) == 2
    assert verifier("nb_bornes > 3 or x", {"nb_bornes", "x"}, logique=True) == []
    assert verifier("nb_bornes > 3", {"nb_bornes"})
    assert verifier("'a' == x", {"x"}, logique=True)


# --- bornes : aucun calcul ne fige le processus ni ne sature la mémoire -----------------------------------


@pytest.mark.parametrize("source", ["9**9**9", "2**100000", "10**1001", "(10**999)**999", "x**x**x", "round(5, -10**9)",
                                    "2.0**2000", "(-8)**0.5", "ceil(1e308*10)"])
def test_puissances_et_calculs_bornes(source):
    debut = time.perf_counter()
    with pytest.raises(ErreurExpression):
        evaluer(source, {"x": 9})
    assert time.perf_counter() - debut < 1
    assert verifier(source, {"x"}) == []  # admise au contrôle statique : c'est l'évaluation qui borne


def test_produit_d_entiers_borne():
    with pytest.raises(ErreurExpression, match="trop grand"):
        evaluer("(10**900)*(10**900)*(10**900)*(10**900)", {})
    with pytest.raises(ErreurExpression, match="exposant"):
        evaluer("2**1001", {})
    assert evaluer("2**10 * 3", {}) == 3072
    assert evaluer("round(3.14159, 2)", {}) == 3.14


@pytest.mark.parametrize("source", ["'x'*10**10", "10**10*'x'", "'ab'*60000", "remplacer('x'*50000, '', 'yy')",
                                    "joindre('-'*1000, 'a'*1000, 'b'*99000)", "texte('x'*100000) + 'y'",
                                    "['x']*10**9", "'%999999999d' % 1"])
def test_textes_bornes(source):
    debut = time.perf_counter()
    with pytest.raises(ErreurExpression):
        evaluer_valeur(source, {})
    assert time.perf_counter() - debut < 1


def test_textes_ordinaires():
    assert evaluer_valeur("'ab'*3", {}) == "ababab"
    assert evaluer_valeur("remplacer('a.b', '.', '-')", {}) == "a-b"
    assert evaluer_valeur("joindre('-', 'a', 'b')", {}) == "a-b"


@pytest.mark.parametrize("source", ["nombre('x')", "ceil(nombre('inf'))", "1/x - 'a'", "'a' < 1", "x / 0.0"])
def test_erreurs_python_converties(source):
    with pytest.raises(ErreurExpression):
        evaluer_valeur(source, {"x": 2})
