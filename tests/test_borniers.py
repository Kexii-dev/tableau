"""Borniers comme dans EPLAN : définition de bornier, ponts, réserve, numérotation, déplacement,
éditeur et plan de bornier (SQLite et PostgreSQL)."""

from __future__ import annotations

import pytest

from tableau.db.controles import controler_appareils, controler_projet
from tableau.db.depot import ErreurDepot
from tableau.db.depot_borniers import (
    ajouter_pont,
    borne_par_repere,
    bornes_du_bornier,
    deplacer_borne,
    lire_bornier,
    marquer_reserve,
    numeroter_bornes,
    supprimer_pont,
)
from tableau.db.depot_projets import (
    ajouter_appareil,
    ajouter_article,
    ajouter_bornes,
    creer_bornier,
    creer_projet,
    definition_du_bornier,
    supprimer_appareil,
    supprimer_fonction,
)
from tableau.db.depot_schemas import calculer_schema, creer_page, definir_potentiel, placer
from tableau.db.nomenclature import calculer
from tableau.db.projets import Pont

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


def _b(projet, designation, niveau=None):
    return borne_par_repere(projet, f"{S01}-X1:{designation}", niveau)


def _designations(bornier):
    return [(g[0].designation, len(g)) for g in bornes_du_bornier(bornier)]


# --- définition de bornier ----------------------------------------------------------------------


def test_definition_de_bornier(session, projet, x1):
    d = definition_du_bornier(x1)
    assert d is not None and d.type == "definition_bornier" and d.est_principale and d.designation is None
    assert d.repere == "=A1+S01-X1" and x1.fonctions[0] is d
    # Les accessoires du bornier (plaques d'extrémité, butées) sont des articles de la définition.
    ajouter_article(session, d, "acme:EP-2.5")
    ajouter_article(session, d, "acme:STOP-35", 2)
    n = calculer(session, projet)
    assert [(l.repere, l.article, l.quantite) for l in n.lignes if l.repere == "=A1+S01-X1"] == [
        ("=A1+S01-X1", "acme:EP-2.5", 1), ("=A1+S01-X1", "acme:STOP-35", 2)]
    assert not [c for c in controler_appareils(session, projet) if c.gravite.value == "erreur"]
    # La définition se place sur une page.
    page = creer_page(session, projet, "21", "Bornier", S01 + "&EFS")
    assert placer(session, page, d, 10, 10).symbole.code == "definition-bornier"
    assert not any(c.regle == "schema.port" for c in controler_projet(session, projet))


def test_definition_creee_par_ajouter_bornes(session, projet):
    # Un appareil créé sans article ni définition : sa fonction « appareil » vide devient la définition.
    x2 = ajouter_appareil(session, projet, identifiant="-X2", structure=S01)
    assert [f.nom for f in x2.fonctions] == ["appareil"]
    ajouter_bornes(session, x2, "acme:TB-2.5-GR", 2)
    assert [(f.nom, f.type, f.designation) for f in x2.fonctions] == [
        ("definition_bornier", "definition_bornier", None), ("etage", "borne", "1"), ("etage", "borne", "2")]
    # Un second appel ne crée pas de deuxième définition.
    ajouter_bornes(session, x2, "acme:TB-2.5-GR", 1)
    assert sum(f.type == "definition_bornier" for f in x2.fonctions) == 1
    with pytest.raises(ErreurDepot, match="pas une définition de bornier"):
        creer_bornier(session, projet, "-X3", S01, definition="borne")


# --- ponts ---------------------------------------------------------------------------------------


def test_ponts_controles(session, projet, x1):
    b1, b2, b3 = _b(projet, "1"), _b(projet, "2"), _b(projet, "3")
    p = ajouter_pont(session, b1, b2)
    assert (p.type, p.bornier, p.article) == ("enfichable", x1, None)
    with pytest.raises(ErreurDepot, match="déjà présent"):
        ajouter_pont(session, b2, b1, "a_vis")
    with pytest.raises(ErreurDepot, match="type de pont"):
        ajouter_pont(session, b2, b3, "soude")
    with pytest.raises(ErreurDepot, match="différentes"):
        ajouter_pont(session, b2, b2)
    x2 = creer_bornier(session, projet, "-X2", S01)
    autre = ajouter_bornes(session, x2, "acme:TB-2.5-GR", 1)[0]
    with pytest.raises(ErreurDepot, match="borniers différents"):
        ajouter_pont(session, b3, autre)
    k1 = ajouter_appareil(session, projet, structure=S01, article="volta:RL-24-1W")
    with pytest.raises(ErreurDepot, match="n'en est pas une"):
        ajouter_pont(session, b3, k1.fonctions[0])
    with pytest.raises(ErreurDepot, match="absent de la bibliothèque"):
        ajouter_pont(session, b2, b3, article="acme:INCONNU")
    # Étages : un pont relie deux bornes au même niveau.
    _, etage2 = ajouter_bornes(session, x1, "acme:DTB-2.5", 1)
    assert etage2.proprietes == {"niveau": 2} and _b(projet, "5", 2) is etage2
    with pytest.raises(ErreurDepot, match="même niveau"):
        ajouter_pont(session, etage2, b3)
    supprimer_pont(session, p)
    assert x1.ponts == [] and session.query(Pont).count() == 0


def test_pont_article_en_nomenclature(session, projet, x1):
    ajouter_pont(session, _b(projet, "1"), _b(projet, "2"), article="acme:BR-2")
    ajouter_pont(session, _b(projet, "2"), _b(projet, "3"), "a_vis")  # sans article : rien en nomenclature
    lignes = [(l.repere, l.article, l.quantite) for l in calculer(session, projet).lignes if l.article == "acme:BR-2"]
    assert lignes == [("=A1+S01-X1:1/2", "acme:BR-2", 1)]
    assert calculer(session, projet, regrouper=True).totaux()["acme:BR-2"] == 1


def test_suppression_d_une_borne_pontee(session, projet, x1):
    ajouter_pont(session, _b(projet, "1"), _b(projet, "2"))
    ajouter_pont(session, _b(projet, "3"), _b(projet, "4"))
    supprimer_fonction(session, _b(projet, "2"))
    assert [(p.borne_a.designation, p.borne_b.designation) for p in x1.ponts] == [("3", "4")]
    supprimer_appareil(session, x1)
    assert session.query(Pont).count() == 0


def _schema(session, projet, x1):
    """-G1 alimente -X1:1 (+) et -X1:3 (-) par le côté extérieur ; -X1:2 et -X1:4 ne sont pas raccordées."""
    page = creer_page(session, projet, "21", "Alimentation", S01 + "&EFS")
    ajouter_appareil(session, projet, identifiant="-G1", structure=S01, article="volta:PS-24-5")
    g1 = next(f for a in projet.appareils if a.identifiant == "-G1" for f in a.fonctions if f.nom == "sortie")
    placer(session, page, g1, 30, 40)                      # + (35, 55) bas, - (45, 55) bas
    placer(session, page, _b(projet, "1"), 32.5, 70)       # 1 (35, 70) haut, 2 (35, 80) bas
    placer(session, page, _b(projet, "3"), 42.5, 70)       # 1 (45, 70) haut
    placer(session, page, _b(projet, "2"), 62.5, 70)
    placer(session, page, _b(projet, "4"), 72.5, 70)
    return page


def test_pont_enfichable_meme_potentiel_sans_connexion(session, projet, x1):
    _schema(session, projet, x1)
    sc = calculer_schema(session, projet)
    pt = {d: _b(projet, d).points[0].id for d in "1234"}
    assert sc.potentiel_point(pt["2"]) is None
    assert {c.regle for c in sc.constats if "X1:2" in c.message} == {"schema.non_raccorde"}
    ajouter_pont(session, _b(projet, "1"), _b(projet, "2"))
    sc = calculer_schema(session, projet)
    assert sc.potentiel_point(pt["2"]) is sc.potentiel_point(pt["1"]) is not None
    assert not any("X1:2" in c.message for c in sc.constats)
    assert all(c.type == "liaison" for c in sc.resultat.connexions)  # un pont enfichable n'est pas une connexion


def test_pont_fil_donne_une_connexion(session, projet, x1):
    _schema(session, projet, x1)
    ajouter_pont(session, _b(projet, "2"), _b(projet, "4"), "fil")
    sc = calculer_schema(session, projet)
    ponts = [c for c in sc.resultat.connexions if c.type == "pont"]
    assert [(c.a.designation, c.b.designation) for c in ponts] == [("=A1+S01-X1:2", "=A1+S01-X1:4")]
    assert sc.potentiel_point(_b(projet, "2").points[0].id) is ponts[0].potentiel
    from tableau.exports.contexte import contexte_schema

    connexions = contexte_schema(session, projet)["connexions"]
    assert [(c["type"], c["de"], c["vers"]) for c in connexions if c["type"] == "pont"] == [("pont", "=A1+S01-X1:2", "=A1+S01-X1:4")]


def test_pont_entre_potentiels_definis_differemment(session, projet, x1):
    page = _schema(session, projet, x1)
    definir_potentiel(session, page, 35, 62.5, tension="+24VDC")
    definir_potentiel(session, page, 45, 62.5, tension="0VDC")
    assert not any(c.regle == "potentiel.contradiction" for c in calculer_schema(session, projet).constats)
    ajouter_pont(session, _b(projet, "1"), _b(projet, "3"))
    contradictions = [c for c in calculer_schema(session, projet).constats if c.regle == "potentiel.contradiction"]
    assert [(c.gravite.value, c.message) for c in contradictions] == [("erreur", "tension contradictoire : +24VDC, 0VDC")]


def test_chaine_de_ponts_par_une_borne_non_representee(session, projet, x1):
    _schema(session, projet, x1)
    x1b = ajouter_bornes(session, x1, "acme:TB-2.5-GR", 1)[0]  # -X1:5, non représentée
    ajouter_pont(session, _b(projet, "1"), x1b)
    ajouter_pont(session, x1b, _b(projet, "4"))
    sc = calculer_schema(session, projet)
    assert sc.potentiel_point(_b(projet, "4").points[0].id) is sc.potentiel_point(_b(projet, "1").points[0].id)


# --- réserve, numérotation, déplacement ---------------------------------------------------------------


def test_reserve(session, projet, x1):
    _schema(session, projet, x1)
    assert any("X1:2 non raccordé" in c.message for c in calculer_schema(session, projet).constats)
    assert marquer_reserve(session, _b(projet, "2")) == [_b(projet, "2")]
    assert _b(projet, "2").proprietes == {"niveau": 1, "reserve": True}
    assert not any("X1:2" in c.message for c in calculer_schema(session, projet).constats)
    marquer_reserve(session, _b(projet, "2"), False)
    assert _b(projet, "2").proprietes == {"niveau": 1}
    # Une borne à étages : tous les étages sont marqués.
    etages = ajouter_bornes(session, x1, "acme:DTB-2.5", 1)
    assert marquer_reserve(session, etages[1]) == etages and all(f.proprietes["reserve"] for f in etages)
    with pytest.raises(ErreurDepot, match="n'est pas une borne"):
        marquer_reserve(session, definition_du_bornier(x1))


def test_numerotation_et_deplacement(session, projet, x1):
    etages = ajouter_bornes(session, x1, "acme:DTB-2.5", 1)  # -X1:5, deux étages
    assert [f.proprietes["niveau"] for f in etages] == [1, 2] and _designations(x1)[-1] == ("5", 2)
    # La borne à étages passe en tête avec ses deux étages.
    deplacer_borne(session, etages[1], 1)
    assert _designations(x1) == [("5", 2), ("1", 1), ("2", 1), ("3", 1), ("4", 1)]
    assert definition_du_bornier(x1).ordre == 0
    with pytest.raises(ErreurDepot, match="position"):
        deplacer_borne(session, etages[0], 9)
    # Renumérotation dans l'ordre, à partir de 10.
    changements = numeroter_bornes(session, x1, 10)
    assert changements[0] == ("5", "10") and _designations(x1) == [("10", 2), ("11", 1), ("12", 1), ("13", 1), ("14", 1)]
    assert [f.designation for f in etages] == ["10", "10"]
    # Garder les réserves : la réserve garde son numéro, qui est sauté.
    marquer_reserve(session, borne_par_repere(projet, f"{S01}-X1:12"))
    deplacer_borne(session, borne_par_repere(projet, f"{S01}-X1:12"), 5)  # la réserve 12 en dernier
    numeroter_bornes(session, x1, 11, garder_reserves=True)
    assert _designations(x1) == [("11", 2), ("13", 1), ("14", 1), ("15", 1), ("12", 1)]
    numeroter_bornes(session, x1)
    assert _designations(x1) == [("1", 2), ("2", 1), ("3", 1), ("4", 1), ("5", 1)]
    assert not [c for c in controler_appareils(session, projet) if c.gravite.value == "erreur"]


def test_ponts_suivent_la_renumerotation(session, projet, x1):
    p = ajouter_pont(session, _b(projet, "1"), _b(projet, "2"))
    deplacer_borne(session, _b(projet, "1"), 4)
    numeroter_bornes(session, x1)
    assert (p.borne_a.designation, p.borne_b.designation) == ("4", "1")


# --- éditeur et plan de bornier ------------------------------------------------------------------------


def test_lire_bornier_et_plan(session, projet, x1, tmp_path):
    import openpyxl

    from tableau.db.depot_projets import moteur_projet
    from tableau.exports.contexte import contexte_schema
    from tableau.exports.moteur import exporter

    _schema(session, projet, x1)
    ajouter_pont(session, _b(projet, "1"), _b(projet, "2"))
    ajouter_pont(session, _b(projet, "2"), _b(projet, "4"), "fil")
    marquer_reserve(session, _b(projet, "4"))
    b = lire_bornier(session, x1)
    assert b["repere"] == "=A1+S01-X1" and b["definition"]["definition"] == "definition_bornier"
    l1, l2, l3, l4 = b["bornes"]
    assert (l1["rang"], l1["borne"], l1["niveau"], l1["article"]) == (1, "1", 1, "acme:TB-2.5-GR")
    assert (l1["exterieur"], l1["interieur"]) == (["=A1+S01-G1:+"], [])
    assert l3["exterieur"] == ["=A1+S01-G1:-"] and l1["potentiel"] == l2["potentiel"] == l4["potentiel"] != l3["potentiel"]
    assert [(p["vers_borne"], p["type"]) for p in l2["ponts"]] == [("1", "enfichable"), ("4", "fil")]
    assert l4["reserve"] and not l1["reserve"] and len(b["ponts"]) == 2

    ctx = contexte_schema(session, projet)
    bornes = [x for x in ctx["bornes"] if x["bornier"] == "=A1+S01-X1"]
    assert [(x["ordre"], x["borne"]) for x in bornes] == [(1, "1"), (2, "2"), (3, "3"), (4, "4")]
    assert (bornes[0]["exterieur"], bornes[0]["interieur"], bornes[0]["ponts"]) == ("=A1+S01-G1:+", None, "2 (enfichable)")
    assert bornes[1]["ponts"] == "1 (enfichable), 4 (fil)" and bornes[3]["reserve"] is True
    g = next(x for x in moteur_projet(projet).standard.exports if x.code == "plan-bornier")
    nom, contenu = exporter(g, ctx, "xlsx")
    assert nom == "Plan_bornier_P1.xlsx"
    (tmp_path / "p.xlsx").write_bytes(contenu)
    ws = openpyxl.load_workbook(tmp_path / "p.xlsx")["Bornes"]
    lignes = [[c.value for c in r] for r in ws.iter_rows()]
    assert lignes[0][:6] == ["Bornier", "Rang", "Borne", "Niveau", "Extérieur", "Intérieur"]
    assert lignes[1][:5] == ["=A1+S01-X1", 1, "1", 1, "=A1+S01-G1:+"] and lignes[4][8] == "réserve"


# --- API et ligne de commande ---------------------------------------------------------------------------


def test_api_du_bornier(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session
    
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        charger_demo(s)
        p = creer_projet(s, "demo", "P1", "Projet un")
        x1 = creer_bornier(s, p, "-X1", S01)
        ajouter_bornes(s, x1, "acme:TB-2.5-GR", 3)
        x2 = creer_bornier(s, p, "-X2", S01)
        ajouter_bornes(s, x2, "acme:TB-2.5-GR", 1)
        s.commit()
        ids = {f.designation: str(f.id) for f in x1.fonctions if f.designation}
        x1_id, x2_borne = str(x1.id), str(x2.fonctions[1].id)
    lecture = TestClient(creer_app(url))
    b = lecture.get(f"/appareils/{x1_id}/bornier").json()
    assert [(x["rang"], x["borne"], x["exterieur"], x["interieur"], x["ponts"]) for x in b["bornes"]] == [
        (1, "1", [], [], []), (2, "2", [], [], []), (3, "3", [], [], [])]
    assert lecture.post(f"/appareils/{x1_id}/ponts", json={"a": ids["1"], "b": ids["2"]}).status_code == 403
    schema = lecture.get(f"/projets/{p.id}/schema").json()
    assert {f["type"] for a in schema["appareils"] for f in a["fonctions"]} == {"definition_bornier", "borne"}

    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    pont = c.post(f"/appareils/{x1_id}/ponts", json={"a": ids["1"], "b": ids["2"], "type": "a_vis"}).json()["id"]
    r = c.post(f"/appareils/{x1_id}/ponts", json={"a": ids["3"], "b": x2_borne})
    assert r.status_code == 422 and "borniers différents" in r.json()["detail"]
    assert c.post(f"/bornes/{ids['3']}/reserve", json={"reserve": True}).json() == {"ids": [ids["3"]]}
    b = c.get(f"/appareils/{x1_id}/bornier").json()
    assert b["bornes"][0]["ponts"][0]["type"] == "a_vis" and b["bornes"][2]["reserve"] is True
    assert c.post(f"/bornes/{ids['3']}/deplacer", json={"position": 1}).status_code == 200
    r = c.post(f"/appareils/{x1_id}/numeroter", json={"debut": 1}).json()
    assert r["changements"] == [{"avant": "3", "apres": "1"}, {"avant": "1", "apres": "2"}, {"avant": "2", "apres": "3"}]
    assert [x["borne"] for x in c.get(f"/appareils/{x1_id}/bornier").json()["bornes"]] == ["1", "2", "3"]
    assert c.post(f"/bornes/{ids['3']}/deplacer", json={"position": 7}).status_code == 422
    assert c.delete(f"/ponts/{pont}").json() == {"id": pont}
    assert c.delete(f"/ponts/{pont}").status_code == 404
    assert c.get(f"/appareils/{x1_id}/bornier").json()["ponts"] == []


def test_cli_du_bornier(tmp_path, capsys):
    from tableau.cli import main

    from .conftest import PROFIL_DEMO

    db = ["--db", f"sqlite:///{tmp_path / 'cli.db'}", "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    assert main([*db, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    assert main([*db, "bornier", "bornes", "demo", "P1", "--", "=A1+S01-X1", "acme:TB-2.5-GR", "4"]) == 0
    capsys.readouterr()
    assert main([*db, "projet", "montrer", "demo", "P1"]) == 0
    sortie = capsys.readouterr().out
    assert "=A1+S01-X1               definition_bornier principale" in sortie and " appareil " not in sortie
    assert main([*db, "bornier", "pont", "demo", "P1", "--type", "fil", "--article", "acme:BR-2", "--", "-X1:1", "-X1:2"]) == 0
    assert "pont fil =A1+S01-X1:1 – =A1+S01-X1:2 ajouté" in capsys.readouterr().out
    assert main([*db, "bornier", "pont", "demo", "P1", "--", "-X1:1", "-X9:2"]) == 1
    assert "appareil inconnu" in capsys.readouterr().err
    assert main([*db, "bornier", "reserve", "demo", "P1", "--", "-X1:4"]) == 0
    assert main([*db, "bornier", "deplacer", "demo", "P1", "--", "-X1:4", "1"]) == 0
    assert "=A1+S01-X1:4 déplacée au rang 1" in capsys.readouterr().out.splitlines()[-1]
    assert main([*db, "bornier", "numeroter", "demo", "P1", "--debut", "3", "--garder-reserves", "--", "-X1"]) == 0
    assert "=A1+S01-X1 : 3 borne(s) renumérotée(s) (1→3, 2→5, 3→6)" in capsys.readouterr().out
    assert main([*db, "bornier", "montrer", "demo", "P1", "--", "-X1"]) == 0
    lignes = capsys.readouterr().out.splitlines()
    assert lignes[0] == "bornier =A1+S01-X1" and lignes[1] == "  définition definition_bornier"
    assert lignes[3].split()[:2] == ["1", "4"] and lignes[3].endswith("[réserve]") and "⟷5(fil)" in lignes[4]
    assert main([*db, "nomenclature", "demo", "P1"]) == 0
    assert "=A1+S01-X1:3/5" in capsys.readouterr().out
    assert main([*db, "bornier", "pont", "demo", "P1", "--supprimer", "--", "-X1:3", "-X1:5"]) == 0
    assert main([*db, "bornier", "pont", "demo", "P1", "--supprimer", "--", "-X1:3", "-X1:5"]) == 1
    assert main([*db, "bornier", "reserve", "demo", "P1", "--non", "--", "-X1:4"]) == 0
    assert "réserve retirée" in capsys.readouterr().out
