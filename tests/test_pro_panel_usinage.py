"""Pro Panel, étape 3 (comme les gabarits de perçage et la fabrication d'EPLAN Pro Panel) : gabarits de perçage des
articles (bibliothèque), usinages calculés des pièces (plaque de montage, porte, parois) depuis les appareils, rails et
goulottes posés et les découpes posées à la main, contrôles (hors pièce, chevauchement, bord), plan de perçage, exports
DXF et CSV, usinages dans la scène 3D, rapport, API, ligne de commande, échange XML, instantané, macros, vérification
en ligne, droits et verrous (SQLite et PostgreSQL)."""

from __future__ import annotations

import csv
import io
import zipfile

import pytest

from tableau.bibliotheque.schema import Article, Percage, UsinageGabarit, diametre_filetage
from tableau.db.depot import ErreurDepot
from tableau.db.depot_implantation import ajouter_objet, changer_article, deplacer, placer_appareil, regler_decoupe, tourner
from tableau.db.depot_projets import ajouter_appareil
from tableau.db.depot_schemas import creer_page
from tableau.db.depot_usinage import calculer, controles, lire
from tableau.exports.usinage import exporter_csv, exporter_dxf, exporter_zip, plan_svg
from tableau.regles import CATALOGUE, VERIFIABLES_EN_LIGNE

from .test_schemas import projet_demo

S01 = "=A1+S01"


def _appareil(projet, identifiant):
    return next(a for a in projet.appareils if a.identifiant == identifiant)


def _implantation(session, projet):
    """Coffret +S01. Face 31 : armoire A1 600 × 800 en (0, 0), plaque P1 530 × 730 en (35, 35), rail R1 de 400 mm en
    (100, 177.5) portant -G1 (sans usinage : sur rail), goulotte G1 de 500 mm en (50, 50), alimentation à visser -G2
    (65 × 125, quatre taraudages M4) en (300, 500). Porte 32 : porte T1 600 × 800, voyant -P1 en (100, 100). Côté 33 :
    armoire de côté."""
    ajouter_appareil(session, projet, identifiant="-G2", structure=S01, article="volta:PS-24-20")
    ajouter_appareil(session, projet, identifiant="-P1", structure=S01, article="volta:LED-22-GN")
    ajouter_appareil(session, projet, identifiant="-S1", structure=S01, article="volta:PB-22-NO")
    face = creer_page(session, projet, "31", "Implantation", S01, type_="implantation", echelle="1:5")
    ajouter_objet(session, face, "armoire", 0, 0, article="acme:CF-600x800")
    ajouter_objet(session, face, "plaque", 35, 35, article="acme:MP-600x800")
    rail = ajouter_objet(session, face, "rail", 100, 177.5, longueur=400, article="acme:TS35-7.5")
    ajouter_objet(session, face, "goulotte", 50, 50, longueur=500, article="acme:GT-40x60")
    placer_appareil(session, face, _appareil(projet, "-G1"), rail=rail)
    (g2,) = placer_appareil(session, face, _appareil(projet, "-G2"), 300, 500)
    porte = creer_page(session, projet, "32", "Porte", S01, type_="implantation", echelle="1:5", vue="porte")
    ajouter_objet(session, porte, "porte", 0, 0)
    (p1,) = placer_appareil(session, porte, _appareil(projet, "-P1"), 100, 100)
    cote = creer_page(session, projet, "33", "Côté gauche", S01, type_="implantation", echelle="1:5", vue="gauche")
    ajouter_objet(session, cote, "armoire", 0, 0)
    session.flush()
    return {"face": face, "porte": porte, "cote": cote, "rail": rail, "g2": g2, "p1": p1}


@pytest.fixture
def pu(session):
    projet = projet_demo(session)
    return {"projet": projet, **_implantation(session, projet)}


def _piece(r, code):
    return next(p for p in r.pieces if p.code == code)


def _regles(constats, regle):
    return sorted(c.message for c in constats if c.regle == regle)


# --- gabarits de perçage de la bibliothèque ------------------------------------------------------------------------


def test_gabarit_de_percage_dans_la_bibliotheque(session):
    assert diametre_filetage("M4") == 4 and diametre_filetage("M6x0,75") == 6
    g = UsinageGabarit(type="taraudage", filetage="M5", y=17.5, pas=250, bout=25)
    assert g.diametre_effectif == 5
    for mauvais, motif in (({"type": "trou"}, "diametre"), ({"type": "taraudage"}, "filetage"),
                           ({"type": "taraudage", "filetage": "4 mm"}, "filetage métrique"),
                           ({"type": "decoupe_rectangulaire", "largeur": 20}, "largeur"),
                           ({"type": "decoupe_rectangulaire", "largeur": 20, "hauteur": 10, "rayon": 6}, "rayon"),
                           ({"type": "trou", "diametre": 5, "largeur": 3}, "pas de `largeur`"),
                           ({"type": "trou", "diametre": 5, "filetage": "M5"}, "taraudage seulement")):
        with pytest.raises(ValueError, match=motif):
            UsinageGabarit(**mauvais)
    with pytest.raises(ValueError, match="exige `dimensions`"):
        Article(fabricant="x", reference="y", designation={"fr": "z"}, categorie="a",
                percage=Percage(usinages=[UsinageGabarit(type="trou", diametre=4)]))
    # Chargé avec l'article (colonne `percage`, migration 0027).
    from tableau.db.bibliotheque import Article as ArticleDb

    from .test_projets import charger_demo

    charger_demo(session)
    led = next(a for a in session.query(ArticleDb).all() if a.reference == "LED-22-GN")
    assert led.percage == {"usinages": [{"type": "decoupe_ronde", "x": 15.0, "y": 15.0, "diametre": 22.5, "bout": 0.0}],
                           "toujours": False}


# --- usinages calculés ---------------------------------------------------------------------------------------------


def test_pieces_et_usinages(pu, session):
    r = calculer(session, pu["face"])
    assert [(p.code, p.type, p.largeur, p.hauteur) for p in r.pieces] == [
        ("P1", "plaque", 530, 730), ("T1", "porte", 600, 800), ("A1-gauche", "paroi_gauche", 300, 800)]
    assert calculer(session, pu["porte"]).pieces[0].code == "P1"  # toute vue du lieu donne le même résultat
    p1 = _piece(r, "P1")
    par_source: dict = {}
    for u in p1.usinages:
        par_source.setdefault(u.source, []).append((u.type, u.x, u.y, u.diametre, u.filetage))
    # Rail R1 (400 mm) : M5 à 25 mm des bouts, répartis régulièrement à 250 mm au plus (175), sur l'axe ; repère de la
    # plaque (coin bas gauche).
    assert par_source["R1"] == [("taraudage", 90, 570, 5, "M5"), ("taraudage", 265, 570, 5, "M5"), ("taraudage", 440, 570, 5, "M5")]
    # Goulotte G1 (500 mm) : Ø 5,5 à 30 mm des bouts, à 300 mm au plus (220).
    assert par_source["G1"] == [("trou", 45, 695, 5.5, None), ("trou", 265, 695, 5.5, None), ("trou", 485, 695, 5.5, None)]
    # Alimentation -G2 à visser : quatre M4 ; -G1 est sur le rail : pas d'usinage.
    assert sorted((x, y) for _t, x, y, _d, _f in par_source["-G2"]) == [(272.5, 147.5), (272.5, 257.5), (322.5, 147.5),
                                                                          (322.5, 257.5)]
    assert "-G1" not in par_source
    # Numérotés dans l'ordre de lecture du plan : de bas en haut, puis de gauche à droite.
    assert [u.numero for u in p1.usinages] == list(range(1, 11)) and p1.usinages[0].y == 147.5
    # Porte : découpe ronde Ø 22,5 au centre du voyant, depuis le coin bas gauche de la porte vue de face.
    (d,) = _piece(r, "T1").usinages
    assert (d.type, d.x, d.y, d.diametre, d.source, d.origine) == ("decoupe_ronde", 115, 685, 22.5, "-P1", "gabarit")
    assert _piece(r, "A1-gauche").usinages == [] and controles(r) == []


def test_fixations_reparties_le_long_d_un_profile():
    from tableau.db.depot_usinage import _le_long

    # Goulotte GT-40x60 de 400 mm (pas 300, bout 30) : le trou du milieu est au milieu.
    assert _le_long(400, 300, 30) == [30, 200, 370]
    assert _le_long(400, 300, 30, "fixe") == [30, 330, 370]  # pas constant d'EPLAN, rattrapé au bout
    # 2000 mm : 1940 / 300 → 7 intervalles égaux de 277,14 mm.
    xs = _le_long(2000, 300, 30)
    assert len(xs) == 8 and xs[0] == 30 and xs[-1] == 1970
    assert max(abs((b - a) - 1940 / 7) for a, b in zip(xs, xs[1:])) < 0.02
    assert _le_long(2000, 300, 30, "fixe") == [30, 330, 630, 930, 1230, 1530, 1830, 1970]
    # Pile un multiple du pas : pas de trou en trop (tolérance).
    assert _le_long(660, 300, 30) == [30, 330, 630] and _le_long(660.04, 300, 30) == [30, 330.02, 630.04]
    # Étendue ≤ pas : deux trous aux bouts ; profilé trop court pour deux : un au milieu.
    assert _le_long(300, 300, 30) == [30, 270] and _le_long(360, 300, 30) == [30, 330]
    assert _le_long(50, 300, 30) == [25] and _le_long(60, 300, 30) == [30]
    assert UsinageGabarit(type="trou", diametre=5.5, pas=300, bout=30).model_dump().get("repartition") is None
    assert UsinageGabarit(type="trou", diametre=5.5, pas=300, repartition="fixe").repartition == "fixe"
    with pytest.raises(ValueError):
        UsinageGabarit(type="trou", diametre=5.5, pas=300, repartition="libre")

def test_article_donne_apres_la_pose(pu, session):
    """Un rail posé sans article ne perce rien ; lui donner l'article TS35-7.5 après la pose (propriétés de l'objet ›
    article) tire les taraudages de son gabarit, comme s'il avait été posé avec."""
    rail = pu["rail"]
    changer_article(session, rail, None)
    assert not [u for u in _piece(calculer(session, pu["face"]), "P1").usinages if u.source == "R1"]
    changer_article(session, rail, "acme:TS35-7.5")
    assert [(u.type, u.x, u.y, u.filetage) for u in _piece(calculer(session, pu["face"]), "P1").usinages if u.source == "R1"] == [
        ("taraudage", 90, 570, "M5"), ("taraudage", 265, 570, "M5"), ("taraudage", 440, 570, "M5")]


def test_rotation_et_toujours(pu, session):
    tourner(session, pu["g2"], 90)  # 125 × 65 : les taraudages tournent avec l'appareil (sens trigonométrique)
    q = pu["g2"]
    u = sorted((x.x, x.y) for x in _piece(calculer(session, pu["face"]), "P1").usinages if x.source == "-G2")
    cx, cy = q.x + q.largeur / 2 - 35, 765 - (q.y + q.hauteur / 2)
    assert u == sorted((round(cx + dx, 2), round(cy + dy, 2)) for dx, dy in ((55, -25), (55, 25), (-55, -25), (-55, 25)))
    # « Immer erzeugen » : un appareil sur rail perce la plaque si son gabarit dit `toujours`.
    art = pu["face"].placements_implantation[0].fonction.articles[0].article
    assert art.reference == "PS-24-5"
    art.percage = {"usinages": [{"type": "trou", "x": 20, "y": 10, "diametre": 4.2}], "toujours": True}
    session.flush()
    assert any(x.source == "-G1" for x in _piece(calculer(session, pu["face"]), "P1").usinages)


def test_decoupes_posees_a_la_main(pu, session):
    porte, cote = pu["porte"], pu["cote"]
    # Découpe ronde identique au gabarit du voyant : comptée une fois.
    d1 = ajouter_objet(session, porte, "decoupe", 103.75, 103.75, largeur=22.5, forme="ronde")
    assert (d1.hauteur, d1.proprietes) == (22.5, {"forme": "ronde"})
    # Découpe rectangulaire (ventilation) et presse-étoupe Ø 20,5 sur la paroi gauche.
    ajouter_objet(session, porte, "decoupe", 250, 600, largeur=92, hauteur=92)
    d3 = ajouter_objet(session, cote, "decoupe", 140, 690, largeur=20, hauteur=30)
    regler_decoupe(session, d3, "ronde")  # carrée, centrée au même endroit
    assert (d3.largeur, d3.hauteur, d3.y) == (20, 20, 695)
    with pytest.raises(ErreurDepot, match="forme 'ovale' inconnue"):
        regler_decoupe(session, d3, "ovale")
    with pytest.raises(ErreurDepot, match="découpe seulement"):
        ajouter_objet(session, porte, "porte", 0, 0, forme="ronde")
    r = calculer(session, porte)
    t1 = _piece(r, "T1")
    assert [(u.type, u.source, u.origine) for u in t1.usinages] == [
        ("decoupe_rectangulaire", "D2", "manuel"), ("decoupe_ronde", "-P1, D1", "gabarit")]
    assert (t1.usinages[0].x, t1.usinages[0].y, t1.usinages[0].largeur) == (296, 154, 92)
    (g,) = _piece(r, "A1-gauche").usinages
    assert (g.type, g.x, g.y, g.diametre) == ("decoupe_ronde", 150, 95, 20)
    assert controles(r) == []


def test_controles(pu, session):
    porte, p1 = pu["porte"], pu["p1"]
    projet = pu["projet"]
    ajouter_appareil(session, projet, identifiant="-S2", structure=S01, article="volta:PB-22-NO")
    (s1,) = placer_appareil(session, porte, _appareil(projet, "-S1"), 120, 100)  # centres à 20 mm : Ø 22,5 se recouvrent
    c = controles(calculer(session, porte))
    assert _regles(c, "implantation.usinage_chevauchement") == [
        "découpe ronde Ø 22.5 de -P1 et découpe ronde Ø 22.5 de -S1 se chevauchent sur la porte T1"]
    deplacer(session, s1, 136, 100)  # 21 mm de matière... moins les 2 mm d'écart du standard ? 36 - 22,5 = 13,5 : bon
    assert not _regles(controles(calculer(session, porte)), "implantation.usinage_chevauchement")
    deplacer(session, s1, 123, 100)  # 23 - 22,5 = 0,5 mm de matière, moins que l'écart minimal (2 mm)
    assert _regles(controles(calculer(session, porte)), "implantation.usinage_chevauchement")
    deplacer(session, s1, 300, 100)
    deplacer(session, p1, 2, 100)  # bord de la découpe à 5,75 mm du bord de la porte (au moins 15 mm)
    (placement_s2,) = placer_appareil(session, porte, _appareil(projet, "-S2"), 580, 300)  # dépasse de la porte
    c = controles(calculer(session, porte))
    assert _regles(c, "implantation.usinage_bord") == [
        "découpe ronde Ø 22.5 de -P1 à 5.8 mm du bord de la porte T1 (au moins 15 mm)"]
    assert _regles(c, "implantation.usinage_hors_piece") == ["découpe ronde Ø 22.5 de -S2 hors de la porte T1"]
    deplacer(session, placement_s2, 620, 300)  # centre hors de la porte : sur aucune pièce
    c = controles(calculer(session, porte))
    assert _regles(c, "implantation.usinage_hors_piece") == [
        "découpe ronde Ø 22.5 de -S2 sur aucune pièce usinée (plaque de montage, porte, paroi)"]
    # Traduits, comme tous les messages du contrôle, nombres au séparateur décimal de la langue (recette n° 5).
    (x,) = [x for x in c if x.regle == "implantation.usinage_bord"]
    assert x.texte("de") == "Rundausbruch Ø 22,5 von -P1 5,8 mm vom Rand: Tür T1 (mindestens 15 mm)"
    assert x.texte("en") == "round cut-out Ø 22.5 of -P1 5.8 mm from the edge of the door T1 (at least 15 mm)"
    # Dans le contrôle de l'implantation et la vérification en ligne (le lieu de montage d'une page touchée).
    from tableau.db.depot_implantation import controler_implantation
    from tableau.db.en_ligne import constats_locaux

    assert _regles(controler_implantation(session, projet), "implantation.usinage_bord")
    assert _regles(constats_locaux(session, projet, [], [porte]), "implantation.usinage_bord")


def test_regles_au_catalogue():
    for code in ("implantation.usinage_hors_piece", "implantation.usinage_chevauchement", "implantation.usinage_bord"):
        assert code in CATALOGUE and code in VERIFIABLES_EN_LIGNE


def test_distance_au_bord_reglable(pu, session, moteur):
    from tableau.db.depot_usinage import reglages

    assert reglages(pu["projet"]) == {"distance_bord": 15.0, "ecart_min": 2.0}  # standard du profil de démonstration
    deplacer(session, pu["p1"], 10, 100)  # 13,75 mm du bord
    assert _regles(controles(calculer(session, pu["porte"])), "implantation.usinage_bord")
    r = calculer(session, pu["porte"])
    r.reglage["distance_bord"] = 10
    assert not _regles(controles(r), "implantation.usinage_bord")


# --- plan de perçage, exports ------------------------------------------------------------------------------------------


def test_plan_dxf_csv(pu, session):
    ajouter_objet(session, pu["porte"], "decoupe", 250, 600, largeur=92, hauteur=92)
    r = calculer(session, pu["face"])
    svg = plan_svg(r, "T1")
    assert 'data-piece="T1"' in svg and 'data-usinages="2"' in svg and ">685<" in svg and ">115<" in svg and ">600<" in svg
    assert "porte T1 · 600 × 800 mm" in svg
    assert "Tür T1" in plan_svg(r, "T1", "de")
    with pytest.raises(ErreurDepot, match="pièce 'X9' absente"):
        plan_svg(r, "X9")
    import ezdxf

    doc = ezdxf.read(io.StringIO(exporter_dxf(r, "P1").decode()))
    msp = doc.modelspace()
    par_calque: dict = {}
    for e in msp:
        par_calque.setdefault(e.dxf.layer, []).append(e)
    assert sorted(par_calque) == ["CONTOUR", "TARAUDAGES", "TROUS"] and {l.dxf.name for l in doc.layers} >= {
        "CONTOUR", "TROUS", "TARAUDAGES", "DECOUPES"}
    assert len(par_calque["TARAUDAGES"]) == 7 and len(par_calque["TROUS"]) == 3
    t = sorted((c.dxf.center.x, c.dxf.center.y, c.dxf.radius) for c in par_calque["TROUS"])
    assert t[0] == (45, 695, 2.75)
    (contour,) = par_calque["CONTOUR"]
    assert [tuple(p[:2]) for p in contour.get_points()] == [(0, 0), (530, 0), (530, 730), (0, 730)]
    porte = ezdxf.read(io.StringIO(exporter_dxf(r, "T1").decode())).modelspace()
    assert sorted(e.dxftype() for e in porte if e.dxf.layer == "DECOUPES") == ["CIRCLE", "LWPOLYLINE"]
    lignes = list(csv.DictReader(io.StringIO(exporter_csv(r).decode()), delimiter=";"))
    assert len(lignes) == 12 and lignes[0].keys() >= {"piece", "type", "x", "y", "diametre", "largeur", "hauteur", "profondeur"}
    porte_csv = [x for x in lignes if x["piece"] == "T1"]
    assert {(x["type"], x["x"], x["y"], x["diametre"], x["largeur"]) for x in porte_csv} == {
        ("decoupe_ronde", "115", "685", "22.5", ""), ("decoupe_rectangulaire", "296", "154", "", "92")}
    assert all(x["lieu"] == "+S01" for x in lignes)
    z = zipfile.ZipFile(io.BytesIO(exporter_zip(r)))
    assert sorted(z.namelist()) == ["P1_S01-A1-gauche.dxf", "P1_S01-P1.dxf", "P1_S01-T1.dxf", "P1_S01-usinages.csv"]


def test_scene_3d(pu, session):
    from tableau.db.depot_3d import scene

    ajouter_objet(session, pu["cote"], "decoupe", 140, 690, largeur=20, forme="ronde")
    s = scene(session, pu["face"])
    porte = [u for u in s["usinages"] if u["porte"]]
    assert porte == [{"piece": "T1", "type": "decoupe_ronde", "rond": True, "diametre": 22.5, "largeur": None, "hauteur": None,
                      "numero": 1, "source": "-P1", "porte": True, "position": [115, 685, 300.3], "normale": "z"}]
    plaque = next(e for e in s["elements"] if e["type"] == "plaque")
    trou = next(u for u in s["usinages"] if u["piece"] == "P1" and u["type"] == "trou")
    assert trou["position"][2] == round(plaque["z"] + plaque["profondeur"] + 0.3, 2)
    (paroi,) = [u for u in s["usinages"] if u["piece"] == "A1-gauche"]
    assert paroi["position"] == [-0.3, 100, 150] and paroi["normale"] == "x"


def test_rapport_plan_de_percage(pu, session):
    from tableau.exports.contexte import contexte_schema

    lignes = contexte_schema(session, pu["projet"])["usinages"]
    assert {x["piece"] for x in lignes} == {"P1", "T1"}
    x = next(x for x in lignes if x["piece"] == "T1")
    assert (x["titre_piece"], x["libelle"], x["x"], x["y"], x["cote"]) == (
        "+S01 porte T1 (600 × 800 mm)", "découpe ronde Ø 22,5", 115, 685, "Ø 22.5")
    from tableau.db.depot_rapports import ajouter_rapport, generer

    r = ajouter_rapport(session, pu["projet"], "plan-percage", "900", structure="=A1&RAP")
    pages = generer(session, r)
    # Par pièce usinée : le plan de perçage dessiné (finitions), puis le tableau de ses usinages.
    assert len(pages) == 4 and [bool(p.contenu.get("dessin")) for p in pages] == [True, False, True, False]


# --- API, ligne de commande --------------------------------------------------------------------------------------------


def _base_fichier(fabrique, url_base):
    from tableau.db.base import ouvrir_session
    
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        projet = projet_demo(s)
        x = _implantation(s, projet)
        s.commit()
        return url, str(x["porte"].id), str(projet.id)


def test_api(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app

    url, porte, projet = _base_fichier(fabrique, url_base)
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    d = c.get(f"/pages/{porte}/usinages").json()
    assert [p["code"] for p in d["pieces"]] == ["P1", "T1", "A1-gauche"] and d["constats"] == []
    t1 = d["pieces"][1]
    assert (t1["nom"], t1["usinages"][0]["cote"], t1["compte"]) == ("porte T1", "Ø 22.5", {"decoupe_ronde": 1})
    r = c.post(f"/pages/{porte}/objets_implantation", json={"type": "decoupe", "x": 250, "y": 600, "largeur": 40, "forme": "ronde"})
    assert r.status_code == 200
    decoupe = r.json()["id"]
    o = next(x for x in c.get(f"/pages/{porte}/implantation").json()["objets"] if x["id"] == decoupe)
    assert (o["forme"], o["largeur"], o["hauteur"]) == ("ronde", 40, 40)
    assert c.patch(f"/objets_implantation/{decoupe}", json={"forme": "rectangulaire"}).status_code == 200
    assert c.patch(f"/objets_implantation/{decoupe}", json={"forme": "ovale"}).status_code == 422
    assert len(c.get(f"/pages/{porte}/usinages").json()["pieces"][1]["usinages"]) == 2
    svg = c.get(f"/pages/{porte}/usinages/T1.svg")
    assert svg.status_code == 200 and svg.headers["content-type"].startswith("image/svg+xml") and 'data-piece="T1"' in svg.text
    dxf = c.get(f"/pages/{porte}/usinages/T1.dxf")
    assert dxf.status_code == 200 and "DECOUPES" in dxf.text and "attachment" in dxf.headers["content-disposition"]
    assert c.get(f"/pages/{porte}/usinages/X9.dxf").status_code == 422
    csv_ = c.get(f"/pages/{porte}/usinages.csv", params={"piece": "T1"})
    assert csv_.status_code == 200 and csv_.text.count("\n") == 3 and csv_.text.startswith("lieu;piece;numero;type;x;y")
    assert zipfile.ZipFile(io.BytesIO(c.get(f"/pages/{porte}/usinages.zip").content)).namelist()
    assert c.get(f"/pages/{porte}/3d").json()["usinages"]
    # Article d'un rail changé après la pose, annulable (Ctrl+Z de l'éditeur) : ses perçages partent et reviennent.
    an = {"X-Tableau-Annulable": "1"}
    face = c.get(f"/projets/{projet}/schema").json()["pages"]
    face = next(p["id"] for p in face if p["numero"] == "31")
    rail = next(o["id"] for o in c.get(f"/pages/{face}/implantation").json()["objets"] if o["designation"] == "R1")
    def percages_r1():
        return [u for u in c.get(f"/pages/{face}/usinages").json()["pieces"][0]["usinages"] if u["source"] == "R1"]
    assert len(percages_r1()) == 3
    assert c.patch(f"/objets_implantation/{rail}", json={"article": None}, headers=an).status_code == 200
    assert percages_r1() == []
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    assert len(percages_r1()) == 3
    # Lecture seule : les usinages se lisent ; la forme d'une découpe ne s'écrit pas.
    lecture = TestClient(creer_app(url, acteur="DR", ecriture=False))
    assert lecture.get(f"/pages/{porte}/usinages").status_code == 200
    assert lecture.patch(f"/objets_implantation/{decoupe}", json={"forme": "ronde"}).status_code in (403, 405)
    assert c.post(f"/projets/{projet}/verrou").status_code == 200
    autre = TestClient(creer_app(url, acteur="XY", ecriture=True))
    assert autre.get(f"/pages/{porte}/usinages").status_code == 200  # lire malgré le verrou d'un autre
    assert autre.patch(f"/objets_implantation/{decoupe}", json={"forme": "ronde"}).status_code == 409


def test_cli(fabrique, url_base, tmp_path, capsys):
    from tableau.cli import main

    url, _porte, _projet = _base_fichier(fabrique, url_base)
    db = ["--db", url]
    # Lecture : sans --acteur.
    assert main([*db, "implantation", "usinages", "demo", "P1", "32"]) == 0
    sortie = capsys.readouterr().out
    assert "T1 : porte T1 600 × 800 mm, 1 usinage(s)" in sortie and "decoupe_ronde" in sortie and "-P1" in sortie
    assert "P1 : plaque de montage P1 530 × 730 mm, 10 usinage(s)" in sortie
    dossier = tmp_path / "dxf"
    assert main([*db, "implantation", "usinages", "demo", "P1", "32", "--dxf", str(dossier), "--csv", str(tmp_path / "u.csv"),
                 "--zip", str(tmp_path / "u.zip")]) == 0
    assert sorted(p.name for p in dossier.iterdir()) == ["P1_S01-A1-gauche.dxf", "P1_S01-P1.dxf", "P1_S01-T1.dxf"]
    assert (tmp_path / "u.csv").read_text().count("\n") == 12
    assert main([*db, "implantation", "usinages", "demo", "P1", "32", "--piece", "T1", "--svg", str(tmp_path / "t1.svg"),
                 "--dxf", str(tmp_path / "t1.dxf")]) == 0
    assert 'data-piece="T1"' in (tmp_path / "t1.svg").read_text() and (tmp_path / "t1.dxf").stat().st_size > 0
    capsys.readouterr()
    assert main([*db, "implantation", "usinages", "demo", "P1", "32", "--svg", str(tmp_path / "x.svg")]) == 1
    assert "--svg : donner la pièce" in capsys.readouterr().err
    # Découpe ronde posée et réglée par la ligne de commande (écriture : --acteur).
    ecr = [*db, "--acteur", "DR"]
    assert main([*ecr, "implantation", "objet", "demo", "P1", "33", "decoupe", "140", "690", "--largeur", "20", "--forme", "ronde"]) == 0
    assert main([*ecr, "implantation", "decoupe", "demo", "P1", "33", "D1", "--forme", "rectangulaire"]) == 0
    assert "découpe D1 : rectangulaire, 20 × 20 mm" in capsys.readouterr().out
    assert main([*db, "implantation", "decoupe", "demo", "P1", "33", "D1", "--forme", "ronde"]) == 2  # écriture sans --acteur


def test_router_etat_en_lecture(fabrique, url_base, capsys):
    """`implantation router --etat` ne fait que lire : ni --acteur ni droit d'écriture (correction de l'étape 2)."""
    from tableau.cli import main

    url, _porte, _projet = _base_fichier(fabrique, url_base)
    assert main(["--db", url, "implantation", "router", "demo", "P1", "31", "--etat"]) == 0
    assert "pas encore routé" in capsys.readouterr().out
    assert main(["--db", url, "implantation", "router", "demo", "P1", "31"]) == 2  # router écrit : --acteur requis
    assert "--acteur est requis" in capsys.readouterr().err


# --- échange XML, instantané, macros, droits ---------------------------------------------------------------------------


def test_echange_xml_et_instantane(pu, session):
    from tableau.db.depot_implantation import objet_par_designation
    from tableau.db.depot_projets import projet_par_code
    from tableau.db.depot_xml import importer_xml
    from tableau.db.instantane import comparer, instantane
    from tableau.exports.xml_projet import exporter_xml

    p = pu["projet"]
    d = ajouter_objet(session, pu["cote"], "decoupe", 140, 690, largeur=20, forme="ronde")
    session.flush()
    r = importer_xml(session, exporter_xml(session, p), "COPIE")
    assert r["ecrit"] and r["constats"] == []
    session.flush()
    q = projet_par_code(session, p.profil, "COPIE")
    assert objet_par_designation(session, q, "D1").proprietes == {"forme": "ronde"}
    # Les usinages se recalculent à l'identique dans la copie (rien d'autre n'est échangé).
    def sans_objet(d):
        return [[{k: v for k, v in u.items() if k != "objet"} for u in x["usinages"]] for x in d["pieces"]]

    from tableau.db.depot_implantation import pages_implantation

    copie = next(pg for pg in pages_implantation(session, q) if pg.numero == "31")
    assert sans_objet(lire(session, pu["face"])) == sans_objet(lire(session, copie))
    i1, i2 = instantane(session, p), instantane(session, q)
    i2["projet"]["code"] = i1["projet"]["code"]
    assert comparer(i1, i2) == {"ajoutes": [], "modifies": [], "supprimes": []}
    assert any("D1/decoupe" in o and "forme=ronde" in o for x in i1["pages"].values() for o in x.get("objets_implantation", []))
    regler_decoupe(session, d, "rectangulaire")
    i1 = instantane(session, p)
    i1["projet"]["code"] = i2["projet"]["code"]
    assert comparer(i2, i1)["modifies"]  # la forme changée : un écart


def test_macro_avec_decoupe_ronde(session, copie_demo):
    from tableau.db.depot_macros import creer_macro, ecrire_macro, inserer_macro
    from tableau.db.depot_projets import creer_projet

    from .test_macros import _recharger
    from .test_projets import charger_demo

    profil = charger_demo(session, copie_demo)
    projet = creer_projet(session, "demo", "P1", "Projet un")
    page = creer_page(session, projet, "31", "Porte", S01, type_="implantation", echelle="1:5", vue="porte")
    ajouter_objet(session, page, "decoupe", 20, 50, largeur=22.5, forme="ronde")
    m = creer_macro(session, page, "percage-22", (10, 40, 100, 100))
    objets = m["variantes"][0]["objets_implantation"]
    assert objets == [{"type": "decoupe", "designation": "D1", "x": 10, "y": 10, "largeur": 22.5, "hauteur": 22.5, "forme": "ronde"}]
    ecrire_macro(copie_demo / "bibliotheque" / "macros" / "copies.yaml", m)
    _recharger(session, profil, copie_demo)
    p2 = creer_page(session, projet, "32", "Porte 2", S01, type_="implantation", vue="porte")
    inserer_macro(session, p2, "percage-22", 0, 200)
    (d,) = p2.objets_implantation
    assert (d.designation, d.proprietes, d.largeur) == ("D2", {"forme": "ronde"}, 22.5)


def test_droits_et_verrous(pu, session):
    """Les usinages se lisent sans verrou ; régler une découpe écrit la page : refusé si le projet est verrouillé."""
    from tableau.db.verrous import ErreurVerrou, prendre

    d = ajouter_objet(session, pu["porte"], "decoupe", 250, 600, largeur=40, hauteur=40)
    session.commit()
    prendre(session, pu["projet"], "autre")
    session.commit()
    assert lire(session, pu["porte"])["pieces"]
    with pytest.raises(ErreurVerrou):
        regler_decoupe(session, d, "ronde")
        session.flush()
    session.rollback()
