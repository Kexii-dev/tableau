"""Recette n° 6 (docs/recette-2026-11-20-n6.md) : liste des fils routés dans la langue du projet (raccordement, tracé,
état), touches du tracé dessiné de la page d'implantation après le choix d'une profondeur, raccordements nommés dans
les courbes d'un fil, tracés dessinés pâlis quand le routage est périmé. SQLite et PostgreSQL."""

from __future__ import annotations

import json
import re
import subprocess

import pytest

from tableau.db.depot_implantation import deplacer
from tableau.db.depot_routage import etat_fil, imposer_trace, router, valeur_liste

from .test_pro_panel_routage import A1, G1P, X11, _fil
from .test_pro_panel_routage_plages import _forte_section, pr  # noqa: F401  (fixture)
from .test_recette_2_suites import EDITEUR, NODE, _fonction_js, _js

# --- défaut 2 : liste des fils routés, valeurs dans la langue du projet ------------------------------------------------


def test_valeurs_de_la_liste_traduites():
    dessine = "routage.liste.trace.dessine"
    assert valeur_liste(dessine, "fr") == "dessiné" and valeur_liste(dessine, "de") == "gezeichnet"
    assert valeur_liste(dessine, "en") == "drawn" and valeur_liste("routage.liste.trace.fige", "de") == "fixiert"
    assert valeur_liste("routage.liste.raccordement.orthogonal", "en") == "orthogonal"
    assert etat_fil(True, "route", "de") == "veraltet" and etat_fil(False, "route", "en") == "routed"
    assert etat_fil(False, "non_place", "de") == "nicht routbar" and etat_fil(False, "route", "fr") == "routé"
    assert valeur_liste("routage.liste.etat.route", "xx") == "routé"  # langue absente du catalogue : le français


def _lignes(session, projet):
    from tableau.exports.contexte import contexte_schema

    return contexte_schema(session, projet)


@pytest.mark.parametrize(("langue", "attendu"), [("fr", ("diagonal", "orthogonal", "dessiné", "routé", "routé")),
                                                 ("de", ("diagonal", "orthogonal", "gezeichnet", "geroutet", "geroutet")),
                                                 ("en", ("diagonal", "orthogonal", "drawn", "routed", "routed"))])
def test_liste_des_fils_routes_dans_la_langue_du_projet(pr, session, langue, attendu):  # noqa: F811
    projet, face = pr["projet"], pr["face"]
    _forte_section(session, pr)  # -K1:A1 → -X1:1 en 16 mm² : raccordement en diagonale
    f = _fil(router(session, face, diagonale_section=10), G1P, A1)
    imposer_trace(session, face, f["cle"], points=[f["points"][len(f["points"]) // 2]])  # un tracé dessiné
    router(session, face, diagonale_section=10)
    projet.langue = langue
    session.flush()
    c = _lignes(session, projet)
    x = next(y for y in c["fils_routes"] if (y["de"], y["vers"]) == (A1, X11))
    d = next(y for y in c["fils_routes"] if (y["de"], y["vers"]) == (G1P, A1))
    connexion = next(y for y in c["connexions"] if {y["de"], y["vers"]} == {A1, X11})
    assert (x["raccordement"], d["raccordement"], d["trace"], x["etat"], connexion["routage"]) == attendu
    assert x["trace"] is None


# --- défaut 1 : tracé dessiné de la page, touches après le choix d'une profondeur --------------------------------------


def test_profondeur_choisie_rend_les_touches_au_dessin():
    js = _js()
    i = js.index('$("#trace2d-z-choix").onchange')
    corps = js[i:js.index("};", i)]
    assert "ev.target.blur()" in corps  # la liste lâche le focus : Entrée valide de nouveau le tracé
    i = js.index('$("#trace2d-z").onkeydown')
    corps = js[i:js.index("};", i)]
    assert '"Enter"' in corps and "blur()" in corps
    # Les touches du dessin restent ignorées dans un champ (sinon la saisie de « -18,5 » effacerait des points).
    assert '["INPUT", "SELECT", "TEXTAREA"].includes(ev.target.tagName)' in _fonction_js(js, "clavier")
    html = (EDITEUR / "index.html").read_text(encoding="utf-8")
    assert re.search(r'<select id="trace2d-z-choix" aria-labelledby="trace2d-z-libelle">', html)
    assert 'id="trace2d-z-libelle" data-t="trace2d_z"' in html


# --- remarque 1 : courbes d'un fil, raccordements nommés -----------------------------------------------------------


@pytest.mark.skipif(NODE is None, reason="node absent")
def test_courbes_nomment_les_raccordements():
    code = (_fonction_js(_js(), "nomPointCourbe")
            + "\nconst f = { de: '-F1:2', vers: '-K1:A1', trace: { points: [[0, 0, 0], [1, 1, 1], [2, 2, 2]] } };"
            + "\nconsole.log(JSON.stringify([0, 1, 3, 4].map((i) => nomPointCourbe(f, i))));"
            + "\nconsole.log(JSON.stringify(nomPointCourbe({ de: 'a', vers: 'b' }, 0)));")
    sortie = subprocess.run([NODE], input=code, capture_output=True, text=True, timeout=30, check=True).stdout.split("\n")
    assert json.loads(sortie[0]) == ["-F1:2", "P1", "P3", "-K1:A1"]
    assert json.loads(sortie[1]) == "a"
    assert "nomPointCourbe(f, c.point)" in _fonction_js(_js(), "listeFils")


# --- remarque 2 : tracés dessinés de la page quand le routage est périmé ------------------------------------------------


def test_traces_de_la_page_palis_si_le_routage_est_perime(pr, session):  # noqa: F811
    corps = _fonction_js(_js(), "afficherTracesPage")
    assert 's.routage?.etat === "perime"' in corps and 't("routage_perime")' in corps and "perime ? 0.4 : 0.85" in corps
    # La scène dit bien le routage périmé quand un porteur d'un point accroché bouge.
    from tableau.db.depot_3d import scene

    face = pr["face"]
    f = _fil(router(session, face), A1, X11)
    imposer_trace(session, face, f["cle"], points=[f["points"][len(f["points"]) // 2]])
    router(session, face)
    assert scene(session, face)["routage"]["etat"] == "a_jour"
    deplacer(session, pr["g1"], 50, 40)
    session.flush()
    assert scene(session, face)["routage"]["etat"] == "perime"
