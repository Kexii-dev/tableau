"""Édition comme EPLAN : annuler / rétablir (pile par projet et par utilisateur, côté serveur), couper, copier, coller et
dupliquer la sélection (presse-papiers en extrait de macro, renumérotation des repères), tout sélectionner, sélection au
rectangle, grille (docs/recette-edition-annuler-copier.md). Les tests de l'API tournent sur SQLite et, avec
`TABLEAU_TEST_PG_URL`, sur PostgreSQL (fixture `fabrique` de conftest.py)."""

from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient

from tableau.api import creer_app
from tableau.db import annulation
from tableau.db.base import ouvrir_session
from tableau.db.depot_projets import ajouter_appareil, ajouter_bornes, creer_projet, repere_structure

from .test_projets import charger_demo
from .test_ui_contextuels_accueil import _fonction, _js, _node, registre  # noqa: F401  (fixture)

AN = {"X-Tableau-Annulable": "1"}


@pytest.fixture
def base(fabrique):
    """Même projet que `test_api_schemas.base` (P1 : -G1, -K1, -X1), sur SQLite et sur PostgreSQL."""
    with ouvrir_session(fabrique, "test") as s:
        charger_demo(s)
        p = creer_projet(s, "demo", "P1", "Projet un")
        ajouter_appareil(s, p, identifiant="-G1", structure="=A1+S01", article="volta:PS-24-5")
        ajouter_appareil(s, p, identifiant="-K1", structure="=A1+S01", article="volta:RL-24-1W")
        ajouter_bornes(s, ajouter_appareil(s, p, identifiant="-X1", structure="=A1+S01"), "acme:TB-2.5-GR", 2)
        repere_structure(s, p, "+", "S00")
        repere_structure(s, p, "#", "LIBRE")
        s.commit()
        projet = str(p.id)
    return fabrique.kw["bind"].url.render_as_string(hide_password=False), projet


def _client(url, acteur="DR", client="onglet-1"):
    c = TestClient(creer_app(url, acteur=acteur, ecriture=True))
    c.headers.update({**AN, "X-Tableau-Client": client})
    return c


def _fonctions(c, projet):
    return {(a["repere"], f["nom"]): f for a in c.get(f"/projets/{projet}/schema").json()["appareils"] for f in a["fonctions"]}


def _page(c, projet, numero="1", type_=None):
    corps = {"numero": numero, "structure": "=A1+S01", **({"type": type_} if type_ else {})}
    return c.post(f"/projets/{projet}/pages", json=corps).json()["id"]


def _svg(c, page):
    return c.get(f"/pages/{page}.svg", params={"editeur": True}).text


def _hist(c, projet):
    return c.get(f"/projets/{projet}/historique").json()


# --- annuler / rétablir ---------------------------------------------------------------------------------------


def test_annuler_retablir_poser_deplacer_supprimer(base):  # noqa: F811
    url, projet = base
    c = _client(url)
    page = _page(c, projet)
    bobine = _fonctions(c, projet)[("=A1+S01-K1", "bobine")]
    pl = c.post(f"/pages/{page}/placements", json={"fonction": bobine["id"], "x": 30, "y": 80}).json()["id"]
    h = _hist(c, projet)
    assert h["annuler"]["libelle"] == {"cle": "ajouter", "objet": "-K1"} and h["annuler"]["page"] == page
    assert h["retablir"] is None and h["profondeur"] == 2  # la page, puis le symbole

    assert c.patch(f"/placements/{pl}", json={"x": 50, "y": 80}).status_code == 200
    assert _hist(c, projet)["annuler"]["libelle"] == {"cle": "deplacer", "objet": "-K1"}
    r = c.post(f"/projets/{projet}/annuler")
    assert r.status_code == 200 and r.json()["libelle"]["cle"] == "deplacer" and r.json()["page"] == page
    assert 'data-x="30.0"' in _svg(c, page) or 'data-x="30"' in _svg(c, page)
    assert _hist(c, projet)["retablir"]["libelle"] == {"cle": "deplacer", "objet": "-K1"}
    assert c.post(f"/projets/{projet}/retablir").status_code == 200
    assert re.search(r'data-id="%s"[^>]*data-x="50' % pl, _svg(c, page)) or 'data-x="50' in _svg(c, page)

    # supprimer, puis annuler : le symbole revient avec le même identifiant
    assert c.delete(f"/placements/{pl}").status_code == 200
    assert f'data-id="{pl}"' not in _svg(c, page)
    assert _hist(c, projet)["annuler"]["libelle"] == {"cle": "supprimer", "objet": "-K1"}
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    assert f'data-id="{pl}"' in _svg(c, page)
    # annuler encore : le déplacement, puis la pose
    assert c.post(f"/projets/{projet}/annuler").json()["libelle"]["cle"] == "deplacer"
    assert c.post(f"/projets/{projet}/annuler").json()["libelle"]["cle"] == "ajouter"
    assert f'data-id="{pl}"' not in _svg(c, page)
    # une nouvelle écriture vide ce qui était à rétablir
    assert _hist(c, projet)["retablir"]["libelle"]["cle"] == "ajouter"
    c.post(f"/pages/{page}/liaisons", json={"type": "angle", "x": 10, "y": 10, "rotation": 0})
    h = _hist(c, projet)
    assert h["retablir"] is None and h["annuler"]["libelle"] == {"cle": "ajouter", "type": "liaison"}


def test_supprimer_une_page_avec_son_contenu_puis_annuler(base):  # noqa: F811
    """Comme EPLAN : `?vider=true` supprime la page avec ce qui y est dessiné, les appareils restent (non placés) ; une
    seule opération, que Ctrl+Z annule entière (la page et ses objets reviennent avec leurs identifiants)."""
    url, projet = base
    c = _client(url)
    page = _page(c, projet, "7")
    bobine = _fonctions(c, projet)[("=A1+S01-K1", "bobine")]
    pl = c.post(f"/pages/{page}/placements", json={"fonction": bobine["id"], "x": 30, "y": 80}).json()["id"]
    tx = c.post(f"/pages/{page}/objets", json={"type": "texte", "x": 10, "y": 10, "contenu": "note"}).json()["id"]
    assert c.delete(f"/pages/{page}").status_code == 422  # sans vider : refusée, comme avant
    profondeur = _hist(c, projet)["profondeur"]

    assert c.delete(f"/pages/{page}", params={"vider": True}).status_code == 200
    schema = c.get(f"/projets/{projet}/schema").json()
    assert page not in {p["id"] for p in schema["pages"]}
    assert _fonctions(c, projet)[("=A1+S01-K1", "bobine")]["placements"] == []  # -K1 reste, non placé
    h = _hist(c, projet)
    assert h["profondeur"] == profondeur + 1 and h["annuler"]["libelle"]["cle"] == "supprimer"

    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    svg = _svg(c, page)
    assert f'data-id="{pl}"' in svg and f'data-id="{tx}"' in svg
    assert [x["page"] for x in _fonctions(c, projet)[("=A1+S01-K1", "bobine")]["placements"]] == [page]


def test_annuler_sans_rien_et_sans_en_tete(base):  # noqa: F811
    url, projet = base
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))  # sans X-Tableau-Annulable : rien n'est gardé
    _page(c, projet)
    assert _hist(c, projet)["annuler"] is None
    r = c.post(f"/projets/{projet}/annuler")
    assert r.status_code == 422 and r.json()["detail"] == "rien à annuler"
    assert c.post(f"/projets/{projet}/retablir", headers={"Accept-Language": "de"}).json()["detail"] == "nichts wiederherzustellen"
    assert TestClient(creer_app(url)).post(f"/projets/{projet}/annuler").status_code == 403  # lecture seule


def test_annuler_seulement_ses_propres_actions_et_conflit(base):  # noqa: F811
    url, projet = base
    dr, pj = _client(url, "DR", "a"), _client(url, "PJ", "b")
    page = _page(dr, projet)
    bobine = _fonctions(dr, projet)[("=A1+S01-K1", "bobine")]
    pl = dr.post(f"/pages/{page}/placements", json={"fonction": bobine["id"], "x": 30, "y": 80}).json()["id"]
    dr.patch(f"/placements/{pl}", json={"x": 40, "y": 80})
    # PJ n'a rien à annuler : la pile de DR n'est pas la sienne
    assert _hist(pj, projet)["annuler"] is None and pj.post(f"/projets/{projet}/annuler").status_code == 422
    pj.patch(f"/placements/{pl}", json={"x": 60, "y": 80})  # PJ déplace le symbole de DR
    r = dr.post(f"/projets/{projet}/annuler")
    assert r.status_code == 409 and r.json()["conflit"] and r.json()["auteur"] == "PJ"
    assert "PJ a modifié depuis" in r.json()["detail"]
    assert 'data-x="60' in _svg(dr, page)  # rien n'a été fait
    h = _hist(dr, projet)
    assert h["annuler"] is None and h["retablir"] is None  # pile vidée jusqu'à l'opération en conflit
    # PJ annule son propre déplacement
    assert pj.post(f"/projets/{projet}/annuler").json()["libelle"] == {"cle": "deplacer", "objet": "-K1"}
    assert 'data-x="40' in _svg(dr, page)


def test_annuler_respecte_le_verrou_de_page(base):  # noqa: F811
    url, projet = base
    dr, pj = _client(url, "DR", "a"), _client(url, "PJ", "b")
    page = _page(dr, projet)
    dr.post(f"/pages/{page}/liaisons", json={"type": "angle", "x": 10, "y": 10, "rotation": 0})
    assert pj.post(f"/pages/{page}/verrou", json={}).status_code == 200
    r = dr.post(f"/projets/{projet}/annuler")
    assert r.status_code == 409 and r.json()["detenteur"] == "PJ"  # le verrou d'un autre refuse l'annulation
    assert _hist(dr, projet)["annuler"]["libelle"]["cle"] == "ajouter"  # l'opération reste à annuler
    pj.delete(f"/pages/{page}/verrou")
    assert dr.post(f"/projets/{projet}/annuler").status_code == 200


def test_supprimer_un_appareil_puis_annuler_rend_fonctions_et_points(base):  # noqa: F811
    """La suppression d'un appareil passe par `session.delete` avant le flush (pas par delete-orphan au flush) :
    le journal note chaque fonction et chaque point supprimés, et Annuler les rend tous."""
    from sqlalchemy import func, select

    from tableau.db.base import creer_moteur, fabrique_sessions
    from tableau.db.modeles import Journal
    from tableau.db.projets import Appareil, Fonction, PointConnexion

    url, projet = base
    c = _client(url)
    fab = fabrique_sessions(creer_moteur(url))

    def compter():
        with fab() as s:
            ap = s.scalars(select(Appareil).where(Appareil.identifiant == "-K1")).one_or_none()
            if ap is None:
                return None
            ids = [f.id for f in ap.fonctions]
            return ap.id, len(ids), s.scalar(select(func.count()).where(PointConnexion.fonction_id.in_(ids)))

    k1, n_fonctions, n_points = compter()
    assert n_fonctions >= 2 and n_points >= 2
    assert c.delete(f"/appareils/{k1}").status_code == 200
    assert compter() is None
    with fab() as s:
        supprimes = {(j.entite, j.entite_id) for j in s.scalars(select(Journal).where(Journal.action == "suppression"))}
    assert ("appareil", str(k1)) in supprimes
    assert sum(1 for e, _ in supprimes if e == "fonction") == n_fonctions
    assert sum(1 for e, _ in supprimes if e == "point_connexion") == n_points
    r = c.post(f"/projets/{projet}/annuler")
    assert r.status_code == 200 and r.json()["libelle"]["cle"] == "supprimer"
    assert compter() == (k1, n_fonctions, n_points)
    with fab() as s:
        assert s.scalar(select(func.count()).select_from(Fonction).where(Fonction.appareil_id == k1)) == n_fonctions


def test_annuler_une_creation_ou_un_autre_a_rattache_est_un_conflit(base):  # noqa: F811
    """DR crée la page 9, PJ y pose -K1 : DR ne peut annuler la création (la page emporterait le symbole de PJ)."""
    url, projet = base
    dr, pj = _client(url, "DR", "a"), _client(url, "PJ", "b")
    page = _page(dr, projet, "9")
    bobine = _fonctions(pj, projet)[("=A1+S01-K1", "bobine")]
    pl = pj.post(f"/pages/{page}/placements", json={"fonction": bobine["id"], "x": 30, "y": 80})
    assert pl.status_code == 200
    r = dr.post(f"/projets/{projet}/annuler")
    assert r.status_code == 409 and r.json()["conflit"] and r.json()["auteur"] == "PJ"
    assert dr.get(f"/pages/{page}.svg").status_code == 200  # la page reste
    assert f'data-id="{pl.json()["id"]}"' in _svg(dr, page)  # et le symbole de PJ
    assert _hist(dr, projet)["annuler"] is None  # pile de DR vidée jusqu'à l'opération en conflit
    assert pj.post(f"/projets/{projet}/annuler").status_code == 200  # PJ retire son symbole
    assert f'data-id="{pl.json()["id"]}"' not in _svg(dr, page)


def test_groupe_une_seule_operation_et_profondeur(base, monkeypatch):  # noqa: F811
    url, projet = base
    c = _client(url)
    page = _page(c, projet)
    ids = [c.post(f"/pages/{page}/liaisons", json={"type": "angle", "x": 10 * i, "y": 10, "rotation": 0}).json()["id"]
           for i in range(1, 4)]
    n = _hist(c, projet)["profondeur"]
    for i in ids:  # supprimer trois objets d'un geste : une opération
        c.delete(f"/liaisons/{i}", headers={"X-Tableau-Groupe": "g1", "X-Tableau-Annulable": "supprimer"})
    h = _hist(c, projet)
    assert h["profondeur"] == n + 1 and h["annuler"]["libelle"] == {"cle": "supprimer", "n": 3}
    c.post(f"/projets/{projet}/annuler")
    assert all(f'data-id="{i}"' in _svg(c, page) for i in ids)
    monkeypatch.setattr(annulation, "PROFONDEUR", 3)
    for i in range(5):
        c.patch(f"/liaisons/{ids[0]}", json={"x": 50 + 2.5 * i, "y": 10})
    assert _hist(c, projet)["profondeur"] == 3


def test_annuler_suppression_d_une_page_et_de_son_contenu(base):  # noqa: F811
    url, projet = base
    c = _client(url)
    page = _page(c, projet, "7")
    bobine = _fonctions(c, projet)[("=A1+S01-K1", "bobine")]
    pl = c.post(f"/pages/{page}/placements", json={"fonction": bobine["id"], "x": 30, "y": 80}).json()["id"]
    tx = c.post(f"/pages/{page}/objets", json={"type": "texte", "contenu": "Commande", "x": 20, "y": 20}).json()["id"]
    assert c.post(f"/pages/{page}/couper", json={"objets": [pl, tx]}).status_code == 200
    assert c.delete(f"/pages/{page}").status_code == 200  # page vide
    assert _hist(c, projet)["annuler"]["libelle"] == {"cle": "supprimer", "type": "page", "objet": "7"}
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    assert page in {p["id"] for p in c.get(f"/projets/{projet}/schema").json()["pages"]}
    assert c.post(f"/projets/{projet}/annuler").json()["libelle"]["cle"] == "couper"
    svg = _svg(c, page)
    assert f'data-id="{pl}"' in svg and "Commande" in svg


def _x1(c, projet):
    return next(a["id"] for a in c.get(f"/projets/{projet}/schema").json()["appareils"] if a["repere"] == "=A1+S01-X1")


def test_supprimer_une_borne_puis_annuler(base):  # noqa: F811
    """Comme EPLAN : une borne de trop se supprime (navigateur d'appareils, éditeur de bornier) avec ses symboles et ses
    ponts ; Ctrl+Z la rend entière, avec les mêmes identifiants."""
    url, projet = base
    c = _client(url)
    page = _page(c, projet)
    x1 = _x1(c, projet)
    b1, b2 = (b["id"] for b in c.get(f"/appareils/{x1}/bornier").json()["bornes"])
    pl = c.post(f"/pages/{page}/placements", json={"fonction": b2, "x": 30, "y": 80}).json()["id"]
    pont = c.post(f"/appareils/{x1}/ponts", json={"a": b1, "b": b2}).json()["id"]
    assert TestClient(creer_app(url)).delete(f"/fonctions/{b2}").status_code == 403  # lecture seule

    r = c.delete(f"/fonctions/{b2}")
    assert r.status_code == 200 and r.json()["ids"] == [b2]
    assert f'data-id="{pl}"' not in _svg(c, page)
    bornier = c.get(f"/appareils/{x1}/bornier").json()
    assert [b["borne"] for b in bornier["bornes"]] == ["1"] and bornier["ponts"] == []
    assert _hist(c, projet)["annuler"]["libelle"]["cle"] == "supprimer"

    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    assert f'data-id="{pl}"' in _svg(c, page)
    bornier = c.get(f"/appareils/{x1}/bornier").json()
    assert [b["id"] for b in bornier["bornes"]] == [b1, b2] and [p["id"] for p in bornier["ponts"]] == [pont]


def test_supprimer_une_fonction_refus(base):  # noqa: F811
    """Règle : seule une borne ou une broche ajoutée un à un part ; ce qui vient de l'article de l'appareil reste, comme
    la dernière fonction d'un appareil (supprimer l'appareil)."""
    url, projet = base
    c = _client(url)
    fn = _fonctions(c, projet)
    r = c.delete(f"/fonctions/{fn[('=A1+S01-K1', 'bobine')]['id']}")
    assert r.status_code == 422 and "ni une borne ni une broche" in r.json()["detail"]
    # fiche tirée d'un article : ses broches appartiennent à l'article
    x4 = c.post(f"/projets/{projet}/fiches", json={"article": "acme:CON-M12-4F", "identifiant": "-X4", "structure": "=A1+S01"}).json()["id"]
    broches = [f for a in c.get(f"/projets/{projet}/schema").json()["appareils"] if a["id"] == x4 for f in a["fonctions"]
               if f["type"] == "broche_femelle"]
    r = c.delete(f"/fonctions/{broches[0]['id']}", headers={"Accept-Language": "de"})
    assert r.status_code == 422 and "acme:CON-M12-4F" in r.json()["detail"] and "Artikel" in r.json()["detail"]
    # fiche sans article : une broche ajoutée par « + broches » part, la définition de fiche reste
    x5 = c.post(f"/projets/{projet}/fiches", json={"structure": "=A1+S01"}).json()["id"]
    ids = c.post(f"/appareils/{x5}/broches", json={"type": "paire", "nombre": 2}).json()["ids"]
    assert c.delete(f"/fonctions/{ids[1]}").json()["ids"] == [ids[1]]
    assert c.delete(f"/fonctions/{ids[0]}").status_code == 200
    definition = next(f for a in c.get(f"/projets/{projet}/schema").json()["appareils"] if a["id"] == x5 for f in a["fonctions"])
    r = c.delete(f"/fonctions/{definition['id']}")
    assert r.status_code == 422 and "ni une borne ni une broche" in r.json()["detail"]
    # verrou : un autre tient le bornier
    x1 = _x1(c, projet)
    b1 = c.get(f"/appareils/{x1}/bornier").json()["bornes"][0]["id"]
    pj = _client(url, "PJ", "b")
    assert pj.post(f"/appareils/{x1}/verrou", json={}).status_code == 200
    r = c.delete(f"/fonctions/{b1}")
    assert r.status_code == 409 and r.json()["detenteur"] == "PJ"


def test_supprimer_la_derniere_borne(session):
    """Le bornier garde sa définition de bornier quand sa dernière borne part ; un appareil réduit à une borne (sans
    définition, par exemple d'un import) la garde : supprimer l'appareil."""
    from tableau.db.depot import ErreurDepot
    from tableau.db.depot_projets import supprimer_borne_ou_broche

    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet un")
    x9 = ajouter_appareil(session, p, identifiant="-X9", structure="=A1+S01", article="acme:TB-2.5-GR")
    x9.fonctions[:] = [f for f in x9.fonctions if f.type == "borne"]
    session.flush()
    with pytest.raises(ErreurDepot, match="dernière fonction"):
        supprimer_borne_ou_broche(session, x9.fonctions[0])
    x1 = ajouter_appareil(session, p, identifiant="-X1", structure="=A1+S01")
    (b,) = ajouter_bornes(session, x1, "acme:TB-2.5-GR", 1)
    etages = ajouter_bornes(session, x1, "acme:DTB-2.5", 1)  # borne à deux étages : elle part entière
    assert len(etages) == 2 and supprimer_borne_ou_broche(session, etages[1]) == etages
    assert supprimer_borne_ou_broche(session, b) == [b]
    assert [f.type for f in x1.fonctions] == ["definition_bornier"]


# --- presse-papiers -------------------------------------------------------------------------------------------


def _schema_avec_k1(c, projet):
    page = _page(c, projet)
    fn = _fonctions(c, projet)
    pl = c.post(f"/pages/{page}/placements", json={"fonction": fn[("=A1+S01-K1", "bobine")]["id"], "x": 30, "y": 80}).json()["id"]
    li = c.post(f"/pages/{page}/liaisons", json={"type": "angle", "x": 30, "y": 60, "rotation": 0}).json()["id"]
    tx = c.post(f"/pages/{page}/objets", json={"type": "texte", "contenu": "Bobine", "x": 40, "y": 70}).json()["id"]
    return page, [pl, li, tx]


def test_copier_coller_renumerote_et_garde_les_liaisons(base):  # noqa: F811
    url, projet = base
    c = _client(url)
    page, ids = _schema_avec_k1(c, projet)
    e = c.post(f"/pages/{page}/extrait", json={"objets": ids}).json()
    assert e["format"] == "tableau/presse-papiers" and e["profil"] == "demo" and e["objets"] == 3
    assert e["type_page"] == "multipolaire" and e["appareils"] == {"-K1": next(iter(e["appareils"].values()))}
    autre = _page(c, projet, "2")
    r = c.post(f"/pages/{autre}/coller", json={"extrait": e, "x": 100, "y": 100})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["renumerotations"] == [{"avant": "=A1+S01-K1", "apres": "=A1+S01-K2"}] and d["nb_appareils"] == 1
    assert _hist(c, projet)["annuler"]["libelle"]["cle"] == "coller"  # verbe donné par l'éditeur ? non : en-tête « 1 »
    svg = _svg(c, autre)
    assert svg.count('data-type="placement"') == 1 and svg.count('data-type="liaison"') == 1 and "Bobine" in svg
    # coin haut gauche de l'extrait (30, 60) au point (100, 100)
    assert re.search(r'data-type="liaison"[^>]*data-x="100', svg) or 'data-x="100' in svg
    # annuler le collage : l'appareil -K2 disparaît aussi
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    reperes = {a["repere"] for a in c.get(f"/projets/{projet}/schema").json()["appareils"]}
    assert "=A1+S01-K2" not in reperes and 'data-type="placement"' not in _svg(c, autre)


def test_couper_coller_garde_le_repere(base):  # noqa: F811
    url, projet = base
    c = _client(url)
    page, ids = _schema_avec_k1(c, projet)
    r = c.post(f"/pages/{page}/couper", json={"objets": ids}, headers={"X-Tableau-Annulable": "couper"})
    assert r.status_code == 200 and r.json()["supprimes"] == 3
    assert 'data-type="placement"' not in _svg(c, page)
    assert _hist(c, projet)["annuler"]["libelle"]["cle"] == "couper"
    autre = _page(c, projet, "2")
    d = c.post(f"/pages/{autre}/coller", json={"extrait": r.json(), "x": 50, "y": 50, "appareils": "existants"},
               headers={"X-Tableau-Annulable": "coller"}).json()
    assert d["renumerotations"] == [] and d["nb_appareils"] == 0
    k1 = next(a for a in c.get(f"/projets/{projet}/schema").json()["appareils"] if a["repere"] == "=A1+S01-K1")
    assert [pl["page"] for f in k1["fonctions"] for pl in f["placements"]] == [autre]
    assert _hist(c, projet)["annuler"]["libelle"] == {"cle": "coller", "objet": "-K1"}


def test_coller_mode_d_insertion(base):  # noqa: F811
    url, projet = base
    c = _client(url)
    page, ids = _schema_avec_k1(c, projet)
    e = c.post(f"/pages/{page}/extrait", json={"objets": ids}).json()
    autre = _page(c, projet, "2")
    d = c.post(f"/pages/{autre}/coller", json={"extrait": e, "x": 100, "y": 100, "appareils": "marquer"}).json()
    assert d["renumerotations"] == [{"avant": "=A1+S01-K1", "apres": "=A1+S01-?K2"}]
    d = c.post(f"/pages/{autre}/coller", json={"extrait": e, "x": 150, "y": 100, "appareils": "inchanges"})
    assert d.status_code == 200 and d.json()["nb_appareils"] == 0  # même repère : même appareil
    d = c.post(f"/pages/{page}/dupliquer", json={"objets": ids, "appareils": "numeroter", "types": ["cables"]}).json()
    assert d["renumerotations"] == [] and d["nb_appareils"] == 1
    r = c.post(f"/pages/{autre}/coller", json={"extrait": e, "x": 0, "y": 0, "appareils": "numeroter", "types": "cables"})
    assert r.status_code == 422
    r = c.post(f"/pages/{autre}/coller", json={"extrait": e, "x": 0, "y": 0, "appareils": "x"}, headers={"Accept-Language": "de"})
    assert r.status_code == 422 and r.json()["detail"].startswith("Betriebsmittel: nouveaux, existants, inchanges")


def test_dupliquer_et_refus(base):  # noqa: F811
    url, projet = base
    c = _client(url)
    page, ids = _schema_avec_k1(c, projet)
    d = c.post(f"/pages/{page}/dupliquer", json={"objets": ids, "dx": 20, "dy": 0}).json()
    assert d["renumerotations"][0]["apres"] == "=A1+S01-K2"
    assert _svg(c, page).count('data-type="placement"') == 2
    assert c.post(f"/pages/{page}/extrait", json={"objets": []}).status_code == 422
    assert c.post(f"/pages/{page}/coller", json={"extrait": {"x": 1}, "x": 0, "y": 0}).json()["detail"].startswith(
        "presse-papiers illisible")
    e = c.post(f"/pages/{page}/extrait", json={"objets": ids}).json()
    implantation = c.post(f"/projets/{projet}/pages", json={"numero": "9", "type": "implantation", "structure": "=A1+S01"}).json()["id"]
    r = c.post(f"/pages/{implantation}/coller", json={"extrait": e, "x": 10, "y": 10})
    assert r.status_code == 422 and "page multipolaire" in r.json()["detail"]
    r = c.post(f"/pages/{page}/coller", json={"extrait": e | {"profil": "autre"}, "x": 10, "y": 10},
               headers={"Accept-Language": "en"})
    assert r.status_code == 422 and r.json()["detail"].startswith("the clipboard comes from profile autre")
    # texte seul : se colle sur toute page (page de garde)
    texte = c.post(f"/pages/{page}/extrait", json={"objets": [ids[2]]}).json()
    garde = c.post(f"/projets/{projet}/pages", json={"numero": "0", "type": "garde", "structure": "=A1+S01"}).json()["id"]
    assert c.post(f"/pages/{garde}/coller", json={"extrait": texte, "x": 10, "y": 10}).status_code == 200


def test_schema_porte_l_historique(base):  # noqa: F811
    url, projet = base
    c = _client(url)
    _page(c, projet)
    assert c.get(f"/projets/{projet}/schema").json()["historique"]["annuler"]["libelle"]["type"] == "page"
    lecture = TestClient(creer_app(url))
    assert lecture.get(f"/projets/{projet}/schema").json()["historique"]["annuler"] is None


# --- autres entrées d'Édition : renommer le repère, PDF d'une page --------------------------------------------


def test_renommer_le_repere_et_annuler(base):  # noqa: F811
    url, projet = base
    c = _client(url)
    k1 = next(a for a in c.get(f"/projets/{projet}/schema").json()["appareils"] if a["repere"] == "=A1+S01-K1")
    r = c.patch(f"/appareils/{k1['id']}", json={"identifiant": "-K12"}, headers={"X-Tableau-Annulable": "renommer"})
    assert r.status_code == 200 and r.json()["repere"] == "=A1+S01-K12"
    assert _hist(c, projet)["annuler"]["libelle"] == {"cle": "renommer", "objet": "-K12"}
    r = c.patch(f"/appareils/{k1['id']}", json={"identifiant": "-G1"})
    assert r.status_code == 422 and r.json()["detail"] == "le repère =A1+S01-G1 est déjà pris"
    assert c.patch(f"/appareils/{k1['id']}", json={}).status_code == 422
    c.post(f"/projets/{projet}/annuler")
    assert "=A1+S01-K1" in {a["repere"] for a in c.get(f"/projets/{projet}/schema").json()["appareils"]}


def test_pdf_d_une_seule_page(base):  # noqa: F811
    url, projet = base
    c = _client(url)
    _page(c, projet, "1")
    _page(c, projet, "2")
    tout = c.get(f"/projets/{projet}/pdf")
    une = c.get(f"/projets/{projet}/pdf", params={"page": "=A1+S01/2"})
    assert une.status_code == 200 and une.headers["content-type"] == "application/pdf"
    assert len(une.content) < len(tout.content)


# --- éditeur ------------------------------------------------------------------------------------------------


def test_editeur_actions_d_edition_branchees(registre):  # noqa: F811
    a = registre["actions"]
    for id_, touche in (("annuler", "Ctrl+Z"), ("retablir", "Ctrl+Y"), ("couper", "Ctrl+X"), ("copier", "Ctrl+C"),
                        ("coller", "Ctrl+V"), ("dupliquer", "Ctrl+D"), ("tout_selectionner", "Ctrl+A"),
                        ("renommer_repere", "F2")):
        assert a[id_]["faire"] and a[id_]["raison"] != "r_indisponible" and a[id_]["touche"] == touche, id_
    assert "Ctrl+Shift+Z" in a["retablir"]["autres"]
    assert a["mode_insertion"]["faire"]
    assert a["grille"]["faire"] and a["grille"]["coche"] and a["exporter_pdf_page"]["faire"]
    # Aide › Guide d'utilisation, le dernier grisé « pas encore dans tableau », est fait (lot 8 des restes, F1)
    assert a["documentation"]["faire"] and a["documentation"]["touche"] == "F1"
    T = registre["T"]
    for langue in ("fr", "de", "en"):
        for cle in ("a_annuler_quoi", "a_retablir_quoi", "annule", "retabli", "op_deplacer", "op_coller", "op_couper",
                    "op_dupliquer", "op_renommer", "copie", "coupe", "colle", "duplique", "renumerote_liste", "r_presse_papiers_vide",
                    "a_pas_grille", "grille_titre", "a_renommer_repere", "a_exporter_pdf_page", "a_mode_insertion",
                    "insertion_inchanges", "insertion_numeroter", "insertion_marquer", "format_numerotation", "numerotes_tous",
                    "numerotes_cables", "numeroter_prefixe", "toujours_ce_mode", "aide_coller"):
            assert T[langue].get(cle), (langue, cle)
            assert "ß" not in T[langue][cle] and (langue == "fr" or " :" not in T[langue][cle]), (langue, cle)
    assert T["fr"]["a_annuler_quoi"] == "Annuler : {o}" and T["de"]["a_annuler_quoi"] == "Rückgängig: {o}"
    # menus contextuels : le groupe presse-papiers ; Coller et Tout sélectionner sur la zone vide
    ctx = {k: {e for e in v if isinstance(e, str)} for k, v in registre["contextuels"].items()}
    for type_ in ("placement", "boite_noire", "liaison", "objet", "implantation", "selection_multiple"):
        assert {"couper", "copier", "dupliquer"} <= ctx[type_], type_
    assert {"coller", "tout_selectionner"} <= ctx["page_vide"]


def test_editeur_en_tetes_annulation_presse_papiers_et_rectangle():
    js = _js()
    api_ = _fonction(js, "api")
    assert '"X-Tableau-Annulable": operation.cle || "1"' in api_ and '"X-Tableau-Groupe"' in api_
    assert "(annuler|retablir)" in api_  # annuler et rétablir ne s'empilent pas
    assert "/projets/${etat.projet}/${sens}" in _fonction(js, "rejouer")
    assert "navigator.clipboard?.writeText" in _fonction(js, "garderExtrait")  # sans en dépendre
    assert 'ev.clipboardData?.getData("text/plain")' in _fonction(js, "surColler")
    assert '"existants" : "nouveaux"' in _fonction(js, "poserCollage")
    # Einfügemodus d'EPLAN : demandé avant de poser, sauf « toujours » ; l'extrait suit le pointeur (outil coller)
    coller = _fonction(js, "collerPressePapiers")
    assert "demanderModeInsertion(coupe)" in coller and 'choisirOutil("coller")' in coller
    assert "m?.toujours && !forcer" in _fonction(js, "demanderModeInsertion")
    assert 'etat.outil === "coller"' in _fonction(js, "fantome") and "c.apercu.svg" in _fonction(js, "apercuCollage")
    assert 'removeAttribute("data-id")' in _fonction(js, "apercuSelection")
    rect = _fonction(js, "selectionRectangle")
    assert "fin[0] < depart[0]" in rect and "b.x1 >= x1" in rect and "b.x2 >= x1 && b.x1 <= x2" in rect
    assert 'enOperation("supprimer"' in _fonction(js, "supprimerSelection")
    assert 'enOperation("deplacer"' in _fonction(js, "deplacerSelection")
    assert "pasGrille()" in _fonction(js, "coordonnees") and "dessinerGrille();" in _fonction(js, "appliquerVue")
