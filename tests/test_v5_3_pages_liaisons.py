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
