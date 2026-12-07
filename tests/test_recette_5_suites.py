"""Suites de la recette n° 5 (docs/recette-2026-11-19-n5.md, remarques laissées) : machines nommées par leur libellé
traduit, commentaires G-code translittérés en ASCII, noms non ASCII du STEP d'OpenCASCADE codés `\\X2\\…\\X0\\`, liste
des fils de la vue 3D sous la barre d'outils, découpe d'un passage de câblage dite dans le plan de perçage, refus de
`DELETE …/routage/traces` traduit, nombres des textes du serveur au séparateur décimal de la langue. SQLite et
PostgreSQL."""

from __future__ import annotations

import importlib.util
import json
import re
import subprocess

import pytest

from tableau.constats import LANGUE, Nombre, msg, nombre_texte
from tableau.db.depot_implantation import ajouter_objet
from tableau.db.depot_usinage import calculer, controles
from tableau.exports.machines import ascii_gcode, exporter, libelle, resume

from .test_pro_panel_suite_routage import pu  # noqa: F401  (fixture)
from .test_recette_2_suites import EDITEUR, NODE, _fonction_js, _js, _textes

# --- remarque 6 : machines nommées par un libellé lisible et traduit ---------------------------------------------------


def test_machines_par_libelle_traduit(pu, session):
    projet = pu["projet"]
    jeton = LANGUE.set("de")
    try:
        r = {m["nom"]: m for m in resume(projet)}
    finally:
        LANGUE.reset(jeton)
    assert r["fraiseuse"]["libelle"] == "Bearbeitungszentrum" and r["perforex"]["libelle"] == "Rittal Perforex"
    assert r["fraiseuse"]["format"] == "gcode" and r["fraiseuse"]["extension"] == "nc"
    from tableau.db.depot_projets import moteur_projet

    m = moteur_projet(projet).standard.usinage.machines["fraiseuse"]
    assert libelle(projet, "fraiseuse", m, "en") == "Machining centre"
    assert libelle(projet, "fraiseuse", m, "fr") == "Centre d'usinage"
    sans = m.model_copy(update={"libelle": {}})
    assert libelle(projet, "x", sans, "fr") == "x"  # sans libellé : la clé


def test_liste_des_machines_de_l_editeur():
    corps = _fonction_js(_js(), "chargerUsinages")
    assert "m.libelle || m.nom" in corps and "t(`format_machine_${m.format}`)" in corps
    assert "${m.format}, .${m.extension}" not in corps and 't("machine_detail"' in corps


# --- remarque 7 : commentaires G-code en ASCII, translittérés ----------------------------------------------------------


def test_commentaires_gcode_translitteres(pu, session):
    assert ascii_gcode("1 decoupe_ronde Ø 20.5") == "1 decoupe_ronde D20.5"
    assert ascii_gcode("92 × 92 R2.5 butée Straße") == "92 x 92 R2.5 butee Strasse"
    assert ascii_gcode("pièce 😀") == "piece ?"  # sans équivalent : marqué, jamais perdu en silence
    porte = pu["porte"]
    ajouter_objet(session, porte, "decoupe", 300, 400, forme="rectangulaire", largeur=92, hauteur=92)
    ajouter_objet(session, porte, "decoupe", 300, 600, forme="ronde", largeur=30.5, hauteur=30.5)  # fraisée : sans foret
    session.flush()
    g = exporter(calculer(session, porte), "fraiseuse", "T1").contenu.decode("ascii").splitlines()
    commentaires = [x for x in g if x.startswith("(")]
    assert any(re.fullmatch(r"\(\d+ decoupe_ronde D30\.5\)", x) for x in commentaires), commentaires  # pas « Ø » perdu
    assert any("92 x 92" in x for x in commentaires) and not any("  " in x for x in commentaires)


# --- remarque 8 : noms non ASCII du STEP d'OpenCASCADE ---------------------------------------------------------------


def test_step_textes_iso_10303_21():
    from tableau.bibliotheque.step import textes_iso
    from tableau.exports.step import _texte

    brut = "#5=PRODUCT('butée d''extrémité','x 😀','',(#6));\n".encode()
    assert textes_iso(brut) == ("#5=PRODUCT(" + _texte("butée d'extrémité") + "," + _texte("x 😀") + ",'',(#6));\n").encode()
    assert textes_iso(b"#1=PRODUCT('-K1');") == b"#1=PRODUCT('-K1');"  # déjà ASCII : inchangé
    assert textes_iso(b"'\xe9'") == b"'\\X2\\00E9\\X0\\'"  # pas de l'UTF-8 : lu en Latin-1


@pytest.mark.skipif(importlib.util.find_spec("OCP") is None, reason="OpenCASCADE (extra step) absent")
def test_step_assemble_noms_non_ascii():
    from tableau.bibliotheque.step import assembler

    contenu = assembler("+S01", [{"nom": "butée d'extrémité", "boite": [0, 0, 0, 10, 20, 30]}])
    texte = contenu.decode("ascii")  # ASCII seul
    assert "PRODUCT('but\\X2\\00E9\\X0\\e d''extr\\X2\\00E9\\X0\\mit\\X2\\00E9\\X0\\'" in texte  # pas « Ã© »


# --- remarque 9 : liste des fils de la vue 3D sous la barre d'outils ---------------------------------------------------


def test_vue_3d_fils_sous_la_barre():
    html = (EDITEUR / "index.html").read_text(encoding="utf-8")
    i = html.index('<div id="v3d-corps">')
    corps = html[i:html.index("\n      </div>\n", i)]
    for x in ('id="v3d-toile"', 'id="v3d-constats"', 'id="v3d-fils"'):
        assert x in corps, x
    assert 'id="v3d-aide"' not in corps and 'id="v3d-aide"' in html[i:]  # sous le corps, dans le flux
    css = (EDITEUR / "editeur.css").read_text(encoding="utf-8")
    assert re.search(r"#v3d-corps \{[^}]*position: relative", css)
    # Posées dans le corps, plus à une hauteur fixe sous une barre qui passe sur deux lignes à 800 px.
    assert not re.search(r"#v3d-(fils|constats) \{[^}]*top: 48px", css)


# --- remarque 10 : découpe d'un passage de câblage dans le plan de perçage ---------------------------------------------


def _remarque(x: dict, langue: str = "fr") -> str:
    js = _js()
    textes = _textes(js)[langue]
    code = (f"const T = {json.dumps(textes)};\n"
            "const t = (c, p = {}) => T[c].replace(/\\{(\\w+)\\}/g, (_, k) => p[k] ?? '');\n"
            f"const etat = {{ langue: {json.dumps(langue)} }};\n"
            + js[js.index("const nombreSaisi = "):js.index("\n", js.index("const nombreSaisi = "))] + "\n"
            + js[js.index("const texteNombres = "):js.index("\n", js.index("const texteNombres = "))] + "\n"
            + _fonction_js(js, "remarqueUsinage")
            + f"\nconsole.log(remarqueUsinage({json.dumps(x)}));")
    return subprocess.run([NODE], input=code, capture_output=True, text=True, timeout=30, check=True).stdout.strip()


@pytest.mark.skipif(NODE is None, reason="node absent")
def test_remarque_passage_de_cablage():
    assert _remarque({"type": "decoupe_rectangulaire", "passage": True}) == "passage de câblage"
    assert _remarque({"type": "decoupe_rectangulaire", "passage": True}, "de") == "Verdrahtungsdurchbruch"
    assert _remarque({"type": "decoupe_rectangulaire", "passage": True}, "en") == "wiring opening"
    assert _remarque({"type": "trou"}) == ""
    x = {"type": "trou", "passage": True, "remplace": {"motif": "machine", "machine": "perforex", "type": "trou", "cote": "Ø 5.5"}}
    assert _remarque(x).startswith("passage de câblage · perforex")


def test_passage_de_cablage_marque_dans_les_usinages(pu, session):
    face = pu["face"]
    ajouter_objet(session, face, "passage", 300, 310, largeur=60, hauteur=20)
    session.flush()
    us = [u for pc in calculer(session, face).pieces for u in pc.usinages if u.passage]
    assert us and all(u.en_donnees()["passage"] is True for u in us)


# --- remarque 11 : refus de DELETE …/routage/traces traduit -----------------------------------------------------------


def test_refus_effacer_trace_traduit(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app

    from .test_pro_panel_machines import _base_fichier

    url, face = _base_fichier(fabrique, url_base)
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    textes = {}
    for langue in ("fr", "de", "en"):
        r = c.delete(f"/pages/{face}/routage/traces", params={"cle": "-K9:1|-X9:1"}, headers={"Accept-Language": langue})
        assert r.status_code == 404
        textes[langue] = r.json()["detail"]
    assert textes == {"fr": "aucun tracé imposé pour -K9:1|-X9:1",
                      "de": "keine Verlegestreckenvorgabe für -K9:1|-X9:1",
                      "en": "no routing track specification for -K9:1|-X9:1"}


# --- remarque 2 (reste) : nombres des textes du serveur au séparateur de la langue -------------------------------------


def test_nombres_des_messages_selon_la_langue():
    m = msg("implantation.remplissage", designation="G1", taux=Nombre(85.5), limite=Nombre(80))
    assert str(m) == "G1 remplie à 85.5 % (limite 80 %)"  # texte source, clé des messages traités : inchangé
    assert m.texte("fr") == "G1 remplie à 85,5 % (limite 80 %)"
    assert m.texte("de").startswith("G1 zu 85,5 %") and m.texte("en").startswith("G1 filled to 85.5 %")
    assert (nombre_texte(2.5, "fr"), nombre_texte(2.5, "de"), nombre_texte(2.5, "en"), nombre_texte(3.0, "fr")) == (
        "2,5", "2,5", "2.5", "3")
    import pickle

    assert pickle.loads(pickle.dumps(m)).texte("de") == m.texte("de")


def test_cotes_des_controles_d_usinage(pu, session):
    from tableau.db.depot_implantation import deplacer

    porte = pu["porte"]
    deplacer(session, pu["p1"], 2, 100)  # bord de la découpe Ø 22,5 à 5,75 mm du bord de la porte
    c = [x for x in controles(calculer(session, porte)) if x.regle == "implantation.usinage_bord"]
    assert c, "le voyant -P1 est trop près du bord de la porte"
    x = c[0]
    assert "Ø 22.5" in x.message and "5.8 mm" in x.message  # clé
    assert "Ø 22,5" in x.texte("fr") and "5,8 mm" in x.texte("fr") and "Ø 22,5" in x.texte("de")
    assert "Ø 22.5" in x.texte("en") and x.en_donnees("fr")["message"] == x.message


def test_navigateur_d_implantation_en_virgule_decimale():
    js = _js()
    corps = _fonction_js(js, "afficherImplantation")
    assert "o: n(o.occupe), l: n(o.longueur)" in corps and "${n(o.largeur)} × ${n(o.hauteur)} mm" in corps
    assert "${nombreSaisi(a.epaisseur)} mm" in corps
    assert "${o.longueur} mm" not in corps and "o: o.occupe" not in corps


@pytest.mark.skipif(NODE is None, reason="node absent")
def test_textes_des_suites_de_la_recette_5():
    T = _textes(_js())
    cles = ("usinage_passage", "machine_detail", *(f"format_machine_{f}" for f in ("csv", "dxf", "gcode", "gabarit")))
    for langue in ("fr", "de", "en"):
        for c in cles:
            assert T[langue][c], (langue, c)
            assert langue == "fr" or ("ß" not in T[langue][c] and not re.search(r"\s:", T[langue][c])), (langue, c)
    assert T["de"]["format_machine_gabarit"] == "Zeilenvorlage" and T["en"]["usinage_passage"] == "wiring opening"
