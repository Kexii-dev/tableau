"""Recette n° 5 (docs/recette-2026-11-19-n5.md) : défauts trouvés dans l'éditeur sur les lots Pro Panel, suite (routage,
machines, STEP) — tracé imposé tenu par un aller-retour dans un passage de câblage en cul-de-sac, fils non routés
absents de la liste de la visionneuse (un tracé imposé impossible ne se voyait ni ne se corrigeait), exceptions de
perçage et découpes de remplacement muettes dans le plan de perçage, rayon vide d'une découpe rectangulaire dans un
gabarit de lignes, pièces de l'export STEP nommées « SOLID » ; textes de l'éditeur FR/DE/EN. SQLite et PostgreSQL."""

from __future__ import annotations

import importlib.util
import re

import pytest

from tableau.db.depot_3d import scene
from tableau.db.depot_implantation import ajouter_objet
from tableau.db.depot_routage import imposer_trace, router
from tableau.db.depot_usinage import calculer
from tableau.exports.machines import exporter

from .test_pro_panel_routage import A1, G1P, _fil
from .test_pro_panel_suite_routage import _derriere, pr, pu  # noqa: F401  (fixtures)
from .test_recette_2_suites import _fonction_js, _js, _textes


# --- défaut 2 : tracé imposé par un passage en cul-de-sac ------------------------------------------------------------


def test_trace_impose_sans_demi_tour(pr, session):
    """Un passage de câblage qui ne touche que G2 ne se traverse pas : imposé, le fil n'y fait pas un aller-retour
    (longueur gonflée, passage ni compté ni rempli), le tracé est impossible, comme dans EPLAN."""
    face = pr["face"]
    assert _fil(router(session, face), G1P, A1)["chemin"] == "G2;G3;G1"
    pc = ajouter_objet(session, face, "passage", 300, 310, largeur=60, hauteur=20)  # dans G2 seulement : cul-de-sac
    session.flush()
    imposer_trace(session, face, f"{G1P}|{A1}", f"G2;{pc.designation};G3;G1")
    r = router(session, face)
    f = _fil(r, G1P, A1)
    assert (f["statut"], f["raison"]) == ("trace_impossible", "sans_chemin")
    assert next(x for x in r.remplissage if x["designation"] == pc.designation)["fils"] == 0
    # Un vrai passage (traversé de G2 à un chemin derrière la plaque, puis à G1) reste imposable.
    imposer_trace(session, face, f"{G1P}|{A1}", "")


def test_trace_impose_par_passages_traverses(pr, session):
    face = pr["face"]
    pc1, pc2, _c1 = _derriere(session, pr)
    imposer_trace(session, face, f"{G1P}|{A1}", "PC1;C1;PC2")
    f = _fil(router(session, face), G1P, A1)
    assert f["statut"] == "route" and f["chemin"] == "G2;PC1;C1;PC2;G1" and f["passages"] == ["PC1", "PC2"]


# --- défaut 3 : fils non routés et détails dans la liste de la visionneuse ------------------------------------------


def test_scene_fils_non_routes_et_passages(pr, session):
    face = pr["face"]
    _derriere(session, pr)
    router(session, face)
    s = scene(session, face)
    f = next(x for x in s["fils"] if (x["de"], x["vers"]) == (G1P, A1))
    assert f["passages"] == ["PC1", "PC2"] and f["longueur_passages"] == 4
    assert s["routage"]["non_routes"] == [] or all(x["statut"] != "route" for x in s["routage"]["non_routes"])
    # Un tracé impossible (par un passage en cul-de-sac) : le fil quitte les fils dessinés mais reste listé, avec son
    # statut et son tracé.
    pc = ajouter_objet(session, face, "passage", 300, 200, largeur=60, hauteur=20)
    session.flush()
    imposer_trace(session, face, f"{G1P}|{A1}", pc.designation)
    router(session, face)
    s = scene(session, face)
    assert not any((x["de"], x["vers"]) == (G1P, A1) for x in s["fils"])
    (n,) = [x for x in s["routage"]["non_routes"] if (x["de"], x["vers"]) == (G1P, A1)]
    assert n["statut"] == "trace_impossible" and n["trace"] == {"passages": [pc.designation], "fige": False}
    assert n["cle"] == f"{G1P}|{A1}" and "points" not in n
    assert s["routage"]["non_routables"] == len(s["routage"]["non_routes"])


def test_liste_des_fils_de_l_editeur():
    js = _js()
    corps = _fonction_js(js, "listeFils")
    assert "s.routage?.non_routes" in corps and "t(`statut_${f.statut}`)" in corps and '"non-route"' in corps
    assert "li.ondblclick = () => imposerTrace(f)" in corps and corps.count("imposerTrace(f)") == 2
    assert 't("trace_fige")' in corps and 't("fil_passages"' in corps and "nombreSaisi(f.section)" in corps


# --- défaut 1 : exceptions de perçage et découpes de remplacement dans le plan de perçage ----------------------------


def test_exception_de_machine_garde_la_decoupe_de_remplacement(pu, session):
    """Une découpe de remplacement (zone interdite) que la machine remplace encore : les deux restent dits."""
    from tableau.db.depot_usinage import pour_machine

    r = calculer(session, pu["face"])
    u = next(x for pc in r.pieces for x in pc.usinages if x.type == "taraudage")
    u.remplace = {"motif": "zone", "zone": "Z1", "x": u.x + 10, "y": u.y}
    m = pour_machine(r, "m", exceptions=[{"type": "taraudage", "filetage": u.filetage, "programme": "77"}])
    v = next(x for pc in m.pieces for x in pc.usinages if x.numero == u.numero and x.source == u.source and x.x == u.x)
    assert v.programme == "77" and v.remplace["motif"] == "machine"
    assert v.remplace["avant"] == {"motif": "zone", "zone": "Z1", "x": u.x + 10, "y": u.y}


def test_plan_de_percage_dit_les_remplacements():
    js = _js()
    corps = _fonction_js(js, "afficherPiece")
    assert '"col_remarque"' in corps and "remarqueUsinage(x)" in corps and "td.colSpan = 8" in corps
    assert "nombreSaisi(x.x), nombreSaisi(x.y), texteNombres(x.cote)" in corps
    r = _fonction_js(js, "remarqueUsinage")
    assert 'r.motif === "zone"' in r and "x.programme" in r and 'usinage_exception' in r


# --- remarques : saisies du passage, textes FR/DE/EN -----------------------------------------------------------------


def test_reglages_du_passage_en_virgule_decimale():
    js = _js()
    i = js.index('el?.dataset.objet === "passage"')
    bloc = js[i:js.index("return true;\n  }", i)]
    assert "valeur: nombreSaisi(o.capacite)" in bloc and "capacite: n(v.capacite)" in bloc
    assert "String(o.z)" not in bloc


def test_textes_de_la_recette_5():
    T = _textes(_js())
    cles = ("trace_fige", "fil_passages", "fil_rayon", "fil_rayon_serre", "col_remarque", "usinage_exception",
            "usinage_programme", "usinage_ersatz", "aide_3d", "statut_trace_impossible")
    for langue in ("fr", "de", "en"):
        for c in cles:
            assert T[langue][c], (langue, c)
    for langue in ("de", "en"):
        for c in cles:
            assert "ß" not in T[langue][c] and not re.search(r"\s:", T[langue][c]), (langue, c, T[langue][c])
    assert T["fr"]["usinage_programme"] == "{m} : sous-programme {p} (au lieu de {u})"
    assert "Doppelklick" in T["de"]["aide_3d"] and "double-click" in T["en"]["aide_3d"]


# --- remarque : rayon d'une découpe rectangulaire dans un gabarit de lignes ------------------------------------------


def test_gabarit_rayon_nul_d_une_decoupe_rectangulaire(pu, session):
    porte = pu["porte"]
    ajouter_objet(session, porte, "decoupe", 300, 400, forme="rectangulaire", largeur=92, hauteur=92)
    session.flush()
    texte = exporter(calculer(session, porte), "steinhauer", "T1").contenu.decode("cp1252")
    (ligne,) = [x for x in texte.splitlines() if x.startswith("RECHTECK")]
    assert ligne.endswith("B=92,00 H=92,00 R=0,00")


# --- défaut 4 : noms des pièces de l'export STEP avec les solides du fabricant ---------------------------------------


@pytest.mark.skipif(importlib.util.find_spec("OCP") is None, reason="OpenCASCADE (extra step) absent")
def test_step_assemble_pieces_nommees():
    from tableau.bibliotheque.step import assembler

    texte = assembler("+S01", [{"nom": "-K1", "boite": [0, 0, 0, 10, 20, 30], "couleur": [0.5, 0.5, 0.5]},
                               {"nom": "G1", "boite": [20, 0, 0, 40, 60, 500]}]).decode("latin-1")
    assert "PRODUCT('-K1'" in texte and "PRODUCT('G1'" in texte and "PRODUCT('SOLID'" not in texte
