"""Implantation, lot V5-2 (grille d'écarts 16) : conception thermique (densité de puissance des appareils placés, point
chaud, répartition haut / bas des pertes et son contrôle, réglages repris par macros et instantané ; E-16-187, E-16-188,
E-16-191) et cotation automatique des appareils posés hors rail (cotes ordonnées depuis la surface de montage ;
E-16-133) ; noyau, rendu, API, ligne de commande, SQLite et PostgreSQL."""

from __future__ import annotations

import pytest

from tableau.db.depot_implantation import ajouter_objet, controler_implantation, placer_appareil, regler_page
from tableau.db.depot_schemas import calculer_schema
from tableau.db.depot_thermique import bilans, densites, regler_thermique
from tableau.schemas.rendu import cotes_hors_rail, rendre_page

from .test_implantation import _scene


@pytest.fixture
def scene(session):
    return _scene(session)


def _pose(scene, session):
    """Armoire 600 × 800 en (−50, −50) ; -F1 (2,1 W) sur le rail en haut ; -G1 (10,4 W, 40 × 125) et -K1 (0,5 W,
    6,2 × 90) posés hors rail dans le bas de la plaque."""
    page = scene["page"]
    a = ajouter_objet(session, page, "armoire", -50, -50, article="acme:CF-600x800")
    placer_appareil(session, page, scene["f1"], rail=scene["rail"])
    placer_appareil(session, page, scene["g1"], 300, 400)
    placer_appareil(session, page, scene["k1"], 400, 450)
    return a


# --- densité de puissance, point chaud (E-16-187, E-16-188) ---------------------------------------------------------


def test_densite_de_puissance(scene, session):
    _pose(scene, session)
    ds = {d["repere"].rsplit("-", 1)[1]: d for d in densites(session, scene["page"])}
    # -G1 : 10,4 W sur 0,5 dm² = 20,8 W/dm², le plus dense : niveau 5 ; -F1 : 14,12 → 4 ; -K1 : 8,96 → 3.
    assert (ds["G1"]["densite"], ds["G1"]["surface"], ds["G1"]["niveau"]) == (20.8, 0.5, 5)
    assert (ds["F1"]["niveau"], ds["K1"]["niveau"]) == (4, 3)
    (b,) = bilans(session, scene["projet"])
    assert (b["point_chaud"], b["densite_max"]) == ("=A1+S01-G1", 20.8)
    # Facteur de simultanéité du champ : la puissance baisse, les niveaux (relatifs) restent.
    regler_thermique(session, _armoire_de(scene), simultaneite=0.5)
    ds = {d["repere"].rsplit("-", 1)[1]: d for d in densites(session, scene["page"])}
    assert (ds["G1"]["puissance"], ds["G1"]["densite"], ds["G1"]["niveau"]) == (5.2, 10.4, 5)
    # Couche de l'éditeur seulement, cachée par défaut, par-dessus les appareils.
    svg = rendre_page(scene["page"], calculer_schema(session, scene["projet"]), editeur=True)
    assert '<g class="densite-puissance" hidden="">' in svg and svg.count('class="niveau-') == 3
    assert 'class="niveau-5"' in svg and "W/dm²" in svg
    assert "densite-puissance" not in rendre_page(scene["page"], calculer_schema(session, scene["projet"]))


def _armoire_de(scene):
    return next(o for o in scene["page"].objets_implantation if o.type == "armoire")


def test_repartition_des_pertes_et_controle(scene, session):
    _pose(scene, session)
    (b,) = bilans(session, scene["projet"])
    rep = b["repartition"]
    # Milieu de l'armoire à y = 350 : -F1 en haut, -G1 et -K1 en bas.
    assert (rep["haut"], rep["bas"], rep["desequilibre"]) == (2.1, 10.9, True)
    assert 0 < rep["centre"] < 400  # centre de dissipation dans la moitié basse (mm depuis le bas de l'armoire)
    # Contrôle seulement quand la conception thermique de l'armoire est réglée (comme EPLAN, facteur de simultanéité).
    assert not [c for c in controler_implantation(session, scene["projet"]) if c.regle == "implantation.thermique_repartition"]
    regler_thermique(session, _armoire_de(scene), simultaneite=1)
    (c,) = [c for c in controler_implantation(session, scene["projet"]) if c.regle == "implantation.thermique_repartition"]
    assert c.message.startswith("armoire A1 : pertes mal réparties, 2.1 W dans la moitié haute contre 10.9 W")
    # Aucun appareil placé : ni répartition ni point chaud, rien à signaler.
    for q in list(scene["page"].placements_implantation):
        if q.fonction.appareil in (scene["g1"], scene["k1"], scene["f1"]):
            session.delete(q)
    session.flush()
    session.expire_all()
    (b,) = bilans(session, scene["projet"])
    assert b["repartition"] is None and b["point_chaud"] is None
    assert not [c for c in controler_implantation(session, scene["projet"]) if c.regle == "implantation.thermique_repartition"]


def test_rapport_thermique(scene, session):
    from tableau.exports.contexte import contexte_schema

    _pose(scene, session)
    (champ,) = contexte_schema(session, scene["projet"])["thermique"]
    assert (champ["pertes_haut"], champ["pertes_bas"], champ["point_chaud"], champ["densite_max"]) == (2.1, 10.9, "=A1+S01-G1", 20.8)
    assert "repartition" not in champ


def test_reglages_thermiques_macro_et_instantane(scene, session):
    from tableau.db.depot_macros import _objet_implantation
    from tableau.db.instantane import _profondeurs_chemin

    a = _pose(scene, session)
    assert _objet_implantation(a, 0, 0).thermique is None and _profondeurs_chemin(a) == ""
    regler_thermique(session, a, installation="mural", t_ext=30)
    m = _objet_implantation(a, 0, 0)
    assert m.thermique == {"installation": "mural", "t_ext": 30.0}
    assert _objet_implantation(scene["plaque"], 0, 0).thermique is None
    assert _profondeurs_chemin(a) == "/thermique=installation=mural,t_ext=30.0"
    # Insertion d'une macro portant l'armoire : les réglages suivent.
    from tableau.bibliotheque import schema as sb
    from tableau.db.depot_macros import _implantation
    from tableau.db.depot_schemas import creer_page

    page2 = creer_page(session, scene["projet"], "32", "Implantation", "=A1+S02", type_="implantation")
    _implantation(session, page2, sb.ContenuMacro(objets_implantation=[m]), 0, 0, None, None)
    (a2,) = [o for o in page2.objets_implantation if o.type == "armoire"]
    assert a2.proprietes["thermique"] == {"installation": "mural", "t_ext": 30.0}


# --- cotes des appareils hors rail (E-16-133) -----------------------------------------------------------------------


def test_cotes_des_appareils_hors_rail(scene, session):
    page = scene["page"]
    _pose(scene, session)
    # Surface P1 (500 × 600 en (0, 0)) : -G1 de 300 à 340, de 75 à 200 depuis le bas ; -K1 de 400 à 406,2, de 60 à 150.
    ((surface, xs, ys),) = cotes_hors_rail(page)
    assert surface.designation == "P1"
    assert (xs, ys) == ([300, 340, 400, 406.2], [60, 75, 150, 200])
    assert 'class="cotes-hors-rail"' not in rendre_page(page, calculer_schema(session, page.projet))
    regler_page(session, page, cotes=True)
    svg = rendre_page(page, calculer_schema(session, page.projet))
    bloc = svg.split('class="cotes-hors-rail" data-surface="P1">')[1].split("</g>")[0]
    assert bloc.count('class="cote"') == 2  # une ligne d'abscisses, une ligne d'ordonnées
    assert bloc.count('class="cote-txt"') == 10  # origine et quatre valeurs de chaque côté
    for valeur in (">406.2<", ">340<", ">75<", ">200<"):
        assert valeur in bloc
    assert 'class="cotes-rail" data-rail="R1"' in svg  # le rail garde sa cote chaînée (-F1)


def test_api_svg_densite_et_cotes(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session

    with ouvrir_session(fabrique, "test") as s:
        sc = _scene(s)
        _pose(sc, s)
        regler_page(s, sc["page"], cotes=True)
        s.commit()
        projet, page = str(sc["projet"].id), str(sc["page"].id)
    c = TestClient(creer_app(url_base))
    svg = c.get(f"/pages/{page}.svg", params={"editeur": "true"}).text
    assert 'class="densite-puissance"' in svg and 'class="cotes-hors-rail"' in svg
    champ = c.get(f"/projets/{projet}/thermique").json()["champs"][0]
    assert champ["point_chaud"] == "=A1+S01-G1" and champ["repartition"]["desequilibre"] is True


def test_cli_thermique_point_chaud(tmp_path, capsys):
    from tableau.cli import main

    from .conftest import PROFIL_DEMO
    from .test_implantation import S01

    db = ["--db", f"sqlite:///{tmp_path / 'cli.db'}", "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    assert main([*db, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    assert main([*db, "appareil", "ajouter", "demo", "P1", "--structure", S01, "--identifiant=-G1", "--article", "volta:PS-24-5"]) == 0
    assert main([*db, "page", "ajouter", "demo", "P1", "31", "--structure", S01, "--type", "implantation"]) == 0
    assert main([*db, "implantation", "objet", "demo", "P1", "31", "armoire", "0", "0", "--article", "acme:CF-600x800"]) == 0
    assert main([*db, "implantation", "placer", "demo", "P1", "31", "--x", "200", "--y", "600", "--", "-G1"]) == 0
    capsys.readouterr()
    assert main([*db, "implantation", "thermique", "demo", "P1"]) == 0
    sortie = capsys.readouterr().out
    assert "point chaud : =A1+S01-G1, 20,8 W/dm²" in sortie
    assert "moitié haute 0 W, moitié basse 10,4 W" in sortie
