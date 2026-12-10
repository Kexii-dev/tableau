"""Articles du projet sans appareil (fournitures, E-13-080 : les « Projektartikel » d'EPLAN) et navigateur de
nomenclature (E-13-077, le « Stückliste-Navigator ») : création, nomenclature et rapports, échange XML, instantané,
annulation, API, ligne de commande, contrôles, éditeur (SQLite et PostgreSQL)."""

from __future__ import annotations

from pathlib import Path

import pytest

from tableau.db import depot_fournitures as dfo
from tableau.db.depot import ErreurDepot
from tableau.db.depot_projets import ajouter_appareil, ajouter_article
from tableau.db.depot_schemas import controler_schema
from tableau.db.nomenclature import calculer, numeroter_positions

from .test_schemas import _fonction, projet_demo

S01 = "=A1+S01"
PG, CABLE, KIT = "acme:PG-M20", "acme:CBL-5G1.5", "acme:KIT-X10"
EDITEUR = Path(__file__).parents[1] / "src" / "tableau" / "editeur"


@pytest.fixture
def projet(session):
    return projet_demo(session)


def _fournitures(session, projet):
    return [(x["article"], x["quantite"], x["unite"]) for x in dfo.lire_fournitures(session, projet)]


# --- modèle : création, modification, refus ---------------------------------------------------------------------------


def test_ajouter_modifier_supprimer(session, projet):
    f = dfo.ajouter_fourniture(session, projet, PG, 12)
    assert (f.article.cle, f.quantite, f.projet) == (PG, 12, projet)
    # La référence seule suffit quand elle est unique ; la quantité se saisit avec une virgule.
    dfo.ajouter_fourniture(session, projet, "CBL-5G1.5", "2,5")
    assert _fournitures(session, projet) == [(CABLE, 2.5, "m"), (PG, 12, None)]
    # Plusieurs d'un coup (la sélection multiple d'EPLAN), quantité 1 par défaut.
    assert [x.article.cle for x in dfo.ajouter_fournitures(session, projet, ["volta:PK-3P-12", {"article": KIT, "quantite": 3}])] == [
        "volta:PK-3P-12", KIT]
    assert dfo.fourniture_par_article(session, projet, "PG-M20") is f
    # Quantité, puis échange de l'article : la quantité reste (« Artikel austauschen » d'EPLAN).
    dfo.modifier_fourniture(session, f, quantite=20)
    dfo.modifier_fourniture(session, f, article="acme:SV-AD-63")
    assert (f.article.cle, f.quantite) == ("acme:SV-AD-63", 20)
    dfo.supprimer_fourniture(session, f)
    assert "acme:SV-AD-63" not in [x[0] for x in _fournitures(session, projet)]


@pytest.mark.parametrize("quantite", [0, -1, "abc", "", None, "nan", True, 1e9])
def test_quantite_invalide_refusee(session, projet, quantite):
    with pytest.raises(ErreurDepot, match="quantité positive"):
        dfo.ajouter_fourniture(session, projet, PG, quantite)
    f = dfo.ajouter_fourniture(session, projet, PG)
    with pytest.raises(ErreurDepot, match="quantité positive"):
        dfo.modifier_fourniture(session, f, quantite=quantite)
    assert f.quantite == 1


def test_article_inconnu_ou_en_double_refuse(session, projet):
    with pytest.raises(ErreurDepot, match="acme:INCONNU"):
        dfo.ajouter_fourniture(session, projet, "acme:INCONNU")
    with pytest.raises(ErreurDepot, match="article attendu"):
        dfo.ajouter_fourniture(session, projet, "  ")
    with pytest.raises(ErreurDepot, match="article attendu"):
        dfo.ajouter_fournitures(session, projet, [])
    f = dfo.ajouter_fourniture(session, projet, PG)
    with pytest.raises(ErreurDepot, match="déjà une fourniture"):
        dfo.ajouter_fourniture(session, projet, PG, 3)
    autre = dfo.ajouter_fourniture(session, projet, KIT)
    with pytest.raises(ErreurDepot, match="déjà une fourniture"):
        dfo.modifier_fourniture(session, autre, article=PG)
    with pytest.raises(ErreurDepot, match="acme:INCONNU"):
        dfo.modifier_fourniture(session, f, article="acme:INCONNU")
    with pytest.raises(ErreurDepot, match="aucune fourniture"):
        dfo.fourniture_par_article(session, projet, "volta:PS-24-5")
    assert (f.article.cle, autre.article.cle) == (PG, KIT)


# --- nomenclature et rapports -----------------------------------------------------------------------------------------


def test_nomenclature(session, projet):
    avant = calculer(session, projet)
    assert not any(l.fourniture for l in avant.lignes)
    dfo.ajouter_fourniture(session, projet, PG, 12)
    dfo.ajouter_fourniture(session, projet, CABLE, 30)
    n = calculer(session, projet)
    # Les fournitures ferment la nomenclature, sans repère ni structure ; un câble se compte en mètres.
    assert [(l.repere, l.article) for l in n.lignes[:len(avant.lignes)]] == [(l.repere, l.article) for l in avant.lignes]
    assert [(l.repere, l.structure, l.article, l.quantite, l.unite, l.fourniture, l.reperes) for l in n.lignes[len(avant.lignes):]] == [
        ("", "", CABLE, 30, "m", True, []), ("", "", PG, 12, None, True, [])]
    assert n.totaux()[PG] == 12 and not n.constats
    assert n.lignes[-1].prix == 1.2 and n.lignes[-1].montant == 14.4 and n.lignes[-1].en_dict()["reperes"] == ""
    # Nomenclature d'une structure, ou d'appareils choisis : pas de fourniture (elles tiennent au projet entier).
    assert not any(l.fourniture for l in calculer(session, projet, structure="+S01").lignes)
    assert not any(l.fourniture for l in calculer(session, projet, appareils=list(projet.appareils)).lignes)


def test_nomenclature_regroupee_et_ensemble(session, projet):
    # Le même article sur un appareil et en fourniture : une seule ligne regroupée, quantités additionnées.
    ajouter_appareil(session, projet, identifiant="-K2", structure=S01, article="volta:RL-24-1W")
    dfo.ajouter_fourniture(session, projet, "volta:RL-24-1W", 2)
    dfo.ajouter_fourniture(session, projet, PG, 5)
    g = {l.article: l for l in calculer(session, projet, regrouper=True).lignes}
    assert (g["volta:RL-24-1W"].quantite, g["volta:RL-24-1W"].reperes, g["volta:RL-24-1W"].fourniture) == (
        4, ["=A1+S01-K1", "=A1+S01-K2"], False)
    assert (g[PG].quantite, g[PG].reperes, g[PG].fourniture) == (5, [], True)
    # Un ensemble en fourniture sort avec ses composants, quantités multipliées.
    dfo.ajouter_fourniture(session, projet, KIT, 2)
    kit = [l for l in calculer(session, projet).lignes if l.fourniture and l.nb_lignes_position > 1]
    assert kit[0].article == KIT and kit[0].type == "article" and {l.type for l in kit[1:]} == {"composant"}
    assert all(l.quantite % 2 == 0 for l in kit[1:])


def test_positions_et_rapport(session, projet):
    from tableau.exports.contexte import contexte_nomenclature

    dfo.ajouter_fourniture(session, projet, PG, 12)
    dfo.ajouter_fourniture(session, projet, KIT, 1)
    n = calculer(session, projet)
    numeros = [l.numero_position for l in n.lignes]
    assert all(isinstance(x, int) for x in numeros)
    # Numérotation enregistrée, un numéro par position : chaque fourniture a sa clé (`|article`).
    r = numeroter_positions(session, projet, None, "tout")
    assert any(p["article"] == PG for p in r.positions)
    c = contexte_nomenclature(session, projet)
    fournies = [l for l in c["lignes"] if l["fourniture"]]
    assert [l["article"] for l in fournies if l["premiere"]] == [KIT, PG] and all(l["repere"] == "" for l in fournies)
    sans = contexte_nomenclature(session, projet, structure="+S01")
    assert c["totaux"]["positions"] == sans["totaux"]["positions"] + 2 and c["totaux"]["articles"][PG] == 12


# --- contrôles -------------------------------------------------------------------------------------------------------


def test_controle_article_abandonne(session, projet):
    f = dfo.ajouter_fourniture(session, projet, PG, 4)
    regles = lambda: [(c.regle, c.objet, c.gravite.value) for c in controler_schema(session, projet)  # noqa: E731
                      if c.regle.startswith("fourniture.")]
    assert regles() == []
    f.article.abandonne = True
    session.flush()
    assert regles() == [("fourniture.article_abandonne", PG, "avertissement")]
    f.article.remplacant = KIT
    session.flush()
    c = dfo.controler_fournitures(session, projet)
    assert len(c) == 1 and KIT in str(c[0].message)
    from tableau.regles import CATALOGUE

    assert set(CATALOGUE["fourniture.article_abandonne"].libelle) == {"fr", "de", "en"}


def test_article_employe_par_le_projet(session, projet):
    from tableau.db.depot_bibliotheque import projets_employant

    f = dfo.ajouter_fourniture(session, projet, PG, 4)
    assert projets_employant(session, f.article) == ["P1"]
    dfo.supprimer_fourniture(session, f)
    from tableau.db.depot import profil_par_code
    from tableau.db.depot_bibliotheque import article_par_cle

    assert projets_employant(session, article_par_cle(session, profil_par_code(session, "demo"), PG)) == []


# --- échange XML et instantané ----------------------------------------------------------------------------------------


def test_xml_aller_retour_et_instantane(session, projet):
    from tableau.db.depot import profil_par_code
    from tableau.db.depot_projets import projet_par_code
    from tableau.db.depot_xml import fusionner_xml, importer_xml
    from tableau.db.instantane import comparer, instantane, lignes_diff
    from tableau.exports.xml_projet import exporter_xml

    sans = exporter_xml(session, projet)
    assert b"<fournitures" not in sans and "fournitures" not in instantane(session, projet)
    vide = instantane(session, projet)
    dfo.ajouter_fourniture(session, projet, PG, 12)
    dfo.ajouter_fourniture(session, projet, CABLE, 2.5)
    xml = exporter_xml(session, projet)
    assert b'<fourniture article="acme:PG-M20" quantite="12"' in xml and b'<fourniture article="acme:CBL-5G1.5" quantite="2.5"' in xml
    assert exporter_xml(session, projet) == xml
    r = importer_xml(session, xml, "COPIE")
    copie = projet_par_code(session, profil_par_code(session, "demo"), "COPIE")
    assert r["comptes"]["fourniture"] == 2 and _fournitures(session, copie) == [(CABLE, 2.5, "m"), (PG, 12, None)]
    assert exporter_xml(session, copie).replace(b'code="COPIE"', b'code="P1"', 1) == xml
    # Instantané : les fournitures y figurent, la comparaison dit ce qui entre, change et sort.
    avant = instantane(session, projet)
    assert avant["fournitures"] == {PG: {"quantite": 12}, CABLE: {"quantite": 2.5}} == instantane(session, copie)["fournitures"]
    assert [d["objet"] for d in comparer(vide, avant)["ajoutes"]] == [f"fourniture {CABLE}", f"fourniture {PG}"]
    dfo.modifier_fourniture(session, dfo.fourniture_par_article(session, projet, PG), quantite=20)
    dfo.supprimer_fourniture(session, dfo.fourniture_par_article(session, projet, CABLE))
    ecart = comparer(avant, instantane(session, projet))
    assert ecart["modifies"] == [{"objet": f"fourniture {PG}", "champs": {"quantite": [12, 20]}}]
    assert ecart["supprimes"] == [{"objet": f"fourniture {CABLE}"}]
    assert {(l["famille"], l["nature"], l["objet"]) for l in lignes_diff(ecart)} == {
        ("fourniture", "modifie", f"fourniture {PG}"), ("fourniture", "supprime", f"fourniture {CABLE}")}
    # Fusion dans un projet qui a déjà la fourniture : la sienne reste, les autres entrent.
    r = fusionner_xml(session, projet, xml)
    assert _fournitures(session, projet) == [(CABLE, 2.5, "m"), (PG, 20, None)] and r["comptes"].get("fourniture") == 1


def test_xml_article_absent_ou_quantite_illisible(session, projet):
    from tableau.db.depot import profil_par_code
    from tableau.db.depot_projets import projet_par_code
    from tableau.db.depot_xml import importer_xml
    from tableau.exports.xml_projet import exporter_xml

    dfo.ajouter_fourniture(session, projet, PG, 12)
    dfo.ajouter_fourniture(session, projet, KIT, 3)
    xml = exporter_xml(session, projet)
    # Article inconnu du profil cible : la fourniture est laissée de côté et signalée ; quantité absente : 1.
    modifie = xml.replace(b'article="acme:PG-M20" quantite="12"', b'article="acme:PLUS-LA" quantite="12"').replace(
        b'article="acme:KIT-X10" quantite="3"', b'article="acme:KIT-X10"')
    assert modifie != xml
    r = importer_xml(session, modifie, "COPIE")
    copie = projet_par_code(session, profil_par_code(session, "demo"), "COPIE")
    assert _fournitures(session, copie) == [(KIT, 1, None)]
    assert [c for c in r["constats"] if "acme:PLUS-LA" in str(c)]
    with pytest.raises(ErreurDepot):
        importer_xml(session, xml.replace(b'quantite="12"', b'quantite="douze"'), "COPIE2")


# --- navigateur de nomenclature --------------------------------------------------------------------------------------


def test_navigateur(session, projet):
    ajouter_appareil(session, projet, identifiant="-K2", structure=S01, article="volta:RL-24-1W")
    ajouter_appareil(session, projet, identifiant="-K9", structure=S01)  # sans article
    ajouter_article(session, _fonction(projet, "-K2", None), PG, 2)
    dfo.ajouter_fourniture(session, projet, PG, 12)
    dfo.ajouter_fourniture(session, projet, KIT, 1)
    d = dfo.lire_navigateur(session, projet)
    lignes = {l["cle"]: l for l in d["lignes"]}
    assert len(lignes) == len(d["lignes"]) == len(calculer(session, projet).lignes)
    # Vue arbre : un nœud par article, quantité totale par unité, ses emplois (appareils et fournitures).
    articles = {a["article"]: a for a in d["articles"]}
    assert articles[PG]["quantites"] == {"": 14}
    emplois = [lignes[c] for c in articles[PG]["emplois"]]
    assert [(e["repere"], e["genre"], e["quantite"], e["fourniture"]) for e in emplois] == [
        ("=A1+S01-K2", "appareil", 2, False), ("", "fourniture", 12, True)]
    assert emplois[1]["id"] == str(dfo.fourniture_par_article(session, projet, PG).id) and emplois[1]["appareil"] is None
    k2 = next(a for a in projet.appareils if a.identifiant == "-K2")
    assert emplois[0]["appareil"] == str(k2.id)
    assert emplois[0]["id"] == str(next(af.id for af in k2.principales[0].articles if af.article.cle == PG))
    assert [lignes[c]["repere"] for c in articles["volta:RL-24-1W"]["emplois"]] == ["=A1+S01-K1", "=A1+S01-K2"]
    assert [a["article"] for a in d["articles"]] == sorted(articles, key=lambda c: tuple(c.split(":", 1)))
    # Composants de l'ensemble fourni : lecture seule ; l'ensemble lui-même : la fourniture.
    kit = [l for l in d["lignes"] if l["fourniture"] and l["article"] != PG]
    assert [(l["type"], l["genre"]) for l in kit][0] == ("article", "fourniture")
    assert {(l["type"], l["genre"]) for l in kit[1:]} == {("composant", "calcule")}
    # Vue liste : appareils sans article à part (« Betriebsmittel ohne Artikel » d'EPLAN).
    assert [x["repere"] for x in d["sans_article"]] == ["=A1+S01-K9"]
    # Édition en place de la quantité d'un article d'appareil.
    af = next(af for af in k2.principales[0].articles if af.article.cle == PG)
    dfo.regler_quantite_article(session, af, "3")
    assert {a["article"]: a for a in dfo.lire_navigateur(session, projet)["articles"]}[PG]["quantites"] == {"": 15}
    with pytest.raises(ErreurDepot, match="quantité positive"):
        dfo.regler_quantite_article(session, af, 0)


def test_navigateur_cable_en_metres(session, projet):
    from tableau.db.depot_cables import creer_cable

    creer_cable(session, projet, CABLE, identifiant="-W1", structure=S01, longueur=8)
    dfo.ajouter_fourniture(session, projet, CABLE, 50)
    d = dfo.lire_navigateur(session, projet)
    a = next(a for a in d["articles"] if a["article"] == CABLE)
    assert a["quantites"] == {"m": 58}
    lignes = {l["cle"]: l for l in d["lignes"]}
    # Le câble du schéma se règle par sa longueur (lecture seule ici) ; la fourniture, par sa quantité.
    assert [(lignes[c]["genre"], lignes[c]["unite"], lignes[c]["quantite"]) for c in a["emplois"]] == [
        ("calcule", "m", 8), ("fourniture", "m", 50)]


# --- API et annulation ------------------------------------------------------------------------------------------------


def test_api_et_annulation(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session

    with ouvrir_session(fabrique, "test") as s:
        p = projet_demo(s)
        s.commit()
        projet = str(p.id)
        k1 = next(a for a in p.appareils if a.identifiant == "-K1")
        af_k1 = str(k1.principales[0].articles[0].id)
    c = TestClient(creer_app(url_base, acteur="DR", ecriture=True))
    c.headers.update({"X-Tableau-Annulable": "1"})
    lire = lambda: [(x["article"], x["quantite"]) for x in c.get(f"/projets/{projet}/fournitures").json()]  # noqa: E731
    assert lire() == []
    # Ajout d'un article, puis de plusieurs (tout ou rien).
    r = c.post(f"/projets/{projet}/fournitures", json={"article": PG, "quantite": 12})
    assert r.status_code == 200 and [(x["article"], x["quantite"], x["unite"]) for x in r.json()] == [(PG, 12, None)]
    pg = r.json()[0]["id"]
    r = c.post(f"/projets/{projet}/fournitures", json={"articles": [KIT, {"article": CABLE, "quantite": "2,5"}]})
    assert r.status_code == 200 and [(x["article"], x["quantite"], x["unite"]) for x in r.json()] == [(KIT, 1, None), (CABLE, 2.5, "m")]
    assert c.post(f"/projets/{projet}/fournitures", json={"articles": ["volta:PK-3P-12", "acme:INCONNU"]}).status_code == 422
    assert lire() == [(CABLE, 2.5), (KIT, 1), (PG, 12)]
    for corps in ({"article": PG}, {"article": "acme:INCONNU"}, {"article": "volta:PK-3P-12", "quantite": 0}, {"articles": "x"}, {}):
        assert c.post(f"/projets/{projet}/fournitures", json=corps).status_code == 422, corps
    # Quantité et échange d'article, annulés puis rétablis.
    assert c.patch(f"/fournitures/{pg}", json={"quantite": 20}).json()["quantite"] == 20
    assert c.patch(f"/fournitures/{pg}", json={"quantite": "-3"}).status_code == 422
    assert c.patch(f"/fournitures/{pg}", json={"article": KIT}).status_code == 422
    r = c.patch(f"/fournitures/{pg}", json={"article": "acme:SV-AD-63"})
    assert r.status_code == 200 and (r.json()["article"], r.json()["quantite"]) == ("acme:SV-AD-63", 20)
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    assert (PG, 20) in lire()
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    assert (PG, 12) in lire()
    assert c.post(f"/projets/{projet}/retablir").status_code == 200
    assert (PG, 20) in lire()
    # Suppression annulée : la fourniture revient avec le même identifiant.
    assert c.delete(f"/fournitures/{pg}").json() == {"supprime": True}
    assert PG not in [a for a, _ in lire()] and c.delete(f"/fournitures/{pg}").status_code == 404
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    assert [x["id"] for x in c.get(f"/projets/{projet}/fournitures").json() if x["article"] == PG] == [pg]
    # Navigateur de nomenclature : lignes, arbre par article, quantité d'un article d'appareil.
    d = c.get(f"/projets/{projet}/navigateur_nomenclature").json()
    assert set(d) == {"lignes", "articles", "sans_article", "constats"}
    ligne = next(l for l in d["lignes"] if l["repere"] == "=A1+S01-K1")
    assert (ligne["genre"], ligne["id"], ligne["quantite"]) == ("appareil", af_k1, 1)
    assert next(l for l in d["lignes"] if l["article"] == PG)["genre"] == "fourniture"
    r = c.patch(f"/articles_fonction/{af_k1}", json={"quantite": 2})
    assert r.status_code == 200 and (r.json()["quantite"], r.json()["repere"]) == (2, "=A1+S01-K1")
    assert c.patch(f"/articles_fonction/{af_k1}", json={"quantite": "zéro"}).status_code == 422
    assert c.patch(f"/articles_fonction/{af_k1}", json={}).status_code == 422
    d = c.get(f"/projets/{projet}/navigateur_nomenclature").json()
    assert next(a for a in d["articles"] if a["article"] == "volta:RL-24-1W")["quantites"] == {"": 2}
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    d = c.get(f"/projets/{projet}/navigateur_nomenclature").json()
    assert next(a for a in d["articles"] if a["article"] == "volta:RL-24-1W")["quantites"] == {"": 1}
    # La nomenclature de l'API compte les fournitures.
    n = c.get("/profils/demo/projets/P1/nomenclature").json()
    assert [l["article"] for l in n["lignes"] if l["fourniture"] and l["premiere"]] == [CABLE, KIT, PG]
    # Lecture seule : lire oui, écrire non.
    lecture = TestClient(creer_app(url_base))
    assert lecture.get(f"/projets/{projet}/fournitures").status_code == 200
    assert lecture.get(f"/projets/{projet}/navigateur_nomenclature").status_code == 200
    assert lecture.post(f"/projets/{projet}/fournitures", json={"article": "volta:PK-3P-12"}).status_code == 403
    assert lecture.delete(f"/fournitures/{pg}").status_code == 403


# --- ligne de commande ------------------------------------------------------------------------------------------------


def test_cli(fabrique, url_base, capsys):
    from tableau.cli import main
    from tableau.db.base import ouvrir_session

    with ouvrir_session(fabrique, "test") as s:
        projet_demo(s)
        s.commit()
    base = ["--db", url_base, "--acteur", "DR"]
    capsys.readouterr()
    assert main([*base, "fourniture", "lister", "demo", "P1"]) == 0
    assert "aucune fourniture" in capsys.readouterr().out
    assert main([*base, "fourniture", "ajouter", "demo", "P1", PG, "KIT-X10", "--quantite", "4"]) == 0
    sortie = capsys.readouterr().out
    assert f"{PG}  × 4" in sortie and f"{KIT}  × 4" in sortie
    assert main([*base, "fourniture", "ajouter", "demo", "P1", CABLE, "--quantite", "12,5"]) == 0
    assert f"{CABLE}  × 12,5 m" in capsys.readouterr().out
    # Refus : déjà fourniture, article inconnu, quantité invalide, fourniture inconnue.
    assert main([*base, "fourniture", "ajouter", "demo", "P1", PG]) == 1
    assert "déjà une fourniture" in capsys.readouterr().err
    assert main([*base, "fourniture", "ajouter", "demo", "P1", "acme:INCONNU"]) == 1
    assert main([*base, "fourniture", "ajouter", "demo", "P1", "volta:PK-3P-12", "--quantite", "0"]) == 1
    assert main([*base, "fourniture", "modifier", "demo", "P1", "volta:PK-3P-12", "--quantite", "2"]) == 1
    capsys.readouterr()
    assert main([*base, "fourniture", "modifier", "demo", "P1", PG, "--quantite", "20"]) == 0
    assert f"{PG}  × 20" in capsys.readouterr().out
    assert main([*base, "fourniture", "modifier", "demo", "P1", "KIT-X10", "--article", "acme:SV-AD-63"]) == 0
    assert "acme:SV-AD-63  × 4" in capsys.readouterr().out
    # La nomenclature les compte, sans repère ; pas celle d'une structure.
    assert main([*base, "nomenclature", "demo", "P1"]) == 0
    sortie = capsys.readouterr().out
    assert sortie.count("(fourniture)") == 3 and PG in sortie
    assert main([*base, "nomenclature", "demo", "P1", "--structure", "+S01"]) == 0
    assert "(fourniture)" not in capsys.readouterr().out
    # Annulable comme toute commande d'écriture.
    assert main([*base, "fourniture", "supprimer", "demo", "P1", PG]) == 0
    assert f"fourniture {PG} retirée" in capsys.readouterr().out
    assert main([*base, "annuler", "demo", "P1"]) == 0
    capsys.readouterr()
    assert main([*base, "--langue", "de", "fourniture", "lister", "demo", "P1"]) == 0
    sortie = capsys.readouterr().out
    assert PG in sortie and CABLE in sortie
    assert main([*base, "--langue", "de", "fourniture", "supprimer", "demo", "P1", "acme:INCONNU"]) == 1
    assert "Kein Projektartikel" in capsys.readouterr().err


def test_aide_cli_traduite(capsys):
    from tableau.cli import main

    for langue, mot in (("fr", "retirer une fourniture du projet"), ("de", "Projektartikel"), ("en", "project part")):
        with pytest.raises(SystemExit):
            main(["--langue", langue, "fourniture", "--help"])
        assert mot in capsys.readouterr().out


# --- éditeur ---------------------------------------------------------------------------------------------------------


def test_editeur_navigateur_de_nomenclature():
    """Fenêtre › Navigateurs › Navigateur de nomenclature : section du volet, vues arbre et liste, actions du registre
    (menu contextuel de la ligne : supprimer en dernier, seul dans son groupe), textes en trois langues."""
    import re

    js = (EDITEUR / "editeur.js").read_text(encoding="utf-8")
    html = (EDITEUR / "index.html").read_text(encoding="utf-8")
    assert '<details id="nav-nomenclature" class="navigateur">' in html
    assert '<span class="vues" data-nav="nomenclature">' in html and 'id="nomenclature-arbre"' in html and 'id="nomenclature-liste"' in html
    assert '"nav_appareils", "nav_implantation", "nav_nomenclature"' in js
    assert '{ details: "#nav-nomenclature", charger: () => afficherNomenclature() }' in js
    menu = re.search(r"ligne_nomenclature: \(\) => \[(.*?)\],\n", js, flags=re.S).group(1)
    assert re.findall(r'"([^"]+)"', menu) == ["nomenclature_quantite", "nomenclature_article", "|", "nomenclature_aller",
                                              "fourniture_ajouter", "|", "fourniture_supprimer"]
    for chemin in ("/navigateur_nomenclature`", "/fournitures`", "`/fournitures/${l.id}`", "`/articles_fonction/${l.id}`"):
        assert chemin in js, chemin
    cles = ("navigateur_nomenclature", "nm_fourniture", "nm_sans_article", "a_nomenclature_quantite", "a_nomenclature_article",
            "a_nomenclature_aller", "a_fourniture_ajouter", "a_fourniture_supprimer", "r_nomenclature_calculee",
            "confirmer_supprimer_fourniture", "fourniture_ajoutee", "fourniture_supprimee")
    for cle in cles:
        assert len(re.findall(rf"\b{cle}: \"", js)) == 3, cle
    assert 'navigateur_nomenclature: "Stücklisten-Navigator"' in js and 'nm_fourniture: "Projektartikel"' in js
    assert 'a_fourniture_ajouter: "Add project part…"' in js
