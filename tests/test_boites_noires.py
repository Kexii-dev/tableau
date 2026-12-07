"""Boîtes noires et points de connexion d'appareil (Black Box et Geräteanschlusspunkte d'EPLAN)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from tableau.db.base import ouvrir_session
from tableau.db.depot import ErreurDepot
from tableau.db.depot_boites_noires import (
    ajouter_point_appareil,
    deplacer_point_appareil,
    fonction_de,
    poser_boite_noire,
    redimensionner,
    renommer_point_appareil,
    supprimer_point_appareil,
)
from tableau.db.depot_liaisons import numeroter_liaisons
from tableau.db.depot_projets import ajouter_appareil, supprimer_appareil
from tableau.db.depot_schemas import (
    ajouter_liaison,
    calculer_schema,
    controler_schema,
    creer_page,
    deplacer,
    placer,
    points_graphiques,
    supprimer,
)
from tableau.db.instantane import instantane
from tableau.db.projets import PointConnexion
from tableau.schemas.rendu import rendre_page

from .test_schemas import DOC, S01, _fonction, projet_demo

L_PLUS, M, G1P, G1M = (f"=A1+S01-{x}" for x in ("A1:L+", "A1:M", "G1:+", "G1:-"))


@pytest.fixture
def projet(session):
    p = projet_demo(session)
    ajouter_appareil(session, p, identifiant="-A1", structure=S01, article="acme:REL-4E2S")
    return p


def _points(boite):
    return [(pa.designation, pa.cote, pa.position, pa.x, pa.y) for pa in boite.points]


def _schema(session, projet):
    """Page 21 : -G1 alimente la boîte noire de l'alimentation de -A1 (+ face à L+, - vers M par deux
    angles) ; page 22 : boîte noire des entrées et sorties de -A1."""
    p21 = creer_page(session, projet, "21", "Alimentation", DOC)
    p22 = creer_page(session, projet, "22", "Automate", DOC)
    placer(session, p21, _fonction(projet, "-G1", "sortie"), 30, 40)             # + (35, 55) bas, - (45, 55) bas
    alim = poser_boite_noire(session, p21, _fonction(projet, "-A1", "alimentation"), 30, 80)  # L+ (35, 80), M (40, 80)
    ajouter_liaison(session, p21, "angle", 45, 70, rotation=180)                 # gauche, haut
    ajouter_liaison(session, p21, "angle", 40, 70)                               # droite, bas
    es = poser_boite_noire(session, p22, _fonction(projet, "-A1", "es"), 100, 40, cote="bas")
    return dict(p21=p21, p22=p22, alim=alim, es=es)


def test_generation_des_points(session, projet):
    page = creer_page(session, projet, "21", "Automate", DOC)
    alim = poser_boite_noire(session, page, fonction_de(next(a for a in projet.appareils if a.identifiant == "-A1")), 31, 79)
    # Fonction principale, coin aligné sur la grille, un point par point de connexion, au pas de 5 mm.
    assert alim.fonction.nom == "alimentation" and (alim.x, alim.y, alim.largeur, alim.hauteur, alim.principal) == (30, 80, 20, 20, True)
    assert _points(alim) == [("L+", "haut", 5, 35, 80), ("M", "haut", 10, 40, 80)]
    es = _fonction(projet, "-A1", "es")
    gauche = poser_boite_noire(session, page, es, 100, 40, cote="gauche", pas=7.5)
    assert (gauche.largeur, gauche.hauteur) == (20, 52.5)
    assert [(d, c, x, y) for d, c, _, x, y in _points(gauche)] == [
        ("I0", "gauche", 100, 47.5), ("I1", "gauche", 100, 55), ("I2", "gauche", 100, 62.5), ("I3", "gauche", 100, 70),
        ("Q0", "gauche", 100, 77.5), ("Q1", "gauche", 100, 85)]
    # Une deuxième représentation de la fonction n'est pas la principale.
    assert not poser_boite_noire(session, page, es, 200, 40, largeur=40, hauteur=30).principal
    with pytest.raises(ErreurDepot, match="pas"):
        poser_boite_noire(session, page, es, 200, 40, pas=3)
    with pytest.raises(ErreurDepot, match="côté"):
        poser_boite_noire(session, page, es, 200, 40, cote="dessus")
    with pytest.raises(ErreurDepot, match="hors du bord"):
        poser_boite_noire(session, page, es, 200, 40, largeur=20)
    vide = poser_boite_noire(session, page, es, 300, 40, points=False)
    assert vide.points == [] and vide.largeur == 20


def test_autoconnecting_potentiels_et_connexions(session, projet):
    s = _schema(session, projet)
    ids = {pg.id for pg in points_graphiques(s["p21"])}
    assert {("appareil", pa.id) for pa in s["alim"].points} <= ids
    sc = calculer_schema(session, projet)
    l_plus = next(pa.point for pa in s["alim"].points if pa.designation == "L+")
    assert sc.potentiel_point(l_plus.id).designations == [G1P, L_PLUS]
    cles = {c.cle for c in sc.resultat.connexions}
    assert {(G1P, L_PLUS), (G1M, M)} <= cles
    # Chemin de la connexion du moins : trois segments, par les deux angles ; il ne traverse pas la boîte.
    moins = next(c for c in sc.resultat.connexions if c.cle == (G1M, M))
    assert [(sg.x1, sg.y1, sg.x2, sg.y2) for sg in sc.segments_connexion(moins)[s["p21"].id]] == [
        (45, 55, 45, 70), (40, 70, 45, 70), (40, 70, 40, 80)]
    # Les points libres des entrées et sorties sont signalés non raccordés ; l'appareil est représenté.
    regles = [(c.regle, c.message) for c in controler_schema(session, projet)]
    assert ("schema.non_raccorde", "=A1+S01-A1:I0 non raccordé") in regles
    assert not any(r == "schema.non_represente" and "A1" in m for r, m in regles)


def test_un_point_d_appareil_n_est_pas_un_conducteur(session, projet):
    """Deux points d'une même boîte, chacun face à un autre point : deux liaisons distinctes."""
    page = creer_page(session, projet, "21", "x", DOC)
    a9 = ajouter_appareil(session, projet, identifiant="-A9", structure=S01, lettre="A")
    b = poser_boite_noire(session, page, a9.fonctions[0], 30, 80, designations=["1", "2"])  # 1 (35, 80), 2 (40, 80)
    placer(session, page, _fonction(projet, "-G1", "sortie"), 30, 40)                    # + (35, 55), - (45, 55)
    ajouter_liaison(session, page, "angle", 45, 70, rotation=180)
    ajouter_liaison(session, page, "angle", 40, 70)
    sc = calculer_schema(session, projet)
    p1, p2 = (pa.point.id for pa in b.points)
    assert sc.potentiel_point(p1) is not sc.potentiel_point(p2)


def test_renvois_et_image_des_contacts(session, projet):
    s = _schema(session, projet)
    sc = calculer_schema(session, projet)
    # La boîte des entrées et sorties renvoie à la fonction principale ; l'image des contacts est sous l'alimentation.
    assert [r.texte for r in sc.renvois_placement[s["es"].id]] == ["/21.1"]
    assert [(e.fonction, e.definition, e.marquages, e.renvoi.texte) for e in sc.miroirs[s["alim"].id]] == [
        ("es", "boite_noire", ["I0", "I1", "I2", "I3", "Q0", "Q1"], "/22.2")]
    svg = rendre_page(s["p21"], sc)
    assert "I0-I1-I2-I3-Q0-Q1 /22.2" in svg and ">REL-4E2S<" in svg
    assert ">/21.1<" in rendre_page(s["p22"], sc)


def test_numerotation_des_liaisons(session, projet):
    _schema(session, projet)
    poses = numeroter_liaisons(session, projet)
    assert [d.numero for d in poses] == ["1", "2"]
    sc = calculer_schema(session, projet)
    assert {c.cle: c.numero for c in sc.resultat.connexions} == {(G1P, L_PLUS): "1", (G1M, M): "2"}


def test_points_libres(session, projet):
    """Appareil sans modèle de fonctions : les points saisis créent les points de connexion de la fonction."""
    page = creer_page(session, projet, "21", "x", DOC)
    a9 = ajouter_appareil(session, projet, identifiant="-A9", structure=S01, lettre="A")
    f = a9.fonctions[0]
    assert f.points == []
    b = poser_boite_noire(session, page, f, 30, 80, cote="gauche", designations=["24V", "0V"])
    assert [pt.marquage for pt in f.points] == ["24V", "0V"] and all(pt.point_logique is None for pt in f.points)
    assert _points(b) == [("24V", "gauche", 5, 30, 85), ("0V", "gauche", 10, 30, 90)]
    # Ajout à la suite sur le bord ; la boîte s'allonge au besoin.
    for d in ("E1", "E2", "E3"):
        ajouter_point_appareil(session, b, d)
    assert [pa.position for pa in b.points] == [5, 10, 15, 20, 25] and b.hauteur == 30
    eth = ajouter_point_appareil(session, b, "ETH", cote="droite", position=10)
    assert (eth.x, eth.y) == (50, 90)
    # Désignation déjà posée : un second point de même désignation, comme EPLAN (signalé, pas refusé).
    eth2 = ajouter_point_appareil(session, b, "ETH", cote="droite", position=15)
    assert eth2.point is not eth.point and [pt.marquage for pt in f.points].count("ETH") == 2
    supprimer(session, eth2)
    with pytest.raises(ErreurDepot, match="même endroit"):
        ajouter_point_appareil(session, b, "X", cote="droite", position=10)
    with pytest.raises(ErreurDepot, match="vide"):
        ajouter_point_appareil(session, b, " ")
    renommer_point_appareil(session, eth, "LAN")
    assert "LAN" in [pt.marquage for pt in f.points]
    renommer_point_appareil(session, eth, "24V")  # admis : deux « 24V »
    assert [pt.marquage for pt in f.points].count("24V") == 2
    renommer_point_appareil(session, eth, "LAN")
    sc = calculer_schema(session, projet)
    assert sc.bornes[eth.point.id].designation == "=A1+S01-A9:LAN"
    # Supprimer un point libre le retire aussi de la fonction.
    supprimer(session, eth)
    assert "LAN" not in [pt.marquage for pt in f.points] and len(b.points) == 5
    # Le point d'un modèle de fonctions reste sur la fonction.
    alim = poser_boite_noire(session, page, _fonction(projet, "-A1", "alimentation"), 200, 80)
    supprimer_point_appareil(session, alim.points[0])
    assert [pt.marquage for pt in alim.fonction.points] == ["L+", "M"] and [pa.designation for pa in alim.points] == ["M"]
    # Un point du modèle déjà présent est réutilisé (pas de doublon sur la fonction).
    ajouter_point_appareil(session, alim, "L+", cote="bas", position=5)
    assert [pt.marquage for pt in alim.fonction.points] == ["L+", "M"]


def test_redimensionner_et_deplacer(session, projet):
    page = creer_page(session, projet, "21", "x", DOC)
    a9 = ajouter_appareil(session, projet, identifiant="-A9", structure=S01, lettre="A")
    b = poser_boite_noire(session, page, a9.fonctions[0], 30, 80, designations=["1"])
    bas = ajouter_point_appareil(session, b, "2", cote="bas", position=10)
    droite = ajouter_point_appareil(session, b, "3", cote="droite", position=5)
    assert ((bas.x, bas.y), (droite.x, droite.y)) == ((40, 100), (50, 85))
    # Les points suivent leur bord.
    redimensionner(session, b, largeur=40, hauteur=30)
    assert ((bas.x, bas.y), (droite.x, droite.y)) == ((40, 110), (70, 85))
    with pytest.raises(ErreurDepot, match="hors du bord"):
        redimensionner(session, b, largeur=10)
    with pytest.raises(ErreurDepot, match="largeur"):
        redimensionner(session, b, largeur=0)
    assert (b.largeur, b.hauteur) == (40, 30)  # un refus ne change rien
    # Déplacer la boîte déplace ses points.
    deplacer(session, b, 60, 80)
    assert (bas.x, bas.y) == (70, 110)
    # Déplacer un point : par bord et position, ou au plus près d'un point de la page.
    deplacer_point_appareil(session, bas, "gauche", 15)
    assert (bas.cote, bas.x, bas.y) == ("gauche", 60, 95)
    deplacer(session, bas, 81, 79)  # près du bord haut
    assert (bas.cote, bas.position, bas.x, bas.y) == ("haut", 20, 80, 80)
    deplacer(session, bas, 200, 79)  # au-delà du coin : ramené sur le bord
    assert (bas.cote, bas.position) == ("haut", 37.5)
    with pytest.raises(ErreurDepot, match="hors du bord"):
        deplacer_point_appareil(session, bas, "haut", 40)
    assert (bas.cote, bas.position) == ("haut", 37.5)


def test_supprimer(session, projet):
    s = _schema(session, projet)
    alim, es = s["alim"], s["es"]
    supprimer(session, alim)
    assert es.principal
    ap = next(a for a in projet.appareils if a.identifiant == "-A1")
    supprimer_appareil(session, ap)
    assert s["p22"].boites_noires == [] and session.query(PointConnexion).filter_by(marquage="L+").count() == 0


def test_rendu(session, projet):
    s = _schema(session, projet)
    sc = calculer_schema(session, projet)
    svg = rendre_page(s["p21"], sc, editeur=True)
    b = s["alim"]
    assert (f'data-type="boite_noire" data-id="{b.id}" data-x="30" data-y="80" data-largeur="20" data-hauteur="20"') in svg
    assert 'class="boite-noire"' in svg and ".boite-noire{fill:none;stroke:#000;stroke-width:.35;stroke-dasharray:6 1.5 1 1.5}" in svg
    pa = b.points[0]
    assert f'data-type="point_appareil" data-id="{pa.id}" data-x="35" data-y="80" data-cote="haut" data-designation="L+"' in svg
    assert ">L+</text>" in svg and 'rotate(-90' in svg and ">-A1</text>" in svg and 'data-poignee="taille"' in svg
    assert "data-poignee" not in rendre_page(s["p21"], sc)


def test_instantane(session, projet):
    s = _schema(session, projet)
    pages = instantane(session, projet)["pages"]
    assert pages["=A1+S01&EFS/21"]["boites_noires"] == ["=A1+S01-A1/alimentation@30,80/20x20[L+:haut5 M:haut10]"]
    redimensionner(session, s["alim"], hauteur=25)
    assert instantane(session, projet)["pages"]["=A1+S01&EFS/21"]["boites_noires"][0].endswith("/20x25[L+:haut5 M:haut10]")


# --- API et ligne de commande ------------------------------------------------------------------


@pytest.fixture
def base(fabrique, url_base):
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        p = projet_demo(s)
        ajouter_appareil(s, p, identifiant="-A1", structure=S01, article="acme:REL-4E2S")
        ajouter_appareil(s, p, identifiant="-A9", structure=S01, lettre="A")
        creer_page(s, p, "21", "Automate", DOC)
        s.commit()
        return url, str(p.id)


def test_api(base):
    url, projet = base
    c = TestClient(creer_app_ecriture(url))
    schema = c.get(f"/projets/{projet}/schema").json()
    page = schema["pages"][0]["id"]
    ap = {a["repere"]: a for a in schema["appareils"]}
    es = next(f for f in ap["=A1+S01-A1"]["fonctions"] if f["nom"] == "es")
    assert es["symboles"] == [] and es["points"] == ["I0", "I1", "I2", "I3", "Q0", "Q1"]
    # Pose par l'appareil (fonction principale) et par la fonction.
    alim = c.post(f"/pages/{page}/boites_noires", json={"appareil": ap["=A1+S01-A1"]["id"], "x": 30, "y": 80}).json()["id"]
    b = c.post(f"/pages/{page}/boites_noires", json={"fonction": es["id"], "x": 100, "y": 40, "cote": "gauche"}).json()["id"]
    libre = c.post(f"/pages/{page}/boites_noires", json={"fonction": ap["=A1+S01-A9"]["fonctions"][0]["id"], "x": 200, "y": 40,
                                                       "designations": "24V, 0V"}).json()["id"]
    assert c.post(f"/pages/{page}/boites_noires", json={"x": 0, "y": 0}).status_code == 422
    r = c.post(f"/pages/{page}/boites_noires", json={"fonction": es["id"], "x": 0, "y": 0, "pas": 1})
    assert r.status_code == 422 and "pas" in r.json()["detail"]
    schema = c.get(f"/projets/{projet}/schema").json()
    fn = {(a["repere"], f["nom"]): f for a in schema["appareils"] for f in a["fonctions"]}
    assert fn[("=A1+S01-A1", "alimentation")]["placements"] == [{"id": alim, "page": page, "type": "boite_noire"}]
    assert fn[("=A1+S01-A9", "appareil")]["points"] == ["24V", "0V"]
    # Position et taille.
    assert c.patch(f"/boites_noires/{b}", json={"x": 120, "largeur": 30, "hauteur": 40}).status_code == 200
    r = c.patch(f"/boites_noires/{b}", json={"hauteur": 10})
    assert r.status_code == 422 and "hors du bord" in r.json()["detail"]
    svg = c.get(f"/pages/{page}.svg", params={"editeur": True}).text
    assert f'data-id="{b}" data-x="120" data-y="40" data-largeur="30" data-hauteur="40"' in svg
    # Points : ajout, déplacement, désignation, suppression.
    pt = c.post(f"/boites_noires/{libre}/points", json={"designation": "ETH", "cote": "bas", "position": 10}).json()["id"]
    assert 'data-designation="ETH"' in c.get(f"/pages/{page}.svg").text
    assert c.patch(f"/points_appareil/{pt}", json={"cote": "droite", "position": 5}).status_code == 200
    assert f'data-id="{pt}" data-x="220" data-y="45" data-cote="droite"' in c.get(f"/pages/{page}.svg").text
    assert c.patch(f"/points_appareil/{pt}", json={"x": 215, "y": 39}).status_code == 200  # au plus près : bord haut
    assert f'data-id="{pt}" data-x="215" data-y="40" data-cote="haut"' in c.get(f"/pages/{page}.svg").text
    assert c.patch(f"/points_appareil/{pt}", json={"designation": "LAN"}).status_code == 200
    assert c.patch(f"/points_appareil/{pt}", json={"cote": "nulle"}).status_code == 422
    assert c.delete(f"/points_appareil/{pt}").status_code == 200
    a9 = next(a for a in c.get(f"/projets/{projet}/schema").json()["appareils"] if a["repere"] == "=A1+S01-A9")
    assert a9["fonctions"][0]["points"] == ["24V", "0V"]
    # Page non vide, puis suppression des boîtes.
    assert c.delete(f"/pages/{page}").status_code == 422
    for x in (alim, b, libre):
        assert c.delete(f"/boites_noires/{x}").status_code == 200
    assert c.delete(f"/pages/{page}").status_code == 200


def creer_app_ecriture(url):
    from tableau.api import creer_app

    return creer_app(url, acteur="DR", ecriture=True)


def test_cli(base, capsys):
    from tableau.cli import main

    url, _ = base
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "boite-noire", "poser", "demo", "P1", "21", "30", "80", "--", "-A1"]) == 0
    assert "boîte noire =A1+S01-A1 (alimentation) sur =A1+S01&EFS/21 en 30, 80, 20 × 20 mm : L+ M" in capsys.readouterr().out
    assert main([*db, "boite-noire", "poser", "demo", "P1", "21", "100", "40", "--fonction", "es", "--cote", "gauche", "--", "-A1"]) == 0
    assert "en 100, 40, 20 × 35 mm : I0 I1 I2 I3 Q0 Q1" in capsys.readouterr().out
    assert main([*db, "boite-noire", "poser", "demo", "P1", "21", "200", "40", "--point", "24V", "--point", "0V", "--", "-A9"]) == 0
    assert capsys.readouterr().out.endswith(": 24V 0V\n")
    assert main([*db, "boite-noire", "point", "demo", "P1", "21", "ETH", "--cote", "bas", "--", "-A9"]) == 0
    assert "point =A1+S01-A9:ETH ajouté (bas, 5 mm)" in capsys.readouterr().out
    assert main([*db, "boite-noire", "poser", "demo", "P1", "21", "0", "0", "--fonction", "rien", "--", "-A1"]) == 1
    assert "fonction 'rien' absente" in capsys.readouterr().err
    assert main([*db, "page", "lister", "demo", "P1"]) == 0
    assert "3 boîte(s) noire(s)" in capsys.readouterr().out


def test_demo_editeur(tmp_path, capsys):
    """La base de démonstration pose les boîtes noires de l'automate, reliées par autoconnecting."""
    import importlib.util

    from .conftest import RACINE

    spec = importlib.util.spec_from_file_location("demo_editeur", RACINE / "exemples" / "demo_editeur.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.main(str(tmp_path / "demo.db"))
    assert "base de démonstration écrite" in capsys.readouterr().out
