"""Campagne de torture, phase 2 : propriétés (Hypothesis) de la **lecture d'un profil** (dossier YAML : standard et
bibliothèque) et du **SVG de bibliothèque** (géométrie des symboles, insérée dans l'éditeur par `innerHTML`).

Propriétés :

- un profil, quel qu'en soit le contenu (YAML mal formé, octets non UTF-8, valeurs remplacées au hasard, imbrication
  profonde, alias YAML), est lu ou refusé par `ErreurProfil` : jamais une autre exception ;
- un profil **accepté** par le schéma ne fait pas lever d'exception au moteur du standard ni à l'auto-contrôle
  (`verifier_profil`, `verifier_bibliotheque`) : ses défauts deviennent des constats ;
- aller-retour : le contenu canonique d'un profil réécrit en YAML (un seul fichier de standard) redonne la même
  empreinte ; deux lectures du même dossier ont la même empreinte ;
- SVG : `verifier_svg` ne lève jamais ; `contenu_sur` ne rend que des balises et attributs de la liste blanche, sans
  valeur dangereuse, quel que soit le SVG reçu.

    TABLEAU_TORTURE=1 uv run --with hypothesis pytest tests/torture/test_proprietes_profil.py -p no:xdist -q
    TABLEAU_TORTURE=1 TABLEAU_TORTURE_PROFIL=torture-long uv run --with hypothesis pytest tests/torture/test_proprietes_profil.py -p no:xdist -q
"""

from __future__ import annotations

import shutil
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
import yaml
from hypothesis import HealthCheck, example, given, settings
from hypothesis import strategies as st

from tableau.bibliotheque.controle import verifier_bibliotheque, verifier_svg
from tableau.bibliotheque.lecture import lire_bibliotheque
from tableau.bibliotheque.svg import ATTRIBUTS, BALISES, contenu_sur, probleme_valeur
from tableau.ecriture_yaml import texte_yaml
from tableau.profil import ErreurProfil, lire_profil
from tableau.standard.moteur import MoteurStandard, verifier_profil

RACINE_DEPOT = Path(__file__).resolve().parents[2]
PROFIL_DEMO = RACINE_DEPOT / "exemples" / "profil-demo"

SANS_FIXTURE = settings(suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow])


class Dossier:
    """Copie de travail du profil de démonstration (standard et `profil.yaml` seulement, plus la bibliothèque pour
    les tests qui la lisent), remise à neuf avant chaque exemple."""

    def __init__(self, bibliotheque: bool = False):
        self.racine = Path(tempfile.mkdtemp(prefix="torture-profil-"))
        self.bibliotheque = bibliotheque

    def neuf(self) -> Path:
        cible = self.racine / "profil"
        if cible.exists():
            shutil.rmtree(cible)
        ignorer = None if self.bibliotheque else shutil.ignore_patterns("bibliotheque", "projets_base")
        shutil.copytree(PROFIL_DEMO, cible, ignore=ignorer)
        return cible

    def fermer(self):
        shutil.rmtree(self.racine, ignore_errors=True)


@pytest.fixture(scope="module")
def dossier():
    d = Dossier()
    yield d
    d.fermer()


@pytest.fixture(scope="module")
def dossier_biblio():
    d = Dossier(bibliotheque=True)
    yield d
    d.fermer()


def _lire_ou_refus(chemin: Path):
    """Lecture complète : profil, moteur, auto-contrôle. Seule `ErreurProfil` est un refus admis."""
    try:
        lu = lire_profil(chemin)
    except ErreurProfil:
        return None
    # Un profil accepté par le schéma s'auto-contrôle sans exception : un gabarit mal formé y devient le constat
    # `standard.chargement` (le moteur, lui, lève `ErreurGabarit` : c'est l'auto-contrôle qui l'attrape).
    constats = verifier_profil(lu.profil)
    if any(c.regle == "standard.chargement" for c in constats):
        return lu, None
    return lu, MoteurStandard.depuis_profil(lu.profil)


FICHIERS_STANDARD = sorted(p.name for p in (PROFIL_DEMO / "standard").glob("*.yaml"))


# --- 1. fichiers YAML quelconques ---------------------------------------------------------------------


@SANS_FIXTURE
@given(st.sampled_from(["profil.yaml", *(f"standard/{f}" for f in FICHIERS_STANDARD)]), st.binary(max_size=300))
@example("standard/lettres.yaml", b"\xff\xfe\x00")
@example("profil.yaml", b"\xc3")
def test_fichier_octets_quelconques(dossier, fichier, octets):
    """DEFAUT : un fichier qui n'est pas en UTF-8 lève `UnicodeDecodeError` (`tableau.profil._lire_yaml` n'attrape
    que `yaml.YAMLError`) au lieu d'`ErreurProfil`."""
    d = dossier.neuf()
    (d / fichier).write_bytes(octets)
    _lire_ou_refus(d)


YAML_HOSTILE = [
    "!!python/object/apply:os.system ['echo pwned']",
    "!!python/name:os.system",
    "a: &a [x, x, x, x, x, x, x, x, x]\nb: &b [*a, *a, *a, *a, *a, *a, *a, *a, *a]\nc: &c [*b, *b, *b, *b, *b, *b, *b, *b, *b]\n"
    "d: &d [*c, *c, *c, *c, *c, *c, *c, *c, *c]\ne: &e [*d, *d, *d, *d, *d, *d, *d, *d, *d]\nf: [*e, *e, *e, *e, *e, *e, *e, *e, *e]",
    "[" * 5000 + "]" * 5000,
    "{a: " * 3000 + "1" + "}" * 3000,
    "lettres: *inconnu",
    "lettres:\n  - lettre: K\n    lettre: F\n",  # clé répétée (PyYAML garde la dernière, sans erreur)
    "\t- x",
    "%YAML 9.9\n---\na: 1",
    "--- !<tag:yaml.org,2002:python/object:object> {}",
    "a: " + "x" * 2_000_000,
]


@pytest.mark.parametrize("contenu", YAML_HOSTILE, ids=range(len(YAML_HOSTILE)))
@pytest.mark.parametrize("fichier", ["profil.yaml", "standard/lettres.yaml"])
def test_yaml_hostile(dossier, contenu, fichier):
    """Balises Python (`!!python/...`) refusées par `safe_load` ; alias « billion laughs » sans expansion ;
    imbrication très profonde : refus propre (DEFAUT si `RecursionError`)."""
    d = dossier.neuf()
    (d / fichier).write_text(contenu, encoding="utf-8")
    _lire_ou_refus(d)


# --- 2. valeurs remplacées au hasard dans un profil valide --------------------------------------------

VALEURS = st.one_of(
    st.none(), st.booleans(), st.integers(min_value=-(10**20), max_value=10**20), st.floats(),
    st.text(max_size=20), st.sampled_from(["{", "}", "[", "{n:0999}", "{lettre}{lettre}", "\\", "-{lettre}{n}",
                                           "(?P<x>", "a" * 500, "ceil(I/0)", "I ** 9999", "__import__('os')",
                                           "{n:0" + "9" * 30 + "}", "", " ", "\x00", "€", "../../etc/passwd"]),
    st.lists(st.text(max_size=5), max_size=3), st.dictionaries(st.text(max_size=5), st.text(max_size=5), max_size=2),
)


def _chemins(objet, prefixe=()):
    """Tous les chemins (clés et indices) vers une valeur de l'arbre YAML."""
    yield prefixe
    if isinstance(objet, dict):
        for k, v in objet.items():
            yield from _chemins(v, (*prefixe, k))
    elif isinstance(objet, list):
        for i, v in enumerate(objet):
            yield from _chemins(v, (*prefixe, i))


def _remplacer(objet, chemin, valeur):
    if not chemin:
        return valeur
    for c in chemin[:-1]:
        objet = objet[c]
    objet[chemin[-1]] = valeur
    return None


@SANS_FIXTURE
@given(st.sampled_from(FICHIERS_STANDARD), st.data(), VALEURS)
def test_valeur_remplacee(dossier, fichier, data, valeur):
    """Une valeur du standard remplacée par n'importe quoi : refus `ErreurProfil`, ou profil accepté qui se charge et
    s'auto-contrôle sans exception."""
    d = dossier.neuf()
    chemin_fichier = d / "standard" / fichier
    donnees = yaml.safe_load(chemin_fichier.read_text(encoding="utf-8"))
    chemins = [c for c in _chemins(donnees) if c]
    chemin = data.draw(st.sampled_from(chemins))
    _remplacer(donnees, chemin, valeur)
    chemin_fichier.write_text(yaml.safe_dump(donnees, allow_unicode=True), encoding="utf-8")
    _lire_ou_refus(d)


# Valeurs ciblées : les gabarits et formules du standard, là où une valeur acceptée par le schéma peut faire
# lever le moteur.
CIBLES = {
    ("reperage.yaml", ("reperage", "syntaxe_produit")): ["-{lettre}{n}{n}", "{lettre}", "-{n}", "-{lettre}{n:0999999}",
                                                          "-{lettre}[{n}]", "-{lettre}{n}]", "{", "-{Lettre}{n}", "",
                                                          "-{lettre}{n}{blatt}", "-[{blatt}]{lettre}{n}", "\\"],
    ("reperage.yaml", ("reperage", "syntaxe_renvoi")): ["/{folio}.{colonne}", "{folio}", "/{x}", "{", ""],
}


@pytest.mark.parametrize("cible,valeur", [(c, v) for c, vs in CIBLES.items() for v in vs])
def test_gabarits_du_standard(dossier, cible, valeur):
    fichier, chemin = cible
    d = dossier.neuf()
    f = d / "standard" / fichier
    donnees = yaml.safe_load(f.read_text(encoding="utf-8"))
    _remplacer(donnees, chemin, valeur)
    # Les exemples rejoués à chaque chargement suivent l'ancienne syntaxe : retirés, pour tester la syntaxe seule.
    donnees["reperage"].pop("exemples_valides", None)
    donnees["reperage"].pop("exemples_invalides", None)
    f.write_text(yaml.safe_dump(donnees, allow_unicode=True), encoding="utf-8")
    _lire_ou_refus(d)


# --- 3. aller-retour du contenu canonique -------------------------------------------------------------


def test_aller_retour_canonique(dossier):
    """Le contenu canonique (`model_dump`) réécrit en un `profil.yaml` et un seul fichier de standard redonne la
    même empreinte ; relire deux fois le même dossier aussi."""
    lu = lire_profil(PROFIL_DEMO)
    assert lire_profil(PROFIL_DEMO).empreinte == lu.empreinte
    contenu = lu.profil.model_dump(mode="json")
    standard = contenu.pop("standard")
    d = dossier.racine / "canonique"
    shutil.rmtree(d, ignore_errors=True)
    (d / "standard").mkdir(parents=True)
    (d / "profil.yaml").write_text(yaml.safe_dump(contenu, allow_unicode=True), encoding="utf-8")
    (d / "standard" / "tout.yaml").write_text(yaml.safe_dump(standard, allow_unicode=True), encoding="utf-8")
    relu = lire_profil(d)
    assert relu.empreinte == lu.empreinte
    assert relu.profil == lu.profil


@SANS_FIXTURE
@given(st.text(min_size=1, max_size=40))
@example("Relais\x85")
def test_aller_retour_nom_du_profil(dossier, nom):
    """Un texte quelconque écrit en YAML comme tableau écrit les fichiers d'un profil (`texte_yaml` :
    `depot_ecriture_profil`, `depot_macros`, `depot_atelier`, `catalogues`) se relit à l'identique. Défaut corrigé
    (P12) : U+0085 (NEL, « … » de cp1252 décodé en latin-1) était écrit tel quel par `yaml.safe_dump(...,
    allow_unicode=True)` et relu comme une espace."""
    d = dossier.neuf()
    f = d / "profil.yaml"
    entete = yaml.safe_load(f.read_text(encoding="utf-8"))
    entete["nom"] = nom
    f.write_text(texte_yaml(entete), encoding="utf-8")
    try:
        lu = lire_profil(d)
    except ErreurProfil:
        return
    assert lu.profil.nom == nom


# --- 4. bibliothèque ------------------------------------------------------------------------------------

FICHIERS_BIBLIO = sorted(str(p.relative_to(PROFIL_DEMO)) for p in (PROFIL_DEMO / "bibliotheque").rglob("*.yaml"))


@settings(suppress_health_check=[HealthCheck.function_scoped_fixture, HealthCheck.too_slow],
          max_examples=min(60, settings().max_examples))
@given(st.sampled_from(FICHIERS_BIBLIO), st.data(), VALEURS)
def test_bibliotheque_valeur_remplacee(dossier_biblio, fichier, data, valeur):
    """Une valeur de la bibliothèque remplacée : refus `ErreurProfil`, ou bibliothèque qui s'auto-contrôle sans
    exception (`verifier_bibliotheque` rend des constats)."""
    d = dossier_biblio.neuf()
    f = d / fichier
    donnees = yaml.safe_load(f.read_text(encoding="utf-8"))
    chemins = [c for c in _chemins(donnees) if c]
    _remplacer(donnees, data.draw(st.sampled_from(chemins)), valeur)
    f.write_text(yaml.safe_dump(donnees, allow_unicode=True), encoding="utf-8")
    try:
        b = lire_bibliotheque(d)
    except ErreurProfil:
        return
    lu = lire_profil(d)
    verifier_bibliotheque(b.bibliotheque, MoteurStandard.depuis_profil(lu.profil), lu.profil.organisation.langues)


@pytest.mark.parametrize("fichier", ["../../profil.yaml", "/etc/passwd", "modeles_3d/../../../profil.yaml",
                                     "modeles_3d/inexistant.glb", "modeles_3d/"])
def test_modele_3d_hors_du_dossier(dossier_biblio, fichier):
    """Le fichier d'un modèle 3D d'article ne sort pas du dossier `bibliotheque/modeles_3d/` : refus propre."""
    d = dossier_biblio.neuf()
    f = d / "bibliotheque" / "articles" / "appareils.yaml"
    donnees = yaml.safe_load(f.read_text(encoding="utf-8"))
    article = next(a for a in donnees["articles"] if a.get("modele_3d"))
    article["modele_3d"]["fichier"] = fichier
    f.write_text(yaml.safe_dump(donnees, allow_unicode=True), encoding="utf-8")
    with pytest.raises(ErreurProfil):
        lire_bibliotheque(d)


# --- 5. SVG de bibliothèque ----------------------------------------------------------------------------

BALISES_SVG = st.sampled_from(sorted(BALISES) + ["script", "foreignObject", "a", "image", "style", "iframe", "set",
                                                 "animate", "svg:script", "html:script"])
NOMS_ATTRIBUTS = st.sampled_from(sorted(ATTRIBUTS) + ["onload", "ONclick", "xlink:href", "href", "src", "style",
                                                      "fill", "xmlns", "xmlns:xlink", "on", "formaction"])
VALEURS_ATTRIBUTS = st.one_of(st.text(max_size=12), st.sampled_from([
    "javascript:alert(1)", " jav&#x09;ascript:alert(1)", "url(http://x/y)", "url(#a)", "url( 'http://x' )", "#a",
    "http://x/y.svg#a", "expression(alert(1))", "\\75 rl(http://x)", "@import 'x'", "data:image/svg+xml,<svg/>",
    "\"><script>alert(1)</script>", "#a\" onload=\"alert(1)", "u\x00rl(http://x)", "URL(HTTP://X)"]))


@st.composite
def _svg(draw, profondeur=0):
    balise = draw(BALISES_SVG)
    attrs = draw(st.dictionaries(NOMS_ATTRIBUTS, VALEURS_ATTRIBUTS, max_size=3))
    texte = []
    for nom, val in attrs.items():
        val = val.replace("&", "&amp;").replace("<", "&lt;").replace('"', "&quot;")
        if nom in ("xmlns", "xmlns:xlink"):
            val = "http://www.w3.org/1999/xlink" if nom == "xmlns:xlink" else "http://www.w3.org/2000/svg"
        texte.append(f' {nom}="{val}"')
    if ":" in balise and "xmlns:" + balise.split(":")[0] not in attrs:
        balise = balise.split(":")[1]
    enfants = draw(st.lists(_svg(profondeur + 1), max_size=2)) if profondeur < 3 else []
    contenu = draw(st.sampled_from(["", "x", "<![CDATA[<script>alert(1)</script>]]>", "<!-- c -->", "<?pi x?>",
                                    "&lt;img src=x onerror=alert(1)&gt;"]))
    return f"<{balise}{''.join(texte)}>{contenu}{''.join(enfants)}</{balise}>"


SVG_DOC = st.builds(lambda corps, vb: f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"'
                                      f'{" viewBox=\"0 0 10 10\"" if vb else ""}>{corps}</svg>',
                    st.lists(_svg(), max_size=3).map("".join), st.booleans())


@given(st.one_of(SVG_DOC, st.text(max_size=200)))
@example('<?xml version="1.0" encoding="utf-7"?><svg viewBox="0 0 1 1"/>')
@example('<!DOCTYPE svg [<!ENTITY x SYSTEM "file:///etc/passwd">]><svg viewBox="0 0 1 1">&x;</svg>')
@example('<svg viewBox="0 0 1 1"><?x ><img src=x onerror=alert(1)>?></svg>')
def test_svg_verifier_ne_leve_jamais(source):
    verifier_svg(source)


@given(SVG_DOC)
@example('<svg xmlns="http://www.w3.org/2000/svg"><text>&lt;script&gt;</text><g><![CDATA[</g><script>alert(1)</script>]]></g></svg>')
@example('<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"><use xlink:href="javascript:alert(1)"/></svg>')
@example('<svg xmlns="http://www.w3.org/2000/svg"><rect style="fill:url(&quot;http://x&quot;)"/></svg>')
def test_svg_contenu_sur_liste_blanche(source):
    """Le contenu réécrit, relu en XML, ne porte que des balises et attributs admis, sans valeur dangereuse ; il ne
    contient ni `<script`, ni commentaire, ni instruction de traitement, ni CDATA."""
    sortie = contenu_sur(source)
    bas = sortie.lower()
    for motif in ("<script", "<!--", "<?", "<![cdata[", "<foreignobject", "<iframe", "<image", "<a "):
        assert motif not in bas, (source, sortie)
    relu = ET.fromstring(f"<svg>{sortie}</svg>")
    for el in relu.iter():
        assert el.tag in BALISES, el.tag
        for nom, valeur in el.attrib.items():
            nom = "xml:space" if nom == "{http://www.w3.org/XML/1998/namespace}space" else nom
            assert nom in ATTRIBUTS and not nom.lower().startswith("on"), nom
            assert probleme_valeur(nom, valeur) is None, (nom, valeur)
