"""Lot V5-3 : objets de remplacement posés sur la page (E-12-059)."""

from __future__ import annotations

import uuid

import pytest
from fastapi.testclient import TestClient

from tableau.db.base import ouvrir_session
from tableau.db.depot_macros import inserer_macro, objets_associes, remplacement, remplacements_page
from tableau.db.depot_projets import creer_projet
from tableau.db.depot_schemas import creer_page, supprimer
from tableau.db.schemas import PlacementSymbole

from .test_macros import S01
from .test_projets import charger_demo


# --- objets de remplacement (E-12-059) --------------------------------------------------------------------------


def test_remplacements_de_la_page(session):
    charger_demo(session)
    projet = creer_projet(session, "demo", "P1", "Projet")
    page = creer_page(session, projet, "1", "Départs", S01)
    autre = creer_page(session, projet, "2", "Autres", S01)
    bas = inserer_macro(session, page, "depart-relais", 60, 120, jeu="24V").insertion
    haut = inserer_macro(session, page, "depart-relais", 160, 40).insertion
    ailleurs = inserer_macro(session, autre, "depart-relais", 60, 40).insertion
    pages_macro = inserer_macro(session, projet, "page-alimentation").insertion  # macro de page : pas d'ancre
    session.flush()
    session.refresh(page)
    assert remplacement(session, bas) and remplacement(session, ailleurs)
    assert not remplacement(session, pages_macro)
    assert remplacements_page(session, page) == [haut, bas]  # ordre de lecture
    # Objets associés : ceux encore présents, dans l'ordre de la pose.
    objets = objets_associes(session, bas)
    assert objets and objets == [tuple(o) for o in bas.objets]
    pl = next(i for t, i in objets if t == PlacementSymbole.__tablename__)
    supprimer(session, session.get(PlacementSymbole, uuid.UUID(pl)))
    session.flush()
    assert pl not in [i for _, i in objets_associes(session, bas)]
    # Macro disparue du profil : plus d'ancre (son jeu ne peut plus être changé).
    bas.code = "macro-absente"
    assert not remplacement(session, bas)


@pytest.fixture
def base(fabrique, url_base):
    with ouvrir_session(fabrique, "test") as s:
        charger_demo(s)
        p = creer_projet(s, "demo", "P1", "Projet un")
        page = creer_page(s, p, "1", "Départs", S01)
        ins = inserer_macro(s, page, "depart-relais", 60, 40, jeu="24V").insertion
        inserer_macro(s, p, "page-alimentation")
        s.commit()
        return url_base, str(p.id), str(page.id), str(ins.id)


def test_api_remplacements(base):
    from tableau.api import creer_app

    url, projet, page, ins = base
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    liste = c.get(f"/projets/{projet}/schema").json()["insertions"]
    i = next(x for x in liste if x["id"] == ins)
    assert (i["remplacement"], i["x"], i["y"], i["page_id"]) == (True, 60, 40, page) and i["objets"]
    assert [x["remplacement"] for x in liste if x["type"] == "page"] == [False]
    r = c.get(f"/pages/{page}/remplacements")
    assert r.status_code == 200 and [x["id"] for x in r.json()] == [ins]
    objets = c.get(f"/insertions/{ins}/objets").json()
    assert [o["id"] for o in objets] == i["objets"] and {o["table"] for o in objets} >= {"placement_symbole"}
    # Affecter un autre jeu de valeurs depuis l'ancre : la même écriture que « Variante et jeu de valeurs… ».
    r = c.post(f"/insertions/{ins}/actualiser", json={"jeu": "48V"})
    assert r.status_code == 200 and r.json()["jeu"] == "48V"
    assert c.get(f"/pages/{uuid.uuid4()}/remplacements").status_code == 404


def test_cli_remplacements(base, capsys):
    from tableau.cli import main

    url, _, _, ins = base
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "macro", "inserees", "demo", "P1", "--remplacements"]) == 0
    out = capsys.readouterr().out
    assert ins[:8] in out and "objet de remplacement en (60 ; 40)" in out and "page-alimentation" not in out
    assert main([*db, "macro", "inserees", "demo", "P1", "--page", "=A1+S01/1"]) == 0
    out = capsys.readouterr().out
    assert ins[:8] in out and "page-alimentation" not in out
    assert main([*db, "--langue", "de", "macro", "inserees", "demo", "P1", "--remplacements"]) == 0
    assert "Platzhalterobjekt bei (60; 40)" in capsys.readouterr().out


# --- navigateur des connexions : vue arbre (E-06-014) -------------------------------------------------------------


def test_arbre_connexions(session):
    from tableau.db.depot_liaisons import arbre_connexions
    from tableau.db.depot_schemas import calculer_schema

    from .test_liaisons import A1, G1P, K11, X1
    from .test_schemas import _schema, projet_demo

    projet = projet_demo(session)
    _schema(session, projet)
    sc = calculer_schema(session, projet)
    arbre = arbre_connexions(session, projet, sc)
    assert [n["structure"] for n in arbre] == ["=A1+S01"]
    aps = {a["repere"]: [(c.a.designation, c.b.designation) for c in a["connexions"]] for a in arbre[0]["appareils"]}
    assert list(aps) == ["=A1+S01-G1", "=A1+S01-K1", "=A1+S01-X1"]  # ordre naturel des repères
    # Chaque connexion sous sa source et sous sa cible.
    assert (G1P, A1) in aps["=A1+S01-G1"] and (G1P, A1) in aps["=A1+S01-K1"]
    assert (X1, K11) in aps["=A1+S01-X1"] and (X1, K11) in aps["=A1+S01-K1"]
    toutes = {(c.a.designation, c.b.designation) for c in sc.connexions_listees()}
    assert {x for l in aps.values() for x in l} == toutes
    assert all(len(l) == len(set(l)) for l in aps.values())  # une seule fois par appareil


def test_api_cli_arbre_connexions(fabrique, url_base, capsys):
    from tableau.api import creer_app
    from tableau.cli import main

    from .test_liaisons import A1, G1P
    from .test_schemas import _schema, projet_demo

    with ouvrir_session(fabrique, "test") as s:
        projet = projet_demo(s)
        _schema(s, projet)
        s.commit()
        ident = str(projet.id)
    c = TestClient(creer_app(url_base, acteur="DR", ecriture=True))
    arbre = c.get(f"/projets/{ident}/connexions/arbre").json()
    assert arbre[0]["structure"] == "=A1+S01"
    g1 = next(a for a in arbre[0]["appareils"] if a["repere"] == "=A1+S01-G1")
    assert (G1P, A1) in [(x["de"], x["vers"]) for x in g1["connexions"]]
    liste = c.get(f"/projets/{ident}/connexions").json()
    ligne = next(x for x in liste if (x["de"], x["vers"]) == (G1P, A1))
    assert (ligne["de_appareil"], ligne["vers_appareil"]) == ("=A1+S01-G1", "=A1+S01-K1")
    capsys.readouterr()
    assert main(["--db", url_base, "--acteur", "DR", "liaisons", "lister", "demo", "P1", "--arbre"]) == 0
    lignes = capsys.readouterr().out.splitlines()
    assert lignes[0] == "=A1+S01" and "  =A1+S01-G1" in lignes
    assert sum(f"{G1P} → {A1}" in x for x in lignes) == 2  # sous -G1 et sous -K1


# --- textes spéciaux (E-02-065) ------------------------------------------------------------------------------------


def test_texte_special(session):
    from tableau.db.depot import ErreurDepot
    from tableau.db.depot_schemas import ajouter_objet, calculer_schema, modifier_texte, regler_format
    from tableau.schemas.rendu import rendre_page

    charger_demo(session)
    projet = creer_projet(session, "demo", "P1", "Station de pompage", proprietes={"client": "Commune"})
    page = creer_page(session, projet, "3", "Départs", S01)
    creer_page(session, projet, "4", "Suite", S01)
    o = ajouter_objet(session, page, "special", 20, 20, "page.page_x_sur_n", taille_texte=5, alignement="droite")
    t = ajouter_objet(session, page, "special", 20, 40, "projet.titre")
    v = ajouter_objet(session, page, "special", 20, 60, "projet.inconnue")
    session.flush()
    svg = rendre_page(page, calculer_schema(session, projet))
    assert ">1/2<" in svg and ">Station de pompage<" in svg and 'data-special="page.page_x_sur_n"' in svg
    assert "‹projet.inconnue›" not in svg  # valeur vide : rien à l'impression
    assert "‹projet.inconnue›" in rendre_page(page, calculer_schema(session, projet), editeur=True)
    # Source changée : la valeur suit ; une propriété du projet aussi.
    modifier_texte(session, v, "projet.client")
    assert v.contenu == "projet.client"
    assert ">Commune<" in rendre_page(page, calculer_schema(session, projet))
    regler_format(session, t, taille_texte=7, alignement="centre")
    assert (t.taille_texte, t.alignement, o.alignement) == (7, "centre", "droite")
    for faux in ("", "titre", "page.", "page.numero {x}", "javascript:alert(1)"):
        with pytest.raises(ErreurDepot, match="source de texte spécial"):
            ajouter_objet(session, page, "special", 0, 0, faux)
    with pytest.raises(ErreurDepot):
        modifier_texte(session, o, textes={"de": "Seite"})
    with pytest.raises(ErreurDepot):
        ajouter_objet(session, page, "special", 0, 0, "page.numero", lien="https://exemple.ch")


def test_api_cli_texte_special(base, capsys):
    from tableau.api import creer_app
    from tableau.cli import main

    url, _, page, _ = base
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    sources = {x["source"]: x["valeur"] for x in c.get(f"/pages/{page}/sources_texte").json()}
    assert sources["page.numero"] == "1" and sources["projet.titre"] == "Projet un" and "page.page_x_sur_n" in sources
    r = c.post(f"/pages/{page}/objets", json={"type": "special", "contenu": "projet.code", "x": 30, "y": 30, "taille_texte": 5})
    assert r.status_code == 200, r.text
    ident = r.json()["id"]
    assert 'data-special="projet.code"' in c.get(f"/pages/{page}.svg").text
    assert c.patch(f"/objets/{ident}", json={"contenu": "page.nom"}).status_code == 200
    assert c.post(f"/pages/{page}/objets", json={"type": "special", "contenu": "rien", "x": 0, "y": 0}).status_code == 422
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "page", "dessin", "demo", "P1", "=A1+S01/1", "special", "50", "50", "--texte", "page.numero"]) == 0
    assert "special" in capsys.readouterr().out
