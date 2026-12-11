"""Rapports : un bloc de pages par repère de structure (E-14-010) et modèles de rapports du projet (E-14-025), comme
le tri des pages de rapport par repère et les « Auswertungsvorlagen » d'EPLAN. Dépôt, contrôle, XML, API, ligne de
commande, migrations. Les tests de l'API tournent sur SQLite et, avec `TABLEAU_TEST_PG_URL`, sur PostgreSQL."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from tableau.api import creer_app
from tableau.db.base import ouvrir_session
from tableau.db.depot import ErreurDepot
from tableau.db.depot_projets import ajouter_appareil, ajouter_bornes, creer_bornier
from tableau.db.depot_rapports import (
    ajouter_rapport,
    blocs,
    calculer,
    controler_decoupage,
    generer,
    lire_decoupage,
    regler_decoupage,
)
from tableau.db.depot_schemas import nom_page

from .test_cables import _scene
from .test_ui_contextuels_accueil import EDITEUR, _js, registre  # noqa: F401  (fixture)


def _scene_blocs(session):
    """La scène des câbles (bornier -X1 en `=A1+S01`, capteur en `=A1+FELD`), plus -X2 en `=A1+S02`, -X3 en `=A2+S01`
    et -X4 dans le sous-lieu `=A1+S01.R1`."""
    sc = _scene(session)
    for repere, structure, n in (("-X2", "=A1+S02", 3), ("-X3", "=A2+S01", 2), ("-X4", "=A1+S01.R1", 1)):
        ajouter_bornes(session, creer_bornier(session, sc["projet"], repere, structure), "acme:TB-2.5-GR", n)
    return sc


@pytest.fixture
def scene(session):
    return _scene_blocs(session)


def _pages(rapport):
    return [(nom_page(p), p.contenu["groupe"], len(p.contenu["lignes"])) for p in sorted(rapport.pages, key=lambda p: p.ordre)]


# --- découpage par repère de structure ---------------------------------------------------------------------------


def test_sans_decoupage_rien_ne_change(scene, session):
    r = ajouter_rapport(session, scene["projet"], "plan-bornier", "300", "=A1")
    assert r.decoupage is None and blocs(session, r) == [("=A1", None)]
    generer(session, r)
    assert [n for n, _g, _l in _pages(r)] == ["=A1/300", "=A1/301", "=A1/302", "=A1/303"]
    assert all("bloc" not in p.contenu for p in r.pages)


def test_un_bloc_par_lieu(scene, session):
    """Chaque lieu principal a ses pages, sous son repère, numérotées depuis le numéro du rapport ; un sous-lieu
    (`+S01.R1`) va avec son lieu ; un lieu sans donnée (`+FELD` n'a pas de bornier) ne fait pas de page."""
    r = ajouter_rapport(session, scene["projet"], "plan-bornier", "300", decoupage="lieu")
    assert blocs(session, r) == [("+FELD", "+FELD"), ("+S01", "+S01"), ("+S02", "+S02")]
    generer(session, r)
    assert _pages(r) == [("+S01/300", "=A1+S01-X1", 5), ("+S01/301", "=A1+S01.R1-X4", 1), ("+S01/302", "=A2+S01-X3", 2),
                         ("+S02/300", "=A1+S02-X2", 3)]
    assert [p.contenu["bloc"] for p in sorted(r.pages, key=lambda p: p.ordre)] == ["+S01", "+S01", "+S01", "+S02"]
    assert [p.ordre for p in sorted(r.pages, key=lambda p: p.ordre)] == [0, 1, 2, 3]
    # ce que le PDF recalcule dans une autre langue suit les pages, une à une
    assert [c["lignes"] for c in calculer(session, r)] == [p.contenu["lignes"] for p in sorted(r.pages, key=lambda p: p.ordre)]
    generer(session, r)  # régénéré : mêmes pages
    assert len(r.pages) == 4


def test_structure_et_filtre_se_combinent(scene, session):
    """La structure des pages du rapport est complétée du repère du bloc ; le filtre du rapport borne les blocs."""
    r = ajouter_rapport(session, scene["projet"], "plan-bornier", "300", "=A1", "=A1", "lieu")
    assert blocs(session, r) == [("=A1+FELD", "=A1+FELD"), ("=A1+S01", "=A1+S01"), ("=A1+S02", "=A1+S02")]
    generer(session, r)
    assert [n for n, _g, _l in _pages(r)] == ["=A1+S01/300", "=A1+S01/301", "=A1+S02/300"]
    # un aspect déjà fixé par le filtre ne se découpe pas davantage
    regler_decoupage(session, r, "lieu")
    r.filtre = "+S01.R1"
    assert blocs(session, r) == [("=A1+S01.R1", "+S01.R1")]


def test_par_installation_et_par_les_deux(scene, session):
    p = scene["projet"]
    r = ajouter_rapport(session, p, "plan-bornier", "300", decoupage="installation")
    generer(session, r)
    assert [n for n, _g, _l in _pages(r)] == ["=A1/300", "=A1/301", "=A1/302", "=A2/300"]
    regler_decoupage(session, r, "installation_lieu")
    assert [s for s, _f in blocs(session, r)] == ["=A1+FELD", "=A1+S01", "=A1+S02", "=A2+S01"]
    generer(session, r)
    assert [n for n, _g, _l in _pages(r)] == ["=A1+S01/300", "=A1+S01/301", "=A1+S02/300", "=A2+S01/300"]
    regler_decoupage(session, r, "aucun")
    generer(session, r)
    assert [p.numero for p in sorted(r.pages, key=lambda p: p.ordre)] == ["300", "301", "302", "303"]
    assert all("bloc" not in p.contenu for p in r.pages)


def test_refus_et_controle(scene, session):
    p = scene["projet"]
    with pytest.raises(ErreurDepot, match="zone"):
        lire_decoupage("zone")
    assert lire_decoupage("") is None and lire_decoupage("aucun") is None and lire_decoupage(" Lieu ") == "lieu"
    r = ajouter_rapport(session, p, "plan-bornier", "300", decoupage="lieu")
    assert controler_decoupage(session, p) == []
    ajouter_appareil(session, p, "-B9", "=A1", "acme:SNS-PNP-M18")  # sans lieu : dans aucun bloc
    (c,) = controler_decoupage(session, p)
    assert c.regle == "rapport.decoupage_sans_repere" and c.objet == "plan-bornier" and "=A1-B9" in c.message
    regler_decoupage(session, r, None)
    assert controler_decoupage(session, p) == []


def test_xml_garde_le_decoupage(scene, session):
    from tableau.db.depot_projets import projet_par_code
    from tableau.db.depot_rapports import rapports
    from tableau.db.depot_xml import importer_xml
    from tableau.exports.xml_projet import exporter_xml

    p = scene["projet"]
    generer(session, ajouter_rapport(session, p, "plan-bornier", "300", decoupage="lieu"))
    xml = exporter_xml(session, p)
    assert b'decoupage="lieu"' in xml
    importer_xml(session, xml, "P2", "demo")
    (r2,) = rapports(session, projet_par_code(session, p.profil, "P2"))
    assert r2.decoupage == "lieu" and len(r2.pages) == 4
    with pytest.raises(ErreurDepot, match="zone"):
        importer_xml(session, xml.replace(b'decoupage="lieu"', b'decoupage="zone"'), "P3", "demo")


def test_xml_garde_le_rapport_fige(scene, session):
    from tableau.db.depot_projets import projet_par_code
    from tableau.db.depot_rapports import figer_rapport, rapports
    from tableau.db.depot_xml import importer_xml
    from tableau.exports.xml_projet import exporter_xml

    p = scene["projet"]
    r = ajouter_rapport(session, p, "plan-bornier", "300")
    generer(session, r)
    figer_rapport(session, r)
    xml = exporter_xml(session, p)
    assert b'fige="true"' in xml
    importer_xml(session, xml, "P2", "demo")
    (r2,) = rapports(session, projet_par_code(session, p.profil, "P2"))
    assert r2.fige


# --- API et ligne de commande ------------------------------------------------------------------------------------


@pytest.fixture
def api(fabrique):
    with ouvrir_session(fabrique, "test") as s:
        sc = _scene_blocs(s)
        s.commit()
        projet = str(sc["projet"].id)
    url = fabrique.kw["bind"].url.render_as_string(hide_password=False)
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    c.headers.update({"X-Tableau-Annulable": "1", "X-Tableau-Client": "onglet-1"})
    return c, projet


def test_api_decoupage(api):
    c, projet = api
    r = c.post(f"/projets/{projet}/rapports", json={"formulaire": "plan-bornier", "numero": "300", "decoupage": "lieu"})
    assert r.status_code == 200, r.text
    x = r.json()
    assert x["decoupage"] == "lieu" and [p["nom_complet"] for p in x["pages"]] == ["+S01/300", "+S01/301", "+S01/302", "+S02/300"]
    r = c.patch(f"/rapports/{x['id']}", json={"decoupage": "installation_lieu"})
    assert r.status_code == 200, r.text
    assert [p["nom_complet"] for p in r.json()["pages"]] == ["=A1+S01/300", "=A1+S01/301", "=A1+S02/300", "=A2+S01/300"]
    assert c.patch(f"/rapports/{x['id']}", json={"decoupage": "zone"}).status_code >= 400
    assert c.post(f"/projets/{projet}/annuler").status_code == 200  # le changement de découpage
    (x,) = c.get(f"/projets/{projet}/rapports").json()
    assert x["decoupage"] == "lieu" and len(x["pages"]) == 4
    assert c.post(f"/projets/{projet}/rapports", json={"formulaire": "plan-bornier", "numero": "400", "decoupage": "zone"}).status_code >= 400


def test_cli_decoupage(api, capsys, fabrique):
    from tableau.cli import main

    url = fabrique.kw["bind"].url.render_as_string(hide_password=False)
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "rapport", "ajouter", "demo", "P1", "plan-bornier", "300", "--decoupage", "lieu"]) == 0
    assert main([*db, "rapport", "generer", "demo", "P1"]) == 0
    capsys.readouterr()
    assert main([*db, "rapport", "lister", "demo", "P1"]) == 0
    sortie = capsys.readouterr().out
    assert "4 page(s)" in sortie and "un bloc par lieu" in sortie
    assert main([*db, "rapport", "decouper", "demo", "P1", "1", "aucun"]) == 0
    assert "découpage aucun" in capsys.readouterr().out
    assert main([*db, "rapport", "lister", "demo", "P1"]) == 0
    assert "un bloc par" not in capsys.readouterr().out


# --- migrations --------------------------------------------------------------------------------------------------


def _colonnes(url, table):
    from sqlalchemy import inspect

    from tableau.db.base import creer_moteur

    moteur = creer_moteur(url)
    with moteur.begin() as cx:
        insp = inspect(cx)
        colonnes = {c["name"] for c in insp.get_columns(table)} if insp.has_table(table) else None
    moteur.dispose()
    return colonnes


def test_migration_0088(tmp_path):
    """Révision 0088 : `rapport.decoupage`, vide pour les rapports existants ; la descente retire la colonne."""
    from alembic import command

    from tableau.db.base import creer_moteur, fabrique_sessions
    from tableau.db.migrer import config_alembic

    from .conftest import migrer_modele

    url = f"sqlite:///{tmp_path / 'migration.db'}"
    migrer_modele(url)
    with ouvrir_session(fabrique_sessions(creer_moteur(url)), "test") as se:
        generer(se, ajouter_rapport(se, _scene_blocs(se)["projet"], "plan-bornier", "300", decoupage="lieu"))
        se.commit()
    assert "decoupage" in _colonnes(url, "rapport")
    command.downgrade(config_alembic(url), "0087")
    assert "decoupage" not in _colonnes(url, "rapport")
    command.upgrade(config_alembic(url), "0088")
    assert "decoupage" in _colonnes(url, "rapport")


# --- modèles de rapports -----------------------------------------------------------------------------------------


def test_modeles_creer_modifier_supprimer(scene, session):
    from tableau.db.depot_rapports import (creer_modele, modele_depuis_rapport, modele_par_nom, modeles, modifier_modele,
                                            rapport_du_modele, supprimer_modele)

    p = scene["projet"]
    m1 = creer_modele(session, p, None, "plan-bornier", "300", "=A1", "=A1", "lieu")
    m2 = creer_modele(session, p, " Nomenclature  client ", "nomenclature", "100")
    assert (m1.nom, m1.formulaire, m1.numero, m1.structure, m1.filtre, m1.decoupage) == ("0001", "plan-bornier", "300", "=A1", "=A1", "lieu")
    assert m2.nom == "Nomenclature client" and creer_modele(session, p, "", "sommaire", "1").nom == "0002"
    assert [m.nom for m in modeles(session, p)] == ["0001", "Nomenclature client", "0002"]
    for nom, code, numero, decoupage, attendu in (("0001", "nomenclature", "1", None, "existe"), ("x", "absent", "1", None, "absent"),
                                                  ("x", "nomenclature", "", None, "numéro"), ("x", "nomenclature", "1", "zone", "zone"),
                                                  ("x" * 61, "nomenclature", "1", None, "trop long")):
        with pytest.raises(ErreurDepot, match=attendu):
            creer_modele(session, p, nom, code, numero, decoupage=decoupage)
    modifier_modele(session, m2, nom="Nomenclature", numero="110", filtre="+S01")
    assert (m2.nom, m2.numero, m2.filtre, m2.formulaire) == ("Nomenclature", "110", "+S01", "nomenclature")
    with pytest.raises(ErreurDepot, match="existe"):
        modifier_modele(session, m2, nom="0001")
    with pytest.raises(ErreurDepot, match="couleur"):
        modifier_modele(session, m2, couleur="rouge")
    assert modele_par_nom(session, p, "Nomenclature") is m2
    with pytest.raises(ErreurDepot, match="inconnu"):
        modele_par_nom(session, p, "absent")
    # d'un rapport existant : mêmes réglages, le rapport devient celui du modèle
    r = ajouter_rapport(session, p, "plan-bornier", "500", "=A2", "=A2", "lieu")
    m3 = modele_depuis_rapport(session, r, "Borniers A2")
    assert (m3.formulaire, m3.numero, m3.structure, m3.filtre, m3.decoupage) == ("plan-bornier", "500", "=A2", "=A2", "lieu")
    assert rapport_du_modele(session, m3) is r
    supprimer_modele(session, m3)  # le rapport reste, sans lien
    session.expire_all()
    assert r.modele_id is None and "Borniers A2" not in [m.nom for m in modeles(session, p)]


def test_generer_depuis_les_modeles(scene, session):
    """En un coup : le modèle sans rapport en reçoit un, celui qui en a un le remet à ses réglages ; un rapport figé
    est laissé ; un rapport fait à la main n'est pas touché."""
    from tableau.db.depot_rapports import creer_modele, figer_rapport, generer_depuis_modeles, modifier_modele, rapports

    p = scene["projet"]
    a_la_main = ajouter_rapport(session, p, "nomenclature", "900")
    m1 = creer_modele(session, p, "Borniers", "plan-bornier", "300", decoupage="lieu")
    m2 = creer_modele(session, p, "Sommaire", "sommaire", "1")
    faits = generer_depuis_modeles(session, p)
    assert [(x["modele"].nom, x["etat"], x["pages"]) for x in faits] == [("Borniers", "cree", 4), ("Sommaire", "cree", 1)]
    r1, r2 = faits[0]["rapport"], faits[1]["rapport"]
    assert r1.modele_id == m1.id and r1.decoupage == "lieu" and len(rapports(session, p)) == 3
    assert a_la_main.pages == [] and a_la_main.genere_le is None
    assert sum(len(pg.contenu["lignes"]) for pg in r2.pages) == 6  # le sommaire, généré en dernier : la page de schéma, les 4 plans, lui
    # le modèle change : son rapport suit, sans en créer un autre
    modifier_modele(session, m1, numero="400", decoupage="installation_lieu")
    faits = generer_depuis_modeles(session, p, [m1])
    assert [(x["etat"], x["rapport"] is r1) for x in faits] == [("actualise", True)]
    assert [n for n, _g, _l in _pages(r1)] == ["=A1+S01/400", "=A1+S01/401", "=A1+S02/400", "=A2+S01/400"]
    assert len(rapports(session, p)) == 3
    # figé : laissé tel quel
    figer_rapport(session, r1)
    modifier_modele(session, m1, numero="600")
    faits = generer_depuis_modeles(session, p)
    assert [(x["modele"].nom, x["etat"]) for x in faits] == [("Borniers", "fige"), ("Sommaire", "actualise")]
    assert r1.numero == "400" and m2.numero == "1"


def test_modeles_fichier_et_projet_de_base(scene, session):
    """Les modèles s'exportent dans un fichier, s'importent dans un autre projet, et suivent le projet dans son
    fichier d'échange : un projet créé depuis un projet de base les reprend."""
    from tableau.db.depot_projets import creer_projet, projet_par_code
    from tableau.db.depot_rapports import (creer_modele, exporter_modeles, generer_depuis_modeles, importer_modeles, modeles,
                                            rapports)
    from tableau.db.depot_xml import importer_xml
    from tableau.exports.xml_projet import exporter_xml

    p = scene["projet"]
    creer_modele(session, p, "Borniers", "plan-bornier", "300", "=A1", "+S01", "lieu")
    creer_modele(session, p, "Sommaire", "sommaire", "1")
    fichier = exporter_modeles(session, p)
    assert fichier.startswith(b"<?xml") and b'<modeles-rapports format="1">' in fichier
    assert b'<modele nom="Borniers" formulaire="plan-bornier" numero="300" filtre="+S01" structure="=A1" decoupage="lieu"' in fichier
    autre = creer_projet(session, "demo", "P9", "Autre")
    creer_modele(session, autre, "Sommaire", "sommaire", "50")
    assert importer_modeles(session, autre, fichier) == [{"nom": "Borniers", "etat": "ajoute"}, {"nom": "Sommaire", "etat": "existe"}]
    assert [(m.nom, m.numero) for m in modeles(session, autre)] == [("Sommaire", "50"), ("Borniers", "300")]
    assert importer_modeles(session, autre, fichier.decode(), remplacer=True)[1] == {"nom": "Sommaire", "etat": "remplace"}
    assert [(m.nom, m.numero) for m in modeles(session, autre)] == [("Sommaire", "1"), ("Borniers", "300")]
    inconnu = fichier.replace(b'formulaire="sommaire"', b'formulaire="absent"').replace(b'nom="Sommaire"', b'nom="Neuf"')
    assert importer_modeles(session, autre, inconnu)[1] == {"nom": "Neuf", "etat": "formulaire_absent"}
    for faux, attendu in ((b"<projet/>", "modeles-rapports"), (fichier.replace(b'nom="Sommaire"', b'nom="Borniers"'), "en double"),
                          (fichier.replace(b'decoupage="lieu"', b'decoupage="zone"'), "zone"), (b"<modeles", "XML")):
        with pytest.raises(ErreurDepot, match=attendu):
            importer_modeles(session, autre, faux)
    # fichier d'échange du projet (c'est aussi ce qu'est un projet de base) : modèles et lien du rapport à son modèle
    generer_depuis_modeles(session, p)
    xml = exporter_xml(session, p)
    assert b"<modeles-rapports>" in xml and b'modele="Borniers"' in xml
    importer_xml(session, xml, "P2", "demo")
    p2 = projet_par_code(session, p.profil, "P2")
    assert [(m.nom, m.formulaire, m.numero, m.structure, m.filtre, m.decoupage) for m in modeles(session, p2)] == [
        ("Borniers", "plan-bornier", "300", "=A1", "+S01", "lieu"), ("Sommaire", "sommaire", "1", None, None, None)]
    assert [r.modele.nom for r in rapports(session, p2)] == ["Borniers", "Sommaire"]
    assert exporter_xml(session, p2).replace(b'code="P2"', b'code="P1"') == xml  # export stable


def test_api_modeles(api):
    c, projet = api
    r = c.post(f"/projets/{projet}/modeles-rapports", json={"formulaire": "plan-bornier", "numero": "300", "decoupage": "lieu"})
    assert r.status_code == 200, r.text
    m = r.json()
    assert (m["nom"], m["formulaire"], m["decoupage"], m["rapport"], m["pages"]) == ("0001", "plan-bornier", "lieu", None, 0)
    assert c.patch(f"/modeles-rapports/{m['id']}", json={"nom": "Borniers", "structure": "=A1"}).json()["nom"] == "Borniers"
    assert c.post(f"/projets/{projet}/modeles-rapports", json={"nom": "Borniers", "formulaire": "sommaire", "numero": "1"}).status_code >= 400
    r = c.post(f"/projets/{projet}/modeles-rapports/generer", json={})
    assert r.status_code == 200, r.text
    assert r.json()["resultats"] == [{"nom": "Borniers", "etat": "cree", "pages": 4}]
    (rapport,) = r.json()["rapports"]
    assert rapport["modele"] == m["id"] and [x["nom_complet"] for x in rapport["pages"]][0] == "=A1+S01/300"
    (lu,) = c.get(f"/projets/{projet}/modeles-rapports").json()
    assert (lu["rapport"], lu["pages"], lu["fige"]) == (rapport["id"], 4, False)
    # un rapport existant devient un modèle ; fichier ; import
    r2 = c.post(f"/projets/{projet}/rapports", json={"formulaire": "sommaire", "numero": "1"}).json()
    m2 = c.post(f"/projets/{projet}/modeles-rapports", json={"rapport": r2["id"], "nom": "Sommaire"}).json()
    assert m2["rapport"] == r2["id"] and m2["formulaire"] == "sommaire"
    f = c.get(f"/projets/{projet}/modeles-rapports.xml")
    assert f.status_code == 200 and "modeles-rapports.xml" in f.headers["content-disposition"] and 'nom="Sommaire"' in f.text
    assert c.delete(f"/modeles-rapports/{m2['id']}").status_code == 200
    assert [x["modele"] for x in c.get(f"/projets/{projet}/rapports").json()] == [m["id"], None]  # le rapport reste
    r = c.post(f"/projets/{projet}/modeles-rapports/importer", json={"xml": f.text})
    assert r.status_code == 200 and r.json() == [{"nom": "Borniers", "etat": "existe"}, {"nom": "Sommaire", "etat": "ajoute"}]
    assert c.post(f"/projets/{projet}/modeles-rapports/importer", json={"xml": "<x/>"}).status_code >= 400
    # annuler : l'import, puis la suppression
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    assert [x["nom"] for x in c.get(f"/projets/{projet}/modeles-rapports").json()] == ["Borniers"]
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    assert [x["nom"] for x in c.get(f"/projets/{projet}/modeles-rapports").json()] == ["Borniers", "Sommaire"]


def test_cli_modeles(api, capsys, fabrique, tmp_path):
    from tableau.cli import main

    url = fabrique.kw["bind"].url.render_as_string(hide_password=False)
    db = ["--db", url, "--acteur", "DR"]
    capsys.readouterr()
    assert main([*db, "rapport", "modele", "lister", "demo", "P1"]) == 0
    assert "aucun modèle de rapport" in capsys.readouterr().out
    assert main([*db, "rapport", "modele", "ajouter", "demo", "P1", "plan-bornier", "300", "--nom", "Borniers", "--decoupage", "lieu"]) == 0
    assert "modèle Borniers ajouté : plan-bornier, pages /300" in capsys.readouterr().out
    assert main([*db, "rapport", "ajouter", "demo", "P1", "sommaire", "1"]) == 0
    assert main([*db, "rapport", "modele", "depuis", "demo", "P1", "1"]) == 0
    assert "modèle 0001 ajouté : sommaire" in capsys.readouterr().out
    assert main([*db, "rapport", "modele", "generer", "demo", "P1"]) == 0
    sortie = capsys.readouterr().out
    assert "Borniers : rapport créé, 4 page(s)" in sortie and "0001 : rapport actualisé, 1 page(s)" in sortie
    assert main([*db, "rapport", "modele", "lister", "demo", "P1"]) == 0
    sortie = capsys.readouterr().out
    assert "découpage lieu" in sortie and "rapport de 4 page(s)" in sortie
    fichier = tmp_path / "modeles.xml"
    assert main([*db, "rapport", "modele", "exporter", "demo", "P1", str(fichier)]) == 0
    assert "2 modèle(s) écrit(s)" in capsys.readouterr().out and b'nom="Borniers"' in fichier.read_bytes()
    assert main([*db, "rapport", "modele", "supprimer", "demo", "P1", "Borniers"]) == 0
    assert main([*db, "rapport", "modele", "supprimer", "demo", "P1", "Borniers"]) == 1
    capsys.readouterr()
    assert main([*db, "rapport", "modele", "importer", "demo", "P1", str(fichier)]) == 0
    sortie = capsys.readouterr().out
    assert "Borniers : ajouté" in sortie and "0001 : existe déjà" in sortie
    assert main([*db, "rapport", "modele", "generer", "demo", "P1", "absent"]) == 1


def test_migration_0089(tmp_path):
    """Révision 0089 : table `modele_rapport` et `rapport.modele_id` ; la descente les retire et garde les rapports."""
    from alembic import command
    from sqlalchemy import text

    from tableau.db.base import creer_moteur, fabrique_sessions
    from tableau.db.depot_rapports import creer_modele, generer_depuis_modeles
    from tableau.db.migrer import config_alembic

    from .conftest import migrer_modele

    url = f"sqlite:///{tmp_path / 'migration.db'}"
    migrer_modele(url)
    with ouvrir_session(fabrique_sessions(creer_moteur(url)), "test") as se:
        p = _scene_blocs(se)["projet"]
        creer_modele(se, p, "Borniers", "plan-bornier", "300", decoupage="lieu")
        generer_depuis_modeles(se, p)
        se.commit()

    def rapports_en_base():
        moteur = creer_moteur(url)
        with moteur.begin() as cx:
            n = cx.execute(text("SELECT count(*) FROM rapport")).scalar()
        moteur.dispose()
        return n

    assert "nom" in _colonnes(url, "modele_rapport") and "modele_id" in _colonnes(url, "rapport")
    command.downgrade(config_alembic(url), "0088")
    assert _colonnes(url, "modele_rapport") is None and "modele_id" not in _colonnes(url, "rapport") and rapports_en_base() == 1
    command.upgrade(config_alembic(url), "0089")
    assert _colonnes(url, "modele_rapport") is not None and "modele_id" in _colonnes(url, "rapport") and rapports_en_base() == 1


# --- éditeur -----------------------------------------------------------------------------------------------------


def test_editeur_decoupage_et_modeles(registre):  # noqa: F811
    """Fenêtre des rapports : découpage à l'ajout et sur un rapport existant, section des modèles ; chaque bouton est
    une action du registre, chaque libellé existe en fr, de, en."""
    a = registre["actions"]
    for id_ in ("generer_modeles_rapports", "nouveau_modele_rapport", "importer_modeles_rapports"):
        assert a[id_]["faire"] and a[id_]["ecriture"] is True, id_
    assert a["exporter_modeles_rapports"]["faire"] and not a["exporter_modeles_rapports"]["ecriture"]
    T = registre["T"]
    for langue in ("fr", "de", "en"):
        for cle in ("decoupage", "decoupage_aucun", "decoupage_installation", "decoupage_lieu", "decoupage_installation_lieu",
                    "bloc_par", "decouper_rapport", "rapport_en_modele", "modeles_rapports", "aucun_modele_rapport", "nom_modele",
                    "nouveau_modele_rapport", "modifier_modele_rapport", "generer_modeles_rapports", "exporter_modeles_rapports",
                    "importer_modeles_rapports", "modele_sans_rapport", "modeles_generes", "modeles_importes",
                    "confirmer_suppression_modele", "modeles_rapports_aide"):
            assert T[langue].get(cle), (langue, cle)
            assert "ß" not in T[langue][cle] and (langue == "fr" or " :" not in T[langue][cle]), (langue, cle)
    js = _js()
    for x in ("/modeles-rapports/generer`", "/modeles-rapports/importer`", "/modeles-rapports.xml`", 'decoupage: $("#ra-decoupage").value',
              "afficherModelesRapports(libelle)", "etat.schema.modeles_rapports", '`/rapports/${r.id}`, "PATCH", { decoupage'):
        assert x in js, x
    html = (EDITEUR / "index.html").read_text(encoding="utf-8")
    for x in ('id="ra-decoupage"', 'id="rapports-modeles-liste"', 'id="rm-generer"', 'id="rm-nouveau"', 'id="rm-exporter"',
              'id="rm-importer"', 'id="fichier-modeles-rapports"'):
        assert x in html, x


def test_api_schema_porte_les_modeles(api):
    c, projet = api
    c.post(f"/projets/{projet}/modeles-rapports", json={"nom": "Borniers", "formulaire": "plan-bornier", "numero": "300"})
    sch = c.get(f"/projets/{projet}/schema").json()
    assert [m["nom"] for m in sch["modeles_rapports"]] == ["Borniers"] and sch["rapports"] == []
