"""Dégagements de montage en implantation (« Einbauabstände » d'EPLAN, écarts E-16-009 et E-16-109) : ceux de
l'article ou ceux du placement qui les remplacent, tournés avec l'appareil, appliqués à la pose sur un rail,
contrôlés (`implantation.degagement` : appareil, accessoire ou goulotte dans un dégagement ; deux dégagements peuvent
se recouvrir), dessinés en 2D (éditeur) et portés par la scène 3D ; API, annulation, ligne de commande, XML, macro et
aimant de l'éditeur (même calcul en JavaScript), SQLite et PostgreSQL."""

from __future__ import annotations

import json
import shutil
import subprocess

import pytest

from tableau.db.depot import ErreurDepot
from tableau.db.depot_implantation import (
    ajouter_accessoire,
    article_de,
    controler_page_implantation,
    degagements_effectifs,
    deplacer,
    empietement,
    lire_page,
    pages_implantation,
    placer_appareil,
    regler_degagements,
    tourner,
    tourner_degagements,
)
from tableau.db.depot_schemas import calculer_schema, creer_page

from .test_implantation import JS_AIMANT, S01, _principale, _scene


@pytest.fixture
def scene(session):
    """Scène de `test_implantation` (plaque P1, goulotte G1 de y 0 à 40, rail R1 d'axe y 117,5 depuis x 20) ; l'article
    du relais -K1 reçoit des dégagements à gauche (5) et à droite (10). -G1 : 25 en haut et en bas ; -F1 : 30."""
    sc = _scene(session)
    article_de(_principale(sc["k1"])).degagements = {"gauche": 5, "droite": 10}
    session.flush()
    return sc


def _degagement(page):
    return sorted(c.message for c in controler_page_implantation(page) if c.regle == "implantation.degagement")


def test_rotation_des_degagements():
    d = {"haut": 1, "bas": 2, "gauche": 3, "droite": 4}
    assert tourner_degagements(d, 0) == d
    # à 90°, le haut de l'article passe à droite (sens des aiguilles d'une montre, comme le rendu de la page)
    assert tourner_degagements(d, 90) == {"haut": 3, "droite": 1, "bas": 4, "gauche": 2}
    assert tourner_degagements(d, 180) == {"haut": 2, "droite": 3, "bas": 1, "gauche": 4}
    assert tourner_degagements(d, 270) == {"haut": 4, "droite": 2, "bas": 3, "gauche": 1}


def test_pose_sur_rail_et_controle(scene, session):
    page, rail = scene["page"], scene["rail"]
    (g1,) = placer_appareil(session, page, scene["g1"], rail=rail)
    (k1,) = placer_appareil(session, page, scene["k1"], rail=rail)
    (f1,) = placer_appareil(session, page, scene["f1"], rail=rail)
    # -G1 de 20 à 60 ; -K1 à 5 mm (son dégagement gauche) ; -F1 à 10 mm (le dégagement droit de -K1, le plus grand)
    assert (g1.x, k1.x, f1.x) == (20, 65, 81.2)
    b = ajouter_accessoire(session, rail, "butee")
    assert b.x == 98.7  # -F1 n'a pas de dégagement à droite
    assert degagements_effectifs(k1) == {"haut": 0, "bas": 0, "gauche": 5, "droite": 10}
    assert degagements_effectifs(b) == {"haut": 0, "bas": 0, "gauche": 0, "droite": 0}
    # -G1 sur le rail (haut en y 55) : 25 mm de dégagement, la goulotte s'arrête en y 40
    assert _degagement(page) == ["goulotte G1 dans le dégagement de montage de -G1 : 15 mm au-dessus, 25 mm requis"]
    # -K1 rapproché de -G1 : -G1 dans son dégagement gauche
    deplacer(session, k1, 62, 0)
    assert "-G1 dans le dégagement de montage de -K1 : 2 mm à gauche, 5 mm requis" in _degagement(page)
    assert empietement(k1, g1) == ("gauche", 2, 5) and empietement(g1, k1) is None
    deplacer(session, k1, 65, 0)
    # Deux dégagements qui se recouvrent : admis (l'espace libre se partage), seul le corps de l'autre compte.
    regler_degagements(session, f1, {"gauche": 10})
    assert f1.degagements == {"haut": 30, "bas": 30, "gauche": 10, "droite": 0}  # les autres côtés : ceux de l'article
    deplacer(session, f1, 81.2, 0)  # 10 mm après -K1 (71,2) : les deux dégagements de 10 mm se recouvrent
    assert len(_degagement(page)) == 1
    # Dégagement propre au placement plus grand : -K1 y entre.
    regler_degagements(session, f1, {"gauche": 20})
    assert "-K1 dans le dégagement de montage de -F1 : 10 mm à gauche, 20 mm requis" in _degagement(page)
    regler_degagements(session, f1, None)  # ceux de l'article de nouveau
    assert f1.degagements is None and degagements_effectifs(f1)["gauche"] == 0
    with pytest.raises(ErreurDepot, match="côtés haut, bas, gauche, droite seulement"):
        regler_degagements(session, f1, {"dessus": 3})
    with pytest.raises(ErreurDepot, match="dégagement gauche"):
        regler_degagements(session, f1, {"gauche": -1})
    # La règle se règle dans le catalogue des règles (sévérité, désactivation) et se vérifie en ligne.
    from tableau.regles import CATALOGUE, VERIFIABLES_EN_LIGNE

    assert "implantation.degagement" in VERIFIABLES_EN_LIGNE and CATALOGUE["implantation.degagement"].gravite == "avertissement"


def test_rotation_vue_de_cote_et_navigateur(scene, session):
    page, rail, p = scene["page"], scene["rail"], scene["projet"]
    (f1,) = placer_appareil(session, page, scene["f1"], rail=rail)
    assert degagements_effectifs(f1) == {"haut": 30, "bas": 30, "gauche": 0, "droite": 0}
    tourner(session, f1, 90)
    assert degagements_effectifs(f1) == {"haut": 0, "bas": 0, "gauche": 30, "droite": 30}
    regler_degagements(session, f1, {"droite": 4})  # vu de face avant rotation : il passe en bas
    assert degagements_effectifs(f1) == {"haut": 0, "bas": 4, "gauche": 30, "droite": 30}
    x = lire_page(session, page)
    fonction = next(f for a in x["appareils"] if a["repere"] == "=A1+S01-F1" for f in a["fonctions"])
    assert fonction["degagements"] == {"haut": 30, "bas": 30, "gauche": 0, "droite": 0}
    (q,) = fonction["placements"]
    assert q["degagements"] == {"haut": 30, "bas": 30, "gauche": 0, "droite": 4} and q["degagements_propres"]
    assert q["degagements_article"] == {"haut": 30, "bas": 30, "gauche": 0, "droite": 0}
    assert q["degagements_effectifs"] == {"haut": 0, "bas": 4, "gauche": 30, "droite": 30}
    # Vue de côté : sans dégagement (ils sont de face).
    cote = creer_page(session, p, "33", "Côté", S01, type_="implantation", vue="gauche")
    (q2,) = placer_appareil(session, cote, scene["g1"], 0, 0)
    assert degagements_effectifs(q2) == {"haut": 0, "bas": 0, "gauche": 0, "droite": 0}


def test_rendu_et_scene_3d(scene, session):
    from tableau.db.depot_3d import scene as scene_3d
    from tableau.schemas.rendu import rendre_page

    page, rail, p = scene["page"], scene["rail"], scene["projet"]
    placer_appareil(session, page, scene["g1"], rail=rail)
    placer_appareil(session, page, scene["k1"], rail=rail)
    sc = calculer_schema(session, p)
    svg = rendre_page(page, sc, editeur=True)
    assert '<g class="degagements">' in svg and 'id="hachure-degagement"' in svg
    assert svg.count('class="degagement"') == 2
    assert 'data-degagements="25 25 0 0"' in svg and 'data-degagements="0 0 5 10"' in svg
    assert 'data-degagements-source="0 0 5 10"' in svg and "data-degagements-propres" not in svg
    pdf = rendre_page(page, sc)  # PDF : affichage de l'éditeur seulement
    assert '<g class="degagements">' not in pdf and "data-degagements" not in pdf
    s3 = scene_3d(session, page)
    par_nom = {e["nom"]: e for e in s3["elements"]}
    assert par_nom["-G1"]["degagements"] == {"haut": 25, "bas": 25, "gauche": 0, "droite": 0}
    assert par_nom["-K1"]["degagements"] == {"haut": 0, "bas": 0, "gauche": 5, "droite": 10}
    assert par_nom["R1"]["degagements"] is None


def test_xml_instantane_et_macro(scene, session):
    from tableau.db.depot_xml import importer_xml
    from tableau.db.instantane import instantane
    from tableau.exports.xml_projet import exporter_xml

    page, rail, p = scene["page"], scene["rail"], scene["projet"]
    (f1,) = placer_appareil(session, page, scene["f1"], rail=rail)
    regler_degagements(session, f1, {"gauche": 12.5})
    session.flush()
    texte = exporter_xml(session, p).decode()
    assert '<degagements>{"bas":30.0,"droite":0.0,"gauche":12.5,"haut":30.0}</degagements>' in texte
    r = importer_xml(session, texte.encode(), "COPIE")
    assert r["ecrit"]
    session.flush()
    from tableau.db.projets import Projet

    copie = session.query(Projet).filter_by(code="COPIE").one()
    (q,) = [q for pg in pages_implantation(session, copie) for q in pg.placements_implantation]
    assert q.degagements == {"haut": 30, "bas": 30, "gauche": 12.5, "droite": 0}
    assert any("/dg 30 30 12.5 0" in e for x in instantane(session, p)["pages"].values() for e in x.get("implantation", []))
    with pytest.raises(ErreurDepot, match="dégagement"):
        importer_xml(session, texte.replace('"gauche":12.5', '"gauche":-3').encode(), "COPIE2")


def test_presse_papiers_garde_les_degagements_du_placement(scene, session):
    from tableau.db.depot_presse_papiers import coller, extraire

    page, rail = scene["page"], scene["rail"]
    (f1,) = placer_appareil(session, page, scene["f1"], rail=rail)
    regler_degagements(session, f1, {"gauche": 7})
    extrait = extraire(session, page, [f1.id])
    autre = creer_page(session, scene["projet"], "34", "Copie", S01, type_="implantation")
    coller(session, autre, extrait, 0, 0)
    session.flush()
    (q,) = autre.placements_implantation
    assert q.degagements == {"haut": 30, "bas": 30, "gauche": 7, "droite": 0}


@pytest.mark.skipif(shutil.which("node") is None, reason="node absent")
def test_meme_calcul_dans_l_editeur(scene, session):
    """aimant_implantation.js : même rotation des dégagements et mêmes empiètements que le serveur ; l'aimant accroche
    le bord de la boîte au bord du dégagement d'un voisin, et le bord de son dégagement au bord d'un voisin."""
    page, rail = scene["page"], scene["rail"]
    (g1,) = placer_appareil(session, page, scene["g1"], rail=rail)
    (k1,) = placer_appareil(session, page, scene["k1"], rail=rail)
    deplacer(session, k1, 62, 0)

    def rect(q, type_="appareil"):
        d = degagements_effectifs(q) if type_ == "appareil" else None
        return {"id": str(q.id), "type": type_, "x": q.x, "y": q.y, "l": q.largeur, "h": q.hauteur, "dg": d,
                "designation": getattr(q, "designation", None) or q.fonction.appareil.identifiant}

    rects = [rect(g1), rect(k1), rect(scene["goulotte"], "goulotte")]
    d = {"haut": 1, "bas": 2, "gauche": 3, "droite": 4}
    script = (f"import * as m from {json.dumps(JS_AIMANT.as_uri())};\n"
              f"const r = {json.dumps(rects)}, d = {json.dumps(d)};\n"
              "const tours = [0, 90, 180, 270].map((x) => m.tournerDegagements(d, x));\n"
              "const emp = r.map((b) => m.empietements(b, r.filter((x) => x.id !== b.id)).map((e) => [e.r.designation, e.sens]));\n"
              # boîte de 10 × 10 sans dégagement près du dégagement droit de -K1 (62 + 6,2 + 10 = 78,2) : accrochée
              "const a = m.aimanter({ x: 79, y: 300, l: 10, h: 10 }, [r[1]], 2);\n"
              # boîte à dégagement gauche de 8 près du bord droit de -G1 (60) : son dégagement s'y accroche (x = 68)
              "const b = m.aimanter({ x: 69, y: 300, l: 10, h: 10, dg: { haut: 0, bas: 0, gauche: 8, droite: 0 } }, [r[0]], 2);\n"
              # deux dégagements ne s'accrochent pas entre eux : bord du dégagement de la boîte (78) sur celui du voisin
              "const c = m.aimanter({ x: 79, y: 300, l: 10, h: 10, dg: { haut: 0, bas: 0, gauche: 1, droite: 0 } }, "
              "[{ ...r[1], x: 61.8 }], 0.5);\n"
              "console.log(JSON.stringify({ tours, emp, a: a.x, b: b.x, c: c.accroche.x }));\n")
    sortie = json.loads(subprocess.run(["node", "--input-type=module", "-e", script], capture_output=True, text=True,
                                       check=True).stdout)
    assert sortie["tours"] == [tourner_degagements(d, r) for r in (0, 90, 180, 270)]
    # serveur : la goulotte dans le dégagement de -G1, -G1 dans celui de -K1
    assert sorted(map(tuple, sortie["emp"][0])) == sorted([(rects[2]["designation"], "sien"), (rects[1]["designation"], "voisin")])
    assert sortie["emp"][1] == [[rects[0]["designation"], "sien"]]
    assert empietement(g1, scene["goulotte"]) is not None and empietement(k1, g1) is not None
    assert sortie["a"] == 78.2 and sortie["b"] == 68 and sortie["c"] is False


def test_api_et_annulation(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session

    with ouvrir_session(fabrique, "test") as s:
        sc = _scene(s)
        s.commit()
        projet, page, f1 = (str(sc[k].id) for k in ("projet", "page", "f1"))
    c = TestClient(creer_app(url_base, acteur="DR", ecriture=True))
    c.headers.update({"X-Tableau-Annulable": "1"})
    (q,) = c.post(f"/pages/{page}/implantation", json={"appareil": f1, "rail": "R1"}).json()["ids"]

    def placement():
        x = c.get(f"/pages/{page}/implantation").json()
        return next(p for a in x["appareils"] for f in a["fonctions"] for p in f["placements"] if p["id"] == q)

    assert placement()["degagements"] == {"haut": 30, "bas": 30, "gauche": 0, "droite": 0}
    assert not placement()["degagements_propres"]
    assert c.patch(f"/placements_implantation/{q}", json={"degagements": {"gauche": "12,5", "droite": 4}}).status_code == 200
    p = placement()
    assert p["degagements"] == {"haut": 30, "bas": 30, "gauche": 12.5, "droite": 4} and p["degagements_propres"]
    assert p["degagements_effectifs"] == p["degagements"]
    assert c.patch(f"/placements_implantation/{q}", json={"degagements": {"gauche": -1}}).status_code == 422
    assert c.patch(f"/placements_implantation/{q}", json={"degagements": {"avant": 1}}).status_code == 422
    assert c.patch(f"/placements_implantation/{q}", json={"degagements": "12"}).status_code == 422
    # Annuler : ceux de l'article de nouveau ; rétablir : ceux du placement.
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    assert not placement()["degagements_propres"]
    assert c.post(f"/projets/{projet}/retablir").status_code == 200
    assert placement()["degagements"]["gauche"] == 12.5
    assert c.patch(f"/placements_implantation/{q}", json={"degagements": None}).status_code == 200
    assert placement()["degagements"]["gauche"] == 0 and not placement()["degagements_propres"]
    # La lecture seule refuse.
    assert TestClient(creer_app(url_base)).patch(f"/placements_implantation/{q}", json={"degagements": None}).status_code == 403


def test_cli_des_degagements(tmp_path, capsys):
    from tableau.cli import main

    from .conftest import PROFIL_DEMO

    db = ["--db", f"sqlite:///{tmp_path / 'cli.db'}", "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    assert main([*db, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    assert main([*db, "appareil", "ajouter", "demo", "P1", "--structure", S01, "--identifiant=-F1", "--article", "volta:MCB-C10-1P"]) == 0
    assert main([*db, "page", "ajouter", "demo", "P1", "31", "--structure", S01, "--type", "implantation"]) == 0
    assert main([*db, "implantation", "objet", "demo", "P1", "31", "rail", "20", "100", "--longueur", "400"]) == 0
    assert main([*db, "implantation", "placer", "demo", "P1", "31", "--rail", "R1", "--", "-F1"]) == 0
    capsys.readouterr()
    assert main([*db, "implantation", "degagements", "demo", "P1", "31", "--", "-F1"]) == 0
    assert capsys.readouterr().out.strip() == (
        "=A1+S01-F1 : dégagements de montage de l'article : haut 30 mm, bas 30 mm, gauche 0 mm, droite 0 mm")
    assert main([*db, "implantation", "degagements", "demo", "P1", "31", "--gauche", "8", "--", "-F1"]) == 0
    assert "dégagements de montage propres au placement : haut 30 mm, bas 30 mm, gauche 8 mm" in capsys.readouterr().out
    assert main([*db, "implantation", "tourner", "demo", "P1", "31", "90", "--", "-F1"]) == 0
    capsys.readouterr()
    assert main([*db, "implantation", "degagements", "demo", "P1", "31", "--", "-F1"]) == 0
    assert "tourné de 90°, sur la page : haut 8, bas 0, gauche 30, droite 30 mm" in capsys.readouterr().out
    assert main([*db, "implantation", "degagements", "demo", "P1", "31", "--article", "--gauche", "1", "--", "-F1"]) == 1
    assert main([*db, "implantation", "degagements", "demo", "P1", "31", "--article", "--", "-F1"]) == 0
    assert "de l'article" in capsys.readouterr().out
    assert main([*db, "implantation", "degagements", "demo", "P1", "31", "--", "R1"]) == 1
