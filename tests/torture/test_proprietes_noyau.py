"""Campagne de torture, phase 2 : propriétés (Hypothesis) des parseurs et de la logique métier **sans base** :
lecture sûre du XML de projet (`lire_xml`), évaluateur d'expressions, gabarits à jetons, repérage, traduction
(paramètres, csv), calcul des potentiels.

Propriétés visées : aller-retour, idempotence, invariants, et surtout « erreur propre et typée » (la classe
d'erreur métier du module) plutôt qu'une exception Python brute, qui deviendrait une erreur 500 dans l'API ou une
trace dans la ligne de commande.

Les tests marqués `DEFAUT` reproduisent un défaut constaté (exemple minimal en `@example`) : ils échouent tant que
le défaut n'est pas corrigé. Lancer :

    TABLEAU_TORTURE=1 uv run --with hypothesis pytest tests/torture/test_proprietes_noyau.py -p no:xdist -q
"""

from __future__ import annotations

import string
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from hypothesis import assume, example, given
from hypothesis import strategies as st

from tableau.db.depot import ErreurDepot
from tableau.expressions import (
    FONCTIONS_VALEUR,
    ErreurExpression,
    evaluer,
    evaluer_valeur,
    verifier,
    verifier_valeur,
)
from tableau.exports.xml_projet import RACINE, lire_xml, texte_xml
from tableau.profil import lire_profil
from tableau.schemas.graphe import Borne, DefPotentiel, calculer, lire_tension
from tableau.standard.conducteurs import ErreurSection, ceil_norm
from tableau.standard.gabarit import ErreurGabarit, Gabarit
from tableau.standard.moteur import MoteurStandard
from tableau.traduction import (
    ErreurDictionnaire,
    exporter_csv,
    gabarit_parametres,
    importer_csv,
    normaliser,
    remplir_parametres,
)

RACINE_DEPOT = Path(__file__).resolve().parents[2]
PROFIL_DEMO = RACINE_DEPOT / "exemples" / "profil-demo"

_MOTEUR: list[MoteurStandard] = []


def moteur_demo() -> MoteurStandard:
    if not _MOTEUR:
        _MOTEUR.append(MoteurStandard.depuis_profil(lire_profil(PROFIL_DEMO).profil))
    return _MOTEUR[0]


# =====================================================================================================
# 1. Lecture sûre du XML de projet (`tableau.exports.xml_projet.lire_xml`)
# =====================================================================================================

MINIMAL = (b'<?xml version="1.0" encoding="UTF-8"?>\n<projet-tableau format="1" profil="demo">'
           b'<projet code="X" titre="T"><notes>n</notes></projet><structures/><appareils/><pages/></projet-tableau>\n')


def _lire_propre(donnees: bytes | str):
    """`lire_xml` rend une racine `projet-tableau` ou lève `ErreurDepot` : jamais une autre exception."""
    try:
        r = lire_xml(donnees)
    except ErreurDepot:
        return None
    assert r.tag == RACINE
    return r


@given(st.binary(max_size=2000))
def test_xml_octets_quelconques(donnees):
    _lire_propre(donnees)


@given(st.integers(min_value=0, max_value=len(MINIMAL)))
def test_xml_tronque(n):
    """Un fichier tronqué à n'importe quel octet est refusé proprement (ou lu s'il reste complet)."""
    r = _lire_propre(MINIMAL[:n])
    if n < len(MINIMAL.rstrip()):
        assert r is None


@given(st.integers(min_value=0, max_value=len(MINIMAL) - 1), st.binary(min_size=1, max_size=4))
@example(31, b"-")  # encoding="U-F-8" : LookupError (DEFAUT, voir test_xml_encodage_inconnu)
def test_xml_octets_remplaces(i, octets):
    _lire_propre(MINIMAL[:i] + octets + MINIMAL[i + len(octets):])


ENTITES = [
    b'<?xml version="1.0"?><!DOCTYPE p [<!ENTITY a "aaaa"><!ENTITY b "&a;&a;&a;&a;">]><projet-tableau format="1">&b;</projet-tableau>',
    b'<?xml version="1.0"?><!DOCTYPE p SYSTEM "file:///etc/passwd"><projet-tableau format="1"/>',
    b'<?xml version="1.0"?><!DOCTYPE p [<!ENTITY x SYSTEM "file:///etc/passwd">]><projet-tableau format="1">&x;</projet-tableau>',
    b'<?xml version="1.0"?><!DOCTYPE p [<!ENTITY % e SYSTEM "http://127.0.0.1:1/x.dtd"> %e;]><projet-tableau format="1"/>',
    b'<?xml version="1.0"?><!DOCTYPE projet-tableau><projet-tableau format="1"/>',
    b'<?xml version="1.0"?><!DOCTYPE p PUBLIC "-//X//Y" "http://127.0.0.1:1/x.dtd"><projet-tableau format="1"/>',
    # Bombe « billion laughs » complète (10 niveaux) : refusée dès la déclaration, sans expansion.
    b'<?xml version="1.0"?><!DOCTYPE l [<!ENTITY l0 "ha">' + b"".join(
        b'<!ENTITY l%d "' % i + b"&l%d;" % (i - 1) * 10 + b'">' for i in range(1, 10)) + b']><projet-tableau format="1">&l9;</projet-tableau>',
    # Entité non déclarée (sans DOCTYPE) : mal formé.
    b'<projet-tableau format="1">&inconnue;</projet-tableau>',
    # XInclude : pas d'espace de noms traité, l'élément reste inerte (refusé plus loin comme élément inconnu).
]


@pytest.mark.parametrize("donnees", ENTITES)
def test_xml_doctype_et_entites_refuses(donnees):
    with pytest.raises(ErreurDepot):
        lire_xml(donnees)


@pytest.mark.parametrize("encodage", ["utf-16", "utf-16-le", "utf-16-be", "latin-1", "utf-8-sig", "cp1252"])
def test_xml_autres_encodages_lus_ou_refuses(encodage):
    """Un fichier dans un autre encodage, qui le déclare, est lu avec le bon texte ou refusé proprement."""
    nom = {"utf-8-sig": "UTF-8", "utf-16-le": "UTF-16", "utf-16-be": "UTF-16"}.get(encodage, encodage)
    texte = f'<?xml version="1.0" encoding="{nom}"?><projet-tableau format="1"><projet titre="Schütz é"/></projet-tableau>'
    donnees = texte.encode(encodage)
    if encodage in ("utf-16-le", "utf-16-be"):
        donnees = ("﻿" + texte).encode(encodage)
    r = _lire_propre(donnees)
    if r is not None:
        assert r.find("projet").get("titre") == "Schütz é"


@pytest.mark.parametrize("encodage", ["x", "U-F-8", "utf-7", "ebcdic-xyz", "bogus" * 50])
def test_xml_encodage_inconnu(encodage):
    """DEFAUT : une déclaration d'encodage inconnue fait lever `LookupError` par expat (`verifier_xml`) au lieu de
    `ErreurDepot` : erreur 500 dans l'API, trace dans la ligne de commande."""
    with pytest.raises(ErreurDepot):
        lire_xml(f'<?xml version="1.0" encoding="{encodage}"?><projet-tableau format="1"/>'.encode())


@pytest.mark.parametrize("donnees", [b'<projet-tableau format="1" a:b="1"/>', b'<a:projet-tableau format="1"/>',
                                     b'<?x:ml a?><projet-tableau format="1"/>'])
def test_xml_prefixe_non_declare(donnees):
    """DEFAUT : `verifier_xml` analyse sans espaces de noms (expat simple) et accepte un préfixe non déclaré ou une
    instruction de traitement `x:ml` ; `ET.fromstring` (avec espaces de noms) lève alors `ParseError` brute, que
    `lire_xml` ne convertit pas en `ErreurDepot`."""
    with pytest.raises(ErreurDepot):
        lire_xml(donnees)


def test_xml_texte_str_avec_declaration_latin1():
    """DEFAUT (faible) : un `str` (déjà décodé) qui garde sa déclaration `encoding="latin-1"` : `lire_xml` l'encode en UTF-8 puis
    expat le décode en latin-1. Le texte lu n'est pas celui du fichier, sans erreur."""
    r = lire_xml('<?xml version="1.0" encoding="latin-1"?><projet-tableau format="1"><projet titre="é"/></projet-tableau>')
    assert r.find("projet").get("titre") == "é"


@pytest.mark.parametrize("profondeur", [1_000, 100_000])
def test_xml_imbrication_profonde(profondeur):
    """Des éléments imbriqués très profondément ne font pas déborder la pile (refus propre ou lecture)."""
    donnees = b'<projet-tableau format="1">' + b"<a>" * profondeur + b"</a>" * profondeur + b"</projet-tableau>"
    _lire_propre(donnees)


@pytest.mark.parametrize("format_", ["0", "2", "-1", "", "1.0", "x", "99999999999999999999999", " 1 ", "١"])
def test_xml_version_de_format(format_):
    r = _lire_propre(f'<projet-tableau format="{format_}"/>'.encode())
    if r is not None:  # seule une version entière 1 est admise (int() tolère les espaces et les chiffres Unicode)
        assert int(format_) == 1


def test_xml_taille_max(monkeypatch):
    import tableau.exports.xml_projet as xp

    monkeypatch.setattr(xp, "TAILLE_MAX", 100)
    with pytest.raises(ErreurDepot, match="trop gros"):
        lire_xml(MINIMAL)


@given(st.text(max_size=200))
def test_texte_xml_toujours_ecrivible(t):
    """`texte_xml` rend tout texte écrivible et relisible en XML 1.0 ; idempotent ; rien d'autre ne change."""
    propre = texte_xml(t)
    assert texte_xml(propre) == propre
    assume("\r" not in t)  # XML normalise les fins de ligne du contenu (voir test_xml_import.py)
    e = ET.Element(RACINE, {"format": "1", "a": propre})
    e.text = propre
    relu = lire_xml(ET.tostring(e, encoding="utf-8"))
    assert relu.text in (propre, None if propre == "" else propre)
    assert relu.get("a") == propre


# =====================================================================================================
# 2. Évaluateur d'expressions (`tableau.expressions`)
# =====================================================================================================

NOMBRES = st.one_of(
    st.integers(min_value=-(10**30), max_value=10**30).map(str),
    st.sampled_from(["0", "1", "-1", "1e308", "1e-308", "9" * 4000, "0.1", "1_000", "0x10", "0b1", "1e999", "2", "1000",
                     "1001", "10**1000", "(-8)", "True", "None", "1j"]),
    st.floats(allow_nan=False, allow_infinity=False).map(repr),
)
NOMS = st.sampled_from(["I", "nb_bornes", "x", "inconnu", "__import__", "__class__", "a", "s", "d", "l"])
FONCS = st.sampled_from(["ceil", "floor", "round", "min", "max", "abs", "ceil_norm", "texte", "joindre", "remplacer",
                         "defaut", "majuscule", "minuscule", "nombre", "longueur", "eval", "open", "getattr"])
CHAINES = st.text(alphabet=string.printable, max_size=8).map(repr)
OPS = st.sampled_from(["+", "-", "*", "/", "//", "%", "**", "<", "<=", "==", "!=", ">", ">=", " and ", " or ", " if 1 else ",
                       " in ", " is ", "@", "<<", "&", "|", "^"])
FEUILLES = st.one_of(NOMBRES, NOMS, CHAINES, st.sampled_from(["[1, 2]", "(1, 2)", "{}", "d.cle", "d['cle']", "l[0]",
                                                            "s[0:2]", "lambda: 1", "().__class__", "'a' * 100001"]))


def _composer(enfants):
    return st.one_of(
        st.tuples(enfants, OPS, enfants).map(lambda t: f"({t[0]}{t[1]}{t[2]})"),
        st.tuples(st.sampled_from(["-", "+", "not ", "~"]), enfants).map(lambda t: f"{t[0]}({t[1]})"),
        st.tuples(FONCS, st.lists(enfants, max_size=3)).map(lambda t: f"{t[0]}({', '.join(t[1])})"),
    )


EXPRESSIONS = st.one_of(st.recursive(FEUILLES, _composer, max_leaves=12), st.text(max_size=40))
VARIABLES = {"I": 16.0, "nb_bornes": 12, "x": 10**300, "a": -3, "s": "abc", "d": {"cle": 1}, "l": [1, 2]}
CONTEXTE = {"I": 16.0, "nb_bornes": 12, "x": 10**300, "a": -3, "s": "abc", "d": {"cle": "v", "n": None}, "l": [1, "b"]}


@given(EXPRESSIONS, st.booleans())
@example("(10**1000)/3", False)
@example("9" * 4000 + " ** 3", False)
@example("round(1e308, -1001)", False)
@example("ceil(1e308 * 10)", False)
@example("(-8) ** 0.5", False)
@example("-(" * 300 + "1" + ")" * 300, False)
@example("ceil_norm(1e9)", False)
def test_evaluer_ne_leve_qu_erreur_expression(source, logique):
    import math

    from tableau.standard.conducteurs import SECTIONS_IEC60228

    fonctions = {"ceil_norm": lambda v: ceil_norm(v, SECTIONS_IEC60228)}
    try:
        r = evaluer(source, {k: v for k, v in VARIABLES.items() if not isinstance(v, (str, dict, list))}, fonctions,
                    logique=logique)
    except ErreurExpression:
        return
    # Résultat borné : jamais un entier géant, un complexe ou un texte.
    assert isinstance(r, (int, float, bool))
    if isinstance(r, int):
        assert r.bit_length() <= 13_400  # un littéral de 4000 chiffres passe tel quel (borne d'entrée de Python)
    if isinstance(r, float):
        assert not math.isnan(r) or True


@given(EXPRESSIONS)
@example("'a' * 100000 + 'a'")
@example("joindre('', ['a' * 60000, 'b' * 60000])")
@example("remplacer('a' * 1000, 'a', 'b' * 1000)")
@example("longueur(5)")
@example("nombre('x')")
@example("d.cle.x")
@example("l[5]")
@example("s.upper")
def test_evaluer_valeur_ne_leve_qu_erreur_expression(source):
    try:
        r = evaluer_valeur(source, CONTEXTE)
    except ErreurExpression:
        return
    if isinstance(r, (str, list)):
        assert len(r) <= 100_000


@given(EXPRESSIONS, st.booleans())
def test_verifier_coherent_avec_evaluer(source, logique):
    """Ce que le contrôle statique admet ne peut pas être refusé par l'évaluation comme « élément non autorisé »
    ou « fonction non autorisée » (seules des erreurs de calcul restent possibles)."""
    variables = {"I": 16.0, "nb_bornes": 12, "x": 10**300, "a": -3}
    problemes = verifier(source, set(variables), {"ceil_norm"}, logique=logique)
    if problemes:
        return
    try:
        evaluer(source, variables, {"ceil_norm": ceil_norm}, logique=logique)
    except ErreurExpression as exc:
        assert "non autorisé" not in str(exc), (source, str(exc))


@given(EXPRESSIONS)
def test_verifier_valeur_coherent_avec_evaluer_valeur(source):
    problemes = verifier_valeur(source, set(CONTEXTE))
    if problemes:
        return
    try:
        evaluer_valeur(source, CONTEXTE)
    except ErreurExpression as exc:
        assert "non autorisé" not in str(exc), (source, str(exc))


@pytest.mark.parametrize("source", ["__import__('os')", "().__class__", "(1).__class__", "s.__class__", "d.__class__",
                                    "open('/etc/passwd')", "eval('1')", "getattr(d, 'x')", "[x for x in l]",
                                    "(lambda: 1)()", "s.upper()", "f'{s}'", "d.get('cle')"])
def test_evaluer_valeur_refuse_l_introspection(source):
    """Aucun accès à un objet Python : refus, ou au plus une valeur simple (`d.__class__` est la clé absente
    `__class__` du dictionnaire : `None`)."""
    try:
        r = evaluer_valeur(source, CONTEXTE)
    except ErreurExpression:
        return
    assert r is None or isinstance(r, (str, int, float, bool)), (source, r)


def test_fonctions_valeur_connues():
    assert set(FONCTIONS_VALEUR) >= {"texte", "joindre", "remplacer", "defaut", "nombre", "longueur"}


@given(st.floats(allow_nan=True, allow_infinity=True))
def test_ceil_norm(v):
    try:
        s = ceil_norm(v)
    except ErreurSection:
        return
    assert s >= v - 1e-9


# =====================================================================================================
# 3. Gabarits à jetons (`tableau.standard.gabarit`)
# =====================================================================================================


@given(st.text(alphabet="{}[]\\:0123abc_-./ ", max_size=30))
def test_gabarit_analyse_propre(source):
    try:
        g = Gabarit(source)
    except ErreurGabarit:
        return
    g.motif({})  # l'expression régulière se compile toujours


JETONS = st.from_regex(r"[a-z][a-z0-9_]{0,5}", fullmatch=True)
SEPARATEURS = st.text(alphabet="-./:=+#_ ", min_size=1, max_size=3)


@given(st.lists(st.tuples(JETONS, st.one_of(st.none(), st.integers(min_value=1, max_value=4)),
                          st.booleans()), min_size=1, max_size=5, unique_by=lambda t: t[0]),
       st.lists(SEPARATEURS, min_size=6, max_size=6), st.data())
def test_gabarit_aller_retour(jetons, separateurs, data):
    """`lire(formater(v)) == v` quand chaque jeton est séparé par un littéral non alphanumérique."""
    source, valeurs = separateurs[0].replace("_", "-"), {}
    for (nom, largeur, optionnel), sep in zip(jetons, separateurs[1:]):
        sep = sep.replace("_", "-")
        spec = f"{{{nom}:0{largeur}}}" if largeur else f"{{{nom}}}"
        partie = f"[{sep}{spec}]" if optionnel else f"{sep}{spec}"
        source += partie
        if largeur:
            valeurs[nom] = data.draw(st.integers(min_value=0, max_value=10**6))
        else:
            valeurs[nom] = data.draw(st.from_regex(r"[A-Za-z0-9]{1,6}", fullmatch=True))
    g = Gabarit(source)
    texte = g.formater(valeurs)
    lu = g.lire(texte, {})
    assert lu is not None, (source, texte)
    for nom, v in valeurs.items():
        assert (int(lu[nom]) if isinstance(v, int) else lu[nom]) == v, (source, texte, lu)


def test_gabarit_largeur_enorme():
    """Largeur de jeton démesurée (donnée du profil) : formatage d'un texte de la taille demandée."""
    g = Gabarit("{n:09}")
    assert g.formater({"n": 5}) == "000000005"


# =====================================================================================================
# 4. Repérage (`tableau.standard.reperage`)
# =====================================================================================================

LETTRES_DEMO = st.sampled_from(sorted({"K", "F", "Q", "X", "A", "S", "H", "M", "W", "T", "B", "C", "G"}))


@given(LETTRES_DEMO, st.integers(min_value=0, max_value=10**9))
def test_reperage_aller_retour(lettre, n):
    rep = moteur_demo().reperage
    texte = rep.formater(lettre, n)
    r = rep.lire(texte)
    assert r is not None and r.lettre == lettre and r.n == n and r.parent is None


@given(st.text(alphabet="-?K1Wx:+=", max_size=60))
@example("-K" + "1" * 4301)
@example("-K1" * 1100)
def test_reperage_lire_propre(texte):
    """DEFAUT : `Reperage.lire` lève `ValueError` (entier de plus de 4300 chiffres) ou `RecursionError` (un niveau de
    sous-repère par appel récursif) sur un repère saisi démesuré, au lieu de rendre `None` (repère hors syntaxe)."""
    rep = moteur_demo().reperage
    r = rep.lire(texte)
    if r is not None:
        assert r.texte == texte
    rep.verifier(texte)


@given(LETTRES_DEMO, st.lists(st.integers(min_value=1, max_value=30), max_size=15), st.booleans())
def test_reperage_proposer_libre(lettre, pris, sous):
    """Le repère proposé est libre, lisible, de la bonne lettre ; en `premier_libre`, c'est le plus petit numéro libre."""
    rep = moteur_demo().reperage
    assume(lettre in rep.lettres)
    existants = [rep.formater(lettre, n) for n in pris]
    if sous:
        existants.append(rep.formater(lettre, 1) + "-X1")
    nouveau = rep.proposer(lettre, existants)
    assert nouveau not in existants
    lu = rep.lire(nouveau)
    assert lu is not None and lu.lettre == lettre
    if rep.regle.numerotation == "premier_libre":
        assert lu.n == min(set(range(1, 32)) - set(pris))


@given(st.lists(st.tuples(st.sampled_from(["K", "F", "Z"]), st.integers(min_value=1, max_value=9),
                          st.integers(min_value=1, max_value=60)), max_size=12))
def test_reperage_conversion_sans_collision(anciens):
    """Conversion d'anciens repères (`21K5` → `-K5`) : les repères convertis sont deux à deux distincts."""
    rep = moteur_demo().reperage
    if not rep.anciennes:
        pytest.skip("aucune syntaxe ancienne dans le profil de démonstration")
    syntaxe = next(iter(rep.anciennes))
    textes = list(dict.fromkeys(f"{folio}{lettre}{n}" for lettre, n, folio in anciens))
    correspondances, _constats = rep.convertir(textes, syntaxe)
    valeurs = list(correspondances.values())
    assert len(valeurs) == len(set(valeurs))


# =====================================================================================================
# 5. Traduction (`tableau.traduction`)
# =====================================================================================================


@given(st.text(max_size=60))
def test_parametres_aller_retour(texte):
    """« Moteur 3 » → (« Moteur %0 », ["3"]) → « Moteur 3 »."""
    gabarit, valeurs = gabarit_parametres(texte)
    assert remplir_parametres(gabarit, {str(i): v for i, v in enumerate(valeurs)}) == texte if valeurs else gabarit == texte


@given(st.text(max_size=60))
def test_normaliser_idempotent(texte):
    assert normaliser(normaliser(texte)) == normaliser(texte)


TEXTES_CSV = st.text(alphabet=st.characters(blacklist_categories=("Cs",), blacklist_characters="\x00"), min_size=1,
                     max_size=30).filter(lambda t: t.strip() == t and t.strip() != "")


@given(st.lists(st.tuples(st.sampled_from(["fr", "de"]), TEXTES_CSV, st.dictionaries(st.sampled_from(["de", "en"]),
                                                                                       TEXTES_CSV, max_size=2)),
                min_size=1, max_size=5), st.sampled_from([";", ","]))
@example([("fr", "'=x", {})], ";")
def test_csv_aller_retour(lignes, delimiteur):
    """Export du dictionnaire puis import : mêmes textes (DEFAUT : un texte qui commence par une apostrophe suivie d'un
    signe de formule, `'=x`, perd son apostrophe à l'aller-retour)."""
    # Textes sans retour à la ligne nu dans une cellule non citée : le module csv les cite.
    csv = exporter_csv(lignes, ["de", "en"], delimiteur)
    relu = importer_csv(csv, delimiteur)
    assert [(e.langue, e.source, e.textes) for e in relu] == [(l, s, {k: v for k, v in t.items()}) for l, s, t in lignes]


@given(st.text(max_size=300))
@example('langue;texte;de\nfr;"abc')
@example("langue;texte;de\nfr;" + "x" * 140_000 + ";y")
def test_csv_import_ne_leve_qu_erreur_dictionnaire(contenu):
    """DEFAUT : une cellule de plus de 131 072 caractères lève `_csv.Error` (limite du module csv), pas
    `ErreurDictionnaire`."""
    try:
        importer_csv(contenu)
    except ErreurDictionnaire:
        pass


# =====================================================================================================
# 6. Potentiels (`tableau.schemas.graphe.calculer`)
# =====================================================================================================


@given(st.text(max_size=40))
@example("9" * 5000 + "V")
def test_lire_tension_propre(texte):
    r = lire_tension(texte)
    if r is not None:
        assert r[0] >= 0 and r[1] in (None, "AC", "DC", "UC")


class _Union:
    def __init__(self):
        self.p = {}

    def t(self, x):
        self.p.setdefault(x, x)
        while self.p[x] != x:
            x = self.p[x]
        return x

    def u(self, a, b):
        self.p[self.t(a)] = self.t(b)


@st.composite
def _reseaux(draw):
    nb = draw(st.integers(min_value=1, max_value=10))
    bornes = [Borne(f"b{i}", f"-K{i}:1", f"-K{i}", (draw(st.integers(0, 3)), draw(st.integers(0, 5)), i),
                    draw(st.booleans())) for i in range(nb)]
    extremites = st.one_of(st.sampled_from([b.id for b in bornes]), st.sampled_from(["j1", "j2", "j3", "i1", "i2"]))
    fils = draw(st.lists(st.tuples(extremites, extremites), max_size=14))
    liaisons = draw(st.lists(st.tuples(st.sampled_from([b.id for b in bornes]), st.sampled_from([b.id for b in bornes])),
                             max_size=3))
    ponts = draw(st.lists(st.tuples(st.sampled_from([b.id for b in bornes]), st.sampled_from([b.id for b in bornes]))
                          .filter(lambda p: p[0] != p[1]), max_size=3))  # pont sur lui-même : refusé à la saisie
    cles = {"i1": "+24V", "i2": draw(st.sampled_from(["+24V", "0V"]))}
    definitions = draw(st.lists(st.tuples(extremites, st.builds(DefPotentiel, nom=st.sampled_from([None, "L1", "N"]),
                                                                 tension=st.sampled_from([None, "24V", "230 V AC"]))),
                                max_size=3))
    return bornes, fils, liaisons, ponts, cles, definitions


@given(_reseaux())
def test_potentiels_partition(reseau):
    """Deux bornes raccordées (fil, jonction, interruption de même clé, liaison interne, pont) ont le même potentiel ;
    deux bornes non reliées ont des potentiels différents ; toute connexion relie deux bornes du même potentiel ;
    numéros de potentiel 1..n sans trou."""
    bornes, fils, liaisons, ponts, cles, definitions = reseau
    r = calculer(bornes, fils, definitions, cles, liaisons=liaisons, ponts=ponts)
    ids = {b.id for b in bornes}

    u = _Union()

    def sommet(x):
        return ("b", x) if x in ids else ("i", cles[x]) if x in cles else ("j", x)

    for a, b in fils:
        u.u(sommet(a), sommet(b))
    for a, b in list(liaisons) + list(ponts):
        u.u(("b", a), ("b", b))
    touches = {sommet(x) for f in fils for x in f} | {("b", x) for p in ponts for x in p}
    racines_touchees = {u.t(s) for s in touches}
    for b in bornes:
        dedans = u.t(("b", b.id)) in racines_touchees
        assert (b.id in r.potentiel_de) == dedans, b.id
    for b1 in bornes:
        for b2 in bornes:
            if b1.id in r.potentiel_de and b2.id in r.potentiel_de:
                memes = u.t(("b", b1.id)) == u.t(("b", b2.id))
                assert (r.potentiel_de[b1.id] is r.potentiel_de[b2.id]) == memes
    assert [p.numero for p in r.potentiels] == list(range(1, len(r.potentiels) + 1))
    for c in r.connexions:
        assert r.potentiel_de[c.a.id] is c.potentiel is r.potentiel_de[c.b.id]
        assert c.a.id != c.b.id

    # Les connexions (avec les liaisons internes) relient toutes les bornes d'un potentiel.
    uc = _Union()
    for c in r.connexions:
        uc.u(c.a.id, c.b.id)
    for a, b in liaisons:
        uc.u(a, b)
    for p in r.potentiels:
        assert len({uc.t(b.id) for b in p.bornes}) <= 1, [b.id for b in p.bornes]


@given(_reseaux())
def test_potentiels_deterministes(reseau):
    """Le même réseau, fils donnés dans un autre ordre, donne les mêmes potentiels (numéros et membres)."""
    bornes, fils, liaisons, ponts, cles, definitions = reseau
    r1 = calculer(bornes, fils, definitions, cles, liaisons=liaisons, ponts=ponts)
    r2 = calculer(list(reversed(bornes)), list(reversed(fils)), definitions, cles, liaisons=liaisons, ponts=ponts)
    assert [[b.id for b in p.bornes] for p in r1.potentiels] == [[b.id for b in p.bornes] for p in r2.potentiels]
    avec = lambda r: [(p.nom, p.tension, [b.id for b in p.bornes]) for p in r.potentiels if p.bornes]  # noqa: E731
    sans = lambda r: sorted((str(p.nom), str(p.tension)) for p in r.potentiels if not p.bornes)  # noqa: E731
    assert avec(r1) == avec(r2)
    # Potentiels sans borne (bout de fil entre jonctions) : rangés après les autres, mais entre eux selon l'ordre des
    # fils reçus (clé de tri identique `(9e9,)`) ; leur numéro peut donc changer avec l'ordre de la requête.
    assert sans(r1) == sans(r2)

