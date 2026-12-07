"""Macros de fenêtre et de page (EPLAN) : format, contrôles, variables et jeux de valeurs, variantes de
représentation, insertion avec numérotation, création depuis une page, API et ligne de commande."""

from __future__ import annotations

import pytest
import yaml
from fastapi.testclient import TestClient

from tableau.bibliotheque.controle import verifier_bibliotheque, verifier_macro
from tableau.bibliotheque.lecture import lire_bibliotheque
from tableau.bibliotheque.macros import ErreurMacro, resoudre, substituer, variables_utilisees
from tableau.bibliotheque.schema import Macro
from tableau.constats import Gravite
from tableau.db.base import ouvrir_session
from tableau.db.bibliotheque import Macro as MacroDB
from tableau.db.depot import ErreurDepot
from tableau.db.depot_bibliotheque import charger_bibliotheque, macro_par_code
from tableau.db.depot_macros import creer_macro, ecrire_macro, inserer_macro
from tableau.db.depot_projets import ajouter_appareil, creer_projet
from tableau.db.depot_boites_noires import poser_boite_noire
from tableau.db.depot_schemas import (
    ajouter_interruption,
    ajouter_liaison,
    calculer_schema,
    creer_page,
    nom_page,
    pages,
)
from tableau.db.projets import Appareil
from tableau.profil import lire_profil
from tableau.standard.moteur import MoteurStandard

from .conftest import PROFIL_DEMO
from .test_projets import charger_demo

S01 = "=A1+S01"


@pytest.fixture
def projet(session):
    charger_demo(session)
    return creer_projet(session, "demo", "P1", "Projet un")


def _ap(projet, repere) -> Appareil:
    return next(a for a in projet.appareils if a.repere == repere)


def _cles(session, projet) -> set[tuple[str, str]]:
    return {c.cle for c in calculer_schema(session, projet).resultat.connexions}


# --- format et contrôles ------------------------------------------------------------------------


def test_lecture_du_profil_demo(profil_demo):
    lue = lire_bibliotheque(PROFIL_DEMO)
    macros = {m.code: m for m in lue.bibliotheque.macros}
    assert set(macros) == {"depart-relais", "page-alimentation", "fiche-m12"}
    dr = macros["depart-relais"]
    assert dr.type == "fenetre" and [v.code for v in dr.variantes] == ["A", "B"] and [j.nom for j in dr.jeux] == ["24V", "48V"]
    assert variables_utilisees(dr) == {"n", "libelle", "tension", "relais"}
    assert macros["page-alimentation"].type == "page" and len(macros["page-alimentation"].variantes[0].pages) == 1
    assert lue.origines["macros depart-relais"].name == "depart-relais.yaml"
    moteur = MoteurStandard.depuis_profil(profil_demo.profil)
    assert not [c for c in verifier_bibliotheque(lue.bibliotheque, moteur) if c.gravite is Gravite.ERREUR]


def test_substitution_et_resolution(profil_demo):
    dr = next(m for m in lire_bibliotheque(PROFIL_DEMO).bibliotheque.macros if m.code == "depart-relais")
    assert substituer({"a": "-K{n}", "b": ["{x} [y] {autre"]}, {"n": "3", "x": "X"}) == {"a": "-K3", "b": ["X [y] {autre"]}
    with pytest.raises(ErreurMacro, match="sans valeur"):
        substituer("{n}", {})
    appareils, v = resoudre(dr, "B", "48V", {"n": "7", "libelle": "Pompe"})
    assert [a.identifiant for a in appareils] == ["-F7", "-K7", "-X7"]
    assert appareils[1].article == "volta:RL-48-1W" and appareils[1].libelle == "Pompe" and appareils[0].libelle == "Protection Pompe"
    assert v.code == "B" and v.potentiels[0].tension == "+48VDC" and v.placements[2].appareil == "-K7"
    # Valeurs saisies > jeu > défauts.
    assert resoudre(dr, jeu="48V", valeurs={"tension": "+60VDC"})[1].potentiels[0].tension == "+60VDC"
    for appel, motif in ((lambda: resoudre(dr, "Z"), "variante 'Z'"), (lambda: resoudre(dr, jeu="12V"), "jeu de valeurs '12V'"),
                         (lambda: resoudre(dr, valeurs={"inconnue": "1"}), "variable 'inconnue' inconnue")):
        with pytest.raises(ErreurMacro, match=motif):
            appel()


def _macro(**champs) -> Macro:
    base = {"code": "essai", "appareils": [{"identifiant": "-K1", "article": "volta:RL-24-1W"}],
            "variantes": [{"code": "A", "placements": [{"appareil": "-K1", "fonction": "bobine", "x": 0, "y": 0}]}]}
    return Macro.model_validate({**base, **champs})


def test_controles_des_macros(profil_demo):
    b = lire_bibliotheque(PROFIL_DEMO).bibliotheque
    moteur = MoteurStandard.depuis_profil(profil_demo.profil)

    def erreurs(m: Macro) -> list[str]:
        return [c.message for c in verifier_macro(m, b, moteur) if c.gravite is Gravite.ERREUR]

    assert erreurs(_macro()) == []
    assert erreurs(_macro(appareils=[{"identifiant": "-K{n}", "article": "volta:RL-24-1W"}],
                          variantes=[{"placements": [{"appareil": "-K{n}", "x": 0, "y": 0}]}])) == ["variable {n} non déclarée"]
    assert "jeu 'j' : variable 'x' non déclarée" in erreurs(_macro(jeux=[{"nom": "j", "valeurs": {"x": "1"}}]))
    assert erreurs(_macro(appareils=[{"identifiant": "-K1", "article": "volta:RIEN"}])) == ["article 'volta:RIEN' inconnu"]
    # Article donné par une variable : contrôlé avec chaque jeu de valeurs.
    variable = dict(variables=[{"nom": "r", "defaut": "volta:RL-24-1W"}], jeux=[{"nom": "faux", "valeurs": {"r": "volta:RIEN"}}],
                    appareils=[{"identifiant": "-K1", "article": "{r}"}])
    assert erreurs(_macro(**variable)) == ["article 'volta:RIEN' inconnu"]
    assert "fonction 'rien' absente de l'appareil (bobine, contact)" in erreurs(
        _macro(variantes=[{"placements": [{"appareil": "-K1", "fonction": "rien", "x": 0, "y": 0}]}]))
    assert "symbole 'borne' inconnu ou d'une autre définition que 'bobine'" in erreurs(
        _macro(variantes=[{"placements": [{"appareil": "-K1", "fonction": "bobine", "symbole": "borne", "x": 0, "y": 0}]}]))
    assert "aucun symbole pour la définition 'boite_noire' : la représenter en boîte noire" in erreurs(
        _macro(appareils=[{"identifiant": "-A1", "article": "acme:REL-4E2S"}], variantes=[{"placements": [{"appareil": "-A1", "x": 0, "y": 0}]}]))
    assert erreurs(_macro(appareils=[{"identifiant": "-A1", "article": "acme:REL-4E2S"}],
                          variantes=[{"boites_noires": [{"appareil": "-A1", "fonction": "es", "x": 0, "y": 0}]}])) == []
    assert "appareil '-K9' absent de la macro" in erreurs(_macro(variantes=[{"placements": [{"appareil": "-K9", "x": 0, "y": 0}]}]))
    assert "placement en 1, 0 hors de la grille de 2.5 mm" in erreurs(
        _macro(variantes=[{"placements": [{"appareil": "-K1", "fonction": "bobine", "x": 1, "y": 0}]}]))
    assert "macro essai : variantes : en double" in erreurs(_macro(variantes=[{"code": "A"}, {"code": "A"}]))
    assert "une macro de fenêtre n'a pas de pages" in erreurs(_macro(variantes=[{"pages": [{"numero": 1}]}]))
    assert "une macro de page décrit son contenu dans `pages`" in erreurs(_macro(type="page"))
    assert "repère '-Z1' : lettre 'Z' absente de la table des lettres" in erreurs(_macro(appareils=[{"identifiant": "-Z1", "article": "volta:RL-24-1W"}],
                                                                                         variantes=[{"code": "A"}]))
    # Borne d'un bornier : fonction et désignation.
    bornier = dict(appareils=[{"identifiant": "-X1", "bornes": [{"article": "acme:TB-2.5-GR", "nombre": 2}]}])
    assert erreurs(_macro(**bornier, variantes=[{"placements": [{"appareil": "-X1", "fonction": "etage", "designation": "2", "x": 0, "y": 0}]}])) == []
    assert "fonction 'etage' (désignation 3) absente de l'appareil (definition_bornier, etage:1, etage:2)" in erreurs(
        _macro(**bornier, variantes=[{"placements": [{"appareil": "-X1", "fonction": "etage", "designation": "3", "x": 0, "y": 0}]}]))
    assert "l'article volta:RL-24-1W n'est pas une borne" in erreurs(
        _macro(appareils=[{"identifiant": "-X1", "bornes": [{"article": "volta:RL-24-1W"}]}], variantes=[{"code": "A"}]))
    # Un appareil non représenté dans une variante : avertissement.
    assert [c.message for c in verifier_macro(_macro(variantes=[{"code": "A"}]), b, moteur)] == ["appareil -K1 non représenté"]


def test_chargement_versionne(session, copie_demo):
    profil = charger_demo(session, copie_demo)
    m = macro_par_code(session, profil, "depart-relais")
    assert (m.type, m.version, m.nom["fr"]) == ("fenetre", 1, "Départ relais") and m.lire().code == "depart-relais"
    fichier = copie_demo / "bibliotheque" / "macros" / "depart-relais.yaml"
    fichier.write_text(fichier.read_text(encoding="utf-8").replace("defaut: Départ", "defaut: Sortie"), encoding="utf-8")
    r = charger_bibliotheque(session, profil, lire_bibliotheque(copie_demo))
    assert r.compteurs[("macro", "modifié(s)")] == 1 and m.version == 2
    fichier.unlink()
    r = charger_bibliotheque(session, profil, lire_bibliotheque(copie_demo))
    assert r.compteurs[("macro", "supprimé(s)")] == 1
    assert sorted(x.code for x in session.query(MacroDB).filter_by(profil_id=profil.id)) == ["fiche-m12", "page-alimentation"]
    with pytest.raises(ErreurDepot, match="macro inconnue"):
        macro_par_code(session, profil, "depart-relais")


# --- insertion -------------------------------------------------------------------------------------


def test_insertion_variante_jeu_valeurs(session, projet):
    page = creer_page(session, projet, "1", "Départs", S01)
    r = inserer_macro(session, page, "depart-relais", 50, 41)  # aligné sur la grille : (50, 40)
    assert (r.variante, r.jeu, r.renumerotations, r.pages) == ("A", None, [], [page])
    assert [a.repere for a in r.appareils] == ["=A1+S01-F1", "=A1+S01-K1", "=A1+S01-X1"]
    k1 = _ap(projet, "=A1+S01-K1")
    assert k1.libelle == {"fr": "Départ"} and k1.principales[0].articles[0].article.cle == "volta:RL-24-1W"
    assert [f.designation for f in _ap(projet, "=A1+S01-X1").fonctions if f.type == "borne"] == ["1", "2"]
    positions = sorted((p.fonction.repere, p.x, p.y, p.rotation) for p in page.placements)
    assert positions == [("=A1+S01-F1", 50, 40, 0), ("=A1+S01-K1", 45, 90, 0), ("=A1+S01-X1:1", 47.5, 70, 0), ("=A1+S01-X1:2", 47.5, 120, 0)]
    assert [(d.x, d.y, d.tension) for d in page.definitions] == [(50, 65, "+24VDC")] and page.objets[0].contenu == "Départ"

    r = inserer_macro(session, page, "depart-relais", 100, 40, variante="B", jeu="48V", valeurs={"n": "5", "libelle": "Pompe"})
    assert (r.variante, r.jeu, [a.repere for a in r.appareils]) == ("B", "48V", ["=A1+S01-F5", "=A1+S01-K5", "=A1+S01-X5"])
    k5 = _ap(projet, "=A1+S01-K5")
    assert k5.principales[0].articles[0].article.cle == "volta:RL-48-1W" and k5.libelle == {"fr": "Pompe"}
    assert {(p.x, p.y, p.rotation) for p in page.placements if p.fonction.appareil is k5} == {(150, 45, 270)}
    assert {d.tension for d in page.definitions} == {"+24VDC", "+48VDC"}
    # Structure d'insertion donnée.
    r = inserer_macro(session, page, "depart-relais", 200, 40, structure="=A2+S02")
    assert [a.repere for a in r.appareils] == ["=A2+S02-F1", "=A2+S02-K1", "=A2+S02-X1"] and r.renumerotations == []


def test_numerotation_a_l_insertion(session, projet):
    page = creer_page(session, projet, "1", "Départs", S01)
    ajouter_appareil(session, projet, identifiant="-K1", structure=S01, article="volta:RL-24-1W")
    inserer_macro(session, page, "depart-relais", 50, 40)
    r = inserer_macro(session, page, "depart-relais", 150, 40)
    # Premier libre (règle du standard) : -F2 (seul -F1 est pris), -K3 (-K1 et -K2 pris), -X2.
    assert [a.repere for a in r.appareils] == ["=A1+S01-F2", "=A1+S01-K3", "=A1+S01-X2"]
    assert r.renumerotations == [("=A1+S01-F1", "=A1+S01-F2"), ("=A1+S01-K1", "=A1+S01-K3"), ("=A1+S01-X1", "=A1+S01-X2")]
    # Les représentations suivent leur appareil renuméroté.
    k3 = _ap(projet, "=A1+S01-K3")
    assert [(p.x, p.y) for p in page.placements if p.fonction.appareil is k3] == [(145, 90)]
    assert ("=A1+S01-X2:1", "=A1+S01-K3:A1") in _cles(session, projet)


def test_autoconnecting_apres_insertion(session, projet):
    """Les liaisons naissent des points alignés : à l'intérieur de la macro et avec la page."""
    page = creer_page(session, projet, "1", "Départs", S01)
    ajouter_interruption(session, page, "+24V", 20, 20, "droite")
    ajouter_liaison(session, page, "angle", 60, 20, rotation=90)  # gauche + bas, au-dessus du point d'insertion
    inserer_macro(session, page, "depart-relais", 60, 40)
    cles = _cles(session, projet)
    assert {("=A1+S01-F1:2", "=A1+S01-X1:1"), ("=A1+S01-X1:1", "=A1+S01-K1:A1"), ("=A1+S01-K1:A2", "=A1+S01-X1:2")} <= cles
    sc = calculer_schema(session, projet)
    f1 = next(pt for pt in _ap(projet, "=A1+S01-F1").principales[0].points if pt.marquage == "1")
    assert sc.potentiel_point(f1.id) is not None and len(sc.segments[page.id]) == 5  # interruption–angle–F1, F1–X1–K1–X1
    # La variante horizontale se relie de gauche à droite.
    p2 = creer_page(session, projet, "2", "Horizontal", S01)
    inserer_macro(session, p2, "depart-relais", 40, 40, variante="B")
    assert ("=A1+S01-K2:A2", "=A1+S01-X2:2") in _cles(session, projet)


def test_macro_de_page(session, projet):
    creer_page(session, projet, "1", "Garde", S01, type_="garde")
    r = inserer_macro(session, projet, "page-alimentation", structure=S01)
    assert [nom_page(p) for p in r.pages] == ["=A1+S01/2"] and r.pages[0].nom == {"fr": "Alimentation 24 V", "de": "Stromversorgung 24 V",
                                                                                  "en": "24 V power supply"}
    assert [a.repere for a in r.appareils] == ["=A1+S01-G1", "=A1+S01-F1"]
    pg = r.pages[0]
    assert (len(pg.placements), len(pg.liaisons), len(pg.interruptions), len(pg.definitions), len(pg.objets)) == (2, 2, 2, 2, 1)
    assert ("=A1+S01-G1:+", "=A1+S01-F1:1") in _cles(session, projet)
    # Deuxième insertion : pages à la suite, appareils renumérotés ; numéro donné.
    r = inserer_macro(session, pg, "page-alimentation")
    assert [nom_page(p) for p in r.pages] == ["=A1+S01/3"] and [a.repere for a in r.appareils] == ["=A1+S01-G2", "=A1+S01-F2"]
    r = inserer_macro(session, projet, "page-alimentation", structure="=A2", numero="10")
    assert [nom_page(p) for p in r.pages] == ["=A2/10"] and r.renumerotations == []


def test_refus_transactionnel(session, projet):
    page = creer_page(session, projet, "1", "Départs", S01)
    inserer_macro(session, projet, "page-alimentation", structure=S01)  # page 2, -G1, -F1
    avant = (len(projet.appareils), len(pages(session, projet)), len(page.placements))
    # La page 2 existe déjà : refusé après la création des appareils, rien ne reste.
    with pytest.raises(ErreurDepot, match="page =A1\\+S01/2 déjà présente"):
        inserer_macro(session, projet, "page-alimentation", structure=S01, numero="2")
    session.expire_all()
    assert (len(projet.appareils), len(pages(session, projet)), len(page.placements)) == avant
    for appel, motif in (
        (lambda: inserer_macro(session, projet, "depart-relais"), "s'insère sur une page"),
        (lambda: inserer_macro(session, page, "depart-relais", valeurs={"x": "1"}), "variable 'x' inconnue"),
        (lambda: inserer_macro(session, page, "depart-relais", valeurs={"relais": "volta:RIEN"}), "article 'volta:RIEN' absent"),
        (lambda: inserer_macro(session, page, "depart-relais", valeurs={"n": "x"}), "repère '-Fx' refusé"),
        (lambda: inserer_macro(session, page, "inconnue"), "macro inconnue"),
    ):
        with pytest.raises(ErreurDepot, match=motif):
            appel()
        session.expire_all()
        assert (len(projet.appareils), len(pages(session, projet)), len(page.placements)) == avant


# --- création depuis une page, puis réinsertion -------------------------------------------------------


def test_creer_puis_reinserer(session, copie_demo):
    profil = charger_demo(session, copie_demo)
    projet = creer_projet(session, "demo", "P1", "Projet un")
    page = creer_page(session, projet, "1", "Départs", S01)
    ajouter_interruption(session, page, "+24V", 20, 20, "droite")
    ajouter_liaison(session, page, "angle", 60, 20, rotation=90)
    inserer_macro(session, page, "depart-relais", 60, 40, valeurs={"libelle": "Ventilateur"})
    a1 = ajouter_appareil(session, projet, identifiant="-A1", structure=S01, article="acme:REL-4E2S")
    poser_boite_noire(session, page, next(f for f in a1.fonctions if f.nom == "es"), 100, 150, cote="bas")

    # Fenêtre : la zone prend le départ (pas l'interruption ni l'angle), coordonnées relatives à son coin.
    m = creer_macro(session, page, "depart-copie", (50, 30, 90, 140), nom="Copie")
    assert (m["code"], m["type"], m["nom"]) == ("depart-copie", "fenetre", {"fr": "Copie"})
    assert [a["identifiant"] for a in m["appareils"]] == ["-F1", "-K1", "-X1"]
    assert m["appareils"][1] == {"identifiant": "-K1", "article": "volta:RL-24-1W", "libelle": {"fr": "Ventilateur"}}
    assert m["appareils"][2]["bornes"] == [{"article": "acme:TB-2.5-GR", "nombre": 2, "debut": 1}]
    v = m["variantes"][0]
    assert v["code"] == "A" and v["placements"][0] == {"appareil": "-F1", "fonction": "pole-1", "symbole": "disjoncteur", "x": 10, "y": 10}
    assert "liaisons" not in v and "interruptions" not in v and v["potentiels"] == [{"x": 10, "y": 35, "tension": "+24VDC"}]

    fichier = copie_demo / "bibliotheque" / "macros" / "copies.yaml"
    ecrire_macro(fichier, m)
    ecrire_macro(fichier, creer_macro(session, page, "page-copie"))  # page entière : macro de page
    ecrire_macro(fichier, m)  # même code : remplacée
    assert [x["code"] for x in yaml.safe_load(fichier.read_text(encoding="utf-8"))["macros"]] == ["page-copie", "depart-copie"]
    r = charger_bibliotheque(session, profil, lire_bibliotheque(copie_demo), MoteurStandard.depuis_profil(lire_profil(copie_demo).profil))
    assert r.compteurs[("macro", "créé(s)")] == 2

    # Réinsertion de la fenêtre : mêmes liaisons, appareils renumérotés.
    p2 = creer_page(session, projet, "2", "Copie", S01)
    ri = inserer_macro(session, p2, "depart-copie", 50, 30)
    assert [a.repere for a in ri.appareils] == ["=A1+S01-F2", "=A1+S01-K2", "=A1+S01-X2"]
    assert sorted((p.fonction.repere.replace("2", "1", 1), p.x, p.y) for p in p2.placements) == sorted(
        (p.fonction.repere, p.x, p.y) for p in page.placements)
    assert {("=A1+S01-F2:2", "=A1+S01-X2:1"), ("=A1+S01-X2:1", "=A1+S01-K2:A1"), ("=A1+S01-K2:A2", "=A1+S01-X2:2")} <= _cles(session, projet)

    # Réinsertion de la page entière : même contenu, boîte noire et points compris.
    rp = inserer_macro(session, projet, "page-copie", structure="=A2")
    p3 = rp.pages[0]
    assert nom_page(p3) == "=A2/1" and [a.repere for a in rp.appareils] == ["=A2-A1", "=A2-F1", "=A2-K1", "=A2-X1"]
    assert (len(p3.placements), len(p3.liaisons), len(p3.interruptions), len(p3.definitions), len(p3.objets), len(p3.boites_noires)) == \
        (len(page.placements), len(page.liaisons), len(page.interruptions), len(page.definitions), len(page.objets), 1)
    b = p3.boites_noires[0]
    assert (b.x, b.y, [(pa.designation, pa.cote, pa.position) for pa in b.points]) == (
        100, 150, [(pa.designation, pa.cote, pa.position) for pa in page.boites_noires[0].points])
    sc = calculer_schema(session, projet)
    seg = {pid: len(x) for pid, x in sc.segments.items()}
    assert seg[p3.id] == seg[page.id]


# --- API, ligne de commande, démonstration ----------------------------------------------------------


@pytest.fixture
def base(fabrique, url_base):
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        charger_demo(s)
        p = creer_projet(s, "demo", "P1", "Projet un")
        creer_page(s, p, "1", "Départs", S01)
        s.commit()
        return url, str(p.id)


def test_api(base):
    from tableau.api import creer_app

    url, projet = base
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    macros = {m["code"]: m for m in c.get("/profils/demo/macros").json()}
    dr = macros["depart-relais"]
    assert (dr["type"], [v["code"] for v in dr["variantes"]], [j["nom"] for j in dr["jeux"]]) == ("fenetre", ["A", "B"], ["24V", "48V"])
    assert dr["variables"][0] == {"nom": "n", "description": {"fr": "Numéro du départ (repères -F, -K, -X)"}, "defaut": "1"}
    assert dr["variantes"][1]["nom"]["fr"] == "Horizontale" and macros["page-alimentation"]["type"] == "page"
    page = c.get(f"/projets/{projet}/schema").json()["pages"][0]["id"]
    r = c.post(f"/pages/{page}/macros", json={"code": "depart-relais", "x": 50, "y": 40, "variante": "B", "jeu": "48V",
                                              "valeurs": {"libelle": "Pompe"}})
    assert r.status_code == 200, r.text
    assert [a["repere"] for a in r.json()["appareils"]] == ["=A1+S01-F1", "=A1+S01-K1", "=A1+S01-X1"] and r.json()["objets"] == 6
    r = c.post(f"/pages/{page}/macros", json={"code": "depart-relais", "x": 50, "y": 80}).json()
    assert r["renumerotations"][0] == {"avant": "=A1+S01-F1", "apres": "=A1+S01-F2"}
    r = c.post(f"/pages/{page}/macros", json={"code": "depart-relais", "x": 0, "y": 0, "jeu": "12V"})
    assert r.status_code == 422 and "jeu de valeurs '12V'" in r.json()["detail"]
    assert c.post(f"/pages/{page}/macros", json={"code": "depart-relais", "valeurs": "x"}).status_code == 422
    r = c.post(f"/projets/{projet}/macros", json={"code": "page-alimentation", "structure": S01}).json()
    assert [p["nom_complet"] for p in r["pages"]] == ["=A1+S01/2"] and r["type"] == "page"
    noms = [p["nom_complet"] for p in c.get(f"/projets/{projet}/schema").json()["pages"]]
    assert noms == ["=A1+S01/1", "=A1+S01/2"]
    lecture = TestClient(creer_app(url))
    assert lecture.post(f"/pages/{page}/macros", json={"code": "depart-relais"}).status_code == 403
    assert len(lecture.get("/profils/demo/macros").json()) == 3
    r = c.post(f"/pages/{page}/macros", json={"code": "depart-relais", "x": 0, "y": 0, "adresses": "garder"})
    assert r.status_code == 422 and "adresses automate" in r.json()["detail"]


def test_cli(base, tmp_path, capsys):
    from tableau.cli import main

    url, _ = base
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "macro", "lister", "demo"]) == 0
    sortie = capsys.readouterr().out
    assert "depart-relais            fenetre  Départ relais  [variantes A B]" in sortie and "    jeu 48V : tension=+48VDC, relais=volta:RL-48-1W" in sortie
    assert "    {n} = 1  Numéro du départ (repères -F, -K, -X)" in sortie
    assert main([*db, "macro", "inserer", "demo", "P1", "1", "50", "40", "depart-relais", "--variante", "B", "--jeu", "48V",
                 "--valeur", "libelle=Pompe", "--valeur", "n=3"]) == 0
    assert "macro depart-relais (variante B, jeu 48V) insérée : 3 appareil(s), 6 objet(s) sur =A1+S01/1" in capsys.readouterr().out
    assert main([*db, "macro", "inserer", "demo", "P1", "1", "50", "100", "depart-relais", "--valeur", "n=3"]) == 0
    assert "renuméroté(s) : =A1+S01-F3 → =A1+S01-F1" in capsys.readouterr().out
    assert main([*db, "macro", "inserer", "demo", "P1", "-", "0", "0", "page-alimentation", "--structure", "=A1+S01"]) == 0
    assert "sur =A1+S01/2" in capsys.readouterr().out
    assert main([*db, "macro", "inserer", "demo", "P1", "1", "200", "40", "fiche-m12", "--adresses", "vider"]) == 0
    assert "macro fiche-m12 (variante A) insérée : 3 appareil(s), 8 objet(s)" in capsys.readouterr().out
    assert main([*db, "macro", "inserer", "demo", "P1", "1", "0", "0", "depart-relais", "--jeu", "12V"]) == 1
    assert "jeu de valeurs '12V'" in capsys.readouterr().err
    fichier = tmp_path / "macros.yaml"
    assert main([*db, "macro", "creer", "demo", "P1", "1", "--fichier", str(fichier), "--zone", "40,30,160,90", "--code", "copie"]) == 0
    assert f"macro copie (fenetre) écrite dans {fichier} : 3 appareil(s), 4 représentation(s)" in capsys.readouterr().out
    assert main([*db, "macro", "creer", "demo", "P1", "2", "--fichier", str(fichier)]) == 0
    assert "macro page-2 (page) écrite" in capsys.readouterr().out
    assert [m["code"] for m in yaml.safe_load(fichier.read_text(encoding="utf-8"))["macros"]] == ["copie", "page-2"]
    assert main([*db, "macro", "creer", "demo", "P1", "1", "--fichier", str(fichier), "--zone", "1,2,3"]) == 1


# --- câbles, fiches, automates, implantation (comme EPLAN) ---------------------------------------------


def _recharger(session, profil, dossier):
    r = charger_bibliotheque(session, profil, lire_bibliotheque(dossier), MoteurStandard.depuis_profil(lire_profil(dossier).profil))
    assert not [c for c in r.constats if c.gravite is Gravite.ERREUR], r.constats
    return r


def test_macro_cable_et_fiche_aller_retour(session, copie_demo):
    from tableau.db.depot_cables import affecter_conducteurs, conducteurs_de, creer_cable, lire_cable, poser_cable
    from tableau.db.depot_fiches import ajouter_broches, broches_de, creer_fiche
    from tableau.db.depot_projets import ajouter_bornes, creer_bornier
    from tableau.db.depot_schemas import placer

    profil = charger_demo(session, copie_demo)
    projet = creer_projet(session, "demo", "P1", "Projet un")
    page = creer_page(session, projet, "1", "Fiche", S01)
    x1 = creer_bornier(session, projet, "-X1", S01)
    ajouter_bornes(session, x1, "acme:TB-2.5-GR", 2)
    x3 = creer_fiche(session, projet, identifiant="-X3", structure=S01)
    ajouter_broches(session, x3, "male", 2)
    ajouter_broches(session, x3, "femelle", 2, debut=1)
    w1 = creer_cable(session, projet, "acme:CBL-5G1.5", "-W1", S01, longueur=3)
    borne = {f.designation: f for f in x1.fonctions if f.type == "borne"}
    broche = {(f.designation, f.type): f for f in broches_de(x3)}
    placer(session, page, borne["1"], 57.5, 60)                            # bas en (60, 70)
    placer(session, page, broche[("1", "broche_male")], 57.5, 100)         # haut en (60, 100)
    placer(session, page, broche[("1", "broche_femelle")], 77.5, 100)      # bas en (80, 110)
    placer(session, page, borne["2"], 77.5, 140)                           # haut en (80, 140)
    poser_cable(session, page, w1, 70, 125, 90, 125)                      # coupe X3:1 (femelle) → X1:2
    affecter_conducteurs(session, w1)
    assert [(f.designation, f.affectation is not None) for f in conducteurs_de(w1)][0] == ("BK", True)

    # Création : le câble (article, longueur), son trait et l'affectation ; la fiche (définition, broches) et
    # les broches mâle 1 et femelle 1 distinguées par leur définition.
    m = creer_macro(session, page, "fiche-cable", (50, 50, 100, 150))
    ap = {a["identifiant"]: a for a in m["appareils"]}
    assert ap["-W1"] == {"identifiant": "-W1", "article": "acme:CBL-5G1.5", "proprietes": {"longueur": 3}}
    assert ap["-X3"]["definition"] == "definition_fiche" and ap["-X3"]["broches"] == [
        {"type": "male", "nombre": 2, "debut": 1, "definition": "broche_male"},
        {"type": "femelle", "nombre": 2, "debut": 1, "definition": "broche_femelle"}]
    assert "fonctions" not in ap["-X3"]
    v = m["variantes"][0]
    assert [(p["appareil"], p.get("designation"), p.get("definition")) for p in v["placements"]] == [
        ("-X1", "1", None), ("-X3", "1", "broche_male"), ("-X3", "1", "broche_femelle"), ("-X1", "2", None)]
    assert v["traits_cable"] == [{"appareil": "-W1", "x1": 20, "y1": 75, "x2": 40, "y2": 75}]
    assert v["affectations"] == [{"cable": "-W1", "conducteur": "BK", "de": "-X3:1", "vers": "-X1:2", "automatique": True}]

    ecrire_macro(copie_demo / "bibliotheque" / "macros" / "copies.yaml", m)
    _recharger(session, profil, copie_demo)

    # Insertion : appareils renumérotés, même trait, même conducteur sur la même connexion.
    p2 = creer_page(session, projet, "2", "Copie", S01)
    r = inserer_macro(session, p2, "fiche-cable", 50, 50)
    assert [a.repere for a in r.appareils] == ["=A1+S01-W2", "=A1+S01-X2", "=A1+S01-X4"]
    w2 = r.appareils[0]
    assert w2.proprietes == {"longueur": 3} and [(d.x1, d.y1, d.x2, d.y2) for d in p2.definitions_cable] == [(70, 125, 90, 125)]
    x = lire_cable(session, w2)
    bk = next(c for c in x["conducteurs"] if c["designation"] == "BK")
    assert bk["automatique"] and (bk["connexion"]["de"], bk["connexion"]["vers"], bk["connexion"]["de_broche"]) == (
        "=A1+S01-X4:1", "=A1+S01-X2:2", "1")
    assert sorted((f.designation, f.type) for f in broches_de(r.appareils[2])) == sorted((f.designation, f.type) for f in broches_de(x3))
    assert not [c for c in calculer_schema(session, projet).constats if c.regle.startswith(("cable.", "fiche.doublon"))]


def test_macro_carte_d_automate(session, copie_demo):
    from tableau.db.depot_automates import creer_carte, modifier_point_automate, point_automate_par_repere, points_automate_de, reglages

    profil = charger_demo(session, copie_demo)
    projet = creer_projet(session, "demo", "P1", "Projet un")
    page = creer_page(session, projet, "1", "Automate", S01)
    a1 = creer_carte(session, projet, "acme:CPU-4E2S", "-A1", S01, station="API1", chassis="0", emplacement="1")
    modifier_point_automate(session, point_automate_par_repere(projet, "-A1:I0"), mnemonique="Marche_pompe", texte="Marche pompe")
    poser_boite_noire(session, page, next(f for f in a1.fonctions if f.type == "boite_automate"), 55, 100, designations=["I0", "I1"])
    m = creer_macro(session, page, "carte", (50, 90, 200, 250))
    a = m["appareils"][0]
    assert a["automate"] == {"station": "API1", "chassis": "0", "emplacement": "1", "adresse_depart": 0}
    assert a["points_automate"][0] == {"designation": "I0", "adresse": "%I0.0", "mnemonique": "Marche_pompe", "texte": {"fr": "Marche pompe"}}
    assert [p["designation"] for p in a["points_automate"]] == ["I0", "I1", "I2", "I3", "Q0", "Q1"]

    # Variables dans les mnémoniques et les textes ; carte d'un autre automate.
    m["variables"] = [{"nom": "pompe"}, {"nom": "api", "defaut": "API2"}]
    a["automate"]["station"] = "{api}"
    a["points_automate"][0].update({"mnemonique": "Marche_{pompe}", "texte": {"fr": "Marche {pompe}"}})
    ecrire_macro(copie_demo / "bibliotheque" / "macros" / "copies.yaml", m)
    _recharger(session, profil, copie_demo)

    p2 = creer_page(session, projet, "2", "Copie", S01)
    r = inserer_macro(session, p2, "carte", 50, 90, valeurs={"pompe": "P2"})
    a2 = r.appareils[0]
    assert reglages(a2)["station"] == "API2"
    i0 = points_automate_de(a2)[2]
    assert (i0.designation, i0.adresse, i0.mnemonique, i0.libelle) == ("I0", "%I0.0", "Marche_P2", {"fr": "Marche P2"})
    # Adresses laissées vides à l'insertion (option d'EPLAN) : mnémoniques et textes restent.
    r = inserer_macro(session, p2, "carte", 50, 40, valeurs={"pompe": "P3"}, adresses="vider")
    assert [f.adresse for f in points_automate_de(r.appareils[0])] == [None] * 8
    assert points_automate_de(r.appareils[0])[2].mnemonique == "Marche_P3"
    with pytest.raises(ErreurDepot, match="adresses automate"):
        inserer_macro(session, p2, "carte", 50, 40, valeurs={"pompe": "P4"}, adresses="garder")


def test_macro_carte_sans_article(session, projet):
    """Points ajoutés à la main (type de signal), sans modèle d'article : repris avec leur type."""
    from tableau.db.depot_automates import ajouter_points_automate, creer_carte, modifier_point_automate, points_automate_de

    page = creer_page(session, projet, "1", "Automate", S01)
    a5 = creer_carte(session, projet, identifiant="-A5", structure=S01)
    ajouter_points_automate(session, a5, "DI", 2)
    modifier_point_automate(session, points_automate_de(a5)[1], adresse="%I8.1")
    poser_boite_noire(session, page, next(f for f in a5.fonctions if f.type == "boite_automate"), 50, 50, designations=["I0", "I1"])
    m = creer_macro(session, page, "carte-libre", (40, 40, 200, 200))
    assert m["appareils"][0]["definition"] == "boite_automate" and m["appareils"][0]["points_automate"] == [
        {"designation": "I0", "type": "DI"}, {"designation": "I1", "type": "DI", "adresse": "%I8.1"}]
    assert not [c for c in verifier_macro(Macro.model_validate(m), lire_bibliotheque(PROFIL_DEMO).bibliotheque) if c.gravite is Gravite.ERREUR]


def test_macro_d_implantation(session, copie_demo):
    from tableau.db.depot_implantation import ajouter_accessoire, ajouter_objet, placer_appareil
    from tableau.db.depot_projets import ajouter_bornes, creer_bornier

    profil = charger_demo(session, copie_demo)
    projet = creer_projet(session, "demo", "P1", "Projet un")
    f1 = ajouter_appareil(session, projet, "-F1", S01, "volta:MCB-C10-1P")
    x1 = creer_bornier(session, projet, "-X1", S01)
    ajouter_bornes(session, x1, "acme:TB-2.5-GR", 2)
    page = creer_page(session, projet, "31", "Implantation", S01, type_="implantation", echelle="1:5")
    ajouter_objet(session, page, "plaque", 0, 0, largeur=400, hauteur=300)
    rail = ajouter_objet(session, page, "rail", 20, 100, longueur=300, article="acme:TS35-7.5")
    placer_appareil(session, page, f1, 30, 100, rotation=90)   # tourné : 85 × 17,5 au lieu de 17,5 × 85
    placer_appareil(session, page, x1, 100, 100)
    ajouter_accessoire(session, rail, "butee", 190, article="acme:STOP-35")   # accessoire du rail

    # Macro de fenêtre de la zone (mm réels) : rail et appareils accrochés, pas la plaque qui dépasse.
    m = creer_macro(session, page, "rail-equipe", (10, 50, 350, 200))
    v = m["variantes"][0]
    assert v["objets_implantation"] == [{"type": "rail", "designation": "R1", "x": 10, "y": 50, "longueur": 300, "largeur": 35,
                                         "article": "acme:TS35-7.5",
                                         "accessoires": [{"type": "butee", "designation": "B1", "position": 180, "largeur": 10,
                                                          "article": "acme:STOP-35"}]}]
    assert [(q["appareil"], q.get("designation"), q.get("rotation", 0), q["rail"]) for q in v["appareils_implantation"]] == [
        ("-X1", "1", 0, "R1"), ("-X1", "2", 0, "R1"), ("-F1", None, 90, "R1")]
    assert [a["identifiant"] for a in m["appareils"]] == ["-F1", "-X1"]
    # Macro de page de la page entière : type et échelle de la page.
    mp = creer_macro(session, page, "coffret")
    pm = mp["variantes"][0]["pages"][0]
    assert (pm["type"], pm["echelle"], [o["type"] for o in pm["objets_implantation"]]) == ("implantation", 5, ["plaque", "rail"])
    fichier = copie_demo / "bibliotheque" / "macros" / "copies.yaml"
    ecrire_macro(fichier, m)
    ecrire_macro(fichier, mp)
    _recharger(session, profil, copie_demo)

    # Insertion sur une autre page d'implantation : rail renuméroté, appareils sur le rail, aux mêmes écarts.
    p2 = creer_page(session, projet, "32", "Implantation 2", S01, type_="implantation")
    r = inserer_macro(session, p2, "rail-equipe", 0, 200)
    assert ("R1", "R2") in r.renumerotations and [a.repere for a in r.appareils] == ["=A1+S01-F2", "=A1+S01-X2"]
    (rail2,) = p2.objets_implantation
    assert (rail2.designation, rail2.x, rail2.y, rail2.largeur) == ("R2", 10, 250, 300)  # relatif au coin de la zone
    assert sorted((q.fonction.repere, q.x - rail2.x, q.rail is rail2) for q in p2.placements_implantation) == [
        ("=A1+S01-F2", 10, True), ("=A1+S01-X2:1", 80, True), ("=A1+S01-X2:2", 85.2, True)]
    # Rotation et accessoires de rail suivent la macro.
    f2 = next(q for q in p2.placements_implantation if q.fonction.appareil.identifiant == "-F2")
    assert (f2.rotation, f2.largeur, f2.hauteur) == (90, 85, 17.5)
    (acc,) = p2.accessoires_implantation
    assert (acc.designation, acc.type, acc.x - rail2.x, acc.largeur, acc.rail is rail2) == ("B2", "butee", 170, 10, True)
    assert ("B1", "B2") in r.renumerotations
    assert sorted(q.x - rail.x for q in page.placements_implantation) == [10, 80, 85.2]
    with pytest.raises(ErreurDepot, match="pas une page d'implantation"):
        inserer_macro(session, creer_page(session, projet, "1", "Schéma", S01), "rail-equipe", 0, 0)
    # Macro de page : nouvelle page d'implantation à l'échelle, plaque et rail renumérotés.
    rp = inserer_macro(session, projet, "coffret", structure="=A1+S02")
    pg = rp.pages[0]
    assert (pg.type, pg.echelle, sorted(o.designation for o in pg.objets_implantation)) == ("implantation", 5, ["P2", "R3"])
    assert len(pg.placements_implantation) == 3 and all(q.rail is not None for q in pg.placements_implantation)
    assert [(a.designation, a.type) for a in pg.accessoires_implantation] == [("B3", "butee")]


def test_controles_des_macros_completes(profil_demo):
    b = lire_bibliotheque(PROFIL_DEMO).bibliotheque

    def macro(y: float) -> Macro:
        return Macro.model_validate({
            "code": "essai",
            "appareils": [{"identifiant": "-W1", "article": "acme:TB-2.5-GR"}, {"identifiant": "-X1", "broches": [{"type": "paire", "nombre": 2}]},
                          {"identifiant": "-A1", "article": "acme:CPU-4E2S", "points_automate": [{"designation": "I9", "mnemonique": "x"}]}],
            "variantes": [{"placements": [{"appareil": "-X1", "designation": "2", "definition": "broche_male", "x": 10, "y": 10}],
                           "traits_cable": [{"appareil": "-W1", "x1": 0, "y1": y, "x2": 10, "y2": y},
                                            {"appareil": "-W9", "x1": 0, "y1": 0, "x2": 5, "y2": 0}],
                           "objets_implantation": [{"type": "goulotte", "designation": "G1", "x": 0, "y": 0, "longueur": 100,
                                                    "accessoires": [{"type": "butee", "article": "acme:ZZZ"}]}],
                           "appareils_implantation": [{"appareil": "-X1", "x": 0, "y": 0, "rail": "R9"}],
                           "affectations": [{"cable": "-W1", "conducteur": "BK", "de": "-X1:1", "vers": "-K9:A1"}]}]})

    assert "trait de câble -W1 hors de la grille de 2.5 mm" in [c.message for c in verifier_macro(macro(1), b)]
    messages = sorted(c.message for c in verifier_macro(macro(0), b) if c.gravite is Gravite.ERREUR)
    assert "l'article acme:TB-2.5-GR n'est pas un câble" in messages
    assert "câble '-W9' absent de la macro" in messages and "appareil '-K9' absent de la macro" in messages
    assert "rail 'R9' absent de la page de la macro" in messages
    # Un accessoire ne se pose que sur un rail, et son article doit exister.
    assert "accessoire butee sur G1 : seul un rail en porte" in messages and "article 'acme:ZZZ' inconnu" in messages
    assert "point de connexion automate 'I9' absent de la carte" in messages
    assert any(x.startswith("fonction None (désignation 2) (définition broche_male) absente") for x in messages)
    # La broche paire 2 existe : sans définition imposée, elle convient.
    ok = macro(0).model_dump()
    ok["variantes"][0]["placements"][0]["definition"] = None
    assert not any(x.startswith("fonction None") for x in (c.message for c in verifier_macro(Macro.model_validate(ok), b)))


def test_macro_de_demonstration_fiche_m12(session, projet):
    """Macro du profil démo : bornes, fiche M12 et câble numéroté, conducteur n sur la broche n."""
    from tableau.db.depot_cables import lire_cable
    from tableau.exports.contexte import contexte_schema

    page = creer_page(session, projet, "1", "Capteurs", S01)
    r = inserer_macro(session, page, "fiche-m12", 60, 40, valeurs={"libelle": "Vanne", "longueur": "7,5"})
    assert [a.repere for a in r.appareils] == ["=A1+S01-X5", "=A1+S01-X51", "=A1+S01-W5"]
    x = lire_cable(session, r.appareils[2])
    assert x["longueur"] == 7.5 and [(c["designation"], c["connexion"] and (c["connexion"]["de"], c["connexion"]["vers_broche"]))
                                     for c in x["conducteurs"][:4]] == [
        ("1", ("=A1+S01-X5:1", "1")), ("2", ("=A1+S01-X5:2", "2")), ("3", ("=A1+S01-X5:3", "3")), ("4", None)]
    broches = [(b["broche"], b["conducteur"]) for b in contexte_schema(session, projet)["broches"]]
    assert broches == [("1", "=A1+S01-W5:1"), ("2", "=A1+S01-W5:2"), ("3", "=A1+S01-W5:3"), ("4", None)]
    assert not [c for c in calculer_schema(session, projet).constats if c.regle.startswith(("cable.", "fiche.cable"))]
    # Seconde insertion : renumérotée, câblée de même.
    r = inserer_macro(session, page, "fiche-m12", 160, 40)
    assert [a.identifiant for a in r.appareils] == ["-X1", "-X2", "-W1"]
    assert [c["connexion"]["vers"] for c in lire_cable(session, r.appareils[2])["conducteurs"][:3]] == ["=A1+S01-X2:1", "=A1+S01-X2:2", "=A1+S01-X2:3"]


# --- mise à jour des macros insérées (« Makros aktualisieren ») ---------------------------------------


def _modifier_macro(dossier, fichier: str, *remplacements: tuple[str, str]) -> None:
    chemin = dossier / "bibliotheque" / "macros" / fichier
    texte = chemin.read_text(encoding="utf-8")
    for avant, apres in remplacements:
        assert avant in texte, avant
        texte = texte.replace(avant, apres)
    chemin.write_text(texte, encoding="utf-8")


def test_insertion_liee_a_sa_macro(session, projet):
    """Une insertion garde son lien : macro, variante, jeu, valeurs, position, version et empreinte."""
    from tableau.db.depot_macros import etat_insertion, insertions

    page = creer_page(session, projet, "1", "Départs", S01)
    r = inserer_macro(session, page, "depart-relais", 50, 40, jeu="48V", valeurs={"libelle": "Ventilateur"})
    ins = r.insertion
    assert ins is not None and (ins.code, ins.type, ins.variante, ins.jeu) == ("depart-relais", "fenetre", "A", "48V")
    assert ins.valeurs == {"libelle": "Ventilateur"} and (ins.x, ins.y, ins.page_id) == (50, 40, page.id)
    assert ins.version == 1 and ins.empreinte == macro_par_code(session, projet.profil, "depart-relais").empreinte
    assert [e["repere"] for e in ins.appareils] == ["=A1+S01-F1", "=A1+S01-K1", "=A1+S01-X1"]
    assert len(ins.objets) == r.objets and ins.pages == []
    assert insertions(session, projet) == [ins] and etat_insertion(session, ins) == "a_jour"
    # Macro de page : les pages créées sont dans le lien.
    rp = inserer_macro(session, projet, "page-alimentation", structure=S01)
    assert [e["numero"] for e in rp.insertion.pages] == ["2"] and rp.insertion.page_id == rp.pages[0].id
    assert len(insertions(session, projet)) == 2


def test_macro_perimee_et_mise_a_jour(session, copie_demo):
    """La macro du profil change : l'insertion est périmée, puis mise à jour en gardant ce qui est au projet."""
    from tableau.db.depot_macros import actualiser_insertion, etat_insertion, insertions

    profil = charger_demo(session, copie_demo)
    projet = creer_projet(session, "demo", "P1", "Projet un")
    page = creer_page(session, projet, "1", "Départs", S01)
    ajouter_appareil(session, projet, identifiant="-K1", structure=S01, article="volta:RL-24-1W")  # force la renumérotation
    r = inserer_macro(session, page, "depart-relais", 50, 40, valeurs={"libelle": "Ventilateur"})
    assert [a.repere for a in r.appareils] == ["=A1+S01-F1", "=A1+S01-K2", "=A1+S01-X1"]
    k2 = _ap(projet, "=A1+S01-K2")
    # Modification à la main dans le projet, après l'insertion.
    f1 = _ap(projet, "=A1+S01-F1")
    f1.libelle = {"fr": "Protection spéciale"}
    session.flush()

    _modifier_macro(copie_demo, "depart-relais.yaml",
                    ('defaut: "volta:RL-24-1W"', 'defaut: "volta:RL-48-1W"'),          # -K : article changé → refait
                    ("nombre: 2}]", "nombre: 3}]"),                                     # -X : une borne de plus → refait
                    ('libelle: "Protection {libelle}"', 'libelle: "Protection de {libelle}"'),  # -F : libellé changé
                    ("contenu: \"{libelle}\"}", "contenu: \"Départ {libelle}\"}"))      # texte de la variante
    _recharger(session, profil, copie_demo)
    (ins,) = [i for i in insertions(session, projet) if i.code == "depart-relais"]
    assert etat_insertion(session, ins) == "perimee"

    # Simulation : le rapport dit ce qui changerait, rien n'est écrit.
    avant = (len(projet.appareils), len(page.placements), len(page.objets), k2.principales[0].articles[0].article.cle)
    sim = actualiser_insertion(session, ins, simulation=True)
    assert (sim.etat, sim.version_avant, sim.version_apres) == ("simulation", 1, 2)
    assert sorted(sim.refaits) == ["=A1+S01-K2", "=A1+S01-X1"] and sim.conserves == ["=A1+S01-F1"]
    assert sim.gardees == ["=A1+S01-F1 : libellé"] and sim.objets_remplaces == sim.objets_poses == 6
    session.expire_all()
    k2 = _ap(projet, "=A1+S01-K2")
    assert (len(projet.appareils), len(page.placements), len(page.objets), k2.principales[0].articles[0].article.cle) == avant
    assert ins.version == 1

    # Mise à jour : repères gardés, variables gardées, contenu à jour, libellé modifié à la main conservé.
    rap = actualiser_insertion(session, ins)
    assert rap.etat == "actualisee" and rap.version_apres == 2 and rap.ajoutes == [] and rap.supprimes == []
    session.expire_all()
    assert sorted(a.repere for a in projet.appareils) == ["=A1+S01-F1", "=A1+S01-K1", "=A1+S01-K2", "=A1+S01-X1"]
    k2 = _ap(projet, "=A1+S01-K2")
    assert k2.principales[0].articles[0].article.cle == "volta:RL-48-1W" and k2.libelle == {"fr": "Ventilateur"}
    assert [f.designation for f in _ap(projet, "=A1+S01-X1").fonctions if f.type == "borne"] == ["1", "2", "3"]
    assert _ap(projet, "=A1+S01-F1").libelle == {"fr": "Protection spéciale"}  # gardé du projet
    assert [o.contenu for o in page.objets] == ["Départ Ventilateur"]
    assert sorted((p.fonction.repere, p.x, p.y) for p in page.placements) == [
        ("=A1+S01-F1", 50, 40), ("=A1+S01-K2", 45, 90), ("=A1+S01-X1:1", 47.5, 70), ("=A1+S01-X1:2", 47.5, 120)]
    assert ("=A1+S01-X1:1", "=A1+S01-K2:A1") in _cles(session, projet)
    assert etat_insertion(session, ins) == "a_jour" and ins.version == 2
    assert actualiser_insertion(session, ins).etat == "a_jour"


def test_appareil_refait_garde_les_representations_du_projet(session, copie_demo):
    """Un appareil refait garde son repère et les représentations posées hors de la macro (implantation)."""
    from tableau.db.depot_implantation import ajouter_objet as ajouter_objet_implantation
    from tableau.db.depot_implantation import placer_appareil
    from tableau.db.depot_macros import actualiser_insertion, insertions

    profil = charger_demo(session, copie_demo)
    projet = creer_projet(session, "demo", "P1", "Projet un")
    page = creer_page(session, projet, "1", "Départs", S01)
    inserer_macro(session, page, "depart-relais", 50, 40)
    impl = creer_page(session, projet, "31", "Implantation", S01, type_="implantation", echelle="1:5")
    rail = ajouter_objet_implantation(session, impl, "rail", 20, 100, longueur=300, article="acme:TS35-7.5")
    places = placer_appareil(session, impl, _ap(projet, "=A1+S01-X1"), 30, 100)
    assert [q.fonction.repere for q in places] == ["=A1+S01-X1:1", "=A1+S01-X1:2"]

    _modifier_macro(copie_demo, "depart-relais.yaml", ("nombre: 2}]", "nombre: 3}]"))
    _recharger(session, profil, copie_demo)
    (ins,) = insertions(session, projet)
    rap = actualiser_insertion(session, ins)
    assert rap.refaits == ["=A1+S01-X1"] and rap.non_replacees == []
    session.expire_all()
    assert sorted((q.fonction.repere, q.x, q.rail is not None) for q in impl.placements_implantation) == [
        ("=A1+S01-X1:1", 30, True), ("=A1+S01-X1:2", 35.2, True)]
    assert rail.appareils and [f.designation for f in _ap(projet, "=A1+S01-X1").fonctions if f.type == "borne"] == ["1", "2", "3"]


def test_mise_a_jour_ecrase_les_modifications(session, copie_demo):
    from tableau.db.depot_macros import actualiser_insertion, insertions

    profil = charger_demo(session, copie_demo)
    projet = creer_projet(session, "demo", "P1", "Projet un")
    page = creer_page(session, projet, "1", "Départs", S01)
    inserer_macro(session, page, "depart-relais", 50, 40, valeurs={"libelle": "Ventilateur"})
    _ap(projet, "=A1+S01-F1").libelle = {"fr": "Protection spéciale"}
    session.flush()
    _modifier_macro(copie_demo, "depart-relais.yaml", ('libelle: "Protection {libelle}"', 'libelle: "Protection de {libelle}"'))
    _recharger(session, profil, copie_demo)
    (ins,) = insertions(session, projet)
    rap = actualiser_insertion(session, ins, modifications="ecraser")
    assert rap.ecrasees == ["=A1+S01-F1 : libellé"] and rap.gardees == []
    session.expire_all()
    assert _ap(projet, "=A1+S01-F1").libelle == {"fr": "Protection de Ventilateur"}
    with pytest.raises(ErreurDepot, match="modifications du projet"):
        actualiser_insertion(session, ins, modifications="garder")


def test_mise_a_jour_macro_de_page_et_refus(session, copie_demo):
    """Macro de page : page gardée, contenu remplacé, page gagnée ou perdue ; un refus ne laisse rien."""
    from tableau.db.depot_macros import actualiser_insertion, actualiser_insertions, etat_insertion, insertions

    profil = charger_demo(session, copie_demo)
    projet = creer_projet(session, "demo", "P1", "Projet un")
    r = inserer_macro(session, projet, "page-alimentation", structure=S01)
    pg = r.pages[0]
    assert nom_page(pg) == "=A1+S01/1" and len(pg.objets) == 1
    bloquante = creer_page(session, projet, "2", "Occupée", S01)

    # Une deuxième page dans la macro : le numéro 2 est pris, le refus ne laisse rien.
    _modifier_macro(copie_demo, "alimentation.yaml",
                    ('              - {type: texte, x: 30, y: 230, contenu: "Alimentation 24 V DC"}',
                     '              - {type: texte, x: 30, y: 230, contenu: "Alimentation 24 V DC"}\n'
                     '          - numero: 2\n            nom: {fr: Suite}\n'
                     '            objets:\n              - {type: texte, x: 30, y: 30, contenu: Suite}'))
    _recharger(session, profil, copie_demo)
    (ins,) = insertions(session, projet)
    assert etat_insertion(session, ins) == "perimee"
    avant = (len(pages(session, projet)), len(pg.objets), len(projet.appareils))
    with pytest.raises(ErreurDepot, match="page =A1\\+S01/2 déjà présente"):
        actualiser_insertion(session, ins)
    session.expire_all()
    assert (len(pages(session, projet)), len(pg.objets), len(projet.appareils)) == avant and ins.version == 1

    # La page qui gênait s'en va : la mise à jour crée la page gagnée et garde la première.
    session.delete(bloquante)
    session.flush()
    (rap,) = actualiser_insertions(session, projet)
    assert rap.pages_ajoutees == ["=A1+S01/2"] and rap.conserves == ["=A1+S01-G1", "=A1+S01-F1"]
    session.expire_all()
    assert [nom_page(p) for p in pages(session, projet)] == ["=A1+S01/1", "=A1+S01/2"]
    assert [e["numero"] for e in ins.pages] == ["1", "2"] and len(pg.objets) == 1

    # La page en trop est retirée de la macro : la mise à jour supprime la page créée.
    _modifier_macro(copie_demo, "alimentation.yaml",
                    ('          - numero: 2\n            nom: {fr: Suite}\n'
                     '            objets:\n              - {type: texte, x: 30, y: 30, contenu: Suite}', ''))
    _recharger(session, profil, copie_demo)
    rap = actualiser_insertion(session, ins)
    assert rap.pages_supprimees == ["=A1+S01/2"]
    session.expire_all()
    assert [nom_page(p) for p in pages(session, projet)] == ["=A1+S01/1"]


def test_mise_a_jour_macro_de_page_garde_la_page_perdue_si_le_projet_y_a_pose(session, copie_demo):
    """Macro de page qui perd une page : la page où l'utilisateur a dessiné reste (son dessin aussi), seul le contenu
    de la macro en part ; elle est signalée dans le rapport. Vide, elle aurait été supprimée."""
    from tableau.db.depot_macros import actualiser_insertion, insertions
    from tableau.db.depot_schemas import ajouter_objet

    profil = charger_demo(session, copie_demo)
    projet = creer_projet(session, "demo", "P1", "Projet un")
    page_suite = ('          - numero: 2\n            nom: {fr: Suite}\n'
                  '            objets:\n              - {type: texte, x: 30, y: 30, contenu: Suite}')
    _modifier_macro(copie_demo, "alimentation.yaml",
                    ('              - {type: texte, x: 30, y: 230, contenu: "Alimentation 24 V DC"}',
                     '              - {type: texte, x: 30, y: 230, contenu: "Alimentation 24 V DC"}\n' + page_suite))
    _recharger(session, profil, copie_demo)
    r = inserer_macro(session, projet, "page-alimentation", structure=S01)
    p2 = next(p for p in r.pages if nom_page(p) == "=A1+S01/2")
    ajouter_objet(session, p2, "texte", 100, 100, "Note de l'utilisateur")
    session.flush()

    _modifier_macro(copie_demo, "alimentation.yaml", (page_suite, ''))
    _recharger(session, profil, copie_demo)
    (ins,) = insertions(session, projet)
    rap = actualiser_insertion(session, ins)
    assert rap.pages_conservees == ["=A1+S01/2"] and rap.pages_supprimees == []
    assert rap.en_dict()["pages_conservees"] == ["=A1+S01/2"]
    assert "=A1+S01/2" in str(rap.resume())
    session.expire_all()
    assert [nom_page(p) for p in pages(session, projet)] == ["=A1+S01/1", "=A1+S01/2"]
    assert [o.contenu for o in p2.objets] == ["Note de l'utilisateur"]  # le texte « Suite » de la macro est parti
    assert [e["numero"] for e in ins.pages] == ["1"]  # la page gardée est détachée de l'insertion


def test_macro_retiree_du_profil_et_insertion_sans_lien(session, copie_demo):
    """Macro retirée du profil : insertion `introuvable`, jamais périmée à tort. Insertion ancienne (sans
    lien) : rien à lister, pas d'erreur."""
    from tableau.db.depot_macros import actualiser_insertion, etat_insertion, insertions, oublier_insertion

    profil = charger_demo(session, copie_demo)
    projet = creer_projet(session, "demo", "P1", "Projet un")
    page = creer_page(session, projet, "1", "Départs", S01)
    r = inserer_macro(session, page, "depart-relais", 50, 40)
    (copie_demo / "bibliotheque" / "macros" / "depart-relais.yaml").unlink()
    _recharger(session, profil, copie_demo)
    (ins,) = insertions(session, projet)
    assert etat_insertion(session, ins) == "introuvable"
    with pytest.raises(ErreurDepot, match="absente du profil"):
        actualiser_insertion(session, ins)

    # Insertion faite avant le lien (ou détachée) : plus listée, le contenu posé reste.
    oublier_insertion(session, ins)
    session.expire_all()
    assert insertions(session, projet) == [] and len(page.placements) == 4 and len(projet.appareils) == len(r.appareils)


def test_mise_a_jour_api_et_cli(base, tmp_path, capsys):
    from tableau.api import creer_app
    from tableau.cli import main

    url, projet = base
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    page = c.get(f"/projets/{projet}/schema").json()["pages"][0]["id"]
    r = c.post(f"/pages/{page}/macros", json={"code": "depart-relais", "x": 50, "y": 40})
    assert r.status_code == 200 and r.json()["insertion"]
    liste = c.get(f"/projets/{projet}/insertions").json()
    assert len(liste) == 1 and liste[0]["etat"] == "a_jour" and liste[0]["macro"] == "depart-relais"
    assert liste[0]["page"] == "=A1+S01/1" and liste[0]["variante"] == "A"
    ident = liste[0]["id"]
    rap = c.post(f"/insertions/{ident}/actualiser", json={"simulation": True}).json()
    assert rap["etat"] == "a_jour" and rap["version_avant"] == 1
    assert c.post(f"/insertions/{ident}/actualiser", json={"modifications": "garder"}).status_code == 422
    assert TestClient(creer_app(url)).post(f"/insertions/{ident}/actualiser", json={}).status_code == 403
    assert c.delete(f"/insertions/{ident}").status_code == 200
    assert c.get(f"/projets/{projet}/insertions").json() == []

    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "macro", "inserer", "demo", "P1", "1", "150", "40", "depart-relais"]) == 0
    capsys.readouterr()
    assert main([*db, "macro", "inserees", "demo", "P1"]) == 0
    sortie = capsys.readouterr().out
    assert "depart-relais" in sortie and "à jour" in sortie and "=A1+S01/1" in sortie
    assert main([*db, "macro", "actualiser", "demo", "P1"]) == 0
    assert "aucune insertion périmée" in capsys.readouterr().out
