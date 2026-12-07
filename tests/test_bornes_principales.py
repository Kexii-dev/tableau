"""Bornes principales et auxiliaires (Hauptklemme / Nebenklemme d'EPLAN), ponts dessinés sur le schéma,
édition en masse des articles de borne (SQLite et PostgreSQL)."""

from __future__ import annotations

import pytest

from tableau.db.base import ouvrir_session
from tableau.db.controles import controler_appareils
from tableau.db.depot import ErreurDepot
from tableau.db.depot_borniers import (
    ajouter_pont,
    borne_par_repere,
    bornes_du_bornier,
    changer_article_bornes,
    definir_borne_principale,
    lire_bornier,
    selection_de_bornes,
)
from tableau.db.depot_projets import ajouter_bornes, creer_bornier, creer_projet, repere_structure
from tableau.db.depot_schemas import calculer_schema, creer_page, placer
from tableau.db.en_ligne import ErreurEnLigne
from tableau.db.nomenclature import calculer
from tableau.db.projets import ArticleFonction
from tableau.schemas.rendu import rendre_page
from tableau.schemas.textes import regler_textes

from .test_projets import charger_demo

S01 = "=A1+S01"


@pytest.fixture
def projet(session):
    charger_demo(session)
    return creer_projet(session, "demo", "P1", "Projet un")


@pytest.fixture
def x1(session, projet):
    b = creer_bornier(session, projet, "-X1", S01)
    ajouter_bornes(session, b, "acme:TB-2.5-GR", 4)
    return b


def _b(projet, designation, niveau=None, nom=None):
    return borne_par_repere(projet, f"{S01}-X1:{designation}", niveau, nom)


def _bornes(session, projet):
    return [(c.regle, c.gravite.value, c.message) for c in controler_appareils(session, projet) if c.regle.startswith("borne.")]


# --- borne principale et bornes auxiliaires ---------------------------------------------------------


def test_borne_a_etages_principale_et_auxiliaire(session, projet, x1):
    etage1, etage2 = ajouter_bornes(session, x1, "acme:DTB-2.5", 1)
    # L'étage 1 est la borne principale (il porte l'article), l'étage 2 une borne auxiliaire.
    assert (etage1.est_principale, etage2.est_principale) == (True, False)
    assert [a.article.cle for a in etage1.articles] == ["acme:DTB-2.5"] and etage2.articles == []
    assert [len(g) for g in bornes_du_bornier(x1)] == [1, 1, 1, 1, 2]
    lignes = [x for x in lire_bornier(session, x1)["bornes"] if x["borne"] == "5"]
    assert [(x["niveau"], x["principale"], x["article"]) for x in lignes] == [(1, True, "acme:DTB-2.5"), (2, False, None)]
    assert _bornes(session, projet) == []
    # La nomenclature compte la borne une fois, par sa borne principale.
    assert [(l.repere, l.article) for l in calculer(session, projet).lignes if l.article == "acme:DTB-2.5"] == [
        ("=A1+S01-X1:5", "acme:DTB-2.5")]


def test_borne_auxiliaire_du_meme_etage(session, projet, x1):
    """Une borne à quatre points dessinée par deux symboles : principale (1, 2) et auxiliaire (3, 4)."""
    principale, auxiliaire = ajouter_bornes(session, x1, "acme:TB-2.5-4P", 1)
    assert (principale.est_principale, auxiliaire.est_principale) == (True, False)
    assert principale.proprietes == auxiliaire.proprietes == {"niveau": 1}
    assert [len(g) for g in bornes_du_bornier(x1)][-1] == 2  # une seule borne, même étage
    assert _b(projet, "5", nom="auxiliaire") is auxiliaire and _b(projet, "5", 1) is principale
    assert _bornes(session, projet) == []
    page = creer_page(session, projet, "21", "Bornes", S01 + "&EFS")
    p1 = placer(session, page, principale, 32.5, 70)
    p2 = placer(session, page, auxiliaire, 52.5, 70)
    for p in (p1, p2):  # article masqué par défaut sur une borne (`affichage.bornes.article`) : montré ici
        regler_textes(session, p, {"article": True})
    svg = rendre_page(page, calculer_schema(session, projet))
    morceau = {p.id: svg.split(f'data-id="{p.id}"', 1)[1].split("</g>\n", 1)[0] for p in (p1, p2)}
    # L'article ne s'écrit qu'à la borne principale ; les deux symboles portent la même désignation.
    assert "TB-2.5-4P" in morceau[p1.id] and "TB-2.5-4P" not in morceau[p2.id]
    assert all("-X1:5" in m for m in morceau.values())
    assert [x["borne"] for x in lire_bornier(session, x1)["bornes"]][-2:] == ["5", "5"]


def test_definir_la_borne_principale(session, projet, x1):
    etage1, etage2 = ajouter_bornes(session, x1, "acme:DTB-2.5", 1)
    borne = definir_borne_principale(session, etage2)
    assert borne == [etage1, etage2]
    assert (etage1.est_principale, etage2.est_principale) == (False, True)
    assert etage1.articles == [] and [a.article.cle for a in etage2.articles] == ["acme:DTB-2.5"]
    assert _bornes(session, projet) == []
    assert [l.repere for l in calculer(session, projet).lignes if l.article == "acme:DTB-2.5"] == ["=A1+S01-X1:5"]
    with pytest.raises(ErreurDepot, match="n'est pas une borne"):
        definir_borne_principale(session, x1.fonctions[0])  # la définition de bornier


def test_controles_des_bornes_principales(session, projet, x1):
    etage1, etage2 = ajouter_bornes(session, x1, "acme:DTB-2.5", 1)
    etage2.est_principale = True
    session.flush()
    assert _bornes(session, projet) == [("borne.principales", "erreur", "borne 5 : 2 bornes principales")]
    etage1.est_principale = etage2.est_principale = False
    session.flush()
    assert ("borne.sans_principale", "erreur", "borne 5 sans borne principale") in _bornes(session, projet)
    etage1.est_principale = True
    etage2.articles.append(ArticleFonction(article=etage1.articles[0].article, quantite=1, ordre=0))
    session.flush()
    assert _bornes(session, projet) == [
        ("borne.article_auxiliaire", "avertissement", "borne auxiliaire etage2 de 5 avec un article (non compté)")]


def test_deux_principales_refusees_en_ligne(fabrique):
    with ouvrir_session(fabrique, "dr") as s:
        charger_demo(s)
        p = creer_projet(s, "demo", "P1", "En ligne")
        repere_structure(s, p, "=", "A1", {"fr": "Armoire"})
        repere_structure(s, p, "+", "S01", {"fr": "Commande"})
        p.schema_controle = "etude"
        x1 = creer_bornier(s, p, "-X1", S01)
        _, etage2 = ajouter_bornes(s, x1, "acme:DTB-2.5", 1)
        s.commit()
        etage2.est_principale = True
        with pytest.raises(ErreurEnLigne, match="2 bornes principales"):
            s.commit()
        s.rollback()


# --- ponts dessinés -----------------------------------------------------------------------------------


def _page(session, projet):
    page = creer_page(session, projet, "21", "Bornier", S01 + "&EFS")
    for d, x in (("1", 32.5), ("2", 42.5), ("3", 52.5)):
        placer(session, page, _b(projet, d), x, 70)  # point 1 (x + 2,5 ; 70) en haut, point 2 (x + 2,5 ; 80) en bas
    return page


def test_pont_dessine_entre_bornes_de_la_page(session, projet, x1):
    page = _page(session, projet)
    p12 = ajouter_pont(session, _b(projet, "1"), _b(projet, "2"))
    p23 = ajouter_pont(session, _b(projet, "2"), _b(projet, "3"), "fil")
    ajouter_pont(session, _b(projet, "3"), _b(projet, "4"))  # -X1:4 n'est pas représentée : pas de trait
    autre = creer_page(session, projet, "22", "Suite", S01 + "&EFS")
    placer(session, autre, _b(projet, "4"), 32.5, 70)  # représentée sur une autre page : toujours rien
    sc = calculer_schema(session, projet)
    dessins = {d.pont_id: d for d in sc.ponts[page.id]}
    assert set(dessins) == {p12.id, p23.id} and autre.id not in sc.ponts
    assert (dessins[p12.id].de, dessins[p12.id].vers) == ((35, 70), (45, 70))  # côté extérieur, d'abord
    assert dessins[p23.id].type == "fil"
    svg = rendre_page(page, sc)
    assert f'<g data-type="pont" data-id="{p12.id}" class="pont pont-enfichable">' in svg
    assert '<polyline points="35,70 45,70"/>' in svg and "pont-fil" in svg
    assert "=A1+S01-X1:1 – =A1+S01-X1:2 (enfichable)" in svg


def test_pont_d_equerre_et_export_dxf(session, projet, x1):
    from tableau.exports.dxf import page_en_dxf

    page = _page(session, projet)
    placer(session, page, _b(projet, "4"), 62.5, 100)  # plus bas : le trait part d'équerre
    ajouter_pont(session, _b(projet, "3"), _b(projet, "4"))
    sc = calculer_schema(session, projet)
    assert '<polyline points="55,70 65,70 65,100"/>' in rendre_page(page, sc)
    doc = page_en_dxf(page, sc)
    traits = [e for e in doc.modelspace() if e.dxf.layer == "LIAISONS" and e.dxftype() in ("LWPOLYLINE", "POLYLINE", "LINE")]
    xs = set()
    for e in traits:
        pts = [(p[0], p[1]) for p in e.get_points()] if e.dxftype() == "LWPOLYLINE" else (
            [(e.dxf.start.x, e.dxf.start.y), (e.dxf.end.x, e.dxf.end.y)] if e.dxftype() == "LINE" else [])
        if len(pts) == 3:
            xs.add(tuple(round(x, 3) for x, _ in pts))
    assert (55, 65, 65) in xs


# --- édition en masse des articles de borne ------------------------------------------------------------


def test_selection_de_bornes(session, projet, x1):
    def noms(texte):
        return [g[0].designation for g in selection_de_bornes(x1, texte)]

    assert noms(None) == noms("*") == ["1", "2", "3", "4"]
    assert noms("2-3") == noms("3-2") == ["2", "3"] and noms("1, 4,1") == ["1", "4"]
    with pytest.raises(ErreurDepot, match="borne inconnue : =A1\\+S01-X1:9"):
        noms("1-9")


def test_changer_l_article_de_plusieurs_bornes(session, projet, x1):
    ajouter_bornes(session, x1, "acme:DTB-2.5", 1)
    bornes = changer_article_bornes(session, selection_de_bornes(x1, "2-3"), "acme:TB-2.5-PE")
    assert [g[0].designation for g in bornes] == ["2", "3"]
    articles = {x["borne"]: x["article"] for x in lire_bornier(session, x1)["bornes"] if x["principale"]}
    assert articles == {"1": "acme:TB-2.5-GR", "2": "acme:TB-2.5-PE", "3": "acme:TB-2.5-PE", "4": "acme:TB-2.5-GR",
                        "5": "acme:DTB-2.5"}
    b2 = _b(projet, "2")
    assert [pt.nature for pt in b2.points] == ["pe", "pe"] and b2.gabarit.article.cle == "acme:TB-2.5-PE"
    assert b2.proprietes == {"niveau": 1}
    # Une borne suffit à la désigner ; un article à un étage retire l'étage en trop, refusé s'il est représenté, sans
    # rien changer.
    page = creer_page(session, projet, "21", "Bornes", S01 + "&EFS")
    placer(session, page, _b(projet, "5", 2), 32.5, 70)
    with pytest.raises(ErreurDepot, match="niveau 2\\) est représentée : l'article acme:TB-2.5-GR a 1 étage"):
        changer_article_bornes(session, [_b(projet, "1"), _b(projet, "5", 2)], "acme:TB-2.5-GR")
    assert lire_bornier(session, x1)["bornes"][0]["article"] == "acme:TB-2.5-GR"
    with pytest.raises(ErreurDepot, match="n'est pas une borne"):
        changer_article_bornes(session, [_b(projet, "1")], "volta:RL-24-1W")
    with pytest.raises(ErreurDepot, match="aucune borne"):
        changer_article_bornes(session, [], "acme:TB-2.5-GR")
    # Entre deux articles à étages : la principale reste celle du modèle.
    autre = creer_bornier(session, projet, "-X2", S01)
    ajouter_bornes(session, autre, "acme:DTB-2.5", 2)
    etage1, etage2 = bornes_du_bornier(autre)[0]
    definir_borne_principale(session, etage2)
    changer_article_bornes(session, [etage1], "acme:DTB-2.5")
    assert (etage1.est_principale, etage2.est_principale) == (True, False)
    assert [a.article.cle for a in etage1.articles] == ["acme:DTB-2.5"] and etage2.articles == []
    assert sum(l.article == "acme:DTB-2.5" for l in calculer(session, projet).lignes) == 3
    assert _bornes(session, projet) == []


def test_marquage_change_par_l_utilisateur_garde(session, projet, x1):
    b1 = _b(projet, "1")
    b1.points[0].marquage = "A"
    session.flush()
    changer_article_bornes(session, [b1], "acme:TB-2.5-PE")
    assert [pt.marquage for pt in b1.points] == ["A", "2"]


# --- API et ligne de commande ---------------------------------------------------------------------------


def test_api(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        charger_demo(s)
        p = creer_projet(s, "demo", "P1", "Projet un")
        x1 = creer_bornier(s, p, "-X1", S01)
        ajouter_bornes(s, x1, "acme:TB-2.5-GR", 3)
        ajouter_bornes(s, x1, "acme:DTB-2.5", 1)
        x2 = creer_bornier(s, p, "-X2", S01)
        ajouter_bornes(s, x2, "acme:TB-2.5-GR", 1)
        s.commit()
        ids = {(f.designation, f.proprietes.get("niveau")): str(f.id) for f in x1.fonctions if f.designation}
        x1_id, x2_borne = str(x1.id), str(x2.fonctions[1].id)
    lecture = TestClient(creer_app(url))
    assert lecture.post(f"/bornes/{ids['4', 2]}/principale").status_code == 403
    assert lecture.post(f"/appareils/{x1_id}/bornes/article", json={"article": "acme:TB-2.5-PE"}).status_code == 403

    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    assert c.post(f"/bornes/{ids['4', 2]}/principale").json() == {"ids": [ids["4", 1], ids["4", 2]]}
    lignes = c.get(f"/appareils/{x1_id}/bornier").json()["bornes"]
    assert [(x["borne"], x["niveau"], x["principale"], x["article"]) for x in lignes if x["borne"] == "4"] == [
        ("4", 1, False, None), ("4", 2, True, "acme:DTB-2.5")]
    r = c.post(f"/appareils/{x1_id}/bornes/article", json={"article": "acme:TB-2.5-PE", "selection": "1-2"})
    assert r.json() == {"ids": [ids["1", 1], ids["2", 1]]}
    r = c.post(f"/appareils/{x1_id}/bornes/article", json={"article": "acme:TB-2.5-PE", "bornes": [ids["3", 1]]})
    assert r.json() == {"ids": [ids["3", 1]]}
    assert [x["article"] for x in c.get(f"/appareils/{x1_id}/bornier").json()["bornes"]][:3] == ["acme:TB-2.5-PE"] * 3
    r = c.post(f"/appareils/{x1_id}/bornes/article", json={"article": "acme:TB-2.5-PE", "bornes": [x2_borne]})
    assert r.status_code == 422 and "n'appartient pas au bornier" in r.json()["detail"]
    # Un article à un étage pour une borne à deux étages : l'étage en trop (non placé) est retiré.
    r = c.post(f"/appareils/{x1_id}/bornes/article", json={"article": "acme:TB-2.5-PE", "selection": "4"})
    assert r.json() == {"ids": [ids["4", 1]]}
    assert [x["niveau"] for x in c.get(f"/appareils/{x1_id}/bornier").json()["bornes"] if x["borne"] == "4"] == [1]
    # Édition en masse des propriétés (PATCH), tout ou rien.
    r = c.patch(f"/appareils/{x1_id}/bornes", json={"selection": "1-2", "valeurs": {"texte": "Pompe", "reserve": True,
                                                                                    "proprietes": {"couleur": "gris"}}})
    assert r.json() == {"ids": [ids["1", 1], ids["2", 1]], "etages": [1, 1]}
    lignes = c.get(f"/appareils/{x1_id}/bornier").json()["bornes"]
    assert [(x["borne"], x["texte"], x["reserve"]) for x in lignes] == [
        ("1", "Pompe", True), ("2", "Pompe", True), ("3", None, False), ("4", None, False)]
    r = c.patch(f"/appareils/{x1_id}/bornes", json={"bornes": [ids["3", 1]], "valeurs": {"article": "acme:DTB-2.5"}})
    assert r.json() == {"ids": [ids["3", 1]], "etages": [2]}
    r = c.patch(f"/appareils/{x1_id}/bornes", json={"selection": "1", "valeurs": {"couleur": "gris"}})
    assert r.status_code == 422 and "champ non modifiable en masse : couleur" in r.json()["detail"]
    assert lecture.patch(f"/appareils/{x1_id}/bornes", json={"valeurs": {"reserve": False}}).status_code == 403
    assert c.post(f"/appareils/{x1_id}/bornes/article", json={"selection": "1"}).status_code == 422


def test_cli(tmp_path, capsys):
    from tableau.cli import main

    from .conftest import PROFIL_DEMO

    db = ["--db", f"sqlite:///{tmp_path / 'cli.db'}", "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    assert main([*db, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    assert main([*db, "bornier", "bornes", "demo", "P1", "--", "=A1+S01-X1", "acme:TB-2.5-GR", "4"]) == 0
    assert main([*db, "bornier", "bornes", "demo", "P1", "--", "=A1+S01-X1", "acme:DTB-2.5", "1"]) == 0
    capsys.readouterr()
    assert main([*db, "bornier", "article", "demo", "P1", "--bornes", "2-3", "--", "-X1", "acme:TB-2.5-PE"]) == 0
    assert "=A1+S01-X1 : article acme:TB-2.5-PE donné à 2 borne(s) (2, 3)" in capsys.readouterr().out
    assert main([*db, "bornier", "article", "demo", "P1", "--", "-X1", "volta:RL-24-1W"]) == 1
    assert "n'est pas une borne" in capsys.readouterr().err
    assert main([*db, "bornier", "principale", "demo", "P1", "--niveau", "2", "--", "-X1:5"]) == 0
    assert "=A1+S01-X1:5 : borne principale etage2 (niveau 2), 1 borne(s) auxiliaire(s)" in capsys.readouterr().out
    assert main([*db, "bornier", "montrer", "demo", "P1", "--", "-X1"]) == 0
    lignes = capsys.readouterr().out.splitlines()
    assert lignes[2].split()[3] == "p/a"
    assert lignes[4].split()[1:5] == ["2", "1", "P", "acme:TB-2.5-PE"]
    assert lignes[-2].split()[1:4] == ["5", "1", "a"] and lignes[-1].split()[1:5] == ["5", "2", "P", "acme:DTB-2.5"]
    # Édition en masse des autres propriétés ; l'article change le nombre d'étages.
    assert main([*db, "bornier", "modifier", "demo", "P1", "--bornes", "1-2", "--texte", "Pompe", "--reserve", "oui",
                 "--propriete", "couleur=gris", "--", "-X1"]) == 0
    assert "=A1+S01-X1 : 2 borne(s) modifiée(s) (1, 2)" in capsys.readouterr().out
    assert main([*db, "bornier", "modifier", "demo", "P1", "--bornes", "3", "--article", "acme:DTB-2.5", "--", "-X1"]) == 0
    assert "(3 [2 étages])" in capsys.readouterr().out
    assert main([*db, "bornier", "modifier", "demo", "P1", "--bornes", "1", "--propriete", "niveau=3", "--", "-X1"]) == 1
    assert "propriété tenue par le programme : niveau" in capsys.readouterr().err
