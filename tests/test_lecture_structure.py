"""Lecture filtrée par structure (lot 4 des restes).

Un utilisateur qui ne lit un projet que par des rôles limités à des structures n'en voit que la partie lisible,
partout : API, ligne de commande, rendu, exports, événements. Les tests de non-fuite parcourent toutes les routes
de lecture de l'API sur la base de démonstration, lue par un utilisateur limité à `=A1+S01` : rien de ce qui est
en `+FELD` (cinq appareils de terrain) ni des pages de rapport ne doit paraître."""

from __future__ import annotations

import re
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from tableau.api import creer_app
from tableau.cli import main
from tableau.db.acces import affecter_role, creer_utilisateur, restreindre_lecture, role_par_code
from tableau.db.base import ouvrir_session
from tableau.db.projets import Appareil, Projet, texte_structure
from tableau.db.schemas import Page

from .test_xml_projet import demo  # noqa: F401  (fixture)

CSRF = {"X-Tableau": "1"}


def _url(fabrique) -> str:
    return fabrique.kw["bind"].url.render_as_string(hide_password=False)


@pytest.fixture
def partielle(demo, fabrique):  # noqa: F811
    """Démonstration ; `ls` lecteur de `=A1+S01` seulement, `pf` projeteur de `=A1+FELD` seulement."""
    s = demo
    p = s.scalar(select(Projet).where(Projet.code == "DEMO"))
    ls = creer_utilisateur(s, "ls", "Lise S", "LS")
    pf = creer_utilisateur(s, "pf", "Paul F", "PF")
    s.flush()
    affecter_role(s, ls, role_par_code(s, "lecteur"), p, "=A1+S01")
    affecter_role(s, pf, role_par_code(s, "projeteur"), p, "=A1+FELD")
    s.commit()
    return fabrique


def _ids(fabrique):
    with ouvrir_session(fabrique, "demo") as s:
        p = s.scalar(select(Projet).where(Projet.code == "DEMO"))
        pages = {pg.id: (texte_structure(pg), pg.type) for pg in s.scalars(select(Page).where(Page.projet_id == p.id))}
        appareils = {a.id: (texte_structure(a), a.repere) for a in p.appareils}
        return p.id, pages, appareils


def test_vue_de_session(partielle):
    pid, pages, appareils = _ids(partielle)
    with ouvrir_session(partielle, "lecture") as s:
        restreindre_lecture(s, "ls")
        vues = {pg.id for pg in s.scalars(select(Page))}
        assert vues == {i for i, (st, t) in pages.items() if st == "=A1+S01"}
        assert all(pages[i][1] != "rapport" for i in vues)
        visibles = {a.id for a in s.scalars(select(Appareil))}
        assert visibles == {i for i, (st, _) in appareils.items() if st == "=A1+S01"}
        p = s.get(Projet, pid)
        assert {a.id for a in p.appareils} == visibles  # relations filtrées aussi
        cache = next(i for i, (st, _) in appareils.items() if st != "=A1+S01")
        assert s.get(Appareil, cache) is None
        assert all("FELD" not in r.code for r in p.structures)
        from sqlalchemy import func

        assert s.scalar(select(func.count()).select_from(Appareil)) == len(visibles)  # compteurs aussi
        s.rollback()


def _routes_lecture(app):
    for r in app.routes:
        if "GET" in getattr(r, "methods", set()) and "{" in r.path and not r.path.startswith("/editeur"):
            yield r.path


def _remplir(chemin: str, ids: dict[str, list[str]]):
    """Chemins concrets d'une route : chaque `{ident}` remplacé par les identifiants du type qu'elle désigne."""
    if chemin.startswith("/profils/{code}/projets/{code_projet}"):
        yield chemin.replace("{code}", "demo").replace("{code_projet}", "DEMO").replace("{gabarit}", "nomenclature")
        return
    if chemin.startswith("/profils/{code}"):
        return  # bibliothèque du profil : hors projet
    debut = chemin.split("/")[1]
    genre = {"projets": "projet", "pages": "page", "appareils": "appareil", "bords_macro": "bord",
             "boites_noires": "boite"}.get(debut)
    if genre is None:
        return
    for ident in ids[genre]:
        c = chemin.replace("{ident}", ident)
        if "{piece}" in c or "{type_}" in c:
            continue
        yield c


def test_api_aucune_fuite(partielle):
    """Toutes les routes de lecture, pour chaque objet lisible : ni 500, ni « FELD », ni repère caché."""
    pid, pages, appareils = _ids(partielle)
    url = _url(partielle)
    app = creer_app(url, acteur="ls")
    c = TestClient(app, raise_server_exceptions=False)
    with ouvrir_session(partielle, "demo") as s:
        from tableau.db.schemas import BoiteNoire, BordMacro

        visibles_pages = [i for i, (st, _) in pages.items() if st == "=A1+S01"]
        bords = [str(b.id) for b in s.scalars(select(BordMacro).where(BordMacro.page_id.in_(visibles_pages)))]
        boites = [str(b.id) for b in s.scalars(select(BoiteNoire).where(BoiteNoire.page_id.in_(visibles_pages)))]
    par_type: dict[str, list] = {}
    for i in visibles_pages:
        par_type.setdefault(pages[i][1], []).append(i)
    echantillon = [i for liste in par_type.values() for i in liste[:2]]  # deux pages de chaque type : assez, et rapide
    ids = {"projet": [str(pid)], "page": [str(i) for i in echantillon],
           "appareil": [str(i) for i, (st, _) in appareils.items() if st == "=A1+S01"], "bord": bords, "boite": boites}
    caches = [rep for st, rep in appareils.values() if st != "=A1+S01"]
    motif = re.compile("FELD")
    vues = 0
    for chemin in _routes_lecture(app):
        for concret in _remplir(chemin, ids):
            params = {"limite": 1} if concret.endswith("/evenements") else {}
            if concret.endswith("/evenements"):
                continue  # flux : testé à part
            r = c.get(concret, params=params)
            assert r.status_code < 500, (concret, r.status_code, r.text[:300])
            if r.status_code >= 400:
                continue
            vues += 1
            corps = r.content.decode("latin-1")
            assert not motif.search(corps), (concret, corps[max(0, corps.find("FELD") - 200):corps.find("FELD") + 100])
            for rep in caches:
                assert f'"{rep}"' not in corps, (concret, rep)
    assert vues > 50


def test_api_objet_cache_comme_inconnu(partielle):
    pid, pages, appareils = _ids(partielle)
    c = TestClient(creer_app(_url(partielle), acteur="ls"))
    cache = next(str(i) for i, (st, _) in appareils.items() if st != "=A1+S01")
    rapport = next(str(i) for i, (_, t) in pages.items() if t == "rapport")
    inconnu = str(uuid.uuid4())
    for chemin in (f"/appareils/{cache}/representations", f"/pages/{rapport}.svg", f"/appareils/{inconnu}/representations",
                   f"/pages/{inconnu}.svg"):
        r = c.get(chemin)
        assert r.status_code == 404, chemin
    # même message qu'un objet inconnu, l'identifiant mis à part
    a = c.get(f"/pages/{rapport}.svg").json()["detail"].replace(rapport, "X")
    b = c.get(f"/pages/{inconnu}.svg").json()["detail"].replace(inconnu, "X")
    assert a == b


def test_api_ecriture_limitee_et_cible_cachee(partielle):
    pid, pages, appareils = _ids(partielle)
    c = TestClient(creer_app(_url(partielle), acteur="pf", ecriture=True))
    page = next(str(i) for i, (st, t) in pages.items() if st == "=A1+S01" and t == "multipolaire")
    r = c.post(f"/pages/{page}/objets", json={"type": "texte", "x": 10, "y": 10, "contenu": "non"}, headers=CSRF)
    assert r.status_code == 404  # page hors de ses structures : pas même son existence
    feld = next(str(i) for i, (st, _) in appareils.items() if st == "=A1+FELD")
    r = c.patch("/projets/{}/appareils".format(pid), json={"ids": [feld], "libelle": {"fr": "Terrain"}}, headers=CSRF)
    assert r.status_code < 500


def test_cli_lecture_filtree(partielle, capsys):
    url = _url(partielle)
    assert main(["--db", url, "--acteur", "ls", "projet", "montrer", "demo", "DEMO"]) == 0
    sortie = capsys.readouterr().out
    assert "FELD" not in sortie and "S01" in sortie
    assert main(["--db", url, "--acteur", "demo", "projet", "montrer", "demo", "DEMO"]) == 0
    assert "FELD" in capsys.readouterr().out


def test_evenements_filtres(partielle):
    from tableau.db.evenements import filtrer_evenement

    pid, pages, appareils = _ids(partielle)
    visible = next(str(i) for i, (st, _) in pages.items() if st == "=A1+S01")
    rapport = next(str(i) for i, (_, t) in pages.items() if t == "rapport")
    feld = next(str(i) for i, (st, _) in appareils.items() if st == "=A1+FELD")
    with ouvrir_session(partielle, "lecture") as s:
        restreindre_lecture(s, "ls")
        e = {"type": "modification", "projet": str(pid), "pages": [visible, rapport], "appareils": [feld],
             "objets": [{"entite": "page", "id": rapport, "action": "modification"}], "nombre": 2, "tronque": False}
        f = filtrer_evenement(s, e)
        assert f["pages"] == [visible] and f["appareils"] == [] and rapport not in str(f) and feld not in str(f)
        assert filtrer_evenement(s, e | {"pages": [rapport]}) is None
        v = {"type": "verrou", "projet": str(pid), "portee": "appareil", "cible": feld, "detenteur": "pf"}
        assert filtrer_evenement(s, v) is None
        s.rollback()
