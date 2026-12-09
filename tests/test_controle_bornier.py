"""Lot V7-1 : « Contrôler le bornier » (Klemmleiste prüfen d'EPLAN) : le contrôle du projet limité aux constats d'un
bornier et de ses bornes (noyau, API, CLI ; SQLite et PostgreSQL)."""

from __future__ import annotations

from tableau.db.controles import controler_projet
from tableau.db.depot_borniers import bornes_du_bornier
from tableau.db.depot_projets import ajouter_appareil, ajouter_bornes, creer_bornier, creer_projet

from .test_projets import charger_demo

S01 = "=A1+S01"


def _scene(s):
    charger_demo(s)
    p = creer_projet(s, "demo", "P1", "Projet un")
    x1 = creer_bornier(s, p, "-X1", S01)
    ajouter_bornes(s, x1, "acme:TB-2.5-GR", 2)
    for g in bornes_du_bornier(x1):
        for f in g:
            f.designation = "1"  # deux bornes « 1 » : erreur sur le bornier
    x2 = creer_bornier(s, p, "-X2", S01)
    ajouter_bornes(s, x2, "acme:TB-2.5-GR", 2)
    for g in bornes_du_bornier(x2):
        for f in g:
            f.designation = "7"
    ajouter_appareil(s, p, identifiant="-K1", structure=S01, lettre="K")  # sans article : information
    s.flush()
    return p, x1


def test_controle_limite_au_bornier(session):
    p, x1 = _scene(session)
    tous = controler_projet(session, p)
    assert {S01 + "-X1", S01 + "-X2", S01 + "-K1"} <= {c.objet for c in tous}
    limites = controler_projet(session, p, appareils=[x1])
    assert limites and {c.objet for c in limites} == {S01 + "-X1"}
    assert any(c.regle == "appareil.designation" for c in limites)
    # Avec une portée de pages sans le bornier (non placé) : rien.
    assert controler_projet(session, p, pages=[], appareils=[x1]) == []


def test_api_cli_controle_bornier(fabrique, url_base, capsys):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session

    with ouvrir_session(fabrique, "test") as s:
        _scene(s)
        s.commit()
    c = TestClient(creer_app(url_base, acteur="DR", ecriture=True))
    r = c.get("/profils/demo/projets/P1/controles", params={"appareil": "-X1"})
    assert r.status_code == 200
    assert {x["appareil"] for x in r.json()} == {S01 + "-X1"}
    r = c.get("/profils/demo/projets/P1/controles", params={"appareil": ["-X1", "-K1"]})
    assert {x["appareil"] for x in r.json()} == {S01 + "-X1", S01 + "-K1"}
    assert c.get("/profils/demo/projets/P1/controles", params={"appareil": "-Z9"}).status_code in (404, 422)

    from tableau.cli import main

    db = ["--db", url_base, "--acteur", "DR"]
    capsys.readouterr()
    assert main([*db, "bornier", "controler", "demo", "P1", "--", "-X1"]) == 1  # une erreur : code retour 1
    sortie = capsys.readouterr().out
    assert S01 + "-X1" in sortie and S01 + "-X2" not in sortie and S01 + "-K1" not in sortie
    assert main([*db, "projet", "controler", "demo", "P1", "--appareil=-K1"]) == 0
    sortie = capsys.readouterr().out
    assert S01 + "-K1" in sortie and S01 + "-X1" not in sortie
    assert main([*db, "bornier", "controler", "demo", "P1", "--", "-K1"]) == 1
    assert "-K1" in capsys.readouterr().err
