"""Implantation 2D, compléments comme EPLAN : un placement par article d'un appareil (article principal et articles
supplémentaires, contrôle « article non placé »), vues d'une armoire (porte avec ses appareils montés en porte et
ses découpes, côtés gauche et droit en profondeur, contrôles de vue et de dépassement), accessoires de rail proposés
depuis la liste d'accessoires de l'article (rail, appareil placé) et posés sur acceptation, comptés une seule fois ;
verrou d'appareil, vérification en ligne, échange XML, instantané, macros, DXF, API et ligne de commande
(SQLite et PostgreSQL)."""

from __future__ import annotations

import io

import pytest

from tableau.db.depot import ErreurDepot
from tableau.db.depot_implantation import (
    ajouter_objet,
    controler_implantation,
    deplacer,
    dimensions,
    lignes,
    lire_page,
    placer_appareil,
    placer_fonction,
    poser_propositions,
    propositions,
    regler_page,
    supprimer,
)
from tableau.db.depot_projets import ajouter_appareil, ajouter_article, creer_projet, supprimer_appareil
from tableau.db.depot_schemas import creer_page
from tableau.db.nomenclature import calculer

from .test_projets import charger_demo

S01 = "=A1+S01"


def _regles(constats, regle):
    return sorted((c.objet, c.message) for c in constats if c.regle == regle)


def _scene(session):
    """Projet P1, coffret =A1+S01 : relais -K1 avec un article supplémentaire (disjoncteur MCB, 17,5 × 85) et un
    repère sans dimensions (MK-5), voyant -P1 et bouton -S1 montés en porte, alimentation -G2 livrée avec une butée.
    Page 31 (face, 1:5) : coffret A1 (600 × 800 × 300), plaque P1, rail R1 (TS35 avec deux butées en liste)."""
    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet un")
    k1 = ajouter_appareil(session, p, "-K1", S01, "volta:RL-24-1W")
    ajouter_article(session, k1.principales[0], "volta:MCB-C10-1P")
    ajouter_article(session, k1.principales[0], "acme:MK-5")
    p1 = ajouter_appareil(session, p, "-P1", S01, "volta:LED-22-GN")
    s1 = ajouter_appareil(session, p, "-S1", S01, "volta:PB-22-NO")
    g2 = ajouter_appareil(session, p, "-G2", S01, "volta:PS-24-10")
    face = creer_page(session, p, "31", "Implantation", S01, type_="implantation", echelle="1:5")
    armoire = ajouter_objet(session, face, "armoire", 0, 0, article="acme:CF-600x800")
    plaque = ajouter_objet(session, face, "plaque", 35, 35, article="acme:MP-600x800")
    rail = ajouter_objet(session, face, "rail", 50, 100, longueur=400, article="acme:TS35-7.5-KIT")
    return {"projet": p, "k1": k1, "p1": p1, "s1": s1, "g2": g2, "face": face, "armoire": armoire, "plaque": plaque, "rail": rail}


@pytest.fixture
def scene(session):
    return _scene(session)


# --- un placement par article ---------------------------------------------------------------------------


def test_un_placement_par_article(scene, session):
    p, face, rail, k1 = scene["projet"], scene["face"], scene["rail"], scene["k1"]
    f = k1.principales[0]
    # Avant : les deux articles qui ont des dimensions sont à placer ; MK-5 (sans dimensions) n'est pas attendu.
    (non,) = [m for o, m in _regles(controler_implantation(session, p), "implantation.non_place") if o == k1.repere]
    assert non == "article non placé : 2 sur 2 en implantation : bobine (volta:RL-24-1W), bobine (volta:MCB-C10-1P)"
    nav = next(a for a in lire_page(session, face)["appareils"] if a["repere"] == k1.repere)
    assert [(x["rang"], x["article"], x["largeur"], x["principal"]) for x in nav["fonctions"]] == [
        (0, "volta:RL-24-1W", 6.2, True), (1, "volta:MCB-C10-1P", 17.5, False)]
    assert len({x["cle"] for x in nav["fonctions"]}) == 2 and not nav["place"]
    # Placer l'appareil : ses articles l'un après l'autre sur le rail, chacun à ses dimensions.
    q0, q1 = placer_appareil(session, face, k1, rail=rail)
    assert (q0.rang_article, q0.largeur, q1.rang_article, q1.largeur, q1.x) == (0, 6.2, 1, 17.5, q0.x + 6.2)
    assert q1.rail is rail and not _regles(controler_implantation(session, p), "implantation.non_place").count((k1.repere, non))
    with pytest.raises(ErreurDepot, match="tout est déjà placé"):
        placer_appareil(session, face, k1, rail=rail)
    # Un article retiré de la page : l'appareil n'est plus tout placé, seul cet article est signalé.
    supprimer(session, q1)
    (non,) = [m for o, m in _regles(controler_implantation(session, p), "implantation.non_place") if o == k1.repere]
    assert non == "article non placé : 1 sur 2 en implantation : bobine (volta:MCB-C10-1P)"
    # Placer un article donné ; le placer deux fois est un doublon de cet article.
    (q1,) = placer_appareil(session, face, f, 300, 300, rang=1)
    placer_fonction(session, face, f, 300, 500, rang=1)
    assert _regles(controler_implantation(session, p), "implantation.doublon") == [
        (f.repere, "article volta:MCB-C10-1P placé 2 fois en implantation (=A1+S01/31, =A1+S01/31)")]
    with pytest.raises(ErreurDepot, match="pas d'article de rang 5"):
        placer_fonction(session, face, f, 0, 0, rang=5)
    with pytest.raises(ErreurDepot, match="MK-5 n'a pas de dimensions"):
        placer_fonction(session, face, f, 0, 0, rang=2)
    # Liste d'implantation : une ligne par placement d'article ; nomenclature inchangée (une ligne par article).
    garde = lambda r: r == k1.repere  # noqa: E731
    appareils, _objets = lignes(session, p, garde, {}, "fr", "fr")
    assert sorted((x["rang_article"], x["article"], x["place"]) for x in appareils) == [
        (0, "volta:RL-24-1W", True), (1, "volta:MCB-C10-1P", True), (1, "volta:MCB-C10-1P", True)]
    n = [l for l in calculer(session, p).lignes if l.repere == f.repere]
    assert [(l.article, l.quantite) for l in n] == [("volta:RL-24-1W", 1), ("volta:MCB-C10-1P", 1), ("acme:MK-5", 1)]


# --- porte et vues de côté --------------------------------------------------------------------------------


def test_porte_et_vues_de_cote(scene, session):
    from tableau.db.en_ligne import constats_locaux

    p, face, k1, p1, s1 = scene["projet"], scene["face"], scene["k1"], scene["p1"], scene["s1"]
    porte = creer_page(session, p, "32", "Porte", S01, type_="implantation", echelle="1:5", vue="porte")
    cote = creer_page(session, p, "33", "Côté gauche", S01, type_="implantation", echelle="1:5")
    regler_page(session, cote, vue_="gauche")
    assert (porte.vue, cote.vue, face.vue) == ("porte", "gauche", None)
    with pytest.raises(ErreurDepot, match="vue d'implantation"):
        regler_page(session, cote, vue_="dessus")
    with pytest.raises(ErreurDepot, match="seule une page d'implantation a une vue"):
        creer_page(session, p, "34", "Schéma", S01, vue="porte")
    # Porte et armoire de côté : dimensions de l'article de l'armoire du lieu (largeur, ou profondeur de côté).
    t = ajouter_objet(session, porte, "porte", 0, 0)
    a = ajouter_objet(session, cote, "armoire", 0, 0)
    assert (t.designation, t.largeur, t.hauteur, t.article) == ("T1", 600, 800, None)
    assert (a.largeur, a.hauteur, a.article) == (300, 800, None)
    d = ajouter_objet(session, porte, "decoupe", 104, 104, largeur=22, hauteur=22)
    assert d.designation == "D1"
    # Appareils montés en porte : sur la vue de porte, aux dimensions de leur article.
    (qp,) = placer_appareil(session, porte, p1, 100, 100)
    (qs,) = placer_appareil(session, porte, s1, 700, 100)  # dépasse de la porte
    assert (qp.largeur, qp.hauteur) == (30, 30)
    # Vue de côté : la profondeur de l'article ; elle ne compte ni pour le doublon ni pour le non placé.
    qk, qk2 = placer_appareil(session, cote, k1, 20, 100)  # ses deux articles, vus de côté
    assert (qk.largeur, qk.hauteur, dimensions(qk.fonction.articles[0].article, "gauche")) == (70, 90, (70, 90))
    assert (qk2.x, qk2.largeur, qk2.hauteur) == (90, 69, 85)
    deplacer(session, qk2, 400, 100)  # l'article supplémentaire dépasse de l'armoire vue de côté
    constats = controler_implantation(session, p)
    assert not _regles(constats, "implantation.doublon")
    assert any(o == k1.repere and "2 sur 2" in m for o, m in _regles(constats, "implantation.non_place"))
    assert _regles(constats, "implantation.depassement") == [
        ("=A1+S01/32", "-S1 dépasse de la porte T1"), ("=A1+S01/33", "-K1 (2) dépasse de l'armoire A2")]
    # Appareil monté en porte placé de face, appareil sur rail placé sur la porte : contrôle de vue.
    supprimer(session, qp)
    placer_appareil(session, face, p1, 100, 600)
    placer_fonction(session, porte, k1.principales[0], 300, 300)
    vue = _regles(controler_implantation(session, p), "implantation.vue")
    assert vue == [("=A1+S01/31", "-P1 : article monté en porte (volta:LED-22-GN), placé sur la vue de face (le placer sur la vue "
                                  "de porte)"),
                   ("=A1+S01/32", "-K1 : article monté sur rail (volta:RL-24-1W), placé sur la porte")]
    # Vérification en ligne : la page touchée suffit.
    locaux = constats_locaux(session, p, [], [porte])
    assert {c.regle for c in locaux} >= {"implantation.vue", "implantation.depassement"}
    # Vue de côté : un article sans profondeur ne s'y place pas.
    x9 = ajouter_appareil(session, p, "-X9", S01, "acme:CON-M12-4M")
    with pytest.raises(ErreurDepot, match="pas de profondeur"):
        placer_appareil(session, cote, x9, 0, 0)
    # Navigateur : la vue et les dimensions de la vue.
    nav = lire_page(session, cote)
    assert (nav["vue"], nav["nom_vue"]) == ("gauche", "côté gauche")
    assert next(a for a in nav["appareils"] if a["repere"] == k1.repere)["fonctions"][0]["largeur"] == 70


def test_rendu_et_dxf_de_la_porte(scene, session):
    from tableau.db.depot_schemas import calculer_schema
    from tableau.exports.dxf import exporter_dxf_page
    from tableau.schemas.rendu import rendre_page

    p = scene["projet"]
    porte = creer_page(session, p, "32", "Porte", S01, type_="implantation", echelle="1:5", vue="porte")
    ajouter_objet(session, porte, "porte", 0, 0)
    ajouter_objet(session, porte, "decoupe", 104, 104, largeur=22, hauteur=22)
    placer_appareil(session, porte, scene["p1"], 100, 100)
    svg = rendre_page(porte, calculer_schema(session, p), editeur=True)
    assert 'data-vue="porte"' in svg and "Vue : porte" in svg
    assert 'data-objet="porte"' in svg and 'class="porte"' in svg and 'data-objet="decoupe"' in svg and 'class="decoupe-croix"' in svg
    ezdxf = pytest.importorskip("ezdxf")
    doc = ezdxf.read(io.StringIO(exporter_dxf_page(session, porte).decode("cp1252")))
    impl = doc.modelspace().query("*[layer=='IMPLANTATION']")
    assert len(impl.query("LWPOLYLINE")) >= 3 and "-P1" in [e.dxf.text for e in impl.query("TEXT")]


# --- accessoires proposés ---------------------------------------------------------------------------------


def test_accessoires_proposes_et_poses(scene, session):
    p, face, rail, g2 = scene["projet"], scene["face"], scene["rail"], scene["g2"]
    # Rail : deux butées de la liste de son article.
    (prop,) = propositions(session, rail)
    assert (prop["type"], prop["article"], prop["quantite"], prop["source"], prop["rail"]) == ("butee", "acme:STOP-35", 2, "R1", "R1")
    assert poser_propositions(session, rail, ["acme:AUTRE"]) == []
    b1, b2 = poser_propositions(session, rail)
    assert (b1.x, b2.x + b2.largeur, b1.source_objet, b2.source_objet) == (50, 450, rail, rail)  # aux deux bouts
    assert propositions(session, rail) == []
    # Appareil sur le rail : sa butée, juste après lui ; la suite se pose avant la butée du bout du rail.
    (q,) = placer_appareil(session, face, g2, rail=rail)
    assert q.x == b1.x + b1.largeur  # après la première butée
    (prop,) = propositions(session, q)
    assert (prop["source"], prop["source_type"], prop["quantite"]) == (g2.repere, "fonction", 1)
    (b3,) = poser_propositions(session, q)
    assert (b3.x, b3.source_fonction) == (q.x + q.largeur, g2.principales[0])
    assert lire_page(session, face)["accessoires"][2]["source"] == g2.repere
    assert not _regles(controler_implantation(session, p), "implantation.chevauchement")
    # Nomenclature : chaque butée une fois (avec l'article du rail ou de l'appareil), pas en plus.
    stop = [l for l in calculer(session, p).lignes if l.article == "acme:STOP-35"]
    assert sorted((l.type, l.quantite) for l in stop) == [("accessoire", 1), ("accessoire", 2)]
    # Appareil hors rail : pas d'accessoire de rail proposé.
    (libre,) = placer_appareil(session, face, scene["k1"].principales[0], 300, 600)
    assert propositions(session, libre) == []
    # Source supprimée : l'accessoire reste, détaché, et se compte alors à part.
    supprimer_appareil(session, g2)
    session.flush()
    session.expire_all()
    assert b3.source_fonction is None
    stop = [l for l in calculer(session, p).lignes if l.article == "acme:STOP-35"]
    assert sorted((l.type, l.quantite) for l in stop) == [("accessoire", 2), ("article", 1)]


def test_accessoire_d_un_appareil_verrouille(fabrique):
    from tableau.db.base import ouvrir_session
    from tableau.db.verrous import ErreurVerrou, prendre

    with ouvrir_session(fabrique, "pj") as s:
        sc = _scene(s)
        placer_appareil(s, sc["face"], sc["g2"], rail=sc["rail"])
        s.commit()
    with ouvrir_session(fabrique, "pj") as s:
        prendre(s, next(a for a in _projet_de(s, "P1").appareils if a.identifiant == "-G2"))
        s.commit()
    with ouvrir_session(fabrique, "lc") as s:
        g2 = next(a for a in _projet_de(s, "P1").appareils if a.identifiant == "-G2")
        with pytest.raises(ErreurVerrou, match="-G2 verrouillé par pj"):
            poser_propositions(s, g2.principales[0].implantations[0])
        s.rollback()
        p = _projet_de(s, "P1")
        r1 = next(o for pg in _pages(s, p) for o in pg.objets_implantation if o.designation == "R1")
        assert len(poser_propositions(s, r1)) == 2  # le rail ne dépend pas de -G2
        s.commit()


def _projet_de(session, code: str):
    from tableau.db.depot import profil_par_code
    from tableau.db.depot_projets import projet_par_code

    return projet_par_code(session, profil_par_code(session, "demo"), code)


def _pages(session, projet):
    from tableau.db.depot_implantation import pages_implantation

    return pages_implantation(session, projet)


# --- échange XML, instantané, macros --------------------------------------------------------------------


def test_echange_xml_et_instantane(scene, session):
    from tableau.db.depot_xml import importer_xml
    from tableau.db.instantane import comparer, instantane
    from tableau.exports.xml_projet import exporter_xml

    p, face, rail, k1 = scene["projet"], scene["face"], scene["rail"], scene["k1"]
    porte = creer_page(session, p, "32", "Porte", S01, type_="implantation", echelle="1:5", vue="porte")
    ajouter_objet(session, porte, "porte", 0, 0)
    ajouter_objet(session, porte, "decoupe", 104, 104, largeur=22, hauteur=22)
    placer_appareil(session, porte, scene["p1"], 100, 100)
    placer_appareil(session, face, k1, rail=rail)
    poser_propositions(session, rail)
    (q,) = placer_appareil(session, face, scene["g2"], rail=rail)
    poser_propositions(session, q)
    session.flush()
    xml = exporter_xml(session, p)
    texte = xml.decode()
    assert 'vue="porte"' in texte and 'rang-article="1"' in texte and 'type="porte"' in texte and 'type="decoupe"' in texte
    assert "source-objet=" in texte and "source-fonction=" in texte
    r = importer_xml(session, xml, "COPIE")
    assert r["ecrit"] and r["constats"] == []
    session.flush()
    q2 = _projet_de(session, "COPIE")
    assert exporter_xml(session, q2).decode().replace('code="COPIE"', 'code="P1"') == texte
    i1, i2 = instantane(session, p), instantane(session, q2)
    i2["projet"]["code"] = i1["projet"]["code"]
    assert comparer(i1, i2) == {"ajoutes": [], "modifies": [], "supprimes": []}
    pg = next(x for x in i1["pages"].values() if x.get("vue") == "porte")
    assert pg["vue"] == "porte"
    face_i = next(x for x in i1["pages"].values() if x.get("implantation") and any("#2" in e for e in x["implantation"]))
    assert any("<R1" in a for a in face_i["accessoires_implantation"])
    # Un article supplémentaire déplacé : un écart, nommé par son rang.
    q1 = next(x for x in face.placements_implantation if x.rang_article == 1)
    q1.x += 50
    session.flush()
    ecarts = comparer(i1, instantane(session, p))["modifies"]
    assert ecarts


def test_macro_d_implantation_par_article(session, copie_demo):
    from tableau.db.depot_macros import creer_macro, ecrire_macro, inserer_macro

    from .test_macros import _recharger

    profil = charger_demo(session, copie_demo)
    p = creer_projet(session, "demo", "P1", "Projet un")
    k1 = ajouter_appareil(session, p, "-K1", S01, "volta:RL-24-1W")
    ajouter_article(session, k1.principales[0], "volta:MCB-C10-1P")
    g2 = ajouter_appareil(session, p, "-G2", S01, "volta:PS-24-10")
    page = creer_page(session, p, "31", "Implantation", S01, type_="implantation", echelle="1:5", vue="porte")
    rail = ajouter_objet(session, page, "rail", 20, 100, longueur=300, article="acme:TS35-7.5-KIT")
    placer_appareil(session, page, k1, rail=rail)
    (q,) = placer_appareil(session, page, g2, rail=rail)
    poser_propositions(session, rail)
    poser_propositions(session, q)
    m = creer_macro(session, page, "rail-kit", (0, 50, 400, 200))
    v = m["variantes"][0]
    assert sorted(q.get("article", 0) for q in v["appareils_implantation"]) == [0, 0, 1]
    assert sorted(a.get("de") for a in v["objets_implantation"][0]["accessoires"]) == ["-G2", "rail", "rail"]
    mp = creer_macro(session, page, "page-porte")
    assert mp["variantes"][0]["pages"][0]["vue"] == "porte"
    fichier = copie_demo / "bibliotheque" / "macros" / "copies.yaml"
    ecrire_macro(fichier, m)
    ecrire_macro(fichier, mp)
    _recharger(session, profil, copie_demo)
    p2 = creer_page(session, p, "32", "Implantation 2", S01, type_="implantation")
    inserer_macro(session, p2, "rail-kit", 0, 300)
    assert sorted(x.rang_article for x in p2.placements_implantation) == [0, 0, 1]
    accs = p2.accessoires_implantation
    assert sorted((a.source_objet is not None, a.source_fonction is not None) for a in accs) == [(False, True), (True, False), (True, False)]
    assert propositions(session, p2.objets_implantation[0]) == []
    r = inserer_macro(session, p, "page-porte", numero="40")
    assert r.pages[0].vue == "porte"


# --- API et ligne de commande -----------------------------------------------------------------------------


def test_api(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session
    
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        sc = _scene(s)
        s.commit()
        projet, face, k1, g2, p1, rail = (str(sc[k].id) for k in ("projet", "face", "k1", "g2", "p1", "rail"))
        f = str(sc["k1"].principales[0].id)
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    porte = c.post(f"/projets/{projet}/pages", json={"numero": "32", "structure": S01, "type": "implantation", "vue": "porte"}).json()["id"]
    assert c.get(f"/pages/{porte}/implantation").json()["vue"] == "porte"
    assert c.patch(f"/pages/{porte}/implantation", json={"vue": "droite"}).json()["vue"] == "droite"
    assert c.patch(f"/pages/{porte}/implantation", json={"vue": "dessus"}).status_code == 422
    c.patch(f"/pages/{porte}/implantation", json={"vue": "porte"})
    assert c.post(f"/pages/{porte}/objets_implantation", json={"type": "porte", "x": 0, "y": 0}).json()["designation"] == "T1"
    assert c.post(f"/pages/{porte}/implantation", json={"appareil": p1, "x": 10, "y": 10}).status_code == 200
    # Un placement par article : `article` donne le rang.
    r = c.post(f"/pages/{face}/implantation", json={"fonction": f, "article": 1, "x": 300, "y": 300}).json()
    assert len(r["ids"]) == 1 and r["propositions"] == []
    nav = c.get(f"/pages/{face}/implantation").json()
    k = next(a for a in nav["appareils"] if a["id"] == k1)
    assert [(x["rang"], bool(x["placements"])) for x in k["fonctions"]] == [(0, False), (1, True)]
    # Accessoires proposés : à la pose d'un rail, la liste ; acceptés, posés.
    r = c.post(f"/pages/{face}/objets_implantation", json={"type": "rail", "x": 50, "y": 300, "longueur": 300,
                                                          "article": "acme:TS35-7.5-KIT"}).json()
    assert [(x["article"], x["quantite"], x["cible"]) for x in r["propositions"]] == [("acme:STOP-35", 2, r["id"])]
    assert len(c.get(f"/objets_implantation/{r['id']}/propositions").json()) == 1
    assert c.post(f"/objets_implantation/{r['id']}/propositions", json={"articles": ["acme:STOP-35"]}).json()["designations"] == ["B1", "B2"]
    assert c.get(f"/objets_implantation/{r['id']}/propositions").json() == []
    # À la pose d'un appareil sur un rail, avec `accessoires` : posés d'office.
    r = c.post(f"/pages/{face}/implantation", json={"appareil": g2, "rail": rail, "accessoires": True}).json()
    assert len(r["accessoires"]) == 1 and r["propositions"] == []
    assert c.get(f"/placements_implantation/{r['ids'][0]}/propositions").json() == []
    assert c.get(f"/pages/{face}/propositions").status_code == 404


def test_cli(tmp_path, capsys):
    from tableau.cli import main

    from .conftest import PROFIL_DEMO

    db = ["--db", f"sqlite:///{tmp_path / 'cli.db'}", "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    assert main([*db, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    assert main([*db, "appareil", "ajouter", "demo", "P1", "--structure", S01, "--identifiant=-G2", "--article", "volta:PS-24-10"]) == 0
    assert main([*db, "appareil", "ajouter", "demo", "P1", "--structure", S01, "--identifiant=-P1", "--article", "volta:LED-22-GN"]) == 0
    assert main([*db, "page", "ajouter", "demo", "P1", "31", "--structure", S01, "--type", "implantation", "--echelle", "1:5"]) == 0
    assert main([*db, "page", "ajouter", "demo", "P1", "32", "--structure", S01, "--type", "implantation", "--vue", "porte"]) == 0
    capsys.readouterr()
    assert main([*db, "implantation", "objet", "demo", "P1", "31", "armoire", "0", "0", "--article", "acme:CF-600x800"]) == 0
    assert main([*db, "implantation", "objet", "demo", "P1", "31", "rail", "50", "100", "--longueur", "400",
                 "--article", "acme:TS35-7.5-KIT"]) == 0
    sortie = capsys.readouterr().out
    assert "proposé : 2 × butée d'extrémité acme:STOP-35 sur le rail R1 (accessoire de R1, --accessoires pour le poser)" in sortie
    assert main([*db, "implantation", "accessoires", "demo", "P1", "31", "--poser", "--", "R1"]) == 0
    sortie = capsys.readouterr().out
    assert "butée d'extrémité B1 posé(e) sur le rail R1 en (50, 100) : 10 mm (acme:STOP-35, accessoire de R1)" in sortie
    assert "butée d'extrémité B2 posé(e) sur le rail R1 en (440, 100)" in sortie
    assert main([*db, "implantation", "placer", "demo", "P1", "31", "--rail", "R1", "--accessoires", "--", "-G2"]) == 0
    sortie = capsys.readouterr().out
    assert "=A1+S01-G2 placé en (60, 55), 60 × 125 mm sur le rail R1" in sortie and "butée d'extrémité B3 posé(e)" in sortie
    assert main([*db, "implantation", "objet", "demo", "P1", "32", "porte", "0", "0"]) == 0
    assert "porte T1 posé(e) en (0, 0) : 600 × 800 mm" in capsys.readouterr().out
    assert main([*db, "implantation", "placer", "demo", "P1", "32", "--x", "100", "--y", "100", "--", "-P1"]) == 0
    assert main([*db, "implantation", "regler", "demo", "P1", "32", "--vue", "gauche"]) == 0
    assert "vue gauche" in capsys.readouterr().out
    assert main([*db, "implantation", "montrer", "demo", "P1", "32"]) == 0
    assert "vue côté gauche" in capsys.readouterr().out
    assert main([*db, "implantation", "placer", "demo", "P1", "31", "--article", "3", "--x", "0", "--y", "0", "--", "-G2"]) == 1
