"""Implantation, lot B2 (grille d'écarts 16, première moitié des lignes B) : zones verrouillées où le placement est refusé
(E-16-016, E-16-072), dimensions saisies à la pose d'un article qui n'en a pas (E-16-121), légende d'armoire avec ses
numéros de position, sa légende de fenêtre et son rapport (E-16-027, E-16-028, E-16-029, E-16-132) ; noyau, rendu,
rapports, API, annulation, ligne de commande, macros et instantanés, SQLite et PostgreSQL."""

from __future__ import annotations

import pytest

from tableau.db.depot import ErreurDepot
from tableau.db.depot_implantation import (
    ajouter_objet,
    article_de,
    controler_implantation,
    controler_page_implantation,
    deplacer,
    lignes_legende,
    lire_page,
    numeros_legende,
    placer_appareil,
    positions_legende,
    regler_legende,
    regler_zone,
    tourner,
)
from tableau.db.depot_schemas import calculer_schema
from tableau.schemas.rendu import rendre_page

from .test_implantation import S01, _principale, _scene


@pytest.fixture
def scene(session):
    return _scene(session)


def _regle(page, regle):
    return sorted(c.message for c in controler_page_implantation(page) if c.regle == regle)


# --- zones verrouillées (E-16-016, E-16-072) ------------------------------------------------------------------------


def test_zone_verrouillee_refuse_la_pose(scene, session):
    page, rail = scene["page"], scene["rail"]
    z = ajouter_objet(session, page, "zone_interdite", 200, 80, largeur=60, hauteur=80)
    assert z.proprietes == {}
    # Portée perçage (défaut) : le placement passe.
    (k1,) = placer_appareil(session, page, scene["k1"], 210, 100)
    deplacer(session, k1, 400, 300)
    regler_zone(session, z, "placement")
    assert z.proprietes == {"portee": "placement"}
    with pytest.raises(ErreurDepot, match=r"-K1 : placement refusé dans la zone verrouillée Z1"):
        deplacer(session, k1, 210, 100)
    assert (k1.x, k1.y) == (400, 300)  # rien n'a bougé
    with pytest.raises(ErreurDepot, match=r"-F1 : placement refusé dans la zone verrouillée Z1"):
        placer_appareil(session, page, scene["f1"], 205, 90)
    # Sur le rail, la pose après le dernier tombe dans la zone : refusée aussi.
    placer_appareil(session, page, scene["g1"], 20, 0, rail=rail)  # 20 → 60
    with pytest.raises(ErreurDepot, match="zone verrouillée Z1"):
        placer_appareil(session, page, scene["f1"], 190, 0, rail=rail)
    # Tout près, sans l'entamer : admis.
    (f1,) = placer_appareil(session, page, scene["f1"], 182.5, 0, rail=rail)
    assert f1.x == 182.5
    with pytest.raises(ErreurDepot, match="zone verrouillée"):
        tourner(session, f1, 90)  # tourné, il entamerait la zone (85 mm de large, centré sur sa position le long du rail)
    assert _regle(page, "implantation.zone_verrouillee") == []
    # Ce qui y entre autrement (zone élargie, rail déplacé) est signalé par le contrôle.
    z.x, z.largeur = 150, 110
    session.flush()
    assert _regle(page, "implantation.zone_verrouillee") == ["-F1 dans la zone verrouillée Z1 (placement interdit)"]
    regler_zone(session, z, "tout")
    assert z.proprietes == {"portee": "tout"}
    regler_zone(session, z, "")
    assert z.proprietes == {} and _regle(page, "implantation.zone_verrouillee") == []
    with pytest.raises(ErreurDepot, match="portée de zone « partout » inconnue"):
        regler_zone(session, z, "partout")
    with pytest.raises(ErreurDepot, match="R1 n'est pas une zone interdite"):
        regler_zone(session, rail, "placement")


def test_zone_verrouillee_et_usinages_rendu_navigateur(scene, session):
    from tableau.db.depot_usinage import pour_page

    page = scene["page"]
    z = ajouter_objet(session, page, "zone_interdite", 300, 300, largeur=50, hauteur=50)
    regler_zone(session, z, "placement")
    _usinages, zones = pour_page(session, page)
    assert not [x for x in zones if x.source == "Z1"]  # une zone de placement ne vise pas les usinages
    regler_zone(session, z, "tout")
    assert [x.source for x in pour_page(session, page)[1] if x.source == "Z1"] == ["Z1"]
    svg = rendre_page(page, calculer_schema(session, page.projet))
    assert 'data-portee="tout"' in svg and 'class="zone-verrouillee"' in svg
    assert next(o for o in lire_page(session, page)["objets"] if o["designation"] == "Z1")["portee"] == "tout"


# --- dimensions saisies à la pose (E-16-121) -------------------------------------------------------------------------


def test_dimensions_saisies_a_la_pose(scene, session):
    page, x2 = scene["page"], scene["x2"]  # fiche M12 : article sans dimensions
    assert article_de(_principale(x2)).dimensions in (None, {})
    with pytest.raises(ErreurDepot, match="n'a pas de dimensions"):
        placer_appareil(session, page, x2, 300, 300)
    assert any(c.regle == "implantation.sans_dimensions" for c in controler_implantation(session, page.projet))
    (q,) = placer_appareil(session, page, x2, 300, 300, rotation=90, largeur="20", hauteur=30)
    assert (q.largeur, q.hauteur, q.rotation) == (30, 20, 90)  # saisies avant rotation
    tourner(session, q, 180)
    assert (q.largeur, q.hauteur) == (20, 30)
    tourner(session, q, 270)
    assert (q.largeur, q.hauteur) == (30, 20)
    constats = controler_implantation(session, page.projet)
    assert not [c for c in constats if c.regle in ("implantation.sans_dimensions", "implantation.dimensions")
                or (c.regle == "implantation.non_place" and c.objet == x2.repere)]
    # Un article qui a ses dimensions ne les saisit pas ; une saisie incomplète ou nulle est refusée.
    with pytest.raises(ErreurDepot, match="a ses dimensions"):
        placer_appareil(session, page, scene["k1"], 100, 300, largeur=10, hauteur=10)
    with pytest.raises(ErreurDepot, match="deux nombres positifs"):
        placer_appareil(session, page, scene["f1"], 100, 300, largeur=10)
    with pytest.raises(ErreurDepot, match="deux nombres positifs"):
        placer_appareil(session, page, scene["f1"], 100, 300, largeur=0, hauteur=10)


# --- légende d'armoire (E-16-027, E-16-028, E-16-029, E-16-132) -------------------------------------------------------


def _avec_appareils(scene, session):
    page, rail = scene["page"], scene["rail"]
    placer_appareil(session, page, scene["g1"], rail=rail)
    placer_appareil(session, page, scene["k1"], rail=rail)
    placer_appareil(session, page, scene["f1"], 300, 400)
    return page


def test_numeros_de_position_et_legende_de_fenetre(scene, session):
    page, plaque = _avec_appareils(scene, session), scene["plaque"]
    assert numeros_legende(page) == {}
    svg = rendre_page(page, calculer_schema(session, page.projet))
    assert 'class="legende-armoire"' not in svg and "data-position" not in svg
    regler_legende(session, plaque, "fenetre")
    # De haut en bas, puis de gauche à droite : -G1 et -K1 sur le rail (même axe), -F1 plus bas.
    assert [(n, q.fonction.repere) for n, q in positions_legende(plaque)] == [
        (1, "=A1+S01-G1"), (2, "=A1+S01-K1"), (3, "=A1+S01-F1")]
    svg = rendre_page(page, calculer_schema(session, page.projet))
    assert svg.count('class="legende-armoire"') == 1 and 'data-lignes="3"' in svg
    assert 'data-position="1"' in svg and ">Légende P1<" in svg and ">volta:RL-24-1W<" not in svg
    assert ">RL-24-1W<" in svg  # la référence de l'article
    # Le numéro remplace le repère sur la page.
    assert ">-K1<" not in svg.split('class="legende-armoire"')[0]
    # Légende de page : les numéros, pas de légende dessinée.
    regler_legende(session, plaque, "page")
    svg = rendre_page(page, calculer_schema(session, page.projet))
    assert 'class="legende-armoire"' not in svg and 'data-position="3"' in svg
    # Position de la légende de fenêtre, et retour aux repères.
    regler_legende(session, plaque, "fenetre", x="620", y=0)
    assert plaque.proprietes == {"legende": "fenetre", "legende_x": 620, "legende_y": 0}
    assert 'x="620"' in rendre_page(page, calculer_schema(session, page.projet))
    regler_legende(session, plaque, "", x="", y=None)
    assert plaque.proprietes == {}
    with pytest.raises(ErreurDepot, match="se règle sur une plaque de montage ou une porte"):
        regler_legende(session, scene["rail"], "fenetre")
    with pytest.raises(ErreurDepot, match="mode de légende « partout » inconnu"):
        regler_legende(session, plaque, "partout")
    with pytest.raises(ErreurDepot, match="un nombre"):
        regler_legende(session, plaque, x="loin")
    nav = next(o for o in lire_page(session, page)["objets"] if o["designation"] == "P1")
    assert nav["legende"] is None


def test_legende_dans_la_langue_du_projet(scene, session):
    page, plaque = _avec_appareils(scene, session), scene["plaque"]
    regler_legende(session, plaque, "fenetre")
    page.projet.langue = "de"
    session.flush()
    svg = rendre_page(page, calculer_schema(session, page.projet))
    assert ">Legende P1<" in svg and ">BMK<" in svg


def test_rapport_legende_d_armoire(scene, session):
    from tableau.exports.contexte import contexte_schema

    page, plaque = _avec_appareils(scene, session), scene["plaque"]
    assert lignes_legende(session, page.projet, {}, "fr", "fr") == []
    regler_legende(session, plaque, "page")
    lignes = contexte_schema(session, page.projet)["legende"]
    assert [(x["position"], x["repere_place"], x["plaque"], x["mode"]) for x in lignes] == [
        (1, "-G1", "P1", "page"), (2, "-K1", "P1", "page"), (3, "-F1", "P1", "page")]
    assert lignes[1]["reference"] == "RL-24-1W" and lignes[1]["rail"] == "R1" and lignes[0]["titre"] == "=A1+S01 P1"


def test_rapport_du_profil_de_demo(scene, session):
    import html

    from tableau.db.depot_rapports import ajouter_rapport, generer

    page, plaque = _avec_appareils(scene, session), scene["plaque"]
    regler_legende(session, plaque, "fenetre")
    p = page.projet
    pages = generer(session, ajouter_rapport(session, p, "legende-armoire", "730", structure="=A1&RAP"))
    svg = html.unescape(rendre_page(pages[0], calculer_schema(session, p)))
    assert "Légende d'armoire" in svg and "=A1+S01 P1" in svg and "RL-24-1W" in svg and ">-K1<" in svg and ">R1<" in svg


def test_macro_xml_et_instantane(scene, session):
    from tableau.db.depot_macros import _objet_implantation
    from tableau.db.instantane import _profondeurs_chemin

    page, plaque = _avec_appareils(scene, session), scene["plaque"]
    z = ajouter_objet(session, page, "zone_interdite", 400, 500, largeur=50, hauteur=50)
    regler_zone(session, z, "placement")
    regler_legende(session, plaque, "fenetre", x=600)
    assert _objet_implantation(z, 0, 0).portee == "placement"
    assert _objet_implantation(plaque, 0, 0).legende == "fenetre"
    assert _profondeurs_chemin(z) == "/portee=placement"
    assert _profondeurs_chemin(plaque) == "/legende=fenetre,600.0"


# --- API, annulation, ligne de commande -------------------------------------------------------------------------------


def test_api_et_annulation(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session

    with ouvrir_session(fabrique, "test") as s:
        sc = _scene(s)
        s.commit()
        projet, page, x2, k1, plaque = (str(sc[k].id) for k in ("projet", "page", "x2", "k1", "plaque"))
    c = TestClient(creer_app(url_base, acteur="DR", ecriture=True))
    c.headers.update({"X-Tableau-Annulable": "1"})
    r = c.post(f"/pages/{page}/objets_implantation", json={"type": "zone_interdite", "x": 200, "y": 300, "largeur": 100,
                                                            "hauteur": 100, "portee": "placement"})
    assert r.status_code == 200
    zone = r.json()["id"]
    r = c.post(f"/pages/{page}/implantation", json={"appareil": k1, "x": 210, "y": 310})
    assert r.status_code == 422 and "zone verrouillée" in r.text
    assert c.patch(f"/objets_implantation/{zone}", json={"portee": "percage"}).status_code == 200
    assert c.post(f"/pages/{page}/implantation", json={"appareil": k1, "x": 210, "y": 310}).status_code == 200
    # Dimensions saisies.
    r = c.post(f"/pages/{page}/implantation", json={"appareil": x2, "x": 400, "y": 400, "largeur": 22, "hauteur": 35})
    assert r.status_code == 200
    # Légende d'armoire : réglée, annulée, rétablie.
    assert c.patch(f"/objets_implantation/{plaque}", json={"legende": "fenetre", "legende_x": 650}).status_code == 200

    def p1():
        return next(o for o in c.get(f"/pages/{page}/implantation").json()["objets"] if o["designation"] == "P1")

    assert (p1()["legende"], p1()["legende_x"]) == ("fenetre", 650)
    assert 'class="legende-armoire"' in c.get(f"/pages/{page}.svg").text
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    assert p1()["legende"] is None
    assert c.post(f"/projets/{projet}/retablir").status_code == 200
    assert p1()["legende"] == "fenetre"
    assert c.patch(f"/objets_implantation/{plaque}", json={"legende": "partout"}).status_code == 422
    assert c.patch(f"/objets_implantation/{zone}", json={"legende": "page"}).status_code == 422
    assert TestClient(creer_app(url_base)).patch(f"/objets_implantation/{plaque}", json={"legende": ""}).status_code == 403


def test_cli(tmp_path, capsys):
    from tableau.cli import main

    from .conftest import PROFIL_DEMO

    db = ["--db", f"sqlite:///{tmp_path / 'cli.db'}", "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    assert main([*db, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    for ident, art in (("-F1", "volta:MCB-C10-1P"), ("-X2", "acme:CON-M12-4M")):
        assert main([*db, "appareil", "ajouter", "demo", "P1", "--structure", S01, f"--identifiant={ident}", "--article", art]) == 0
    assert main([*db, "page", "ajouter", "demo", "P1", "31", "--structure", S01, "--type", "implantation"]) == 0
    assert main([*db, "implantation", "objet", "demo", "P1", "31", "plaque", "0", "0", "--largeur", "500", "--hauteur", "600"]) == 0
    assert main([*db, "implantation", "objet", "demo", "P1", "31", "zone_interdite", "100", "100", "--largeur", "50",
                 "--hauteur", "50", "--portee", "placement"]) == 0
    capsys.readouterr()
    assert main([*db, "implantation", "zone", "demo", "P1", "31", "Z1"]) == 0
    assert capsys.readouterr().out.strip() == "zone interdite Z1 : 50 × 50 mm, interdit : placement"
    assert main([*db, "implantation", "placer", "demo", "P1", "31", "--x", "110", "--y", "110", "--", "-F1"]) == 1
    assert "zone verrouillée Z1" in capsys.readouterr().err
    assert main([*db, "implantation", "zone", "demo", "P1", "31", "Z1", "--portee", "tout"]) == 0
    assert main([*db, "implantation", "placer", "demo", "P1", "31", "--x", "300", "--y", "100", "--", "-F1"]) == 0
    assert main([*db, "implantation", "placer", "demo", "P1", "31", "--x", "300", "--y", "300", "--largeur", "20",
                 "--hauteur", "30", "--", "-X2"]) == 0
    capsys.readouterr()
    assert main([*db, "implantation", "legende", "demo", "P1", "31", "P1", "--mode", "fenetre"]) == 0
    sortie = capsys.readouterr().out
    assert "légende d'armoire de P1 : légende de fenêtre" in sortie
    assert "  1 : =A1+S01-F1 (volta:MCB-C10-1P)" in sortie and "  2 : =A1+S01-X2 (acme:CON-M12-4M)" in sortie
    assert main([*db, "implantation", "legende", "demo", "P1", "31", "Z1", "--mode", "page"]) == 1


# --- cotation automatique des rails (E-16-133) ------------------------------------------------------------------------


def test_cotes_chainees_des_rails(scene, session):
    from tableau.db.depot_implantation import regler_page
    from tableau.schemas.rendu import suites_rail

    page, rail = scene["page"], scene["rail"]
    placer_appareil(session, page, scene["g1"], rail=rail)  # 20 → 60
    placer_appareil(session, page, scene["k1"], rail=rail)  # 60 → 66,2
    placer_appareil(session, page, scene["f1"], 150, 0, rail=rail)  # 150 → 167,5, après un vide
    assert suites_rail(rail) == [[(20, 60), (60, 66.2)], [(150, 167.5)]]
    assert 'class="cotes-rail"' not in rendre_page(page, calculer_schema(session, page.projet))
    regler_page(session, page, cotes=True)
    svg = rendre_page(page, calculer_schema(session, page.projet))
    bloc = svg.split('class="cotes-rail" data-rail="R1">')[1].split("</g>")[0]
    assert bloc.count('class="cote"') == 2  # deux chaînes : le vide en coupe une nouvelle
    assert bloc.count('class="cote-txt"') == 3  # une cote par appareil
    for valeur in (">40<", ">6.2<", ">17.5<"):
        assert valeur in bloc
