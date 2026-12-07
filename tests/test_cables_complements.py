"""Câbles, compléments comme EPLAN : rôle des conducteurs (type de potentiel N, PE…), ordre d'affectation,
blindage dessiné avec son point de blindage, câbles confectionnés (fiches de l'article, brochage des
conducteurs, nomenclature), bibliothèque, API, ligne de commande, rendu, XML et instantané."""

from __future__ import annotations

import pytest

from tableau.bibliotheque.controle import verifier_bibliotheque
from tableau.bibliotheque.lecture import lire_bibliotheque
from tableau.constats import Gravite
from tableau.db.depot import ErreurDepot
from tableau.db.depot_cables import (
    affecter_conducteur,
    affecter_conducteurs,
    conducteur_par_designation,
    conducteurs_de,
    creer_cable,
    lire_cable,
    modifier_cable,
    poser_blindage,
    poser_cable,
    regler_blindage,
    role_conducteur,
)
from tableau.db.depot_projets import ajouter_bornes, supprimer_appareil
from tableau.db.depot_schemas import calculer_schema, creer_page, definir_potentiel, placer, supprimer

from .test_bibliotheque import _modifier
from .test_cables import B, S01, X, _fonction, _regles, _scene


@pytest.fixture
def scene(session):
    return _scene(session)


# --- rôles des conducteurs ------------------------------------------------------------------------


def test_roles_depuis_l_article(scene, session):
    w1 = creer_cable(session, scene["projet"], "acme:CBL-5G1.5", "-W1", "=A1")
    assert {f.designation: role_conducteur(f, {"GNYE"}) for f in conducteurs_de(w1)} == {
        "BK": None, "BN": None, "GY": None, "BU": "N", "GNYE": "PE"}
    w3 = creer_cable(session, scene["projet"], "acme:CBL-4X0.5-CY", "-W3", "=A1")
    assert role_conducteur(conducteur_par_designation(w3, "SH"), {"GNYE"}) == "SH"
    w2 = creer_cable(session, scene["projet"], "acme:CBL-7G0.75-NR", "-W2", "=A1")
    assert role_conducteur(conducteur_par_designation(w2, "GNYE"), {"GNYE"}) == "PE"  # vert-jaune sans rôle : PE


def test_affectation_selon_le_role(scene, session):
    """Le conducteur bleu (rôle N) va à la connexion N, et à elle seule ; une connexion N prend un conducteur
    sans rôle quand le câble n'a pas de conducteur N."""
    p, page = scene["projet"], scene["page"]
    w1 = creer_cable(session, p, "acme:CBL-5G1.5", "-W1", "=A1")
    poser_cable(session, page, w1, 50, 115, 110, 105)
    assert [(a.conducteur.designation, a.texte.split(" → ")[0]) for a in affecter_conducteurs(session, w1)] == [
        ("BK", X[0]), ("BN", X[1]), ("GY", X[2]), ("BU", X[3]), ("GNYE", X[4])]
    assert _regles(calculer_schema(session, p).constats) == []
    # À la main : le bleu hors du N, une autre couleur sur le N alors que le câble a son bleu.
    affecter_conducteur(session, conducteur_par_designation(w1, "BU"), X[0], B[0])
    affecter_conducteur(session, conducteur_par_designation(w1, "BK"), X[3], B[3])
    sc = calculer_schema(session, p)
    roles = [c for c in sc.constats if c.regle == "cable.role"]
    assert sorted((c.objet, c.gravite) for c in roles) == [(f"{X[0]} → {B[0]}", Gravite.AVERTISSEMENT),
                                                          (f"{X[3]} → {B[3]}", Gravite.AVERTISSEMENT)]
    assert any("réservé au N" in c.message for c in roles)
    # Un câble sans conducteur N : la connexion N prend un conducteur sans rôle.
    supprimer(session, w1.fonctions[0].definitions_cable[0])
    supprimer_appareil(session, w1)
    w2 = creer_cable(session, p, "acme:CBL-7G0.75-NR", "-W2", "=A1")
    poser_cable(session, page, w2, 50, 115, 110, 105)
    assert [a.conducteur.designation for a in affecter_conducteurs(session, w2)] == ["1", "2", "3", "4", "GNYE"]
    assert _regles(calculer_schema(session, p).constats) == []


def test_ordre_d_affectation(scene, session):
    """`source` (défaut, comme EPLAN) : l'ordre des bornes de l'appareil source ; `trait` : le sens du tracé."""
    p, page = scene["projet"], scene["page"]
    w2 = creer_cable(session, p, "acme:CBL-7G0.75-NR", "-W2", "=A1", ordre="trait")
    poser_cable(session, page, w2, 110, 105, 50, 115)  # tracé de droite à gauche
    assert lire_cable(session, w2)["ordre_affectation"] == "trait"
    assert [(a.conducteur.designation, a.texte.split(" → ")[0]) for a in affecter_conducteurs(session, w2)] == [
        ("GNYE", X[4]), ("1", X[3]), ("2", X[2]), ("3", X[1]), ("4", X[0])]
    poses = affecter_conducteurs(session, w2, "tout", ordre="source")
    assert [(a.conducteur.designation, a.texte.split(" → ")[0]) for a in poses] == [
        ("1", X[0]), ("2", X[1]), ("3", X[2]), ("4", X[3]), ("GNYE", X[4])]
    modifier_cable(session, w2, "source")
    assert w2.proprietes["ordre_affectation"] == "source"
    with pytest.raises(ErreurDepot, match="ordre"):
        modifier_cable(session, w2, "hasard")
    with pytest.raises(ErreurDepot, match="ordre"):
        affecter_conducteurs(session, w2, ordre="hasard")


# --- blindage dessiné ------------------------------------------------------------------------------


def _blindee(scene, session):
    """Câble blindé -W3 dont le symbole de blindage coupe les cinq liaisons ; son point de blindage, au bout
    droit, regarde vers le haut une borne de terre -X1:6 posée à droite."""
    p, page, x1 = scene["projet"], scene["page"], scene["x1"]
    ajouter_bornes(session, x1, "acme:TB-2.5-PE", 1)                      # -X1:6
    placer(session, page, _fonction(x1, "etage", "6"), 117.5, 60)       # bas en (120, 70)
    w3 = creer_cable(session, p, "acme:CBL-4X0.5-CY", "-W3", "=A1")
    b = poser_blindage(session, page, w3, 55, 125, 120, 125, "fin", "haut")
    return w3, b


def test_blindage_dessine(scene, session):
    p, page = scene["projet"], scene["page"]
    w3, b = _blindee(scene, session)
    sh = conducteur_par_designation(w3, "SH")
    assert b.fonction is sh and [pt.marquage for pt in sh.points] == ["SH"] and b.point == (120, 125)
    sc = calculer_schema(session, p)
    cc = sc.cables[w3.id]
    assert [c.a.designation for c in cc.coupees] == X  # le blindage coupe les liaisons : elles sont au câble
    c = cc.blindes[sh.id][0]
    assert {c.a.designation, c.b.designation} == {"=A1-W3:SH", "=A1+S01-X1:6"} and (c.cable, c.conducteur) == ("=A1-W3", "SH")
    assert cc.bouts(c)[0].designation == "=A1-W3:SH"
    assert cc.appareils("source") == ["=A1+S01-X1"] and cc.appareils("cible") == ["=A1+FELD-B1"]  # sans la liaison du blindage
    # La borne de terre n'est pas au PE : signalé ; un point de définition PE sur la liaison du blindage, plus rien.
    assert ("cable.blindage", c.texte) in _regles(sc.constats)
    definir_potentiel(session, page, 120, 100, nom="PE", nature="AC", role="PE")
    sc = calculer_schema(session, p)
    assert not [x for x in sc.constats if x.regle == "cable.blindage"]
    # Les conducteurs s'affectent, le blindage n'est pas affecté à la main.
    assert [a.conducteur.designation for a in affecter_conducteurs(session, w3)] == ["BN", "WH", "GN", "YE"]
    x = lire_cable(session, w3)
    ligne = next(k for k in x["conducteurs"] if k["designation"] == "SH")
    assert ligne["dessine"] and ligne["affecte"] and ligne["connexion"]["de"] == "=A1-W3:SH"
    assert x["blindages"][0] | {"id": None, "page": None} == {"id": None, "page": None, "conducteur": "SH", "nom_page": f"{S01}/1",
                                                            "x1": 55, "y1": 125, "x2": 120, "y2": 125, "raccord": "fin",
                                                            "direction": "haut"}
    with pytest.raises(ErreurDepot, match="point de blindage"):
        affecter_conducteur(session, sh, X[0], B[0])
    # Sans point de blindage : le blindage n'est plus raccordé, il s'affecte à la main.
    regler_blindage(session, b, None)
    sc = calculer_schema(session, p)
    assert sh.id not in sc.cables[w3.id].blindes
    regler_blindage(session, b, "fin", "haut")
    supprimer(session, scene["x1"].fonctions[-1].placements[0])  # la borne de terre retirée : point non raccordé
    assert ("cable.blindage", f"{S01}/1.3") in _regles(calculer_schema(session, p).constats)
    with pytest.raises(ErreurDepot, match="pas de blindage"):
        poser_blindage(session, page, creer_cable(session, p, "acme:CBL-5G1.5", "-W1", "=A1"), 55, 130, 120, 130)
    with pytest.raises(ErreurDepot, match="raccord"):
        regler_blindage(session, b, "milieu")
    with pytest.raises(ErreurDepot, match="direction"):
        regler_blindage(session, b, direction="nord")


def test_rendu_du_blindage(scene, session):
    import io

    import ezdxf

    from tableau.exports.dxf import exporter_dxf_page
    from tableau.schemas.rendu import rendre_page

    p, page = scene["projet"], scene["page"]
    w3, b = _blindee(scene, session)
    svg = rendre_page(page, calculer_schema(session, p), editeur=True)
    assert f'data-type="blindage" data-id="{b.id}" data-x="55" data-y="125" data-x2="120" data-y2="125"' in svg
    assert 'data-raccord="fin" data-direction="haut"' in svg
    assert '<ellipse class="blindage" cx="87.5" cy="125" rx="32.5" ry="1.5"' in svg
    assert '<circle class="point-blindage" data-port="blindage" cx="120" cy="125"' in svg and ">=A1-W3:SH</text>" in svg
    doc = ezdxf.read(io.StringIO(exporter_dxf_page(session, page).decode("cp1252")))
    calques = {e.dxf.layer for e in doc.modelspace() if e.dxftype() in ("ELLIPSE", "CIRCLE", "SPLINE", "LWPOLYLINE", "POLYLINE")}
    assert "CABLES" in calques


# --- câble confectionné ----------------------------------------------------------------------------


def _confectionne(scene, session, croise=False):
    """Câble confectionné -W4 (M12, 2 m) sur une page 2 : broches femelles de -X1 (=A1) en haut, broches mâles de
    -X2 en bas, quatre liaisons verticales coupées par le trait. `croise` : -X2 posée à l'envers (4 à 1)."""
    p = scene["projet"]
    w4 = creer_cable(session, p, "acme:CBL-M12-4-2M", "-W4", "=A1")
    page = creer_page(session, p, "2", "Câble confectionné", S01)
    fiches = {f.fiche_cable: f for f in w4.fiches_cable}
    for i in range(4):
        placer(session, page, _fonction(fiches["X1"], str(i + 1)), 57.5 + 10 * i, 60)                   # port en (60 + 10 i, 70)
        placer(session, page, _fonction(fiches["X2"], str(4 - i if croise else i + 1)), 57.5 + 10 * i, 140)  # port en (…, 140)
    poser_cable(session, page, w4, 50, 105, 100, 100)
    return w4, fiches, page


def test_cable_confectionne(scene, session):
    p = scene["projet"]
    w4, fiches, page = _confectionne(scene, session)
    assert w4.proprietes == {"longueur": 2.0}  # longueur de l'article
    assert {k: (f.repere, f.cable is w4) for k, f in fiches.items()} == {"X1": ("=A1-W4-X1", True), "X2": ("=A1-W4-X2", True)}
    assert [(f.designation, f.proprietes["debut"], f.proprietes["fin"]) for f in conducteurs_de(w4)] == [
        ("BN", "X1:1", "X2:1"), ("WH", "X1:2", "X2:2"), ("BU", "X1:3", "X2:3"), ("BK", "X1:4", "X2:4")]
    assert [(a.conducteur.designation, a.texte) for a in affecter_conducteurs(session, w4)] == [
        (c, f"=A1-W4-X1:{i} → =A1-W4-X2:{i}") for i, c in enumerate(("BN", "WH", "BU", "BK"), 1)]
    assert _regles(calculer_schema(session, p).constats) == []
    x = lire_cable(session, w4)
    assert x["confectionne"] and [(f["nom"], f["repere"], f["article"]) for f in x["fiches"]] == [
        ("X1", "=A1-W4-X1", "acme:CON-M12-4F-C"), ("X2", "=A1-W4-X2", "acme:CON-M12-4M")]
    # Nomenclature : le câble à la pièce, ses fiches pas à part.
    from tableau.db.nomenclature import calculer

    n = calculer(session, p)
    ligne = next(x for x in n.lignes if x.article == "acme:CBL-M12-4-2M")
    assert (ligne.quantite, ligne.unite, ligne.montant) == (1, None, 18.9)
    assert not [x for x in n.lignes if x.article in ("acme:CON-M12-4F-C", "acme:CON-M12-4M")]
    assert not [c for c in n.constats if c.regle == "nomenclature.longueur"]
    # La fiche retirée : signalé (vérifiable en ligne) ; le câble supprimé, sa fiche restante compte à nouveau.
    supprimer_appareil(session, fiches["X2"])
    session.expire(w4, ["fiches_cable"])
    assert ("cable.confection", "=A1-W4") in _regles(calculer_schema(session, p).constats)
    supprimer(session, w4.fonctions[0].definitions_cable[0])
    supprimer_appareil(session, w4)
    session.expire(fiches["X1"])
    assert fiches["X1"].cable_id is None
    assert [x.article for x in calculer(session, p).lignes if x.repere.startswith("=A1-W4-X1")] == ["acme:CON-M12-4F-C"]


def test_brochage_du_cable_confectionne(scene, session):
    """Une fiche câblée à l'envers : le brochage de l'article n'est pas respecté (erreur, comme EPLAN)."""
    p = scene["projet"]
    w4, _, _ = _confectionne(scene, session, croise=True)
    affecter_conducteurs(session, w4)
    erreurs = [c for c in calculer_schema(session, p).constats if c.regle == "cable.brochage"]
    assert erreurs and all(c.gravite is Gravite.ERREUR for c in erreurs)
    assert "brochage de l'article : X1:1 → X2:1" in erreurs[0].message


def test_controle_des_cables_confectionnes(copie_demo, moteur):
    def casser(d):
        w = next(a for a in d["articles"] if a["reference"] == "CBL-M12-4-2M")
        w["fiches"].append({"nom": "X3", "article": "acme:CBL-5G1.5"})
        w["fonctions"][1]["debut"] = "X1:9"
        w["fonctions"][2]["fin"] = "X7:2"
        w["fonctions"][0]["role"] = "N"

    _modifier(copie_demo, "articles/cables.yaml", casser)
    erreurs = [c.message for c in verifier_bibliotheque(lire_bibliotheque(copie_demo).bibliotheque, moteur) if c.gravite is Gravite.ERREUR]
    assert "fiche X3 : acme:CBL-5G1.5 n'est pas une fiche" in erreurs
    assert "conducteur BN : broche X1:9 absente de la fiche" in erreurs
    assert "conducteur WH : fiche X7 absente de l'article" in erreurs
    assert "rôle ou brochage sur cable, qui n'est pas un conducteur" in erreurs


# --- échange XML, instantané -----------------------------------------------------------------------


def test_xml_et_instantane(scene, session):
    from tableau.db.depot_xml import importer_xml
    from tableau.db.instantane import instantane
    from tableau.exports.xml_projet import exporter_xml

    p = scene["projet"]
    w3, _ = _blindee(scene, session)
    _confectionne(scene, session)
    i = instantane(session, p)
    assert i["pages"][f"{S01}/1"]["blindages"] == ["=A1-W3:SH@55,125/120,125/fin/haut"]
    assert next(a for a in i["appareils"] if a["repere"] == "=A1-W4-X2")["cable"] == "=A1-W4/X2"
    xml = exporter_xml(session, p)
    importer_xml(session, xml, code="P2")
    from tableau.db.depot_projets import projet_par_code

    copie = projet_par_code(session, p.profil, "P2")
    j = instantane(session, copie)
    assert j["pages"][f"{S01}/1"]["blindages"] == i["pages"][f"{S01}/1"]["blindages"]
    assert next(a for a in j["appareils"] if a["repere"] == "=A1-W4-X2")["cable"] == "=A1-W4/X2"
    sc = calculer_schema(session, copie)
    w = next(cc for cc in sc.cables.values() if cc.repere == "=A1-W3")
    assert [f.designation for f in w.conducteurs if f.id in w.blindes] == ["SH"]


# --- API et ligne de commande ---------------------------------------------------------------------------


def test_api(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session
    
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        sc = _scene(s)
        ajouter_bornes(s, sc["x1"], "acme:TB-2.5-PE", 1)
        placer(s, sc["page"], _fonction(sc["x1"], "etage", "6"), 117.5, 60)
        s.commit()
        projet, page = str(sc["projet"].id), str(sc["page"].id)
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    w3 = c.post(f"/projets/{projet}/cables", json={"article": "acme:CBL-4X0.5-CY", "identifiant": "-W3", "structure": "=A1",
                                                   "ordre": "trait"}).json()["id"]
    assert c.get(f"/appareils/{w3}/cable").json()["ordre_affectation"] == "trait"
    assert c.patch(f"/appareils/{w3}/cable", json={"ordre": "source"}).status_code == 200
    assert c.patch(f"/appareils/{w3}/cable", json={"ordre": "x"}).status_code == 422
    r = c.post(f"/pages/{page}/blindages", json={"cable": w3, "x1": 55, "y1": 125, "x2": 120, "y2": 125, "direction": "haut"})
    assert r.status_code == 200
    b = r.json()["id"]
    cable = c.get(f"/appareils/{w3}/cable").json()
    assert cable["blindages"][0]["raccord"] == "fin" and next(k for k in cable["conducteurs"] if k["designation"] == "SH")["dessine"]
    assert 'data-type="blindage"' in c.get(f"/pages/{page}.svg", params={"editeur": True}).text
    assert c.patch(f"/blindages/{b}", json={"raccord": "debut", "direction": "bas"}).status_code == 200
    assert c.get(f"/appareils/{w3}/cable").json()["blindages"][0]["raccord"] == "debut"
    assert c.patch(f"/blindages/{b}", json={"x": 50, "y": 125}).status_code == 200
    assert c.patch(f"/blindages/{b}", json={"direction": "nord"}).status_code == 422
    assert c.post(f"/appareils/{w3}/affecter", json={"ordre": "trait"}).status_code == 200
    assert c.delete(f"/pages/{page}").status_code == 422
    assert c.delete(f"/blindages/{b}").json() == {"id": b}
    assert c.get(f"/appareils/{w3}/cable").json()["blindages"] == []
    w4 = c.post(f"/projets/{projet}/cables", json={"article": "acme:CBL-M12-4-2M", "structure": "=A1"}).json()["id"]
    assert [f["nom"] for f in c.get(f"/appareils/{w4}/cable").json()["fiches"]] == ["X1", "X2"]
    article = c.get("/profils/demo/articles/acme:CBL-M12-4-2M").json()
    assert article["fiches"][0] == {"nom": "X1", "article": "acme:CON-M12-4F-C"} and article["fonctions"][1]["debut"] == "X1:1"


def test_cli(tmp_path, capsys):
    from tableau.cli import main

    from .conftest import PROFIL_DEMO

    db = ["--db", f"sqlite:///{tmp_path / 'cli.db'}", "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    assert main([*db, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    assert main([*db, "page", "ajouter", "demo", "P1", "1", "--structure", "=A1+S01"]) == 0
    capsys.readouterr()
    assert main([*db, "cable", "ajouter", "demo", "P1", "acme:CBL-M12-4-2M", "--structure", "=A1", "--ordre", "trait"]) == 0
    sortie = capsys.readouterr().out
    assert "câble =A1-W1 (acme:CBL-M12-4-2M, 2 m) : conducteurs BN WH BU BK" in sortie and "fiche X2 : =A1-W1-X2" in sortie
    assert main([*db, "cable", "regler", "demo", "P1", "--ordre", "source", "--", "-W1"]) == 0
    assert "ordre d'affectation source" in capsys.readouterr().out
    assert main([*db, "cable", "ajouter", "demo", "P1", "acme:CBL-4X0.5-CY", "--structure", "=A1"]) == 0
    capsys.readouterr()
    assert main([*db, "cable", "blindage", "demo", "P1", "1", "50", "120", "90", "120", "--", "-W2"]) == 0
    assert "point de blindage non raccordé" in capsys.readouterr().out
    assert main([*db, "cable", "blindage", "demo", "P1", "1", "50", "130", "90", "130", "--", "-W1"]) == 1  # pas de blindage
    assert main([*db, "cable", "affecter", "demo", "P1", "--ordre", "trait", "--", "-W1"]) == 0
    capsys.readouterr()
    assert main([*db, "cable", "montrer", "demo", "P1", "--", "-W1"]) == 0
    sortie = capsys.readouterr().out
    assert "(ordre : source)" in sortie and "fiche X1 : =A1-W1-X1 (acme:CON-M12-4F-C)" in sortie and "[X1:1 → X2:1]" in sortie
