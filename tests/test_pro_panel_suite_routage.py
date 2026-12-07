"""Pro Panel, suite (routage), comme EPLAN Pro Panel : passages de câblage (Verdrahtungsdurchbrüche : nœuds du réseau
de routage, capacité, remplissage, longueur supplémentaire, découpe de leur pièce), tracés imposés des connexions et des
câbles (Verlegestreckenvorgabe : porteurs à traverser dans l'ordre, tracé figé), rayons de courbure (longueur, passage
trop serré), découpes de remplacement des profilés hors des zones interdites (Ersatzdurchbruch) et exceptions de perçage
d'une machine (Bohrausnahmen) ; API, ligne de commande, scène 3D, macros, instantané (SQLite et PostgreSQL)."""

from __future__ import annotations

import csv
import io
import math

import pytest

from tableau.db.depot import ErreurDepot
from tableau.db.depot_3d import construire, scene
from tableau.db.depot_implantation import ajouter_objet, deplacer, regler_passage, supprimer
from tableau.db.depot_routage import (
    controler_routage,
    courbures,
    effacer_trace,
    etat,
    imposer_trace,
    jonctions,
    lire_traces,
    porteurs,
    router,
)
from tableau.db.depot_usinage import calculer, controles, pour_machine
from tableau.exports.usinage import exporter_csv, exporter_dxf
from tableau.regles import CATALOGUE

from .test_pro_panel_routage import A1, G1P, X11, _appareil, _fil
from .test_pro_panel_routage import _implantation as _implantation_routage
from .test_pro_panel_usinage import _implantation as _implantation_usinage
from .test_schemas import _schema, projet_demo


@pytest.fixture
def pr(session):
    projet = projet_demo(session)
    s = _schema(session, projet)
    return {"projet": projet, **s, **_implantation_routage(session, projet)}


@pytest.fixture
def pu(session):
    projet = projet_demo(session)
    return {"projet": projet, **_implantation_usinage(session, projet)}


def _derriere(session, pr):
    """G3 retirée : G1 et G2 ne se touchent plus. Deux passages de câblage, PC1 dans G2 et PC2 dans G1, et un chemin de
    routage C1 derrière la plaque (z -25) qui va de l'un à l'autre : le seul chemin entre G2 et G1."""
    face = pr["face"]
    supprimer(session, pr["g3"])
    pc1 = ajouter_objet(session, face, "passage", 300, 310, largeur=60, hauteur=20)
    pc2 = ajouter_objet(session, face, "passage", 300, 60, largeur=60, hauteur=20)
    c1 = ajouter_objet(session, face, "chemin", 327, 70, longueur=250, vertical=True)
    from tableau.db.depot_implantation import regler_chemin

    regler_chemin(session, c1, z=-25)
    session.flush()
    return pc1, pc2, c1


# --- passages de câblage -------------------------------------------------------------------------------------------


def test_passage_de_cablage_dans_le_reseau(pr, session):
    face = pr["face"]
    assert _fil(router(session, face), G1P, A1)["chemin"] == "G2;G3;G1"
    pc1, pc2, _c1 = _derriere(session, pr)
    assert (pc1.designation, pc1.type, pc1.largeur, pc1.hauteur) == ("PC1", "passage", 60, 20)
    m = construire(session, face)
    assert [(x.nom, x.z, x.z2, x.capacite) for x in m.passages] == [("PC1", 34.5, -25.5, 1200), ("PC2", 34.5, -25.5, 1200)]
    ps = porteurs(m)
    liens = {(ps[i].designation, ps[k].designation) for i, k, *_ in jonctions(ps, 5)}
    assert {("G1", "PC2"), ("G2", "PC1"), ("C1", "PC1"), ("C1", "PC2")} <= liens
    assert not {("G1", "C1"), ("G2", "C1")} & liens  # le chemin de derrière ne touche les goulottes que par les passages
    r = router(session, face)
    f = _fil(r, G1P, A1)
    assert f["statut"] == "route" and f["chemin"] == "G2;PC1;C1;PC2;G1"
    # Longueur supplémentaire de chaque passage traversé (2 mm, réglage du standard, comme EPLAN).
    assert f["passages"] == ["PC1", "PC2"] and f["longueur_passages"] == 4
    assert f["longueur"] == round(f["longueur_reseau"] + 200 + 4)
    # Remplissage du passage : sa capacité (largeur × hauteur à défaut).
    x = next(x for x in r.remplissage if x["designation"] == "PC1")
    assert x["type"] == "passage" and x["fils"] >= 1 and x["section_utile"] == 1200 and x["taux"] is not None
    # Réglages du passage : capacité, longueur supplémentaire propre.
    regler_passage(session, pc1, capacite=5, longueur_supplementaire=10)
    assert etat(session, face)[1]  # le réseau a changé : routage périmé
    r = router(session, face)
    f = _fil(r, G1P, A1)
    assert f["longueur_passages"] == 12
    assert any(c.regle == "implantation.remplissage" and "PC1" in c.message for c in controler_routage(session, pr["projet"]))
    with pytest.raises(ErreurDepot, match="positif"):
        regler_passage(session, pc1, capacite=0)
    with pytest.raises(ErreurDepot, match="même profondeur"):
        regler_passage(session, pc1, z=10, z2=10)


def test_passage_usinage_et_rendu(pr, session):
    pc1, pc2, _c1 = _derriere(session, pr)
    r = calculer(session, pr["face"])
    p1 = next(p for p in r.pieces if p.code == "P1")
    decoupes = [u for u in p1.usinages if u.passage]
    assert [(u.type, u.source, u.largeur, u.hauteur, u.x, u.y) for u in decoupes] == [
        ("decoupe_rectangulaire", "PC1", 60, 20, 295, 445), ("decoupe_rectangulaire", "PC2", 60, 20, 295, 695)]
    lignes = list(csv.DictReader(io.StringIO(exporter_csv(r, "P1").decode()), delimiter=";"))
    assert {x["source"] for x in lignes if x["type"] == "decoupe_rectangulaire"} >= {"PC1", "PC2"}
    assert b"DECOUPES" in exporter_dxf(r, "P1")
    from .test_pro_panel_finitions import rendre_page

    svg = rendre_page(session, pr["face"])
    assert 'class="passage"' in svg and 'data-objet="passage"' in svg
    s = scene(session, pr["face"])
    assert [x["nom"] for x in s["passages"]] == ["PC1", "PC2"] and s["passages"][0]["couleur"].startswith("#")
    # Un passage relié à rien est signalé (en ligne, comme un chemin de routage isolé).
    from tableau.db.depot_3d import controler_lieu

    ajouter_objet(session, pr["face"], "passage", 400, 600, largeur=30, hauteur=30)
    assert [c.message for c in controler_lieu(session, pr["face"]) if c.regle == "implantation.chemin"] == [
        "passage de câblage PC3 relié à aucune goulotte ni à aucun chemin"]
    from tableau.db.depot_schemas import creer_page

    porte = creer_page(session, pr["projet"], "32", "Porte", "=A1+S01", type_="implantation", vue="porte")
    with pytest.raises(ErreurDepot, match="vue de face"):
        ajouter_objet(session, porte, "passage", 10, 10)


def test_passage_porte_par_un_gabarit(pr, session):
    """Une découpe `passage: true` du gabarit d'un article (peigne de câblage, plaque de passage) est aussi un passage."""
    from tableau.bibliotheque.schema import Percage

    with pytest.raises(ValueError, match="une découpe seulement"):
        Percage.model_validate({"usinages": [{"type": "trou", "diametre": 4, "passage": True}]})
    art = _appareil(pr["projet"], "-K1").principales[0].articles[0].article
    art.percage = Percage.model_validate({"usinages": [{"type": "decoupe_rectangulaire", "x": 22, "y": 40, "largeur": 20,
                                                        "hauteur": 10, "passage": True}]}).model_dump()
    session.flush()
    m = construire(session, pr["face"])
    (x,) = m.passages
    assert x.nom == "-K1/1" and (x.largeur, x.hauteur, x.capacite) == (20, 10, 200)


# --- tracés imposés ------------------------------------------------------------------------------------------------


def test_trace_impose(pr, session):
    face, p = pr["face"], pr["projet"]
    ajouter_objet(session, face, "chemin", 227, 90, longueur=210, vertical=True)  # C1 : raccourci entre G1 et G2
    cle = f"{G1P}|{A1}"
    assert _fil(router(session, face), G1P, A1)["chemin"] == "G2;C1;G1"
    # Imposé par G3 : le routage le respecte, même plus long.
    imposer_trace(session, face, cle, "G3")
    assert etat(session, face)[1]  # périmé jusqu'au prochain routage
    assert lire_traces(session, face) == [{"cle": cle, "passages": ["G3"], "fige": False, "porteurs": None, "cable": False,
                                          "dessine": False}]
    f = _fil(router(session, face), G1P, A1)
    assert f["chemin"] == "G2;G3;G1" and f["trace"] == {"passages": ["G3"], "fige": False}
    assert not etat(session, face)[1]
    # Refus : connexion inconnue, porteur inconnu.
    with pytest.raises(ErreurDepot, match="ni une connexion"):
        imposer_trace(session, face, "=A1-X|=A1-Y", "G1")
    with pytest.raises(ErreurDepot, match="G9 absent du réseau"):
        imposer_trace(session, face, cle, ["G9"])
    # G3 retirée : le tracé imposé ne peut plus être tenu (signalé), le fil n'est pas routé ailleurs.
    supprimer(session, pr["g3"])
    f = _fil(router(session, face), G1P, A1)
    assert (f["statut"], f["raison"], f["manque"]) == ("trace_impossible", "inconnu", "G3")
    c = [x for x in controler_routage(session, p) if x.regle == "implantation.trace_impose"]
    assert c and "tracé imposé par G3, absent du réseau de routage" in c[0].message
    assert c[0].texte("de").endswith("Verlegestreckenvorgabe über G3, nicht im Routingpfadnetz")
    # Imposé dans l'ordre inverse (G1 puis G2, pour un fil qui part de G2 et finit dans G1) : sans demi-tour, aucun
    # chemin ne le tient (recette n° 5 : avant, le fil faisait des allers-retours G2 → G1 → G2 → G1).
    imposer_trace(session, face, cle, "G1;G2")
    f = _fil(router(session, face), G1P, A1)
    assert (f["statut"], f["raison"]) == ("trace_impossible", "sans_chemin")
    # Retiré : le plus court chemin reprend.
    assert effacer_trace(session, face, cle) and lire_traces(session, face) == []
    assert _fil(router(session, face), G1P, A1)["chemin"] == "G2;C1;G1"


def test_trace_fige(pr, session):
    face = pr["face"]
    cle = f"{A1}|{X11}"
    with pytest.raises(ErreurDepot, match="doit d'abord être routé"):
        imposer_trace(session, face, cle, fige=True)
    r = router(session, face)
    avant = _fil(r, A1, X11)
    imposer_trace(session, face, cle, fige=True)
    (t,) = lire_traces(session, face)
    assert t["fige"] and t["porteurs"] == ["G1"]
    # Un chemin plus court posé ensuite : le tracé figé est gardé tel quel.
    ajouter_objet(session, face, "chemin", 150, 150, longueur=400)
    f = _fil(router(session, face), A1, X11)
    assert (f["points"], f["chemin"], f["longueur"]) == (avant["points"], "G1", avant["longueur"])
    assert f["trace"]["fige"]
    # Un bout déplacé : le tracé figé ne tient plus.
    q = next(q for q in face.placements_implantation if q.fonction.appareil.identifiant == "-K1")
    deplacer(session, q, q.x + 20, q.y)
    f = _fil(router(session, face), A1, X11)
    assert (f["statut"], f["raison"]) == ("trace_impossible", "fige")
    assert any("tracé figé, mais un bout a bougé" in c.message for c in controler_routage(session, pr["projet"]))


# --- rayons de courbure --------------------------------------------------------------------------------------------


def test_courbures_unitaires():
    # Équerre de 90° : raccourci (2 − π/2) r ; segment trop court pour l'arc : trop serré.
    k = courbures([(0, 0, 0), (100, 0, 0), (100, 100, 0)], 10)
    assert k["coudes"] == 1 and k["raccourci"] == round((2 - math.pi / 2) * 10, 1) and k["serres"] == []
    k = courbures([(0, 0, 0), (100, 0, 0), (100, 15, 0), (200, 15, 0)], 10)  # deux coudes à 15 mm : 2 × 10 > 15
    assert k["coudes"] == 2 and k["serres"] == ["raccordement"]
    assert courbures([(0, 0, 0), (100, 0, 0)], 10)["coudes"] == 0
    assert courbures([(0, 0, 0), (1, 0, 0), (1, 1, 0)], None) == {"coudes": 0, "raccourci": 0.0, "serres": []}


def test_rayon_de_courbure_au_routage(pr, session):
    face, p = pr["face"], pr["projet"]
    r = router(session, face)
    f0 = _fil(r, A1, X11)
    assert "rayon_courbure" not in f0  # sans rayon (standard : rayon_facteur 0, comme EPLAN sans propriété d'article)
    r = router(session, face, rayon_facteur=4)
    f = _fil(r, A1, X11)
    assert f["rayon_courbure"] == round(4 * f["diametre"], 1) and f["coudes"] >= 2
    assert f["longueur"] == f0["longueur"]  # pas dans la longueur sans le réglage
    r = router(session, face, rayon_facteur=4, courbure_longueur=True)
    f = _fil(r, A1, X11)
    assert f["raccourci_courbure"] > 0 and abs(f["longueur"] - (f0["longueur"] - f["raccourci_courbure"])) <= 1
    assert r.parametres["courbure_longueur"] is True
    # Rayon démesuré : passage trop serré, signalé.
    router(session, face, rayon_facteur=40)
    c = [x for x in controler_routage(session, p) if x.regle == "implantation.rayon_courbure"]
    assert c and "rayon de courbure minimal de 132 mm non tenu" in c[0].message


# --- découpes de remplacement, exceptions de perçage ---------------------------------------------------------------------


def test_decoupe_de_remplacement_d_un_profile(pu, session):
    """Un taraudage du rail R1 (M5 à 25 mm des bouts, 250 mm au plus entre deux : x 125, 300, 475 sur la page) dans une zone
    interdite est déplacé le long du rail juste hors de la zone (Ersatzdurchbruch d'EPLAN)."""
    face = pu["face"]
    ajouter_objet(session, face, "zone_interdite", 290, 180, largeur=30, hauteur=30)
    r = calculer(session, face)
    p1 = next(p for p in r.pieces if p.code == "P1")
    taraudages = sorted((u for u in p1.usinages if u.source == "R1"), key=lambda u: u.x)
    assert [u.x for u in taraudages] == [90, 252.4, 440]
    deplace = taraudages[1]
    assert deplace.remplace == {"motif": "zone", "zone": "Z1", "x": 265, "y": 570}
    assert not [c for c in controles(r) if c.regle == "implantation.usinage_zone_interdite"]
    lignes = list(csv.DictReader(io.StringIO(exporter_csv(r, "P1").decode()), delimiter=";"))
    assert next(x for x in lignes if x["x"] == "252.4")["remplace"] == "zone Z1 @ 265 570"
    # Le gabarit l'interdit (`ersatz: false`) : l'usinage reste, le contrôle le signale.
    rail = pu["rail"]
    rail.article.percage = {**rail.article.percage, "ersatz": False}
    session.flush()
    r = calculer(session, face)
    assert [c for c in controles(r) if c.regle == "implantation.usinage_zone_interdite"]


def test_exceptions_de_percage_d_une_machine(pu, session):
    r = calculer(session, pu["face"])
    st = pour_machine(r, "steinhauer")  # profil de démo : taraudage M5 → sous-programme 1105
    m5 = [u for u in next(p for p in st.pieces if p.code == "P1").usinages if u.filetage == "M5"]
    assert m5 and all(u.programme == "1105" and u.remplace["machine"] == "steinhauer" for u in m5)
    assert all(u.programme is None for p in r.pieces for u in p.usinages)  # l'original reste
    assert b"PROGRAMME_1105" in exporter_dxf(st, "P1")
    lignes = list(csv.DictReader(io.StringIO(exporter_csv(st, "P1").decode()), delimiter=";"))
    assert {x["programme"] for x in lignes if x["filetage"] == "M5"} == {"1105"}
    assert next(x for x in lignes if x["filetage"] == "M5")["remplace"] == "machine steinhauer : taraudage M5"
    # Perforex : un trou de 5,5 (rivets de la goulotte) percé à 6.
    pf = pour_machine(r, "perforex")
    trous = [u for p in pf.pieces for u in p.usinages if u.type == "trou" and u.source == "G1"]
    assert trous and {u.diametre for u in trous} == {6} and trous[0].remplace["cote"] == "Ø 5.5"
    with pytest.raises(ErreurDepot, match="inconnue du standard"):
        pour_machine(r, "kiesling")
    from tableau.standard.schema import ExceptionPercage

    with pytest.raises(ValueError, match="l'un des deux"):
        ExceptionPercage.model_validate({"type": "trou", "diametre": 5})


# --- catalogue, API, ligne de commande, macros, instantané --------------------------------------------------------------


def test_regles_au_catalogue():
    assert {"implantation.trace_impose", "implantation.rayon_courbure"} <= CATALOGUE.keys()
    from tableau.constats import msg

    assert msg("implantation.rayon_courbure", quoi="a → b", mm="12", ou="G1").texte("de") == \
        "a → b: minimaler Biegeradius von 12 mm unterschritten (G1)"


def _base_fichier(fabrique, url_base):
    from tableau.db.base import ouvrir_session
    
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        projet = projet_demo(s)
        _schema(s, projet)
        x = _implantation_routage(s, projet)
        s.commit()
        return url, str(x["face"].id)


def test_api(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app

    url, face = _base_fichier(fabrique, url_base)
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    r = c.post(f"/pages/{face}/objets_implantation", json={"type": "passage", "x": 300, "y": 310, "largeur": 60, "hauteur": 20,
                                                         "capacite": 900, "longueur_supplementaire": 3})
    assert r.status_code == 200 and r.json()["designation"] == "PC1"
    pc = r.json()["id"]
    o = next(x for x in c.get(f"/pages/{face}/implantation").json()["objets"] if x["id"] == pc)
    assert (o["type"], o["capacite"], o["longueur_supplementaire"], o["z"], o["z2"]) == ("passage", 900, 3, 30, -30)
    assert c.patch(f"/objets_implantation/{pc}", json={"z2": -40}).status_code == 200
    assert c.patch(f"/objets_implantation/{pc}", json={"capacite": -1}).status_code == 422
    assert c.post(f"/pages/{face}/routage", json={"rayon_facteur": 4}).status_code == 200
    cle = f"{G1P}|{A1}"
    r = c.put(f"/pages/{face}/routage/traces", json={"cle": cle, "passages": "G3"})
    assert r.status_code == 200 and r.json()["etat"] == "perime" and r.json()["traces"][0]["passages"] == ["G3"]
    assert c.get(f"/pages/{face}/routage/traces").json()[0]["cle"] == cle
    assert c.put(f"/pages/{face}/routage/traces", json={"cle": cle, "passages": "G9"}).status_code == 422
    d = c.post(f"/pages/{face}/routage", json={}).json()
    f = next(x for x in d["liste"] if x["cle"] == cle)
    assert f["chemin"] == "G2;G3;G1" and f["trace"]["passages"] == ["G3"]
    assert any(x["designation"] == "PC1" for x in d["remplissage"])
    assert c.delete(f"/pages/{face}/routage/traces", params={"cle": cle}).status_code == 200
    assert c.delete(f"/pages/{face}/routage/traces", params={"cle": cle}).status_code == 404
    u = c.get(f"/pages/{face}/usinages", params={"machine": "steinhauer"}).json()
    assert u["machine"] == "steinhauer" and "perforex" in u["machines"]
    csv_ = c.get(f"/pages/{face}/usinages.csv", params={"machine": "steinhauer"})
    assert csv_.status_code == 200 and "1105" in csv_.text and "remplace;programme" in csv_.text.splitlines()[0]
    assert c.get(f"/pages/{face}/usinages.csv", params={"machine": "x"}).status_code == 422
    assert c.get(f"/pages/{face}/3d").json()["passages"][0]["nom"] == "PC1"


def test_cli(fabrique, url_base, tmp_path, capsys):
    from tableau.cli import main

    url, _face = _base_fichier(fabrique, url_base)
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "implantation", "objet", "demo", "P1", "31", "passage", "300", "310", "--largeur", "60", "--hauteur", "20",
                 "--capacite", "800"]) == 0
    assert main([*db, "implantation", "passage", "demo", "P1", "31", "PC1", "--longueur-supplementaire", "5"]) == 0
    sortie = capsys.readouterr().out
    assert "passage de câblage PC1 : 60 × 20 mm, z 30 → -30 mm, capacité 800 mm², longueur supplémentaire 5 mm" in sortie
    assert main([*db, "implantation", "trace", "demo", "P1", "31", f"{G1P}|{A1}", "--par", "G3"]) == 0
    assert f"{G1P}|{A1} : par G3" in capsys.readouterr().out
    assert main(["--db", url, "implantation", "trace", "demo", "P1", "31"]) == 0  # lecture : sans --acteur
    assert main([*db, "implantation", "router", "demo", "P1", "31", "--rayon-facteur", "4", "--courbure-longueur"]) == 0
    sortie = capsys.readouterr().out
    assert "tracé imposé G3" in sortie and "coude(s)" in sortie
    assert main([*db, "implantation", "trace", "demo", "P1", "31", f"{G1P}|{A1}", "--retirer"]) == 0
    assert "aucun tracé imposé" in capsys.readouterr().out
    fichier = tmp_path / "u.csv"
    assert main(["--db", url, "implantation", "usinages", "demo", "P1", "31", "--machine", "steinhauer", "--csv", str(fichier)]) == 0
    assert "PC1" in fichier.read_text()


def test_echange_xml(pr, session):
    """Passages de câblage (objet d'implantation et ses propriétés) et tracés imposés passent par l'échange XML."""
    from tableau.db.depot_projets import projet_par_code
    from tableau.db.depot_xml import importer_xml
    from tableau.exports.xml_projet import exporter_xml

    face, p = pr["face"], pr["projet"]
    pc = ajouter_objet(session, face, "passage", 300, 310, largeur=60, hauteur=20)
    regler_passage(session, pc, capacite=700)
    router(session, face)
    imposer_trace(session, face, f"{A1}|{X11}", fige=True)
    imposer_trace(session, face, f"{G1P}|{A1}", "G3")
    session.flush()
    xml = exporter_xml(session, p)
    assert b"<traces-routage>" in xml and b'type="passage"' in xml
    r = importer_xml(session, xml, "COPIE")
    assert r["ecrit"] and r["constats"] == []
    session.flush()
    q = projet_par_code(session, p.profil, "COPIE")
    from tableau.db.depot_implantation import pages_implantation

    copie = next(pg for pg in pages_implantation(session, q) if pg.numero == "31")
    traces = lire_traces(session, copie)
    assert sorted((t["cle"], t["passages"], t["fige"]) for t in traces) == sorted([
        (f"{A1}|{X11}", [], True), (f"{G1P}|{A1}", ["G3"], False)])
    assert next(o for o in copie.objets_implantation if o.type == "passage").proprietes == {"capacite": 700}
    f = _fil(router(session, copie), G1P, A1)
    assert f["chemin"] == "G2;G3;G1"


def test_echange_xml_garde_les_reglages_du_routage(pr, session):
    """Revue 21/11 b (basse) : les réglages du routage d'un lieu (surcharges du dialogue « Router les fils ») passent
    par l'échange XML ; le résultat se recalcule (périmé à l'import), le relancer reprend les mêmes réglages."""
    from tableau.db.depot_implantation import pages_implantation
    from tableau.db.depot_projets import projet_par_code
    from tableau.db.depot_routage import router_de_nouveau
    from tableau.db.depot_xml import importer_xml
    from tableau.exports.xml_projet import exporter_xml

    face, p = pr["face"], pr["projet"]
    r = router(session, face, reserve=77, longueur_supplementaire=11)
    session.flush()
    xml = exporter_xml(session, p)
    assert b"<routages>" in xml
    assert importer_xml(session, xml, "COPIE")["ecrit"]
    session.flush()
    copie = next(pg for pg in pages_implantation(session, projet_par_code(session, p.profil, "COPIE")) if pg.numero == "31")
    rc, perime = etat(session, copie)
    assert rc is not None and perime and rc.fils == []
    assert rc.parametres["surcharges"] == ["longueur_supplementaire", "reserve"] and rc.parametres["reserve"] == 77
    refait = router_de_nouveau(session, copie)
    assert refait.parametres == r.parametres and not etat(session, copie)[1]
    assert exporter_xml(session, projet_par_code(session, p.profil, "COPIE")).count(b"<routage ") == 1


def test_macro_et_instantane_d_un_passage(pr, session):
    from tableau.db.depot_macros import creer_macro
    from tableau.db.instantane import instantane

    pc = ajouter_objet(session, pr["face"], "passage", 300, 310, largeur=60, hauteur=20)
    regler_passage(session, pc, capacite=500, z2=-40)
    session.flush()
    m = creer_macro(session, pr["face"], "passage", (290, 300, 400, 350))
    objets = m["variantes"][0]["objets_implantation"]
    assert any(o["type"] == "passage" and o.get("capacite") == 500 and o.get("z2") == -40 for o in objets)
    i = instantane(session, pr["projet"])
    assert any("PC1/passage" in o and "capacite=500" in o for x in i["pages"].values() for o in x.get("objets_implantation", []))
