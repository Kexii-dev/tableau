"""Copier des pages d'un projet dans un autre du même profil (lot B9, E-02-027), comme EPLAN copie des pages d'un projet
ouvert dans un autre : fenêtre « adapter la structure », appareils repris, projet source seulement lu."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from tableau.api import creer_app
from tableau.db.depot import ErreurDepot
from tableau.db.depot_pages import copier_pages, planifier_copie
from tableau.db.depot_projets import creer_projet
from tableau.db.depot_schemas import nom_page, pages

from .test_api_schemas import base  # noqa: F401  (fixture)
from .test_schemas import DOC, _schema, projet_demo


@pytest.fixture
def projet(session):
    return projet_demo(session)


def test_copier_depuis_un_autre_projet(session, projet):
    s = _schema(session, projet)
    cible = creer_projet(session, "demo", "P2", "Projet deux")
    lignes = planifier_copie(session, cible, [s["p21"], s["p22"]], source=projet)
    assert [x.apres for x in lignes] == [DOC + "/1", DOC + "/2"]  # à la suite des pages (aucune) du projet cible
    r = copier_pages(session, cible, [s["p21"], s["p22"]], source=projet)
    assert [nom_page(b) for _, b in r.pages] == [DOC + "/1", DOC + "/2"] and r.renumerotations == []
    assert {b.projet_id for _, b in r.pages} == {cible.id}
    assert {"=A1+S01-G1", "=A1+S01-K1", "=A1+S01-X1"} <= {a.repere for a in cible.appareils}
    assert len(pages(session, projet)) == 2  # source intacte
    # les pages doivent venir du projet source annoncé
    with pytest.raises(ErreurDepot, match="autre projet"):
        copier_pages(session, cible, [r.pages[0][1]], source=projet)


def test_copier_entre_profils_refuse(session, projet):
    import uuid

    s = _schema(session, projet)
    autre = creer_projet(session, "demo", "P3", "Trois")
    autre.profil_id = uuid.uuid4()  # profil différent (simulé : refusé avant toute lecture ou écriture)
    with session.no_autoflush, pytest.raises(ErreurDepot, match="profil"):
        planifier_copie(session, autre, [s["p21"]], source=projet)
    session.rollback()


def test_api_et_cli(base, fabrique, capsys):  # noqa: F811
    from tableau.cli import main
    from tableau.db.base import ouvrir_session
    from tableau.db.depot import profil_par_code
    from tableau.db.depot_projets import projet_par_code

    url, projet = base
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    ann = {"X-Tableau-Annulable": "1"}
    page = c.post(f"/projets/{projet}/pages", json={"numero": "1", "structure": "=A1+S01"}).json()["id"]
    assert main(["--db", url, "--acteur", "DR", "projet", "creer", "demo", "P2", "Deux"]) == 0
    with ouvrir_session(fabrique, "test") as s:
        p2 = str(projet_par_code(s, profil_par_code(s, "demo"), "P2").id)
    a = c.post(f"/projets/{p2}/copier-pages", json={"pages": [page], "source": projet, "structure": "=B1", "simuler": True}).json()
    assert a["lignes"][0]["apres"] == "=B1+S01/1"
    r = c.post(f"/projets/{p2}/copier-pages", json={"pages": [page], "source": projet}, headers=ann)
    assert r.status_code == 200, r.text
    assert [x["nom_complet"] for x in c.get(f"/projets/{p2}/schema").json()["pages"]] == ["=A1+S01/1"]
    assert c.post(f"/projets/{p2}/annuler").status_code == 200
    assert c.get(f"/projets/{p2}/schema").json()["pages"] == []
    # sans `source`, la page d'un autre projet est refusée ; source inconnue : 404
    assert c.post(f"/projets/{p2}/copier-pages", json={"pages": [page]}).status_code == 422
    assert c.post(f"/projets/{p2}/copier-pages", json={"pages": [page], "source": page}).status_code == 404
    capsys.readouterr()
    assert main(["--db", url, "--acteur", "DR", "page", "copier", "demo", "P2", "=A1+S01/1", "--depuis", "P1",
                 "--structure", "=C1"]) == 0
    assert "=C1+S01/1" in capsys.readouterr().out
