"""Points de connexion comme EPLAN : désignations de point en double sur un même appareil (deux « + » d'une
alimentation, message P007004 réglable) et boîte noire de plusieurs fonctions (la boîte représente l'appareil,
un symbole posé dedans en prend le repère)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from tableau.bibliotheque.controle import verifier_bibliotheque
from tableau.bibliotheque.lecture import lire_bibliotheque
from tableau.constats import Gravite
from tableau.db.base import ouvrir_session
from tableau.db.controles import controler_appareils
from tableau.db.depot import ErreurDepot
from tableau.db.depot_bibliotheque import charger_bibliotheque
from tableau.db.depot_boites_noires import (
    ajouter_point_appareil,
    poser_boite_noire,
    poser_symbole_dans_boite,
    renommer_point_appareil,
    symboles_de_boite,
)
from tableau.db.depot_cables import connexion_par_designations
from tableau.db.depot_liaisons import numeroter_liaisons
from tableau.db.depot_macros import creer_macro
from tableau.db.depot_projets import ajouter_appareil, creer_projet
from tableau.db.depot_schemas import calculer_schema, creer_page, deplacer, rang_designation
from tableau.profil import lire_profil
from tableau.regles import regle
from tableau.standard.moteur import MoteurStandard

from .test_projets import charger_demo
from .test_schemas import DOC, S01, _fonction


@pytest.fixture
def profil_double(copie_demo):
    """Le profil de démonstration porte l'alimentation à deux « + » et deux « - » (volta:PS-24-10-2X)."""
    return copie_demo


@pytest.fixture
def projet(session, profil_double):
    charger_demo(session, profil_double)
    p = creer_projet(session, "demo", "P1", "Projet un")
    ajouter_appareil(session, p, identifiant="-G2", structure=S01, article="volta:PS-24-10-2X")
    ajouter_appareil(session, p, identifiant="-A1", structure=S01, article="acme:REL-4E2S")
    ajouter_appareil(session, p, identifiant="-A9", structure=S01, lettre="A")
    ajouter_appareil(session, p, identifiant="-K1", structure=S01, article="volta:RL-24-1W")
    return p


def _ap(projet, identifiant):
    return next(a for a in projet.appareils if a.identifiant == identifiant)


def _doubles(session, projet, ap=None):
    return [c for c in controler_appareils(session, projet, [ap] if ap else None) if c.regle == "appareil.point_double"]


# --- désignations en double -----------------------------------------------------------------------------


def test_bibliotheque_admet_les_designations_en_double(session, profil_double):
    """Le modèle de fonctions d'un article peut porter deux « + » : ni erreur de bibliothèque ni refus en base, et un
    rechargement retrouve les points par leur rang."""
    lue = lire_bibliotheque(profil_double)
    assert not [c for c in verifier_bibliotheque(lue.bibliotheque) if c.gravite is Gravite.ERREUR]
    profil = charger_demo(session, profil_double)
    from tableau.db.bibliotheque import Article

    art = next(a for a in session.query(Article) if a.reference == "PS-24-10-2X")
    points = art.fonctions[0].points
    assert [(p.marquage, p.point_logique, p.ordre) for p in points] == [("+", "plus", 0), ("+", "plus", 1), ("-", "moins", 2),
                                                                        ("-", "moins", 3)]
    ids = [p.id for p in points]
    moteur = MoteurStandard.depuis_profil(lire_profil(profil_double).profil)
    assert charger_bibliotheque(session, profil, lue, moteur).action == "inchangee"
    assert [p.id for p in art.fonctions[0].points] == ids


def test_appareil_et_controle_reglable(session, projet):
    g2 = _ap(projet, "-G2")
    f = g2.fonctions[0]
    assert [pt.marquage for pt in f.points] == ["+", "+", "-", "-"] and len({pt.id for pt in f.points}) == 4
    assert [rang_designation(pt) for pt in f.points] == [1, 2, 1, 2]
    doubles = _doubles(session, projet, g2)
    assert [(c.gravite, c.objet) for c in doubles] == [(Gravite.AVERTISSEMENT, "=A1+S01-G2")] * 2
    assert "=A1+S01-G2:+ en double (2 points)" in doubles[0].message
    # Règle du catalogue : avertissement, vérifiable en ligne ; le schéma de vérification l'éteint (comme EPLAN).
    r = regle("appareil.point_double")
    assert r.gravite is Gravite.AVERTISSEMENT and r.en_ligne and r.libelle["de"] == "Doppelte Anschlussbezeichnung"
    from tableau.standard.moteur import Controles
    from tableau.standard.schema import ReglageControle, SchemaControle

    eteinte = Controles(SchemaControle(code="x", regles=[ReglageControle(code="appareil.point_double", actif=False)]))
    assert eteinte.appliquer(doubles) == []
    erreur = Controles(SchemaControle(code="y", regles=[ReglageControle(code="appareil.point_double", gravite="erreur")]))
    assert {c.gravite for c in erreur.appliquer(doubles)} == {Gravite.ERREUR}
    # Bornes et broches : leurs points sont la borne elle-même, pas de faux doublon ; -K1 n'a pas de doublon.
    assert not _doubles(session, projet, _ap(projet, "-K1"))


def test_points_libres_en_double_et_renommage(session, projet):
    page = creer_page(session, projet, "21", "x", DOC)
    a9 = _ap(projet, "-A9")
    b = poser_boite_noire(session, page, a9.fonctions[0], 30, 80, designations=["PE", "PE", "L"])
    assert [pa.designation for pa in b.points] == ["PE", "PE", "L"] and len({pa.point.id for pa in b.points}) == 3
    ajouter_point_appareil(session, b, "L")  # désignation déjà posée : un second point
    assert [pt.marquage for pt in a9.fonctions[0].points] == ["PE", "PE", "L", "L"]
    renommer_point_appareil(session, b.points[3], "N")
    assert [m.message for m in _doubles(session, projet, a9)] == ["désignation de point de connexion =A1+S01-A9:PE en double (2 points)"]


def _boites_reliees(session, projet, page, designations_a9):
    """-G2 en boîte noire, ses quatre points vers le bas ; -A9 en boîte noire en face, points vers le haut."""
    g2 = poser_boite_noire(session, page, _ap(projet, "-G2").fonctions[0], 30, 40, cote="bas")  # x 35 40 45 50, y 60
    a9 = poser_boite_noire(session, page, _ap(projet, "-A9").fonctions[0], 30, 80, cote="haut", points=False,
                           designations=designations_a9)
    return g2, a9


def test_liaisons_distinguees_par_le_point(session, projet):
    page = creer_page(session, projet, "21", "x", DOC)
    g2, a9 = _boites_reliees(session, projet, page, ["1", "1", "2", "2"])
    sc = calculer_schema(session, projet)
    connexions = sorted(sc.resultat.connexions, key=lambda c: c.a.ordre)
    assert len(connexions) == 4
    # Affichage d'EPLAN : les deux « + » s'écrivent pareil ; ce sont deux points distincts.
    assert [(c.a.designation, c.b.designation) for c in connexions] == [
        ("=A1+S01-G2:+", "=A1+S01-A9:1"), ("=A1+S01-G2:+", "=A1+S01-A9:1"), ("=A1+S01-G2:-", "=A1+S01-A9:2"),
        ("=A1+S01-G2:-", "=A1+S01-A9:2")]
    # Deux points distincts ; les deux « + » d'un même point logique sont reliés dans l'appareil : un potentiel.
    assert len({c.a.id for c in connexions}) == 4 and len(sc.resultat.potentiels) == 2
    # Désignation seule ambiguë ; le rang (index interne) lève l'ambiguïté.
    with pytest.raises(ErreurDepot, match=r"ambiguë.*préciser le rang"):
        connexion_par_designations(sc, "-G2:+", "-A9:1")
    c2 = connexion_par_designations(sc, "-G2:+#2", "-A9:1#2")
    assert c2.a.id == g2.points[1].point.id and c2.b.id == a9.points[1].point.id
    assert connexion_par_designations(sc, "-G2:-#1", "-A9:2#1").a.id == g2.points[2].point.id
    # Numérotation des liaisons : une par connexion, comme pour des désignations différentes.
    assert len(numeroter_liaisons(session, projet)) == 4
    assert not [c for c in calculer_schema(session, projet).constats if c.regle == "schema.non_raccorde" and "G2" in c.message]


# --- boîte noire de plusieurs fonctions -----------------------------------------------------------------


def test_boite_de_plusieurs_fonctions(session, projet):
    page = creer_page(session, projet, "21", "x", DOC)
    alim, es = _fonction(projet, "-A1", "alimentation"), _fonction(projet, "-A1", "es")
    b = poser_boite_noire(session, page, alim, 30, 80, fonctions=[es])
    assert [pa.designation for pa in b.points] == ["L+", "M", "I0", "I1", "I2", "I3", "Q0", "Q1"]
    assert {pa.point.fonction.nom for pa in b.points} == {"alimentation", "es"}
    # La boîte représente aussi la fonction `es` : elle est placée.
    sc = calculer_schema(session, projet)
    assert b in sc.representations[es.id]
    # Un point d'une autre fonction ajouté ensuite ; une fonction d'un autre appareil est refusée.
    k1 = _ap(projet, "-K1")
    with pytest.raises(ErreurDepot, match="un seul appareil"):
        ajouter_point_appareil(session, b, "A1", fonction=k1.fonctions[0])
    with pytest.raises(ErreurDepot, match="un seul appareil"):
        poser_boite_noire(session, page, alim, 200, 80, fonctions=[k1.fonctions[0]])
    supprimer = b.points[-1]
    b.points.remove(supprimer)
    session.flush()
    pa = ajouter_point_appareil(session, b, "Q1", cote="bas", position=10, fonction=es)
    assert pa.point.fonction is es and pa.point.marquage == "Q1"
    # La macro de boîte noire garde la fonction de chaque point.
    m = creer_macro(session, page, "boite-a1", boite=b)
    points = m["variantes"][0]["boites_noires"][0]["points"]
    assert points[0] == {"designation": "L+", "position": 5}
    assert {"designation": "Q1", "cote": "bas", "position": 10, "fonction": "es"} in points


def test_symbole_dans_la_boite(session, projet):
    page = creer_page(session, projet, "21", "x", DOC)
    a9 = _ap(projet, "-A9")
    b = poser_boite_noire(session, page, a9.fonctions[0], 30, 40, largeur=60, hauteur=40, designations=["24V"])
    # Symbole posé dans la boîte : une fonction auxiliaire de l'appareil de la boîte (EPLAN : il en prend le repère).
    p = poser_symbole_dans_boite(session, b, 50, 50, symbole="contact_no", nom="contact")
    assert p.fonction.appareil is a9 and not p.fonction.est_principale and p.fonction.nom == "contact"
    assert symboles_de_boite(b) == [p]
    with pytest.raises(ErreurDepot, match="hors de la boîte"):
        poser_symbole_dans_boite(session, b, 200, 200, symbole="contact_no")
    k1 = _ap(projet, "-K1")
    # Un symbole d'un autre appareil posé hors de la boîte ne lui appartient pas.
    from tableau.db.depot_schemas import placer

    autre = placer(session, page, next(f for f in k1.fonctions if f.points), 200, 50)
    assert autre not in symboles_de_boite(b) and k1.identifiant == "-K1"
    # Les symboles de la boîte la suivent quand elle bouge.
    deplacer(session, b, 130, 40)
    assert (p.x, p.y) == (150, 50) and (autre.x, autre.y) == (200, 50)
    deplacer(session, b, 30, 40)
    # Sa macro emporte la boîte et ses symboles : macro de fenêtre (une macro de symbole n'a qu'une représentation).
    m = creer_macro(session, page, "boite-a9", boite=b)
    v = m["variantes"][0]
    assert m["type"] == "fenetre" and len(v["boites_noires"]) == 1
    assert [(x["fonction"], x["x"], x["y"]) for x in v["placements"]] == [("contact", 20, 10)]
    # Un symbole d'un autre appareil posé dans la boîte en reprend le repère (EPLAN : imbriqué, `-A9-K1`).
    poser_symbole_dans_boite(session, b, 70, 50, fonction=next(f for f in k1.fonctions if f.points and not f.placements))
    assert k1.identifiant == "-A9-K1" and k1.imbrique_dans is a9


# --- API et ligne de commande ---------------------------------------------------------------------------


@pytest.fixture
def base(fabrique, url_base, profil_double):
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        charger_demo(s, profil_double)
        p = creer_projet(s, "demo", "P1", "Projet un")
        ajouter_appareil(s, p, identifiant="-A1", structure=S01, article="acme:REL-4E2S")
        ajouter_appareil(s, p, identifiant="-A9", structure=S01, lettre="A")
        ajouter_appareil(s, p, identifiant="-G2", structure=S01, article="volta:PS-24-10-2X")
        creer_page(s, p, "21", "Automate", DOC)
        s.commit()
        return url, str(p.id)


def test_api(base):
    from tableau.api import creer_app

    url, projet = base
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    schema = c.get(f"/projets/{projet}/schema").json()
    page = schema["pages"][0]["id"]
    ap = {a["repere"]: a for a in schema["appareils"]}
    assert ap["=A1+S01-G2"]["fonctions"][0]["points"] == ["+", "+", "-", "-"]
    fn = {f["nom"]: f for f in ap["=A1+S01-A1"]["fonctions"]}
    b = c.post(f"/pages/{page}/boites_noires", json={"fonction": fn["alimentation"]["id"], "x": 30, "y": 80,
                                                     "fonctions": [fn["es"]["id"]]}).json()["id"]
    q = c.post(f"/boites_noires/{b}/points", json={"designation": "L+", "cote": "bas", "position": 5})
    assert q.status_code == 200  # désignation déjà posée : un second L+
    r = c.post(f"/boites_noires/{b}/symboles", json={"symbole": "contact_no", "nom": "contact", "x": 40, "y": 90})
    assert r.status_code == 200, r.text
    schema = c.get(f"/projets/{projet}/schema").json()
    a1 = next(a for a in schema["appareils"] if a["repere"] == "=A1+S01-A1")
    fn = {f["nom"]: f for f in a1["fonctions"]}
    assert fn["alimentation"]["points"] == ["L+", "M", "L+"]
    assert [x["type"] for x in fn["es"]["placements"]] == ["boite_noire"] and fn["contact"]["placements"][0]["type"] == "placement"
    hors = c.post(f"/boites_noires/{b}/symboles", json={"symbole": "contact_no", "x": 400, "y": 400})
    assert hors.status_code == 422
    assert "appareil.point_double" in [x["regle"] for x in c.get("/profils/demo/projets/P1/controles").json()]


def test_cli(base, capsys):
    from tableau.cli import main

    url, _ = base
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "boite-noire", "poser", "demo", "P1", "21", "30", "80", "--avec", "es", "--", "-A1"]) == 0
    assert capsys.readouterr().out.endswith(": L+ M I0 I1 I2 I3 Q0 Q1\n")
    assert main([*db, "boite-noire", "poser", "demo", "P1", "21", "200", "40", "--point", "PE", "--point", "PE", "--", "-A9"]) == 0
    assert capsys.readouterr().out.endswith(": PE PE\n")
    assert main([*db, "boite-noire", "point", "demo", "P1", "21", "PE", "--", "-A9"]) == 0
    assert "point =A1+S01-A9:PE (n° 3 de cette désignation) ajouté" in capsys.readouterr().out
    assert main([*db, "boite-noire", "symbole", "demo", "P1", "21", "40", "90", "--symbole", "contact_no", "--nom", "contact",
                 "--", "-A1"]) == 0
    assert "=A1+S01-A1 (contact) : symbole contact_no dans la boîte noire" in capsys.readouterr().out
    assert main([*db, "regles", "lister"]) == 0
    assert "appareil.point_double" in capsys.readouterr().out


def test_echange_xml_garde_les_points_en_double(session, projet):
    """L'échange XML du projet distingue les points par leur identifiant : deux « + » et les liaisons de chacun
    reviennent à l'identique."""
    from tableau.db.depot_projets import projet_par_code
    from tableau.db.depot_xml import importer_xml
    from tableau.exports.xml_projet import exporter_xml

    page = creer_page(session, projet, "21", "x", DOC)
    _boites_reliees(session, projet, page, ["1", "1", "2", "2"])
    xml = exporter_xml(session, projet)
    importer_xml(session, xml, "COPIE")
    copie = projet_par_code(session, projet.profil, "COPIE")
    assert [pt.marquage for pt in _ap(copie, "-G2").fonctions[0].points] == ["+", "+", "-", "-"]

    def bouts(p):
        return sorted((c.a.designation, c.b.designation) for c in calculer_schema(session, p).resultat.connexions)

    assert bouts(copie) == bouts(projet) and len(bouts(copie)) == 4
    assert exporter_xml(session, copie).replace(b"COPIE", b"P1").count(b"<point ") == xml.count(b"<point ")
