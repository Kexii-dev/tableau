"""Macros, finitions comme EPLAN : macro retournée (miroir) à l'insertion, macro d'implantation tournée, coudes et
sommets donnés par une variable, bord de macro posé avec la macro, affectation manuelle d'objets à un bord de macro
(dedans ou hors du bord), mise à jour des macros placées champ par champ et affectations de conducteurs d'un câble
extérieur gardées quand un appareil est refait ; XML, API et CLI."""

from __future__ import annotations

import pytest

from tableau.bibliotheque.macros import transformer_variante
from tableau.bibliotheque.schema import VarianteMacro
from tableau.db.depot import ErreurDepot
from tableau.db.depot_macros import (
    abandonner_affectation_bord,
    actualiser_insertion,
    affecter_objets_bord,
    contenu_bord,
    controler_bords_macro,
    creer_macro_bord,
    insertions,
    inserer_macro,
    poser_bord_macro,
)
from tableau.db.depot_projets import ajouter_appareil, creer_projet
from tableau.db.depot_schemas import creer_page, placer

from .conftest import PROFIL_DEMO
from .test_macros import _ap, _modifier_macro, _recharger
from .test_projets import charger_demo

S01 = "=A1+S01"

MACROS = """
macros:
  - code: relais-miroir
    type: fenetre
    variables:
      - {nom: x_coude, defaut: "-10"}
    appareils:
      - {identifiant: "-K5", article: "volta:RL-24-1W"}
    variantes:
      - code: A
        placements:
          - {appareil: "-K5", fonction: contact, x: 0, y: 20}
        interruptions:
          - {cle: "MIROIR", x: 5, y: 10, direction: gauche}
        liaisons:
          - {type: angle, x: 5, y: 5}
        lignes_liaison:
          - {x1: 5, y1: 40, x2: 20, y2: 50, points: [["{x_coude}", 50]]}
        objets:
          - {type: polyligne, x: 0, y: 0, points: [[0, 0], ["{x_coude}", "2,5"]]}
        cadre: {x: -5, y: 0, largeur: 30, hauteur: 60}
  - code: rail-tourne
    type: fenetre
    appareils:
      - {identifiant: "-K8", article: "volta:RL-24-1W"}
    variantes:
      - code: A
        representation: implantation
        objets_implantation:
          - {type: rail, designation: R1, x: 0, y: 0, longueur: 100, article: "acme:TS35-7.5"}
        appareils_implantation:
          - {appareil: "-K8", x: 10, y: 0, rail: R1}
"""


@pytest.fixture
def projet(session, copie_demo):
    profil = charger_demo(session, copie_demo)
    (copie_demo / "bibliotheque" / "macros" / "miroir.yaml").write_text(MACROS, encoding="utf-8")
    _recharger(session, profil, copie_demo)
    return creer_projet(session, "demo", "P1", "Projet un")


# --- miroir, rotation d'une implantation, variables dans les coudes ---------------------------------------


def test_transformation_des_symboles_de_liaison():
    v = VarianteMacro.model_validate({"liaisons": [{"type": "angle", "x": 5, "y": 0}, {"type": "t", "x": 0, "y": 5,
                                                                                         "cibles": "droite,bas"}]})
    m = transformer_variante(v, miroir=True)
    angle, t = m.liaisons
    # Angle (bras droite et bas) retourné : bras gauche et bas, soit l'angle tourné de 90°.
    assert (angle.x, angle.y, angle.rotation) == (-5, 0, 90)
    # T retourné : mêmes bras, l'ordre de câblage passe de droite à gauche.
    assert (t.rotation, t.cibles) == (0, "gauche,bas")
    tm = transformer_variante(v, 90, miroir=True).liaisons[1]
    assert tm.rotation == 90 and tm.cibles == "gauche,bas"  # bras réels : bas (droite retourné puis tourné), gauche


def test_macro_retournee(session, projet):
    page = creer_page(session, projet, "1", "Miroir", S01)
    r = inserer_macro(session, page, "relais-miroir", 100, 100, miroir=True)
    assert r.miroir and r.insertion.miroir and r.en_dict()["miroir"] is True
    (k,) = page.placements
    assert (k.x, k.y, k.rotation, k.miroir) == (100, 120, 0, True)
    (i,) = page.interruptions
    assert (i.x, i.y, i.direction) == (95, 110, "droite")
    (a,) = page.liaisons
    assert (a.x, a.y, a.rotation) == (95, 105, 90)
    (li,) = page.lignes_liaison
    assert li.sommets == [(95, 140), (110, 150), (80, 150)]  # coude donné par la variable {x_coude} = -10, retourné
    (o,) = page.objets
    assert [tuple(p) for p in o.points] == [(100, 100), (110, 102.5)]
    # Retournée puis tournée de 90° : (0, 20) → (0, 20) → (-20, 0).
    page2 = creer_page(session, projet, "2", "Miroir tourné", S01)
    r2 = inserer_macro(session, page2, "relais-miroir", 100, 100, miroir=True, rotation=90, valeurs={"x_coude": "-20"})
    (k,) = page2.placements
    assert (k.x, k.y, k.rotation, k.miroir) == (80, 100, 90, True)
    # La mise à jour rejoue le miroir.
    actualiser_insertion(session, r2.insertion, forcer=True)
    (k,) = page2.placements
    assert (k.x, k.y, k.rotation, k.miroir) == (80, 100, 90, True)
    # Une macro de page ne se retourne pas.
    with pytest.raises(ErreurDepot, match="ne se tourne ni ne se retourne"):
        inserer_macro(session, projet, "page-alimentation", structure=S01, miroir=True)
    with pytest.raises(ErreurDepot, match="nombre attendu|valeur refusée"):
        inserer_macro(session, page2, "relais-miroir", 0, 0, valeurs={"x_coude": "loin"})


def test_coudes_par_variable_controles_au_chargement():
    from tableau.bibliotheque.controle import verifier_macro
    from tableau.bibliotheque.lecture import lire_bibliotheque
    from tableau.bibliotheque.schema import Macro

    b = lire_bibliotheque(PROFIL_DEMO).bibliotheque
    m = Macro.model_validate({"code": "coude", "variables": [{"nom": "x", "defaut": "10"}],
                              "jeux": [{"nom": "faux", "valeurs": {"x": "abc"}}],
                              "variantes": [{"lignes_liaison": [{"x1": 0, "y1": 0, "x2": 20, "y2": 20,
                                                                 "points": [["{x}", 0]]}]}]})
    assert any("abc" in c.message for c in verifier_macro(m, b))


def test_macro_d_implantation_tournee(session, projet):
    from tableau.db.depot_implantation import dimensions

    impl = creer_page(session, projet, "2", "Implantation", S01, type_="implantation", echelle="1:5")
    r = inserer_macro(session, impl, "rail-tourne", 100, 100, rotation=90)
    (rail,) = impl.objets_implantation
    assert not rail.horizontal and (rail.x, rail.y, rail.hauteur) == (100 - rail.largeur, 100, 100)
    (q,) = impl.placements_implantation
    w, h = dimensions(q.fonction.articles[0].article)
    # Macro tournée de 90° dans le sens horaire (sens du SVG, celui des positions) : l'appareil aussi, soit 270° dans
    # le sens trigonométrique de la rotation d'implantation (revue du 21/11/2026 b, n° 15 ; le test figeait 90).
    assert q.rotation == 270 and (q.largeur, q.hauteur) == (h, w) and q.rail is rail
    assert q.y == 110  # 10 mm le long du rail, devenu vertical
    with pytest.raises(ErreurDepot, match="ne se retourne pas"):
        inserer_macro(session, impl, "rail-tourne", 300, 100, miroir=True)
    # La mise à jour repose l'implantation tournée.
    actualiser_insertion(session, r.insertion, forcer=True)
    (q,) = impl.placements_implantation
    assert q.rotation == 270 and q.y == 110 and not q.rail.horizontal


# --- bord de macro posé avec la macro ---------------------------------------------------------------------


def test_bord_pose_avec_la_macro(session, projet):
    page = creer_page(session, projet, "1", "Bord", S01)
    r = inserer_macro(session, page, "relais-miroir", 100, 100, rotation=90, bord=True)
    (b,) = page.bords_macro
    assert (b.nom, b.variante, b.usage, b.type) == ("relais-miroir", "A", "referencant", "fenetre")
    # Cadre (-5, 0, 30, 60) tourné de 90° autour du point d'insertion : (-60, -5, 60, 30).
    assert (b.x, b.y, b.largeur, b.hauteur, b.insertion_x, b.insertion_y) == (40, 95, 60, 30, 100, 100)
    assert not [c for c in controler_bords_macro(page) if c.regle == "macro.bord_reference"]
    # La mise à jour remplace le bord ; supprimé à la main, il n'est pas reposé.
    actualiser_insertion(session, r.insertion, forcer=True)
    session.expire(page)
    assert len(page.bords_macro) == 1
    from tableau.db.depot_schemas import supprimer

    supprimer(session, page.bords_macro[0])
    actualiser_insertion(session, r.insertion, forcer=True)
    session.expire(page)
    assert page.bords_macro == []
    # Sans `bord`, rien.
    page2 = creer_page(session, projet, "2", "Sans bord", S01)
    inserer_macro(session, page2, "relais-miroir", 100, 100)
    assert page2.bords_macro == []


# --- affectation manuelle d'objets à un bord ---------------------------------------------------------------


def _deux_relais(session, projet):
    page = creer_page(session, projet, "1", "Bords", S01)
    k1 = ajouter_appareil(session, projet, identifiant="-K1", structure=S01, article="volta:RL-24-1W")
    k2 = ajouter_appareil(session, projet, identifiant="-K2", structure=S01, article="volta:RL-24-1W")
    p1 = placer(session, page, next(f for f in k1.fonctions if f.nom == "bobine"), 50, 50)
    p2 = placer(session, page, next(f for f in k2.fonctions if f.nom == "bobine"), 200, 50)
    bord = poser_bord_macro(session, page, 40, 40, 30, 40, "deux")
    return page, bord, p1, p2


def test_affectation_manuelle_d_objets_au_bord(session, projet):
    page, bord, p1, p2 = _deux_relais(session, projet)
    assert contenu_bord(session, bord) == [p1]
    assert [a["identifiant"] for a in creer_macro_bord(session, bord)["appareils"]] == ["-K1"]
    # -K2, hors du bord, lui est affecté : le bord ne contient plus que les objets affectés.
    affecter_objets_bord(session, bord, [p2])
    assert bord.attribution_manuelle and contenu_bord(session, bord) == [p2]
    m = creer_macro_bord(session, bord)
    assert [a["identifiant"] for a in m["appareils"]] == ["-K2"]
    assert m["variantes"][0]["placements"][0]["x"] == 160  # relatif au point d'insertion du bord (40, 40)
    affecter_objets_bord(session, bord, [p1])
    assert {a["identifiant"] for a in creer_macro_bord(session, bord)["appareils"]} == {"-K1", "-K2"}
    affecter_objets_bord(session, bord, [p2], "retirer")
    assert contenu_bord(session, bord) == [p1]
    # Un objet supprimé disparaît de l'affectation ; une affectation vide laisse le bord vide.
    affecter_objets_bord(session, bord, [], "remplacer")
    assert "macro.bord_vide" in [c.regle for c in controler_bords_macro(page)]
    abandonner_affectation_bord(session, bord)
    assert not bord.attribution_manuelle and bord.objets == [] and contenu_bord(session, bord) == [p1]
    autre = creer_page(session, projet, "2", "Autre", S01)
    k3 = ajouter_appareil(session, projet, identifiant="-K3", structure=S01, article="volta:RL-24-1W")
    p3 = placer(session, autre, next(f for f in k3.fonctions if f.nom == "bobine"), 50, 50)
    with pytest.raises(ErreurDepot, match="page du bord"):
        affecter_objets_bord(session, bord, [p3])
    with pytest.raises(ErreurDepot, match="ajouter"):
        affecter_objets_bord(session, bord, [p2], "mettre")


def test_affectation_manuelle_xml(session, projet):
    from tableau.db.depot_projets import projet_par_code
    from tableau.db.depot_xml import importer_xml
    from tableau.exports.xml_projet import exporter_xml

    page, bord, p1, p2 = _deux_relais(session, projet)
    affecter_objets_bord(session, bord, [p2])
    xml = exporter_xml(session, projet)
    assert b'attribution-manuelle="true"' in xml
    importer_xml(session, xml, code="P2")
    copie = projet_par_code(session, projet.profil, "P2")
    from tableau.db.depot_macros import bords_macro

    (b,) = bords_macro(session, copie)
    (o,) = contenu_bord(session, b)
    assert b.attribution_manuelle and o.fonction.appareil.identifiant == "-K2" and o.page_id == b.page_id


# --- mise à jour champ par champ, affectations de conducteurs gardées ------------------------------------


def test_mise_a_jour_champ_par_champ(session, copie_demo):
    profil = charger_demo(session, copie_demo)
    projet = creer_projet(session, "demo", "P1", "Projet un")
    page = creer_page(session, projet, "1", "Départs", S01)
    inserer_macro(session, page, "depart-relais", 50, 40, valeurs={"libelle": "Ventilateur"})
    f1, x1 = _ap(projet, "=A1+S01-F1"), _ap(projet, "=A1+S01-X1")
    f1.libelle = {"fr": "Protection spéciale"}
    f1.proprietes = {"note": "à garder"}
    x1.libelle = {"fr": "Bornes à moi"}
    session.flush()
    _modifier_macro(copie_demo, "depart-relais.yaml",
                    ('libelle: "Protection {libelle}"', 'libelle: "Protection de {libelle}"'),
                    ('libelle: "Bornes {libelle}"', 'libelle: "Bornier {libelle}"'))
    _recharger(session, profil, copie_demo)
    (ins,) = insertions(session, projet)
    sim = actualiser_insertion(session, ins, simulation=True)
    assert sorted(c["cle"] for c in sim.conflits) == ["-F1:libelle", "-X1:libelle"]
    c = next(c for c in sim.conflits if c["cle"] == "-F1:libelle")
    assert c == {"cle": "-F1:libelle", "appareil": "=A1+S01-F1", "champ": "libelle", "projet": {"fr": "Protection spéciale"},
                 "macro": {"fr": "Protection de Ventilateur"}, "avant": {"fr": "Protection Ventilateur"}, "choix": "projet"}
    # -F1 : la macro l'emporte ; -X1 : le projet (défaut). La propriété ajoutée dans le projet reste.
    rap = actualiser_insertion(session, ins, choix={"-F1:libelle": "macro"})
    assert rap.ecrasees == ["=A1+S01-F1 : libellé"] and rap.gardees == ["=A1+S01-X1 : libellé"]
    session.expire_all()
    f1, x1 = _ap(projet, "=A1+S01-F1"), _ap(projet, "=A1+S01-X1")
    assert f1.libelle == {"fr": "Protection de Ventilateur"} and f1.proprietes == {"note": "à garder"}
    assert x1.libelle == {"fr": "Bornes à moi"}
    with pytest.raises(ErreurDepot, match="choix"):
        actualiser_insertion(session, ins, forcer=True, choix={"-F1:libelle": "les deux"})


def test_appareil_refait_garde_textes_et_affectations_de_cable(session, copie_demo):
    from tableau.db.depot_cables import affecter_conducteur, conducteurs_de, creer_cable, poser_cable
    from tableau.db.depot_schemas import calculer_schema

    profil = charger_demo(session, copie_demo)
    projet = creer_projet(session, "demo", "P1", "Projet un")
    page = creer_page(session, projet, "1", "Départs", S01)
    inserer_macro(session, page, "depart-relais", 50, 40)
    x1 = _ap(projet, "=A1+S01-X1")
    x1.libelle = {"fr": "Bornes du projet"}
    # Câble hors de la macro, en travers de la liaison -F1:2 → -X1:1 (y 60 à 70), conducteur 1 affecté à la main.
    w1 = creer_cable(session, projet, "acme:CBL-5G1.5", "-W1", S01)
    poser_cable(session, page, w1, 40, 65, 60, 65)
    conducteur = conducteurs_de(w1)[0]
    affecter_conducteur(session, conducteur, "=A1+S01-F1:2", "=A1+S01-X1:1")
    session.flush()

    _modifier_macro(copie_demo, "depart-relais.yaml", ("nombre: 2}]", "nombre: 3}]"))  # -X1 refait
    _recharger(session, profil, copie_demo)
    (ins,) = insertions(session, projet)
    rap = actualiser_insertion(session, ins)
    assert rap.refaits == ["=A1+S01-X1"] and len(rap.affectations_reprises) == 1 and rap.affectations_perdues == []
    assert "affectation(s) de conducteur gardée(s)" in rap.resume()
    session.expire_all()
    assert _ap(projet, "=A1+S01-X1").libelle == {"fr": "Bornes du projet"}  # changé dans le projet, pas dans la macro
    sc = calculer_schema(session, projet)
    cc = sc.cables[w1.id]
    porteuse = cc.affectations.get(conducteur.id)
    assert porteuse is not None and "=A1+S01-X1:1" in porteuse.cle
    assert not [c for c in sc.constats if c.regle == "cable.orpheline"]


def test_appareil_refait_garde_ponts_reserve_et_textes_des_bornes(session, copie_demo):
    """Revue du 21/11 (n° 5) : un bornier refait par la mise à jour garde ses ponts, ses réserves, les textes et
    propriétés saisis sur ses bornes ; ce qui n'a plus de borne est signalé, pas perdu en silence."""
    from tableau.db.depot_borniers import ajouter_pont, borne_par_repere, marquer_reserve, modifier_bornes

    profil = charger_demo(session, copie_demo)
    projet = creer_projet(session, "demo", "P1", "Projet un")
    page = creer_page(session, projet, "1", "Départs", S01)
    inserer_macro(session, page, "depart-relais", 50, 40)
    b1, b2 = borne_par_repere(projet, "=A1+S01-X1:1"), borne_par_repere(projet, "=A1+S01-X1:2")
    ajouter_pont(session, b1, b2)
    marquer_reserve(session, b2)
    modifier_bornes(session, [b1], {"texte": "Commun", "proprietes": {"repere_fil": "L+"}})
    session.flush()

    _modifier_macro(copie_demo, "depart-relais.yaml", ("nombre: 2}]", "nombre: 3}]"))  # -X1 refait
    _recharger(session, profil, copie_demo)
    (ins,) = insertions(session, projet)
    rap = actualiser_insertion(session, ins)
    assert rap.refaits == ["=A1+S01-X1"] and rap.donnees_perdues == []
    session.expire_all()
    x1 = _ap(projet, "=A1+S01-X1")
    assert len(x1.ponts) == 1
    assert {x1.ponts[0].borne_a.designation, x1.ponts[0].borne_b.designation} == {"1", "2"}
    b1, b2 = borne_par_repere(projet, "=A1+S01-X1:1"), borne_par_repere(projet, "=A1+S01-X1:2")
    assert b2.proprietes.get("reserve") is True and not borne_par_repere(projet, "=A1+S01-X1:3").proprietes.get("reserve")
    assert b1.libelle == {"fr": "Commun"} and b1.proprietes.get("repere_fil") == "L+"

    # La borne 3 reçoit une réserve et un pont, puis la macro revient à 2 bornes : la borne 3 et son pont sont signalés.
    b3 = borne_par_repere(projet, "=A1+S01-X1:3")
    ajouter_pont(session, b2, b3)
    marquer_reserve(session, b3)
    session.flush()
    _modifier_macro(copie_demo, "depart-relais.yaml", ("nombre: 3}]", "nombre: 2}]"))
    _recharger(session, profil, copie_demo)
    (ins,) = insertions(session, projet)
    rap = actualiser_insertion(session, ins)
    assert rap.refaits == ["=A1+S01-X1"]
    assert rap.donnees_perdues == ["=A1+S01-X1:3", "=A1+S01-X1:2–3"]
    assert rap.en_dict()["donnees_perdues"] == rap.donnees_perdues
    assert "données du projet non reprises" in rap.resume() and "=A1+S01-X1:3" in rap.resume()
    session.expire_all()
    x1 = _ap(projet, "=A1+S01-X1")
    assert len(x1.ponts) == 1 and borne_par_repere(projet, "=A1+S01-X1:2").proprietes.get("reserve") is True


def test_carte_refaite_garde_adresses_et_mnemoniques_du_projet(session, copie_demo):
    """Une carte d'automate refaite garde les adresses et mnémoniques changés dans le projet ; ceux que seul la macro a
    changés suivent la macro."""
    from tableau.db.depot_automates import creer_carte, modifier_point_automate, point_automate_par_repere, points_automate_de
    from tableau.db.depot_boites_noires import poser_boite_noire
    from tableau.db.depot_macros import creer_macro, ecrire_macro

    from .test_macros import _recharger

    profil = charger_demo(session, copie_demo)
    projet = creer_projet(session, "demo", "P1", "Projet un")
    page = creer_page(session, projet, "1", "Automate", S01)
    a1 = creer_carte(session, projet, "acme:CPU-4E2S", "-A1", S01, station="API1", chassis="0", emplacement="1")
    modifier_point_automate(session, point_automate_par_repere(projet, "-A1:I0"), mnemonique="Marche")
    poser_boite_noire(session, page, next(f for f in a1.fonctions if f.type == "boite_automate"), 55, 100, designations=["I0", "I1"])
    m = creer_macro(session, page, "carte", (50, 90, 200, 250))
    chemin = copie_demo / "bibliotheque" / "macros" / "copies.yaml"
    ecrire_macro(chemin, m)
    _recharger(session, profil, copie_demo)
    p2 = creer_page(session, projet, "2", "Copie", S01)
    carte = inserer_macro(session, p2, "carte", 50, 90).appareils[0]
    repere = carte.repere
    pts = {f.designation: f for f in points_automate_de(carte)}
    modifier_point_automate(session, pts["I1"], adresse="%I9.1", mnemonique="Arret")  # saisis dans le projet
    session.flush()

    m["appareils"][0]["automate"]["emplacement"] = "2"  # carte refaite
    m["appareils"][0]["points_automate"][0]["mnemonique"] = "Marche_pompe"  # changé dans la seule macro
    ecrire_macro(chemin, m)
    _recharger(session, profil, copie_demo)
    ins = next(i for i in insertions(session, projet) if i.code == "carte")
    rap = actualiser_insertion(session, ins)
    assert rap.refaits == [repere] and rap.donnees_perdues == []
    session.expire_all()
    carte = next(a for a in projet.appareils if a.repere == repere)
    pts = {f.designation: f for f in points_automate_de(carte)}
    assert (pts["I1"].adresse, pts["I1"].mnemonique) == ("%I9.1", "Arret")
    assert pts["I0"].mnemonique == "Marche_pompe"


# --- API et ligne de commande ---------------------------------------------------------------------------


def test_api(fabrique, url_base, copie_demo):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session
    
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        profil = charger_demo(s, copie_demo)
        (copie_demo / "bibliotheque" / "macros" / "miroir.yaml").write_text(MACROS, encoding="utf-8")
        _recharger(s, profil, copie_demo)
        p = creer_projet(s, "demo", "P1", "Projet un")
        page, bord, p1, p2 = _deux_relais(s, p)
        page2 = creer_page(s, p, "2", "Insertion", S01)
        s.commit()
        ids = {"page2": str(page2.id), "bord": str(bord.id), "p2": str(p2.id), "projet": str(p.id)}
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    r = c.post(f"/pages/{ids['page2']}/macros", json={"code": "relais-miroir", "x": 100, "y": 100, "miroir": True, "bord": True})
    assert r.status_code == 200, r.text
    assert r.json()["miroir"] is True
    ins = next(i for i in c.get(f"/projets/{ids['projet']}/insertions").json())
    assert ins["miroir"] is True
    assert c.get(f"/projets/{ids['projet']}/bords_macro").json()[-1]["usage"] == "referencant"
    r = c.put(f"/bords_macro/{ids['bord']}/objets", json={"objets": [{"type": "placements", "id": ids["p2"]}]})
    assert r.status_code == 200, r.text
    assert r.json() == {"attribution_manuelle": True, "objets": [{"type": "placements", "id": ids["p2"]}]}
    assert c.get(f"/bords_macro/{ids['bord']}/objets").json()["attribution_manuelle"] is True
    assert c.get(f"/bords_macro/{ids['bord']}/macro").json()["macro"]["appareils"][0]["identifiant"] == "-K2"
    assert c.put(f"/bords_macro/{ids['bord']}/objets", json={"objets": [{"type": "x", "id": "y"}]}).status_code == 422
    assert c.patch(f"/bords_macro/{ids['bord']}", json={"attribution_manuelle": False}).status_code == 200
    assert c.get(f"/bords_macro/{ids['bord']}/objets").json()["attribution_manuelle"] is False
    assert c.delete(f"/bords_macro/{ids['bord']}/objets").status_code == 200
    r = c.post(f"/insertions/{ins['id']}/actualiser", json={"forcer": True, "choix": {"-K5:libelle": "macro"}})
    assert r.status_code == 200 and r.json()["conflits"] == [] and r.json()["affectations_perdues"] == []
    assert c.post(f"/insertions/{ins['id']}/actualiser", json={"forcer": True, "choix": ["x"]}).status_code == 422


def test_cli(tmp_path, capsys, copie_demo):
    from tableau.cli import main
    from tableau.db.base import creer_moteur, fabrique_sessions, ouvrir_session

    url = f"sqlite:///{tmp_path / 'cli.db'}"
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    with ouvrir_session(fabrique_sessions(creer_moteur(url)), "test") as s:
        profil = charger_demo(s, copie_demo)
        (copie_demo / "bibliotheque" / "macros" / "miroir.yaml").write_text(MACROS, encoding="utf-8")
        _recharger(s, profil, copie_demo)
        p = creer_projet(s, "demo", "P1", "Projet un")
        _deux_relais(s, p)
        creer_page(s, p, "2", "Insertion", S01)
        s.commit()
    capsys.readouterr()
    assert main([*db, "macro", "inserer", "demo", "P1", "2", "100", "100", "relais-miroir", "--miroir", "--bord"]) == 0
    assert "retournée" in capsys.readouterr().out
    assert main([*db, "macro", "inserees", "demo", "P1"]) == 0
    assert "miroir" in capsys.readouterr().out
    assert main([*db, "macro", "bord-objets", "demo", "P1", "deux", "--repere", "=A1+S01-K2"]) == 0
    sortie = capsys.readouterr().out
    assert "affectation manuelle, 1 objet(s)" in sortie and "=A1+S01-K2" in sortie
    assert main([*db, "macro", "bord-objets", "demo", "P1", "deux", "--abandonner"]) == 0
    assert "objets dans le bord, 1 objet(s)" in capsys.readouterr().out
    assert main([*db, "macro", "actualiser", "demo", "P1", "--simulation"]) == 0
