"""Macros, compléments comme EPLAN : bord de macro (Makrokasten) avec nom, variante et point d'insertion ;
macros de symbole et de boîte noire (textes et graphiques libres de la boîte) ; variables dans les valeurs
numériques ; blindages et câbles confectionnés dans les macros ; lettre de variante écrite à la création ;
échange XML, API, ligne de commande."""

from __future__ import annotations

import pytest
import yaml
from fastapi.testclient import TestClient

from tableau.bibliotheque.controle import verifier_macro
from tableau.bibliotheque.lecture import lire_bibliotheque
from tableau.bibliotheque.schema import Macro
from tableau.constats import Gravite
from tableau.db.base import ouvrir_session
from tableau.db.depot import ErreurDepot
from tableau.db.depot_bibliotheque import macro_par_code
from tableau.db.depot_boites_noires import poser_boite_noire
from tableau.db.depot_cables import conducteurs_de, creer_cable, poser_blindage, poser_cable
from tableau.db.depot_macros import (
    actualiser_insertion,
    bords_macro,
    controler_bords_macro,
    creer_macro,
    creer_macro_depuis_bords,
    ecrire_macro,
    inserer_macro,
    modifier_bord_macro,
    poser_bord_macro,
)
from tableau.db.depot_projets import ajouter_appareil, creer_projet, projet_par_code
from tableau.db.depot_schemas import ajouter_objet, calculer_schema, creer_page, deplacer, pages, supprimer

from .test_cables import _fonction
from .test_macros import S01, _recharger
from .test_projets import charger_demo

S02 = "=A1+S02"


def _ecrire(dossier, *macros) -> None:
    for m in macros:
        ecrire_macro(dossier / "bibliotheque" / "macros" / "copies.yaml", m)


# --- bord de macro et point d'insertion ---------------------------------------------------------------


def test_bord_de_macro_variantes_et_point_d_insertion(session, copie_demo):
    profil = charger_demo(session, copie_demo)
    projet = creer_projet(session, "demo", "P1", "Projet un")
    p1 = creer_page(session, projet, "1", "Variante A", S01)
    p2 = creer_page(session, projet, "1", "Variante B", S02)
    inserer_macro(session, p1, "depart-relais", 60, 40)
    inserer_macro(session, p2, "depart-relais", 60, 40, variante="B")
    # Deux bords de même nom, variantes A et B ; le point d'insertion est le port 1 du disjoncteur.
    ba = poser_bord_macro(session, p1, 50, 30, 40, 110, "depart-bord", insertion=(60, 40), description="Départ par bord")
    bb = poser_bord_macro(session, p2, 50, 30, 110, 30, "depart-bord", "b", insertion=(60, 40))
    assert (bb.variante, bb.insertion_x, bb.insertion_y, ba.description) == ("B", 60, 40, {"fr": "Départ par bord"})
    assert [b.variante for b in bords_macro(session, projet, "depart-bord")] == ["A", "B"]
    assert controler_bords_macro(p1) == []

    m = creer_macro_depuis_bords(session, projet, "depart-bord")
    assert (m["code"], m["type"], m["nom"]) == ("depart-bord", "fenetre", {"fr": "Départ par bord"})
    assert [a["identifiant"] for a in m["appareils"]] == ["-F1", "-K1", "-X1"]
    va, vb = m["variantes"]
    assert va["cadre"] == {"x": -10, "y": -10, "largeur": 40, "hauteur": 110} and vb["code"] == "B"
    # Coordonnées relatives au point d'insertion : celles de la macro d'origine ; orientation par sa lettre.
    origine = macro_par_code(session, profil, "depart-relais").lire()
    lue = Macro.model_validate(m)
    for code in ("A", "B"):
        assert sorted((p.x, p.y, p.rotation) for p in lue.variante(code).placements) == sorted(
            (p.x, p.y, p.rotation) for p in origine.variante(code).placements)
    assert vb["placements"][0] == {"appareil": "-F1", "fonction": "pole-1", "symbole": "disjoncteur", "x": 0, "y": 0, "variante": "B"}
    assert "rotation" not in str(vb["placements"])

    # Enregistrée, rechargée, réinsérée : le contenu se pose par rapport au point d'insertion.
    _ecrire(copie_demo, m)
    _recharger(session, profil, copie_demo)
    p3 = creer_page(session, projet, "2", "Copie", S01)
    r = inserer_macro(session, p3, "depart-bord", 100, 50, variante="B")
    assert [a.repere for a in r.appareils] == ["=A1+S01-F2", "=A1+S01-K2", "=A1+S01-X2"]
    assert sorted((p.x - 100, p.y - 50) for p in p3.placements) == sorted((p.x - 60, p.y - 40) for p in p2.placements)
    assert macro_par_code(session, profil, "depart-bord").lire().variante("A").cadre.largeur == 40

    # Le bord se déplace avec son point d'insertion ; nom, variante, taille et point se modifient.
    deplacer(session, ba, 55, 30)
    assert (ba.x, ba.insertion_x) == (55, 65)
    modifier_bord_macro(session, ba, insertion=(60, 40), largeur=35)
    assert (ba.insertion_x, ba.largeur) == (60, 35)
    # Même nom et même variante deux fois : signalé (en ligne) et refusé à la création.
    double = poser_bord_macro(session, p3, 90, 40, 40, 110, "depart-bord", "A")
    assert [c.regle for c in controler_bords_macro(p3)] == ["macro.bord_double"]
    from tableau.db.en_ligne import constats_locaux

    assert "macro.bord_double" in {c.regle for c in constats_locaux(session, projet, [], [p3])}
    with pytest.raises(ErreurDepot, match="variante A en double"):
        creer_macro_depuis_bords(session, projet, "depart-bord")
    modifier_bord_macro(session, double, nom="vide", variante="C")
    supprimer(session, p3.placements[0])
    vide = poser_bord_macro(session, p3, 250, 200, 20, 20, "rien")
    assert [c.regle for c in controler_bords_macro(p3) if "rien" in c.message] == ["macro.bord_vide"]
    for appel, motif in ((lambda: poser_bord_macro(session, p3, 0, 0, 10, 10, "a b"), "nom de macro"),
                         (lambda: poser_bord_macro(session, p3, 0, 0, 10, 10, "x", "Z"), "variante"),
                         (lambda: poser_bord_macro(session, p3, 0, 0, 0, 10, "x"), "largeur"),
                         (lambda: modifier_bord_macro(session, vide, type_="page"), "type")):
        with pytest.raises(ErreurDepot, match=motif):
            appel()


# --- macros de symbole et de boîte noire ------------------------------------------------------------------


def test_macro_de_boite_noire(session, copie_demo):
    profil = charger_demo(session, copie_demo)
    projet = creer_projet(session, "demo", "P1", "Projet un")
    page = creer_page(session, projet, "1", "Boîte", S01)
    a1 = ajouter_appareil(session, projet, identifiant="-A1", structure=S01, article="acme:REL-4E2S")
    b = poser_boite_noire(session, page, next(f for f in a1.fonctions if f.nom == "es"), 100, 150, cote="bas")
    texte = ajouter_objet(session, page, "texte", 102.5, 155, "Relais 4E2S", boite=b)
    cadre = ajouter_objet(session, page, "rectangle", 105, 157.5, largeur=5, hauteur=5, boite=b)
    ajouter_objet(session, page, "texte", 300, 20, "hors boîte")
    # Textes et graphiques libres de la boîte noire : ils la suivent.
    deplacer(session, b, 110, 150)
    assert [(o.x, o.y) for o in (texte, cadre)] == [(112.5, 155), (115, 157.5)] and b.objets == [texte, cadre]
    with pytest.raises(ErreurDepot, match="page de la boîte"):
        ajouter_objet(session, creer_page(session, projet, "9", "Autre", S01), "texte", 0, 0, "x", boite=b)

    m = creer_macro(session, page, "boite-a1", boite=b)
    assert (m["type"], [a["identifiant"] for a in m["appareils"]]) == ("symbole", ["-A1"])
    v = m["variantes"][0]
    assert v["cadre"] == {"x": 0, "y": 0, "largeur": b.largeur, "hauteur": b.hauteur} and "objets" not in v
    boite = v["boites_noires"][0]
    assert (boite["x"], boite["y"], len(boite["points"])) == (0, 0, len(b.points))
    assert boite["objets"] == [{"x": 2.5, "y": 5, "contenu": "Relais 4E2S"},
                               {"type": "rectangle", "x": 5, "y": 7.5, "largeur": 5, "hauteur": 5}]
    _ecrire(copie_demo, m)
    _recharger(session, profil, copie_demo)
    assert macro_par_code(session, profil, "boite-a1").type == "symbole"

    # Réinsérée : la boîte, ses points, ses textes et graphiques, rattachés à la boîte.
    p2 = creer_page(session, projet, "2", "Copie", S01)
    r = inserer_macro(session, p2, "boite-a1", 50, 50)
    assert r.insertion.type == "symbole" and [a.repere for a in r.appareils] == ["=A1+S01-A2"]
    b2 = p2.boites_noires[0]
    assert (b2.x, b2.y, len(b2.points)) == (50, 50, len(b.points))
    assert sorted((o.type, o.x, o.y, o.boite_id == b2.id) for o in p2.objets) == [("rectangle", 55, 57.5, True), ("texte", 52.5, 55, True)]
    # La macro de symbole se met à jour comme une macro de fenêtre ; supprimer la boîte emporte ses objets.
    assert actualiser_insertion(session, r.insertion, forcer=True).objets_poses == 3
    supprimer(session, p2.boites_noires[0])
    session.expire(p2)
    assert p2.objets == []


def test_macro_de_symbole_et_controles(session, copie_demo, moteur):
    charger_demo(session, copie_demo)
    projet = creer_projet(session, "demo", "P1", "Projet un")
    page = creer_page(session, projet, "1", "Départs", S01)
    inserer_macro(session, page, "depart-relais", 60, 40)
    # Le relais seul (bobine en 55, 90) : une macro de symbole, insertion au point donné.
    m = creer_macro(session, page, "bobine", (50, 85, 70, 115), type_="symbole", insertion=(60, 90))
    assert m["type"] == "symbole" and [a["identifiant"] for a in m["appareils"]] == ["-K1"]
    assert m["variantes"][0]["placements"] == [{"appareil": "-K1", "fonction": "bobine", "symbole": "bobine", "x": -5, "y": 0}]
    with pytest.raises(ErreurDepot, match="une seule représentation"):
        creer_macro(session, page, "trop", (50, 30, 90, 140), type_="symbole")
    with pytest.raises(ErreurDepot, match="variante de macro"):
        creer_macro(session, page, "x", (50, 30, 90, 140), variante="Z")
    b = lire_bibliotheque(copie_demo).bibliotheque
    double = Macro.model_validate({**m, "variantes": [{"code": "A", "placements": m["variantes"][0]["placements"] * 2,
                                                       "liaisons": [{"type": "angle", "x": 0, "y": 0}]}]})
    erreurs = [c.message for c in verifier_macro(double, b, moteur) if c.gravite is Gravite.ERREUR]
    assert "une macro de symbole a une seule représentation (un symbole ou une boîte noire)" in erreurs
    assert "une macro de symbole n'a que sa représentation, ses textes et ses graphiques" in erreurs


# --- variables dans les valeurs numériques -----------------------------------------------------------------

MACRO_NUMERIQUE = {
    "code": "bornes-n", "type": "fenetre",
    "variables": [{"nom": "n", "defaut": "2"}, {"nom": "debut", "defaut": "1"}, {"nom": "longueur", "defaut": "5"}],
    "jeux": [{"nom": "long", "valeurs": {"longueur": "12,5"}}],
    "appareils": [{"identifiant": "-X1", "bornes": [{"article": "acme:TB-2.5-GR", "nombre": "{n}", "debut": "{debut}"}]},
                  {"identifiant": "-W1", "article": "acme:CBL-5G1.5", "proprietes": {"longueur": "{longueur}"}}],
    "variantes": [{"code": "A", "placements": [{"appareil": "-X1", "fonction": "etage", "designation": "{debut}", "x": 0, "y": 0}],
                   "traits_cable": [{"appareil": "-W1", "x1": -5, "y1": 20, "x2": 5, "y2": 20}]}],
}


def test_variables_dans_les_nombres(session, copie_demo, moteur):
    profil = charger_demo(session, copie_demo)
    _ecrire(copie_demo, MACRO_NUMERIQUE)
    _recharger(session, profil, copie_demo)
    projet = creer_projet(session, "demo", "P1", "Projet un")
    page = creer_page(session, projet, "1", "Bornes", S01)
    # Valeurs converties : nombre de bornes, début de la numérotation, longueur du câble (virgule décimale).
    r = inserer_macro(session, page, "bornes-n", 50, 50, jeu="long", valeurs={"n": "3", "debut": "4"})
    x1, w1 = r.appareils
    assert sorted(f.designation for f in x1.fonctions if f.type == "borne") == ["4", "5", "6"]
    assert w1.proprietes == {"longueur": 12.5} and len(conducteurs_de(w1)) == 5
    assert r.insertion.valeurs == {"n": "3", "debut": "4"}
    # Contrôlées à l'insertion : rien n'est posé.
    avant = len(projet.appareils)
    for valeurs, motif in (({"n": "0"}, r"bornes\.0\.nombre = '0' : au moins 1"), ({"n": "deux"}, "entier attendu"),
                           ({"n": "2.5"}, "entier attendu"), ({"longueur": "-2"}, "longueur -2 invalide"),
                           ({"longueur": "beaucoup"}, "longueur 'beaucoup' invalide")):
        with pytest.raises(ErreurDepot, match=motif):
            inserer_macro(session, page, "bornes-n", 100, 50, valeurs=valeurs)
    assert len(projet.appareils) == avant
    # Contrôle de la bibliothèque : un jeu de valeurs qui donne un nombre invalide est une erreur.
    b = lire_bibliotheque(copie_demo).bibliotheque
    faux = Macro.model_validate({**MACRO_NUMERIQUE, "jeux": [{"nom": "faux", "valeurs": {"n": "deux"}}]})
    assert any("bornes.0.nombre = 'deux' : entier attendu" in c.message for c in verifier_macro(faux, b, moteur)
               if c.gravite is Gravite.ERREUR)
    assert not [c for c in verifier_macro(Macro.model_validate(MACRO_NUMERIQUE), b, moteur) if c.gravite is Gravite.ERREUR]


# --- blindages et câbles confectionnés -------------------------------------------------------------------


def test_macro_blindage_et_cable_confectionne(session, copie_demo):
    from tableau.db.depot_projets import ajouter_bornes, creer_bornier
    from tableau.db.depot_schemas import placer

    profil = charger_demo(session, copie_demo)
    projet = creer_projet(session, "demo", "P1", "Projet un")
    page = creer_page(session, projet, "1", "Câbles", S01)
    x5 = creer_bornier(session, projet, "-X5", S01)
    ajouter_bornes(session, x5, "acme:TB-2.5-GR", 2)
    for i in range(2):
        placer(session, page, _fonction(x5, "etage", str(i + 1)), 57.5 + 10 * i, 60)    # bas en (60 + 10 i, 70)
    w3 = creer_cable(session, projet, "acme:CBL-4X0.5-CY", "-W3", S01)
    poser_cable(session, page, w3, 55, 110, 75, 110)
    poser_blindage(session, page, w3, 55, 120, 75, 120, "fin", "haut")
    w4 = creer_cable(session, projet, "acme:CBL-M12-4-2M", "-W4", S01)
    fiches = {f.fiche_cable: f for f in w4.fiches_cable}
    placer(session, page, _fonction(fiches["X1"], "1"), 117.5, 60)                     # X1 représentée, X2 non
    poser_cable(session, page, w4, 110, 100, 130, 100)

    m = creer_macro(session, page, "cables", (50, 50, 140, 130))
    ap = {a["identifiant"]: a for a in m["appareils"]}
    assert set(ap) == {"-W3", "-W4", "-W4-X1", "-X5"} and "-W4-X2" not in ap  # fiche repérée sous son câble
    assert ap["-W4-X1"]["cable"] == "-W4" and ap["-W4-X1"]["fiche_cable"] == "X1" and ap["-W4"]["proprietes"] == {"longueur": 2}
    assert m["variantes"][0]["blindages"] == [{"appareil": "-W3", "x1": 5, "y1": 70, "x2": 25, "y2": 70, "direction": "haut"}]
    _ecrire(copie_demo, m)
    _recharger(session, profil, copie_demo)

    # Insertion : le blindage est redessiné ; le câble confectionné retrouve ses deux fiches, X2 créée.
    p2 = creer_page(session, projet, "2", "Copie", S01)
    r = inserer_macro(session, p2, "cables", 50, 50)
    w3b = next(a for a in r.appareils if a.fonctions[0].articles and a.fonctions[0].articles[0].article.cle == "acme:CBL-4X0.5-CY")
    w4b = next(a for a in r.appareils if a.fonctions[0].articles and a.fonctions[0].articles[0].article.cle == "acme:CBL-M12-4-2M")
    assert [(b.fonction.appareil is w3b, b.x1, b.y1, b.x2, b.direction) for b in p2.blindages] == [(True, 55, 120, 75, "haut")]
    assert sorted(f.fiche_cable for f in w4b.fiches_cable) == ["X1", "X2"] and len(r.appareils) == 5
    # Le câble renuméroté à l'insertion (-W4 est pris) : ses fiches le suivent (repère subordonné).
    assert sorted(f.identifiant for f in w4b.fiches_cable) == [f"{w4b.identifiant}-X1", f"{w4b.identifiant}-X2"]
    assert not [c for c in calculer_schema(session, projet).constats if c.regle == "cable.confection"]

    # Mise à jour : rien n'est doublé, les fiches restent rattachées, le blindage suit la macro.
    chemin = copie_demo / "bibliotheque" / "macros" / "copies.yaml"
    chemin.write_text(chemin.read_text(encoding="utf-8").replace("direction: haut", "direction: bas"), encoding="utf-8")
    _recharger(session, profil, copie_demo)
    rapport = actualiser_insertion(session, r.insertion)
    assert rapport.etat == "actualisee" and not rapport.ajoutes and not rapport.supprimes
    session.expire_all()
    assert [b.direction for b in p2.blindages] == ["bas"]
    assert sorted(f.fiche_cable for f in w4b.fiches_cable) == ["X1", "X2"]
    assert len(projet.appareils) == 10


# --- échange XML, API, ligne de commande ----------------------------------------------------------------


def test_xml_bord_et_objets_de_boite(session):
    from tableau.db.depot_xml import importer_xml
    from tableau.exports.xml_projet import exporter_xml

    charger_demo(session)
    projet = creer_projet(session, "demo", "P1", "Projet un")
    page = creer_page(session, projet, "1", "Boîte", S01)
    a1 = ajouter_appareil(session, projet, identifiant="-A1", structure=S01, article="acme:REL-4E2S")
    b = poser_boite_noire(session, page, next(f for f in a1.fonctions if f.nom == "es"), 100, 150)
    ajouter_objet(session, page, "texte", 102.5, 155, "Relais", boite=b)
    poser_bord_macro(session, page, 95, 145, 60, 40, "relais", "C", "symbole", "Relais", insertion=(100, 150))
    xml = exporter_xml(session, projet)
    assert b'<bord-macro ' in xml and b'boite="P1.1"' in xml
    importer_xml(session, xml, "COPIE")
    (pc,) = pages(session, projet_par_code(session, projet.profil, "COPIE"))
    (bord,) = pc.bords_macro
    assert (bord.nom, bord.variante, bord.type, bord.insertion_x, bord.description) == ("relais", "C", "symbole", 100, {"fr": "Relais"})
    assert [(o.contenu, o.boite is pc.boites_noires[0]) for o in pc.objets] == [("Relais", True)]
    assert exporter_xml(session, pc.projet).replace(b"COPIE", b"P1") == xml


@pytest.fixture
def base(fabrique, url_base):
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        charger_demo(s)
        p = creer_projet(s, "demo", "P1", "Projet un")
        page = creer_page(s, p, "1", "Départs", S01)
        inserer_macro(s, page, "depart-relais", 60, 40)
        a1 = ajouter_appareil(s, p, identifiant="-A1", structure=S01, article="acme:REL-4E2S")
        b = poser_boite_noire(s, page, next(f for f in a1.fonctions if f.nom == "es"), 200, 150)
        s.commit()
        return url, str(p.id), str(page.id), str(b.id)


def test_api(base):
    from tableau.api import creer_app

    url, projet, page, boite = base
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    r = c.post(f"/pages/{page}/bords_macro", json={"x": 50, "y": 30, "largeur": 40, "hauteur": 110, "nom": "depart",
                                                  "variante": "B", "insertion": {"x": 60, "y": 40}, "description": "Départ"})
    assert r.status_code == 200, r.text
    bord = r.json()["id"]
    assert c.patch(f"/bords_macro/{bord}", json={"variante": "A"}).status_code == 200
    (b,) = c.get(f"/projets/{projet}/bords_macro").json()
    assert (b["nom"], b["variante"], b["insertion"], b["description"]) == ("depart", "A", {"x": 60, "y": 40}, {"fr": "Départ"})
    # Dessiné dans l'éditeur seulement (objet d'édition, ni imprimé ni exporté).
    assert 'data-type="bord_macro"' in c.get(f"/pages/{page}.svg?editeur=true").text
    assert "bord_macro" not in c.get(f"/pages/{page}.svg").text
    m = c.get(f"/bords_macro/{bord}/macro").json()
    assert m["macro"]["variantes"][0]["cadre"] == {"x": -10, "y": -10, "largeur": 40, "hauteur": 110}
    assert yaml.safe_load(m["yaml"])["macros"][0]["code"] == "depart"
    assert c.post(f"/pages/{page}/bords_macro", json={"x": 0, "y": 0, "largeur": 5, "hauteur": 5, "nom": "x", "variante": "Z"}).status_code == 422
    assert c.patch(f"/bords_macro/{bord}", json={"x": 55, "y": 30}).status_code == 200
    assert c.get(f"/projets/{projet}/bords_macro").json()[0]["insertion"] == {"x": 65, "y": 40}
    assert TestClient(creer_app(url)).post(f"/pages/{page}/bords_macro", json={}).status_code == 403
    assert c.delete(f"/bords_macro/{bord}").status_code == 200
    assert c.get(f"/projets/{projet}/bords_macro").json() == []
    # Texte libre d'une boîte noire, puis macro de boîte noire (macro de symbole).
    r = c.post(f"/pages/{page}/objets", json={"type": "texte", "x": 202.5, "y": 155, "contenu": "Relais", "boite": boite})
    assert r.status_code == 200, r.text
    assert f'data-boite="{boite}"' in c.get(f"/pages/{page}.svg?editeur=true").text
    m = c.get(f"/boites_noires/{boite}/macro").json()["macro"]
    assert (m["code"], m["type"], m["variantes"][0]["boites_noires"][0]["objets"]) == (
        "boite-a1", "symbole", [{"x": 2.5, "y": 5, "contenu": "Relais"}])


def test_cli(base, tmp_path, capsys):
    from tableau.cli import main

    url, *_ = base
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "macro", "bord", "demo", "P1", "1", "50", "30", "40", "110", "depart", "--insertion", "60,40"]) == 0
    assert "bord de macro depart (A, fenetre) sur =A1+S01/1 : (50, 30) 40 × 110, point d'insertion (60, 40)" in capsys.readouterr().out
    assert main([*db, "macro", "bords", "demo", "P1"]) == 0
    assert "depart" in capsys.readouterr().out
    fichier = tmp_path / "macros.yaml"
    assert main([*db, "macro", "generer", "demo", "P1", "depart", "--fichier", str(fichier)]) == 0
    assert f"macro depart (fenetre) écrite dans {fichier} : variantes A, 3 appareil(s)" in capsys.readouterr().out
    m = yaml.safe_load(fichier.read_text(encoding="utf-8"))["macros"][0]
    assert m["variantes"][0]["placements"][0]["x"] == 0
    assert main([*db, "macro", "creer", "demo", "P1", "1", "--fichier", str(fichier), "--zone", "50,85,70,115", "--symbole",
                 "--insertion", "60,90", "--code", "bobine"]) == 0
    assert "macro bobine (symbole) écrite" in capsys.readouterr().out
    assert main([*db, "macro", "bord", "demo", "P1", "1", "0", "0", "10", "10", "x", "--variante", "Z"]) == 1
    assert main([*db, "page", "dessin", "demo", "P1", "1", "texte", "202.5", "155", "--texte", "Relais", "--boite", "=A1+S01-A1"]) == 0
    assert "dans la boîte noire =A1+S01-A1" in capsys.readouterr().out
    assert main([*db, "macro", "creer", "demo", "P1", "1", "--fichier", str(fichier), "--boite", "=A1+S01-A1"]) == 0
    assert "macro boite-a1 (symbole) écrite" in capsys.readouterr().out
    m = next(x for x in yaml.safe_load(fichier.read_text(encoding="utf-8"))["macros"] if x["code"] == "boite-a1")
    assert m["variantes"][0]["boites_noires"][0]["objets"] == [{"x": 2.5, "y": 5, "contenu": "Relais"}]
