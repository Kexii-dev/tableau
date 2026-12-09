"""Lot V6-3 : dernière modification de la page au cartouche (E-02-020), flèches des lignes (E-02-149), renvoi sans
colonne hors du cadre (E-07-005), fonctions mathématiques des expressions (E-11-098)."""

from __future__ import annotations

import time

import pytest
from fastapi.testclient import TestClient

from tableau.db.base import ouvrir_session
from tableau.db.depot import ErreurDepot
from tableau.db.depot_schemas import (
    ajouter_interruption,
    ajouter_objet,
    calculer_schema,
    creer_page,
    regler_fleches,
)
from tableau.db.depot_projets import creer_projet
from tableau.expressions import ErreurExpression, evaluer
from tableau.schemas.geometrie import Cadre
from tableau.schemas.rendu import rendre_page, valeurs_cartouche
from tableau.standard.gabarit import Gabarit

from .test_macros import S01
from .test_projets import charger_demo
from .test_schemas import DOC, projet  # noqa: F401  (fixture)

# --- dernière modification de la page (E-02-020) ----------------------------------------------------------------


def test_cartouche_derniere_modification(session):
    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet")
    page = creer_page(session, p, "1", "Départs", S01)
    session.flush()
    v = valeurs_cartouche(page, calculer_schema(session, p))
    assert v["page.modifie_le"] == page.modifie_le.date().isoformat() and v["page.modifie_par"] == page.modifie_par
    # Un objet posé plus tard par un autre auteur : la page est « modifiée » par lui.
    time.sleep(0.01)
    o = ajouter_objet(session, page, "texte", 20, 20, "Note")
    o.modifie_par = "XY"
    session.flush()
    v = valeurs_cartouche(page, calculer_schema(session, p))
    assert v["page.modifie_par"] == "XY"


# --- flèches (E-02-149) -----------------------------------------------------------------------------------------


def test_fleches_ligne(session):
    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet")
    page = creer_page(session, p, "1", "Départs", S01)
    li = ajouter_objet(session, page, "ligne", 20, 20, x2=60, y2=20, fleches="fin")
    po = ajouter_objet(session, page, "polyligne", 20, 40, points=[[40, 40], [40, 60]], fleches="deux")
    session.flush()
    svg = rendre_page(page, calculer_schema(session, p))
    assert 'data-fleches="fin"' in svg and 'data-fleches="deux"' in svg
    assert svg.count('class="fleche"') == 3
    assert 'd="M60,20 L57.5' in svg  # pointe au second point, dans l'axe de la ligne
    regler_fleches(session, li, None)
    assert li.fleches is None
    regler_fleches(session, po, "debut")
    assert po.fleches == "debut"
    with pytest.raises(ErreurDepot):
        regler_fleches(session, li, "milieu")
    with pytest.raises(ErreurDepot):
        ajouter_objet(session, page, "rectangle", 0, 0, largeur=10, hauteur=10, fleches="fin")
    with pytest.raises(ErreurDepot):
        ajouter_objet(session, page, "polyligne", 0, 0, points=[[10, 0], [10, 10]], ferme=True, fleches="fin")


@pytest.fixture
def base(fabrique, url_base):
    with ouvrir_session(fabrique, "test") as s:
        charger_demo(s)
        p = creer_projet(s, "demo", "P1", "Projet un")
        page = creer_page(s, p, "1", "Départs", S01)
        s.commit()
        return url_base, str(p.id), str(page.id)


def test_api_cli_fleches(base, capsys):
    from tableau.api import creer_app
    from tableau.cli import main

    url, projet, page = base
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    c.headers.update({"X-Tableau-Annulable": "1"})
    r = c.post(f"/pages/{page}/objets", json={"type": "ligne", "x": 20, "y": 20, "x2": 60, "y2": 20, "fleches": "debut"})
    assert r.status_code == 200, r.text
    ident = r.json()["id"]
    assert 'data-fleches="debut"' in c.get(f"/pages/{page}.svg").text
    assert c.patch(f"/objets/{ident}", json={"fleches": "deux"}).status_code == 200
    assert 'data-fleches="deux"' in c.get(f"/pages/{page}.svg").text
    assert c.patch(f"/objets/{ident}", json={"fleches": "travers"}).status_code == 422
    # Annuler rend la flèche d'avant.
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    assert 'data-fleches="debut"' in c.get(f"/pages/{page}.svg").text
    sources = {x["source"]: x["valeur"] for x in c.get(f"/pages/{page}/sources_texte").json()}
    assert sources["page.modifie_par"] == "DR" and len(sources["page.modifie_le"]) == 10
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "page", "dessin", "demo", "P1", "=A1+S01/1", "ligne", "10", "80", "--x2", "50", "--y2", "80",
                 "--fleches", "fin"]) == 0
    capsys.readouterr()
    assert 'data-fleches="fin"' in c.get(f"/pages/{page}.svg").text


# --- renvoi sans colonne hors du cadre (E-07-005) --------------------------------------------------------------


def test_renvoi_hors_cadre(session, projet):  # noqa: F811
    p1, p2 = (creer_page(session, projet, str(k), f"Page {k}", DOC) for k in (1, 2))
    i1 = ajouter_interruption(session, p1, "L1", 380, 50, "droite")
    i2 = ajouter_interruption(session, p2, "L1", 5, 50)  # à gauche du cadre (marge de 10 mm)
    sc = calculer_schema(session, projet)
    vers_hors = sc.renvois_interruption[i1.id][0]
    assert vers_hors.colonne == "" and vers_hors.texte.endswith("/2")
    vers_dedans = sc.renvois_interruption[i2.id][0]
    assert vers_dedans.colonne and vers_dedans.texte.endswith(f"/1.{vers_dedans.colonne}")


def test_cadre_et_gabarit_sans_colonne():
    from tableau.standard.reperage import Reperage

    k = Cadre.depuis_gabarit("A3", "paysage", [str(i) for i in range(10)], list("ABCDEF"))
    assert not k.hors_cadre(10, 10) and not k.hors_cadre(410, 287)
    assert k.hors_cadre(5, 50) and k.hors_cadre(50, 295) and k.hors_cadre(415)
    r = Reperage.__new__(Reperage)
    for syntaxe, attendu in (("/{folio}.{colonne}", "/21"), ("({folio}.{colonne})", "(21)"), ("{folio}/{colonne}", "21")):
        r.gabarit_renvoi = Gabarit(syntaxe)
        assert r.renvoi(21, "") == attendu
        assert r.renvoi(21, "3") == Gabarit(syntaxe).formater({"folio": 21, "colonne": "3"})


# --- fonctions mathématiques (E-11-098) -------------------------------------------------------------------------


def test_fonctions_mathematiques():
    assert evaluer("round(sin(30), 6)", {}) == 0.5
    assert evaluer("round(cos(60) + tan(45), 6)", {}) == 1.5
    assert evaluer("sqrt(16) + round(atan(1))", {}) == 49
    assert evaluer("round(frac(2.75), 2)", {}) == 0.75 and evaluer("round(frac(-2.75), 2)", {}) == -0.75
    assert evaluer("round(log(exp(2)), 6)", {}) == 2
    with pytest.raises(ErreurExpression):
        evaluer("sqrt(-1)", {})
    with pytest.raises(ErreurExpression):
        evaluer("exp(100000)", {})
