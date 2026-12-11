"""Rapports intégrés (E-14-032), comme la sortie « placement manuel » des rapports d'EPLAN : le tableau d'un formulaire
posé dans une page de schéma. Dépôt, rendu, débordement du cadre, contrôle, actualisation avec les rapports en pages,
PDF, XML, instantané, macro et presse-papiers, annulation, API, ligne de commande, migration. Les tests de l'API
tournent sur SQLite et, avec `TABLEAU_TEST_PG_URL`, sur PostgreSQL (`fabrique`)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from tableau.api import creer_app
from tableau.db.base import ouvrir_session
from tableau.db.depot import ErreurDepot
from tableau.db.depot_projets import ajouter_bornes, creer_bornier
from tableau.db.depot_rapports import (
    actualiser,
    actualiser_integre,
    ajouter_rapport,
    calculer_integre,
    controler_rapports_integres,
    figer_rapport,
    generer,
    lignes_visibles,
    rapports_integres,
    regler_rapport_integre,
)
from tableau.db.depot_schemas import ajouter_objet, calculer_schema, controler_schema, creer_page, deplacer, supprimer
from tableau.schemas.rendu import rendre_page

from .test_cables import S01, _scene
from .test_ui_contextuels_accueil import EDITEUR, _js, registre  # noqa: F401  (fixture)

AN = {"X-Tableau-Annulable": "1"}


@pytest.fixture
def scene(session):
    return _scene(session)


def _svg(session, page, editeur=False):
    return rendre_page(page, calculer_schema(session, page.projet), editeur)


# --- dépôt -------------------------------------------------------------------------------------------------------


def test_poser_un_rapport_integre(scene, session):
    p, page = scene["projet"], scene["page"]
    o = ajouter_objet(session, page, "rapport", 200, 40, "plan-bornier", filtre="+S01")
    assert (o.type, o.contenu, o.filtre, o.largeur, o.hauteur) == ("rapport", "plan-bornier", "+S01", 180.0, 60.0)
    d = o.donnees
    assert d["formulaire"] == "plan-bornier" and d["genere_le"]
    assert d["titre"] == "Plan de bornier =A1+S01-X1"  # un seul bornier sous le filtre : son titre et son en-tête
    assert d["entete"] and len(d["lignes"]) == 5 and len(d["reperes"]) == 5
    assert [c["entete"] for c in d["colonnes"]][0] and all(len(l) == len(d["colonnes"]) for l in d["lignes"])
    assert rapports_integres(session, p) == [o]
    # aucune page n'est générée : le rapport vit dans la page de schéma
    assert [pg.type for pg in calculer_schema(session, p).pages] == ["multipolaire"]


def test_refus_a_la_pose(scene, session):
    page = scene["page"]
    with pytest.raises(ErreurDepot, match="absent du standard"):
        ajouter_objet(session, page, "rapport", 10, 10, "absent")
    with pytest.raises(ErreurDepot, match="absent du standard"):
        ajouter_objet(session, page, "rapport", 10, 10, "garde")  # un formulaire de page de garde n'est pas un rapport
    with pytest.raises(ErreurDepot):
        ajouter_objet(session, page, "rapport", 10, 10, "plan-bornier", filtre="S01 ?")
    with pytest.raises(ErreurDepot):
        ajouter_objet(session, page, "rapport", 10, 10, "plan-bornier", largeur=0)
    with pytest.raises(ErreurDepot, match="rapport intégré"):
        ajouter_objet(session, page, "rectangle", 10, 10, filtre="+S01")  # un filtre ne vaut que pour un rapport intégré
    # une page de rapport est générée : rien ne s'y pose
    r = ajouter_rapport(session, scene["projet"], "plan-bornier", "300", "=A1&RAP")
    with pytest.raises(ErreurDepot, match="page de rapport"):
        ajouter_objet(session, generer(session, r)[0], "rapport", 10, 10, "nomenclature")


def test_plusieurs_groupes_d_un_seul_tenant(scene, session):
    """Rapport d'ensemble, comme EPLAN : deux borniers sous le filtre, un seul tableau, titre du formulaire."""
    p = scene["projet"]
    x2 = creer_bornier(session, p, "-X2", S01)
    ajouter_bornes(session, x2, "acme:TB-2.5-GR", 3)
    d = calculer_integre(session, p, "plan-bornier", None)
    assert d["titre"] == "Plan de bornier" and d["entete"] == [] and len(d["lignes"]) == 8
    # chaque bornier s'annonce par une ligne de titre dans le tableau
    assert d["sections"] == [[0, "Plan de bornier =A1+S01-X1"], [5, "Plan de bornier =A1+S01-X2"]]
    o = ajouter_objet(session, scene["page"], "rapport", 200, 40, "plan-bornier", hauteur=100)
    hl = o.donnees["hauteur_ligne"]
    svg = _svg(session, scene["page"])
    assert svg.count('class="ent section"') == 2 and svg.count('class="ligne-rapport"') == 8 and "data-manquantes" not in svg
    assert lignes_visibles(o.donnees, 100) == (8, 8)
    # cadre plus court : un titre de groupe prend une place, et n'est pas écrit seul en bas du cadre
    base = hl + 2 + hl  # titre du rapport, titres des colonnes
    assert lignes_visibles(o.donnees, base + 10 * hl) == (8, 8)       # 8 lignes + 2 titres de groupe
    assert lignes_visibles(o.donnees, base + 9 * hl) == (6, 8)        # 2 titres + 6 lignes, la dernière place dit « … »
    assert lignes_visibles(o.donnees, base + 8 * hl) == (5, 8)        # le titre de -X2 ne reste pas seul
    assert lignes_visibles(o.donnees, base + 7 * hl) == (5, 8)
    assert lignes_visibles(o.donnees, base + 6 * hl) == (4, 8)
    supprimer(session, o)
    vide = calculer_integre(session, p, "plan-bornier", "+FELD")  # rien sous le filtre : le tableau vide, sans erreur
    assert vide["lignes"] == [] and vide["titre"]


def test_actualiser_avec_les_rapports(scene, session):
    """« Actualiser les rapports » met à jour les rapports en pages et les rapports intégrés ; un rapport figé garde
    ses pages, le rapport intégré, lui, ne se fige pas (EPLAN) et suit."""
    p, page = scene["projet"], scene["page"]
    r = ajouter_rapport(session, p, "plan-bornier", "300", "=A1&RAP")
    generer(session, r)
    o = ajouter_objet(session, page, "rapport", 200, 40, "plan-bornier")
    assert len(o.donnees["lignes"]) == 5
    ajouter_bornes(session, scene["x1"], "acme:TB-2.5-GR", 2)
    assert len(o.donnees["lignes"]) == 5  # gardé tel quel jusqu'à l'actualisation
    figer_rapport(session, r)
    nombre = actualiser(session, p)
    assert nombre == {"integre:=A1+S01/1:plan-bornier": 7} and len(o.donnees["lignes"]) == 7
    assert len(r.pages[0].contenu["lignes"]) == 5  # figé : inchangé
    ajouter_bornes(session, scene["x1"], "acme:TB-2.5-GR", 1)
    actualiser_integre(session, o)  # lui seul
    assert len(o.donnees["lignes"]) == 8
    with pytest.raises(ErreurDepot, match="rapport intégré"):
        actualiser_integre(session, ajouter_objet(session, page, "rectangle", 10, 10))


def test_formulaire_disparu_ne_bloque_pas_l_actualisation(scene, session):
    p, page = scene["projet"], scene["page"]
    o = ajouter_objet(session, page, "rapport", 200, 40, "plan-bornier")
    bon = ajouter_objet(session, page, "rapport", 200, 120, "nomenclature")
    o.contenu = "disparu"  # formulaire retiré du standard depuis la pose
    session.flush()
    avant = dict(o.donnees)
    assert list(actualiser(session, p)) == ["integre:=A1+S01/1:nomenclature"]
    assert o.donnees == avant and bon.donnees["lignes"]
    assert [(c.regle, c.gravite.value, c.objet) for c in controler_rapports_integres(session, p)] == [
        ("rapport.integre_formulaire", "erreur", "=A1+S01/1")]


def test_regler_formulaire_et_filtre(scene, session):
    page = scene["page"]
    o = ajouter_objet(session, page, "rapport", 200, 40, "plan-bornier", filtre="+S01")
    regler_rapport_integre(session, o, "nomenclature")
    assert (o.contenu, o.filtre, o.donnees["formulaire"]) == ("nomenclature", "+S01", "nomenclature")
    regler_rapport_integre(session, o, None, "", garder_filtre=False)
    assert (o.contenu, o.filtre) == ("nomenclature", None)
    with pytest.raises(ErreurDepot, match="absent du standard"):
        regler_rapport_integre(session, o, "absent")
    assert o.contenu == "nomenclature"


# --- rendu, débordement, contrôle --------------------------------------------------------------------------------


def test_rendu_dans_le_cadre(scene, session):
    page = scene["page"]
    o = ajouter_objet(session, page, "rapport", 200, 40, "plan-bornier", largeur=150, hauteur=80)
    svg = _svg(session, page, editeur=True)
    assert f'data-id="{o.id}"' in svg and 'data-objet="rapport"' in svg and 'data-formulaire="plan-bornier"' in svg
    assert 'data-largeur="150"' in svg and 'data-hauteur="80"' in svg and 'data-lignes="5"' in svg
    assert "data-manquantes" not in svg and "Plan de bornier =A1+S01-X1" in svg
    assert svg.count('class="ligne-rapport"') == 5
    assert '<rect class="cadre-rapport" x="200" y="40" width="150" height="80"/>' in svg
    deplacer(session, o, 100, 100)  # il se déplace comme tout objet de la page
    assert (o.x, o.y) == (100, 100) and 'x="100" y="100" width="150"' in _svg(session, page)
    supprimer(session, o)
    assert 'data-objet="rapport"' not in _svg(session, page)


def test_debordement_tronque_et_signale(scene, session):
    """Choix de tableau là où la référence EPLAN se tait : ce qui ne tient pas dans le cadre n'est pas écrit, la
    dernière ligne dit combien manquent, le contrôle le signale ; agrandir le cadre suffit."""
    p, page = scene["projet"], scene["page"]
    o = ajouter_objet(session, page, "rapport", 200, 40, "plan-bornier", hauteur=30)
    hl = o.donnees["hauteur_ligne"]
    montrees, total = lignes_visibles(o.donnees, o.hauteur)
    assert total == 5 and 0 < montrees < 5
    svg = _svg(session, page)
    assert f'data-manquantes="{5 - montrees}"' in svg and svg.count('class="ligne-rapport"') == montrees
    assert f"… {5 - montrees} ligne(s) non affichée(s)" in svg
    c = [x for x in controler_schema(session, p) if x.regle.startswith("rapport.")]
    assert [(x.regle, x.gravite.value, x.objet) for x in c] == [("rapport.integre_tronque", "avertissement", "=A1+S01/1")]
    assert f"{montrees} ligne(s) sur 5" in c[0].message
    o.hauteur = 30 + 10 * hl  # agrandi : tout tient, sans recalcul
    session.flush()
    assert lignes_visibles(o.donnees, o.hauteur) == (5, 5)
    assert "data-manquantes" not in _svg(session, page)
    assert not [x for x in controler_schema(session, p) if x.regle.startswith("rapport.")]
    assert lignes_visibles(None, 60) == (0, 0)
    assert lignes_visibles(o.donnees, 1) == (0, 5)  # cadre minuscule : rien, tout manque


def test_regles_au_catalogue():
    from tableau.regles import CATALOGUE

    for code in ("rapport.integre_tronque", "rapport.integre_formulaire"):
        assert set(CATALOGUE[code].libelle) == {"fr", "de", "en"}


def test_pdf_et_langue_de_sortie(scene, session):
    pytest.importorskip("cairosvg")
    from pypdf import PdfReader
    import io

    from tableau.exports.pdf import exporter_pdf

    p, page = scene["projet"], scene["page"]
    ajouter_objet(session, page, "rapport", 200, 40, "plan-bornier")
    texte = PdfReader(io.BytesIO(exporter_pdf(session, p))).pages[0].extract_text()
    assert "Plan de bornier" in texte
    allemand = PdfReader(io.BytesIO(exporter_pdf(session, p, langue="de"))).pages[0].extract_text()
    assert "Klemmenplan" in allemand and "Plan de bornier" not in allemand  # recalculé dans la langue de sortie, sans écrire


def test_dxf(scene, session):
    from tableau.exports.dxf import exporter_dxf_page

    page = scene["page"]
    ajouter_objet(session, page, "rapport", 200, 40, "plan-bornier")
    texte = exporter_dxf_page(session, page).decode("utf-8", "replace")
    assert "Plan de bornier =A1+S01-X1" in texte


# --- XML, instantané, macro --------------------------------------------------------------------------------------


def test_xml_aller_retour(scene, session):
    from tableau.db.depot_xml import importer_xml
    from tableau.db.depot_projets import projet_par_code
    from tableau.exports.xml_projet import exporter_xml

    p, page = scene["projet"], scene["page"]
    o = ajouter_objet(session, page, "rapport", 200, 40, "plan-bornier", filtre="+S01", largeur=150, hauteur=80)
    xml = exporter_xml(session, p)
    assert b'type="rapport"' in xml and b'filtre="+S01"' in xml and b"<donnees>" in xml
    importer_xml(session, xml, "P2", "demo")
    p2 = projet_par_code(session, p.profil, "P2")
    (copie,) = rapports_integres(session, p2)
    assert (copie.contenu, copie.filtre, copie.largeur, copie.hauteur) == ("plan-bornier", "+S01", 150, 80)
    assert copie.donnees == o.donnees
    assert exporter_xml(session, p2).replace(b'code="P2"', b'code="P1"') == xml  # export stable
    # un filtre sur un autre objet, ou des données mal formées : refusé, ou laissées vides (à actualiser)
    with pytest.raises(ErreurDepot):
        importer_xml(session, xml.replace(b'type="rapport"', b'type="rectangle"'), "P3", "demo")
    abime = xml.replace(b"<donnees>{", b'<donnees>{"x":1,')
    abime = abime.replace(b'"titre":', b'"titre_":')
    importer_xml(session, abime, "P4", "demo")
    (vide,) = rapports_integres(session, projet_par_code(session, p.profil, "P4"))
    assert vide.donnees is None and "à actualiser" in _svg(session, vide.page)
    actualiser_integre(session, vide)
    assert len(vide.donnees["lignes"]) == 5


def test_instantane(scene, session):
    from tableau.db.instantane import instantane

    p, page = scene["projet"], scene["page"]
    ajouter_objet(session, page, "rapport", 200, 40, "plan-bornier", filtre="+S01")
    (objets,) = [pg["objets"] for pg in instantane(session, p)["pages"].values() if pg.get("objets")]
    assert objets == ["rapport@200,40/180x60 plan-bornier [+S01]"]


# --- API : pose, modification, annulation, copier-coller ---------------------------------------------------------


@pytest.fixture
def api(fabrique):
    with ouvrir_session(fabrique, "test") as s:
        sc = _scene(s)
        s.commit()
        projet, page = str(sc["projet"].id), str(sc["page"].id)
    url = fabrique.kw["bind"].url.render_as_string(hide_password=False)
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    c.headers.update({**AN, "X-Tableau-Client": "onglet-1"})
    return c, projet, page


def test_api_poser_modifier_actualiser(api):
    c, projet, page = api
    r = c.post(f"/pages/{page}/objets", json={"type": "rapport", "contenu": "plan-bornier", "x": 200, "y": 40, "filtre": "+S01"})
    assert r.status_code == 200, r.text
    ident = r.json()["id"]
    (x,) = c.get(f"/projets/{projet}/rapports/integres").json()
    assert (x["id"], x["page"], x["nom_complet"], x["formulaire"], x["filtre"]) == (ident, page, "=A1+S01/1", "plan-bornier", "+S01")
    assert (x["largeur"], x["hauteur"], x["lignes"], x["manquantes"]) == (180, 60, 5, 0) and x["genere_le"]
    assert c.get(f"/projets/{projet}/schema").json()["rapports_integres"] == [x]
    assert 'data-objet="rapport"' in c.get(f"/pages/{page}.svg", params={"editeur": True}).text
    # formulaire, filtre, cadre
    assert c.patch(f"/objets/{ident}", json={"contenu": "nomenclature", "filtre": None}).status_code == 200
    assert c.patch(f"/objets/{ident}", json={"hauteur": 20, "largeur": 120}).status_code == 200
    (x,) = c.get(f"/projets/{projet}/rapports/integres").json()
    assert (x["formulaire"], x["filtre"], x["largeur"], x["hauteur"]) == ("nomenclature", None, 120, 20)
    assert x["manquantes"] > 0
    assert c.patch(f"/objets/{ident}", json={"contenu": "absent"}).status_code == 422
    assert c.patch(f"/objets/{ident}", json={"filtre": "?"}).status_code == 422
    assert c.post(f"/pages/{page}/objets", json={"type": "rapport", "contenu": "absent", "x": 1, "y": 1}).status_code == 422
    # actualiser : lui seul, puis avec les rapports du projet
    assert c.post(f"/objets/{ident}/actualiser", json={}).json()["id"] == ident
    assert c.post(f"/projets/{projet}/rapports/actualiser", json={}).status_code == 200
    texte = c.post(f"/pages/{page}/objets", json={"type": "texte", "contenu": "x", "x": 5, "y": 5}).json()["id"]
    assert c.post(f"/objets/{texte}/actualiser", json={}).status_code == 422
    # contrôle du projet
    constats = c.get("/profils/demo/projets/P1/controles").json()
    assert "rapport.integre_tronque" in [k["regle"] for k in (constats["constats"] if isinstance(constats, dict) else constats)]
    assert c.delete(f"/objets/{ident}").status_code == 200
    assert c.get(f"/projets/{projet}/rapports/integres").json() == []


def test_api_annuler_retablir(api):
    c, projet, page = api
    ident = c.post(f"/pages/{page}/objets", json={"type": "rapport", "contenu": "plan-bornier", "x": 200, "y": 40}).json()["id"]
    assert c.patch(f"/objets/{ident}", json={"x": 100, "y": 100}).status_code == 200
    assert c.post(f"/projets/{projet}/annuler").status_code == 200  # le déplacement
    (x,) = c.get(f"/projets/{projet}/rapports/integres").json()
    assert (x["x"], x["y"]) == (200, 40)
    assert c.post(f"/projets/{projet}/annuler").status_code == 200  # la pose
    assert c.get(f"/projets/{projet}/rapports/integres").json() == []
    assert c.post(f"/projets/{projet}/retablir").status_code == 200
    (x,) = c.get(f"/projets/{projet}/rapports/integres").json()
    assert (x["id"], x["lignes"]) == (ident, 5)  # revenu avec son contenu
    assert c.delete(f"/objets/{ident}").status_code == 200
    assert c.post(f"/projets/{projet}/annuler").status_code == 200  # la suppression
    assert c.get(f"/projets/{projet}/rapports/integres").json()[0]["lignes"] == 5


def test_api_copier_coller(api):
    """Copié puis collé (presse-papiers en extrait de macro), le rapport intégré garde formulaire, filtre et cadre, et
    se recalcule au collage, comme EPLAN."""
    c, projet, page = api
    ident = c.post(f"/pages/{page}/objets", json={"type": "rapport", "contenu": "plan-bornier", "x": 200, "y": 40, "filtre": "+S01",
                                                   "largeur": 150, "hauteur": 80}).json()["id"]
    e = c.post(f"/pages/{page}/extrait", json={"objets": [ident]}).json()
    assert e["objets"] == 1
    autre = c.post(f"/projets/{projet}/pages", json={"numero": "2", "structure": "=A1+S01"}).json()["id"]
    r = c.post(f"/pages/{autre}/coller", json={"extrait": e, "x": 50, "y": 50})
    assert r.status_code == 200, r.text
    liste = c.get(f"/projets/{projet}/rapports/integres").json()
    assert [(x["nom_complet"], x["formulaire"], x["filtre"], x["largeur"], x["hauteur"], x["lignes"]) for x in liste] == [
        ("=A1+S01/1", "plan-bornier", "+S01", 150, 80, 5), ("=A1+S01/2", "plan-bornier", "+S01", 150, 80, 5)]


# --- ligne de commande -------------------------------------------------------------------------------------------


def test_cli(api, capsys, fabrique):
    from tableau.cli import main

    url = fabrique.kw["bind"].url.render_as_string(hide_password=False)
    db = ["--db", url, "--acteur", "DR"]
    capsys.readouterr()
    assert main([*db, "rapport", "integres", "demo", "P1"]) == 0
    assert "aucun rapport intégré" in capsys.readouterr().out
    assert main([*db, "rapport", "integrer", "demo", "P1", "=A1+S01/1", "plan-bornier", "200", "40", "--filtre", "+S01",
                 "--hauteur", "25"]) == 0
    sortie = capsys.readouterr().out
    assert "rapport intégré plan-bornier posé sur =A1+S01/1 en (200, 40) : 5 ligne(s)" in sortie and "hors du cadre" in sortie
    assert main([*db, "rapport", "integrer", "demo", "P1", "=A1+S01/1", "absent", "10", "10"]) == 1
    capsys.readouterr()
    assert main([*db, "rapport", "generer", "demo", "P1"]) == 0  # « actualiser » : les rapports intégrés aussi
    assert main([*db, "rapport", "integres", "demo", "P1"]) == 0
    sortie = capsys.readouterr().out
    assert "plan-bornier" in sortie and "=A1+S01/1" in sortie and "+S01" in sortie and "5 ligne(s)" in sortie
    assert main([*db, "rapport", "retirer-integre", "demo", "P1", "2"]) == 1
    capsys.readouterr()
    assert main([*db, "rapport", "retirer-integre", "demo", "P1", "1"]) == 0
    assert "retiré de =A1+S01/1" in capsys.readouterr().out
    assert main([*db, "--langue", "de", "rapport", "integres", "demo", "P1"]) == 0
    assert "keine eingebettete Auswertung" in capsys.readouterr().out


# --- migration ---------------------------------------------------------------------------------------------------


def test_migration_0087(tmp_path):
    """Révision 0087 : `filtre` et `donnees` sur `objet_graphique` ; la descente retire les rapports intégrés et garde
    le reste du dessin."""
    from alembic import command
    from sqlalchemy import inspect, text

    from tableau.db.base import creer_moteur, fabrique_sessions
    from tableau.db.migrer import config_alembic

    from .conftest import migrer_modele

    url = f"sqlite:///{tmp_path / 'migration.db'}"
    migrer_modele(url)
    with ouvrir_session(fabrique_sessions(creer_moteur(url)), "test") as se:
        sc = _scene(se)
        ajouter_objet(se, sc["page"], "rapport", 200, 40, "plan-bornier")
        ajouter_objet(se, sc["page"], "rectangle", 10, 10)
        se.commit()

    def lire():
        moteur = creer_moteur(url)
        with moteur.begin() as cx:
            types = sorted(r[0] for r in cx.execute(text("SELECT type FROM objet_graphique")))
            colonnes = {c["name"] for c in inspect(cx).get_columns("objet_graphique")}
        moteur.dispose()
        return types, {"filtre", "donnees"} & colonnes

    assert lire() == (["rapport", "rectangle"], {"filtre", "donnees"})
    command.downgrade(config_alembic(url), "0086")
    assert lire() == (["rectangle"], set())
    command.upgrade(config_alembic(url), "0087")
    assert lire() == (["rectangle"], {"filtre", "donnees"})


# --- éditeur -----------------------------------------------------------------------------------------------------


def test_editeur_outil_menus_et_textes(registre):  # noqa: F811
    """Règles d'interface (docs/ui/refonte-interface.md) : l'outil est une action du registre, rangée dans le menu
    Insertion ; le menu contextuel de l'objet porte ses actions ; chaque libellé existe en fr, de, en."""
    a = registre["actions"]
    assert a["outil_rapport_integre"]["cle"] == "rapport_integre" and a["outil_rapport_integre"]["ecriture"] == "page"
    assert a["modifier_rapport_integre"]["touche"] == "e" and a["modifier_rapport_integre"]["contexte"]
    assert a["actualiser_rapport_integre"]["faire"] and a["actualiser_rapport_integre"]["ecriture"] == "page"
    assert {"modifier_rapport_integre", "actualiser_rapport_integre", "copier", "supprimer_selection"} <= {
        e for e in registre["contextuels"]["objet"] if isinstance(e, str)}
    T = registre["T"]
    for langue in ("fr", "de", "en"):
        for cle in ("rapport_integre", "rapport", "aide_rapport_integre", "rapport_integre_aide", "a_modifier_rapport_integre",
                    "a_actualiser_rapport_integre", "largeur_cadre", "hauteur_cadre", "rapports_integres", "aucun_rapport_integre",
                    "lignes_n", "lignes_hors_cadre", "rapport_integre_actualise", "prop_lignes", "prop_filtre", "prop_hors_cadre",
                    "prop_touches_rapport_integre"):
            assert T[langue].get(cle), (langue, cle)
            assert "ß" not in T[langue][cle] and (langue == "fr" or " :" not in T[langue][cle]), (langue, cle)
    js = _js()
    assert '"outil_cadre_structure", "outil_rapport_integre", "|"' in js  # menu Insertion
    for x in ('case "rapport_integre":', "saisirRapportIntegre", "modifierRapportIntegre", "/actualiser`", "rapports_integres",
              'type: "rapport"', "rapport_integre:"):
        assert x in js, x
    html = (EDITEUR / "index.html").read_text(encoding="utf-8")
    assert 'id="rapports-integres-liste"' in html and 'data-t="rapports_integres"' in html
    css = (EDITEUR / "editeur.css").read_text(encoding="utf-8")
    assert "rect.cadre-rapport" in css
