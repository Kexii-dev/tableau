"""Campagne de torture, phase 2 : propriétés (Hypothesis) de l'**import XML de projet** (`tableau.db.depot_xml`) et
de l'aller-retour export → import → export (`tableau.exports.xml_projet`), sur la base de démonstration (SQLite).

Propriétés :

- **erreurs propres** : un fichier d'échange muté au hasard à partir de l'export de la démonstration (attribut
  remplacé par une valeur aux limites, élément supprimé ou dupliqué, JSON altéré, identifiants croisés) est importé
  ou refusé par `ErreurDepot` (ou `ErreurDroit`), jamais par une autre exception (qui serait une erreur 500 dans
  l'API) ; le refus n'écrit rien ;
- **cohérence avec la saisie** : ce que l'import accepte respecte les règles que la saisie impose (ponts) ;
- **aller-retour** : un projet aux textes quelconques (notes, propriétés, titre) exporté puis réimporté redonne les
  mêmes textes ; l'import d'un fichier accepté puis réexporté est un point fixe (export(import(x)) stable).

    TABLEAU_TORTURE=1 uv run --with hypothesis pytest tests/torture/test_proprietes_xml_projet.py -p no:xdist -q
"""

from __future__ import annotations

import copy
import itertools
import xml.etree.ElementTree as ET

import pytest
from hypothesis import HealthCheck, example, given, settings
from hypothesis import strategies as st

from tableau.db.acces import ErreurDroit
from tableau.db.depot import ErreurDepot, profil_par_code
from tableau.db.depot_projets import projet_par_code
from tableau.db.depot_xml import importer_xml
from tableau.exports.xml_projet import exporter_xml

from tests.test_xml_projet import demo  # noqa: F401  (fixture : base de démonstration restaurée)

AVEC_BASE = settings(suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow,
                                            HealthCheck.data_too_large], deadline=None)
_COMPTEUR = itertools.count(1)


def _projet(s, code="DEMO"):
    return projet_par_code(s, profil_par_code(s, "demo"), code)


def _export_demo(s) -> bytes:
    return exporter_xml(s, _projet(s), revisions=True)


def _importer(s, donnees: bytes, ecrire: bool = False):
    """Importe sous un code neuf ; rend le rapport, ou `None` pour un refus propre. Toute autre exception remonte."""
    code = f"FUZZ{next(_COMPTEUR)}"
    try:
        return importer_xml(s, donnees, code, ecrire=ecrire), code
    except (ErreurDepot, ErreurDroit):
        assert projet_par_code(s, profil_par_code(s, "demo"), code, obligatoire=False) is None, "refus sans rien écrire"
        return None, code


# --- 1. mutations de l'export de la démonstration -------------------------------------------------------

VALEURS_LIMITES = st.one_of(
    st.sampled_from([
        "", " ", "0", "-1", "1", "true", "false", "nan", "NaN", "inf", "-inf", "1e309", "1e-400", "1_000", "0x10",
        "99999999999999999999", "-99999999999999999999", "9" * 30, "2147483648", "9223372036854775808",
        "1.5", "-0", "١", "²", "2026-13-45", "2026-02-30", "0001-01-01", "9999-12-31T23:59:59+99:00",
        "A1", "A1.F1", "A1.F1.P1", "P1", "P1.1", "R1", "M1", "A9999", "=A1", "+S01", "=Z9+Z9", "&", "=",
        "a" * 5000, "‮", "﻿", "é", "-K1-K1-K1", "-K" + "1" * 30, "javascript:alert(1)",
        "file:///etc/passwd", "../../x", "%s%s%n", "{lettre}", "null", "[]", "{}",
    ]),
    st.text(max_size=12),
    st.integers(min_value=-(10**25), max_value=10**25).map(str),
    st.floats().map(repr),
)
JSON_LIMITES = st.sampled_from([
    "", "null", "NaN", "Infinity", "-Infinity", "1e999", "[]", "{}", "[" * 2000 + "]" * 2000, '{"a":' * 2000 + "1" + "}" * 2000,
    '"\\ud800"', '{"__proto__": 1}', "[1, 2", "true", '"x"', "123456789012345678901234567890",
])


@st.composite
def _mutations(draw, n_elements: int):
    """Liste de mutations `(sorte, indice d'élément, …)` à appliquer à l'arbre de l'export."""
    sortes = st.sampled_from(["attribut", "attribut", "attribut", "supprimer", "dupliquer", "texte_json", "id_croise",
                              "attribut_inconnu"])
    return draw(st.lists(st.tuples(sortes, st.integers(min_value=0, max_value=n_elements - 1), VALEURS_LIMITES,
                                   JSON_LIMITES, st.integers(min_value=0, max_value=50)), min_size=1, max_size=3))


def _appliquer(racine: ET.Element, mutations) -> list[str]:
    """Applique les mutations ; rend leur description (pour le rapport d'échec)."""
    journal = []
    for sorte, i, valeur, json_, k in mutations:
        elements = list(racine.iter())
        parents = {enfant: parent for parent in racine.iter() for enfant in parent}
        e = elements[i % len(elements)]
        if sorte in ("attribut", "id_croise") and e.attrib:
            nom = sorted(e.attrib)[k % len(e.attrib)]
            if sorte == "id_croise":
                ids = [x.get("id") for x in racine.iter() if x.get("id")]
                valeur = ids[k % len(ids)]
            e.set(nom, valeur)
            journal.append(f"<{e.tag}> {nom}={valeur[:60]!r}")
        elif sorte == "attribut_inconnu":
            e.set(f"inconnu{k}", valeur)
            journal.append(f"<{e.tag}> inconnu{k}={valeur[:60]!r}")
        elif sorte == "supprimer" and e in parents:
            parents[e].remove(e)
            journal.append(f"- <{e.tag} {dict(list(e.attrib.items())[:2])}>")
        elif sorte == "dupliquer" and e in parents:
            parents[e].append(copy.deepcopy(e))
            journal.append(f"+ <{e.tag} {dict(list(e.attrib.items())[:2])}>")
        elif sorte == "texte_json":
            cibles = [x for x in racine.iter() if x.text and x.text.strip()[:1] in "[{\"0123456789tfn-"]
            if cibles:
                x = cibles[k % len(cibles)]
                x.text = json_
                journal.append(f"<{x.tag}> texte={json_[:60]!r}")
    return journal


@settings(AVEC_BASE, max_examples=min(100, settings().max_examples))
@given(st.data())
def test_import_mute_refus_propre(demo, data):
    """Un fichier muté est importé (simulation) ou refusé par `ErreurDepot` ; jamais une exception brute."""
    xml = _export_demo(demo)
    racine = ET.fromstring(xml)
    mutations = data.draw(_mutations(len(list(racine.iter()))))
    journal = _appliquer(racine, mutations)
    donnees = ET.tostring(racine, encoding="utf-8")
    try:
        _importer(demo, donnees, ecrire=False)
    except Exception as exc:  # noqa: BLE001 — c'est précisément ce que la propriété interdit
        raise AssertionError(f"exception brute {type(exc).__name__}: {str(exc)[:300]} après {journal}") from exc


@pytest.mark.parametrize("sorte", ["attribut", "id_croise", "supprimer", "dupliquer", "texte_json"])
def test_import_mute_inventaire(demo, sorte):
    """Inventaire (graine fixe, 120 mutations d'une sorte) des exceptions brutes de l'import : une ligne par
    signature distincte (classe, ligne de `src/` qui lève, balise et attribut mutés). Le test échoue s'il en trouve."""
    import random
    import traceback

    hasard = random.Random(20261207)
    xml = _export_demo(demo)
    n = len(list(ET.fromstring(xml).iter()))
    valeurs = ["", "x", "-1", "99999999999999999999", "nan", "1.5", "A1", "P1.1", "true", "2026-99-99", "[", "é"]
    trouvees: dict[tuple, str] = {}
    for _ in range(120):
        racine = ET.fromstring(xml)
        json_ = hasard.choice(["NaN", "[" * 2000 + "]" * 2000, "1e999", "[1, 2", "null", '"x"', "{}", "[]"])
        journal = _appliquer(racine, [(sorte, hasard.randrange(n), hasard.choice(valeurs), json_, hasard.randrange(50))])
        try:
            _importer(demo, ET.tostring(racine, encoding="utf-8"), ecrire=False)
        except Exception as exc:  # noqa: BLE001
            pile = [f for f in traceback.extract_tb(exc.__traceback__) if "/src/tableau/" in f.filename]
            lieu = f"{pile[-1].filename.split('/src/')[-1]}:{pile[-1].lineno}" if pile else "?"
            cle = (type(exc).__name__, lieu, journal[0].split("=")[0][:40] if journal else "")
            trouvees.setdefault(cle, f"{journal} → {str(exc).splitlines()[0][:160]}")
            demo.rollback()
    assert not trouvees, "\n".join(f"{k}: {v}" for k, v in sorted(trouvees.items()))


# --- 2. exemples minimaux des défauts trouvés (attribut seul) ------------------------------------------


def _avec_attribut(xml: bytes, chemin: str, nom: str, valeur: str, rang: int = 0) -> bytes:
    racine = ET.fromstring(xml)
    e = racine.findall(chemin)[rang]
    e.set(nom, valeur)
    return ET.tostring(racine, encoding="utf-8")


@pytest.mark.parametrize("chemin,nom,valeur", [
    ("structures/structure", "ordre", "99999999999999999999"),  # entier hors de l'INTEGER de SQLite (64 bits)
    ("appareils/appareil/fonction", "ordre", "9223372036854775808"),
    ("pages/page", "ordre", "-99999999999999999999"),
    ("appareils/appareil", "identifiant", "-K" + "1" * 4400),  # repère démesuré (int() > 4300 chiffres)
    ("appareils/appareil", "identifiant", "-K1" * 1100),  # sous-repères démesurés (récursion)
    (".//point-appareil", "cote", ""),  # contrainte CHECK ck_point_appareil_cote : IntegrityError
    (".//point-appareil", "cote", "dessus"),
    (".//insertion", "adresses", "true"),  # contrainte CHECK ck_insertion_macro_adresses : IntegrityError
])
def test_import_valeur_aux_limites(demo, chemin, nom, valeur):
    """DEFAUT : une valeur numérique ou un repère aux limites fait lever une exception brute (`OverflowError`,
    `ValueError`, `RecursionError`) au lieu du refus `ErreurDepot` ; dans l'API, une erreur 500."""
    donnees = _avec_attribut(_export_demo(demo), chemin, nom, valeur)
    _importer(demo, donnees, ecrire=True)
    try:
        demo.commit()  # vérification en ligne au commit
    except ErreurDepot:
        demo.rollback()


@pytest.mark.parametrize("contenu", ["NaN", "Infinity", "[NaN]", '{"x": -Infinity}'])
def test_import_json_non_standard(demo, contenu):
    """DEFAUT (à vérifier sous PostgreSQL) : `_json` et `_dict` (type="json") acceptent `NaN` et `Infinity`
    (`json.loads` les admet) alors que `_float` les refuse expressément (« ni JSON valide, ni JSONB sous
    PostgreSQL ») ; le fichier exporté ensuite n'est plus du JSON standard."""
    racine = ET.fromstring(_export_demo(demo))
    cible = next(x for x in racine.iter("propriete") if x.get("type") == "json")
    cible.text = contenu
    rapport, code = _importer(demo, ET.tostring(racine, encoding="utf-8"), ecrire=True)
    if rapport is None:
        return
    demo.commit()
    texte = exporter_xml(demo, _projet(demo, code)).decode()
    assert "NaN" not in texte and "Infinity" not in texte, "valeur non finie reprise dans le projet importé"


@pytest.mark.parametrize("variante", ["meme_borne", "type_inconnu", "quantite_negative", "double"])
def test_import_ponts_comme_la_saisie(demo, variante):
    """L'import d'un `<pont>` applique les règles de `ajouter_pont` (saisie) : pas de pont d'une borne sur
    elle-même, type connu, quantité positive, pas de pont en double. DEFAUT : l'import n'en contrôle aucune."""
    from tableau.db.depot_borniers import ajouter_pont, est_borne

    # La démonstration n'a pas de pont : on en pose un par la saisie, entre deux bornes d'un même niveau.
    for ap in _projet(demo).appareils:
        bornes = [f for f in ap.fonctions if est_borne(f)]
        paires = [(a, b) for a in bornes for b in bornes
                  if a is not b and a.proprietes.get("niveau") == b.proprietes.get("niveau")]
        if paires:
            ajouter_pont(demo, *paires[0])
            break
    racine = ET.fromstring(_export_demo(demo))
    pont = next(racine.iter("pont"))
    if variante == "meme_borne":
        pont.set("b", pont.get("a"))
    elif variante == "type_inconnu":
        pont.set("type", "n_importe_quoi")
    elif variante == "quantite_negative":
        pont.set("quantite", "-5")
    else:
        parent = next(p for p in racine.iter() if pont in list(p))
        parent.append(copy.deepcopy(pont))
    rapport, _code = _importer(demo, ET.tostring(racine, encoding="utf-8"), ecrire=True)
    if rapport is not None:
        try:
            demo.commit()
        except ErreurDepot:  # refus à la vérification en ligne : acceptable
            demo.rollback()
            return
    assert rapport is None, f"pont {variante} accepté par l'import"


# --- 3. aller-retour des textes -----------------------------------------------------------------------

TEXTES = st.text(alphabet=st.characters(blacklist_categories=("Cs",)), max_size=40)


def _texte_xml(t: str) -> str:
    """Un titre fait seulement de caractères retirés par le nettoyage est vide une fois exporté : l'import reprend
    alors le code du projet comme titre (titre obligatoire), ce n'est pas un aller-retour à tester ici."""
    from tableau.exports.xml_projet import texte_xml

    return texte_xml(t)


@AVEC_BASE
@given(notes=TEXTES, titre=TEXTES.filter(lambda t: _texte_xml(t).strip() != ""), cle=TEXTES.filter(bool), valeur=TEXTES)
@example(notes="ligne 1\r\nligne 2", titre="T", cle="k", valeur="v")
@example(notes="x", titre="T", cle="k", valeur="a\rb")
@example(notes="x", titre="T\r", cle="k", valeur="v")
def test_aller_retour_textes(demo, notes, titre, cle, valeur):
    """Textes libres d'un projet (notes, titre, propriété) : export puis import redonnent les mêmes textes, au
    nettoyage documenté près (`texte_xml` : contrôles C0 retirés, VT et FF → saut de ligne). DEFAUT (faible) : un
    retour chariot `\\r` dans un texte écrit en contenu d'élément est normalisé en `\\n` par l'analyseur XML
    (`ElementTree` ne l'échappe qu'en attribut), le texte réimporté diffère."""
    from tableau.exports.xml_projet import texte_xml

    p = _projet(demo)
    p.notes, p.titre, p.proprietes = notes, titre, {**p.proprietes, cle: valeur}
    demo.flush()
    rapport, code = _importer(demo, exporter_xml(demo, p), ecrire=True)
    assert rapport is not None
    q = _projet(demo, code)
    attendu = lambda t: texte_xml(t)  # noqa: E731
    assert (q.notes, q.titre, q.proprietes.get(texte_xml(cle))) == (attendu(notes), attendu(titre), attendu(valeur))
    demo.rollback()


@settings(AVEC_BASE, max_examples=min(25, settings().max_examples))
@given(st.data())
def test_import_point_fixe(demo, data):
    """Un fichier muté accepté par l'import : réexporté, puis réimporté et réexporté, il ne change plus
    (export ∘ import est idempotent). Mutations restreintes aux valeurs d'attributs."""
    xml = _export_demo(demo)
    racine = ET.fromstring(xml)
    mutations = data.draw(_mutations(len(list(racine.iter()))))
    mutations = [(s, i, v, j, k) for s, i, v, j, k in mutations if s == "attribut"] or mutations[:0]
    _appliquer(racine, mutations)
    try:
        rapport, code = _importer(demo, ET.tostring(racine, encoding="utf-8"), ecrire=True)
    except Exception:  # noqa: BLE001 — les exceptions brutes relèvent de test_import_mute_refus_propre
        demo.rollback()
        return
    if rapport is None:
        return
    x1 = exporter_xml(demo, _projet(demo, code), revisions=True)
    rapport2, code2 = _importer(demo, x1, ecrire=True)
    assert rapport2 is not None, "un fichier exporté par tableau est refusé à l'import"
    x2 = exporter_xml(demo, _projet(demo, code2), revisions=True)
    assert x2.replace(f'code="{code2}"'.encode(), b"", 1) == x1.replace(f'code="{code}"'.encode(), b"", 1)
    demo.rollback()
