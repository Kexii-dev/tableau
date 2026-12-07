"""Restes de l'inventaire, lot 7 (docs/architecture/restes.md) : annuler et rétablir les écritures faites hors de
l'éditeur — commandes d'écriture de la ligne de commande, fusion XML, import DXF — dans la même pile, par projet et par
utilisateur, que l'éditeur (`tableau.db.annulation`). Les tests tournent sur SQLite et, avec `TABLEAU_TEST_PG_URL`,
sur PostgreSQL (fixture `fabrique` de conftest.py)."""

from __future__ import annotations

import time

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from tableau.api import creer_app
from tableau.cli import main
from tableau.db import annulation
from tableau.db.base import ouvrir_session
from tableau.db.depot import profil_par_code
from tableau.db.depot_projets import creer_projet, projet_par_code, repere_structure
from tableau.db.modeles import OperationAnnulation
from tableau.db.projets import Appareil, Projet, texte_structure
from tableau.db.schemas import ObjetGraphique, Page
from tableau.exports.xml_projet import exporter_xml

from .test_edition_annuler_copier import _client, _hist, base  # noqa: F401  (fixture)
from .test_xml_projet import demo  # noqa: F401  (fixture)


def _url(fabrique) -> str:
    return fabrique.kw["bind"].url.render_as_string(hide_password=False)


def _projet(s, code):
    return projet_par_code(s, profil_par_code(s, "demo"), code)


def _pages(fabrique, code) -> int:
    with ouvrir_session(fabrique, "lecture") as s:
        p = _projet(s, code)
        return s.scalar(select(func.count()).select_from(Page).where(Page.projet_id == p.id))


# --- la ligne de commande rejoint la pile de l'utilisateur ----------------------------------------------------------


def test_commande_annulee_et_retablie(base, capsys):  # noqa: F811
    url, projet = base
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "page", "ajouter", "demo", "P1", "5", "--structure", "=A1+S01"]) == 0
    capsys.readouterr()
    c = _client(url, "DR")
    h = _hist(c, projet)
    assert h["annuler"]["libelle"] == {"cle": "ajouter", "type": "page", "objet": "5", "origine": "cli"}
    assert main([*db, "historique", "demo", "P1"]) == 0
    sortie = capsys.readouterr().out
    assert "à annuler" in sortie and "Ajouter la page 5 (ligne de commande)" in sortie
    assert "1 opération(s) à annuler, 0 à rétablir (au plus 100)" in sortie

    assert main([*db, "annuler", "demo", "P1"]) == 0
    assert capsys.readouterr().out.strip() == "Annulé : Ajouter la page 5 (ligne de commande)"
    assert not any(p["numero"] == "5" for p in c.get(f"/projets/{projet}/schema").json()["pages"])
    assert main([*db, "annuler", "demo", "P1"]) == 1
    assert "rien à annuler" in capsys.readouterr().err
    assert main([*db, "--langue", "de", "retablir", "demo", "P1"]) == 0
    assert capsys.readouterr().out.strip() == "Wiederhergestellt: Hinzufügen Seite 5 (Befehlszeile)"
    assert any(p["numero"] == "5" for p in c.get(f"/projets/{projet}/schema").json()["pages"])
    assert main([*db, "--langue", "en", "historique", "demo", "P1"]) == 0
    sortie = capsys.readouterr().out
    assert "to undo" in sortie and "Add page 5 (command line)" in sortie


def test_une_commande_une_operation_et_plusieurs_d_un_coup(base, capsys):  # noqa: F811
    url, projet = base
    db = ["--db", url, "--acteur", "DR"]
    for n in ("1", "2", "3"):
        assert main([*db, "page", "ajouter", "demo", "P1", n, "--structure", "=A1+S01"]) == 0
    assert _hist(_client(url, "DR"), projet)["profondeur"] == 3
    capsys.readouterr()
    assert main([*db, "annuler", "demo", "P1", "--nombre", "2"]) == 0
    assert capsys.readouterr().out.splitlines() == ["Annulé : Ajouter la page 3 (ligne de commande)",
                                                    "Annulé : Ajouter la page 2 (ligne de commande)"]
    # plus qu'il n'y en a : ce qui est fait reste, le refus est dit
    assert main([*db, "annuler", "demo", "P1", "-n", "5"]) == 0
    sortie = capsys.readouterr()
    assert "Ajouter la page 1" in sortie.out and "rien à annuler" in sortie.err
    assert main([*db, "retablir", "demo", "P1", "-n", "3"]) == 0
    assert len(capsys.readouterr().out.splitlines()) == 3
    assert {p["numero"] for p in _client(url, "DR").get(f"/projets/{projet}/schema").json()["pages"]} >= {"1", "2", "3"}


def test_une_nouvelle_commande_vide_ce_qui_etait_a_retablir(base, capsys):  # noqa: F811
    url, projet = base
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "page", "ajouter", "demo", "P1", "1", "--structure", "=A1+S01"]) == 0
    assert main([*db, "annuler", "demo", "P1"]) == 0
    assert _hist(_client(url, "DR"), projet)["retablir"] is not None
    assert main([*db, "page", "ajouter", "demo", "P1", "2", "--structure", "=A1+S01"]) == 0
    assert _hist(_client(url, "DR"), projet)["retablir"] is None


def test_editeur_annule_une_commande_et_inversement(base, capsys):  # noqa: F811
    url, projet = base
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "appareil", "modifier", "demo", "P1", "--libelle", "Relais de commande", "--", "-K1"]) == 0
    c = _client(url, "DR")
    h = _hist(c, projet)
    assert h["annuler"]["libelle"] == {"cle": "modifier", "objet": "-K1", "origine": "cli"}
    # l'éditeur du même utilisateur l'annule : même pile
    r = c.post(f"/projets/{projet}/annuler")
    assert r.status_code == 200 and r.json()["libelle"]["origine"] == "cli"
    k1 = next(a for a in c.get(f"/projets/{projet}/schema").json()["appareils"] if a["repere"].endswith("-K1"))
    assert "Relais de commande" not in str(k1)
    # une écriture de l'éditeur, annulée par la ligne de commande
    page = c.post(f"/projets/{projet}/pages", json={"numero": "9", "structure": "=A1+S01"}).json()["id"]
    capsys.readouterr()
    assert main([*db, "annuler", "demo", "P1"]) == 0
    assert capsys.readouterr().out.strip() == "Annulé : Ajouter la page 9"
    assert all(p["id"] != page for p in c.get(f"/projets/{projet}/schema").json()["pages"])
    pile = c.get(f"/projets/{projet}/historique", params={"pile": True}).json()["operations"]
    # la page écrite depuis l'éditeur a vidé ce qui était à rétablir (la commande annulée)
    assert [(o["etat"], o["libelle"].get("origine")) for o in pile] == [("annulee", None)]


def test_chaque_utilisateur_sa_pile(base, capsys):  # noqa: F811
    url, projet = base
    assert main(["--db", url, "--acteur", "DR", "page", "ajouter", "demo", "P1", "1", "--structure", "=A1+S01"]) == 0
    assert _hist(_client(url, "PJ"), projet)["annuler"] is None
    capsys.readouterr()
    assert main(["--db", url, "--acteur", "PJ", "annuler", "demo", "P1"]) == 1
    assert "rien à annuler" in capsys.readouterr().err
    assert main(["--db", url, "historique", "demo", "P1"]) == 2  # sans acteur : pas de pile
    assert main(["--db", url, "annuler", "demo", "P1"]) == 2


def test_conflit_objet_change_par_un_autre(base, capsys):  # noqa: F811
    url, projet = base
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "page", "ajouter", "demo", "P1", "1", "--structure", "=A1+S01"]) == 0
    assert main([*db, "appareil", "modifier", "demo", "P1", "--libelle", "Commande", "--", "-K1"]) == 0
    # PJ change le même appareil depuis l'éditeur
    pj = _client(url, "PJ", "b")
    k1 = next(a for a in pj.get(f"/projets/{projet}/schema").json()["appareils"] if a["repere"].endswith("-K1"))
    r = pj.patch(f"/projets/{projet}/appareils", json={"appareils": [k1["id"]], "valeurs": {"libelle": "Autre"}})
    assert r.status_code == 200, r.text
    capsys.readouterr()
    assert main([*db, "annuler", "demo", "P1"]) == 1
    err = capsys.readouterr().err
    assert "PJ a modifié depuis un objet de cette opération" in err and "pile d'annulation vidée" in err
    h = _hist(_client(url, "DR"), projet)
    assert h["annuler"] is None and h["retablir"] is None  # vidée jusqu'à elle (la page comprise, plus ancienne)
    assert _pages(_fabrique_de(url), "P1") == 1  # rien n'a été annulé
    assert main([*db, "--langue", "de", "annuler", "demo", "P1"]) == 1
    assert "nichts rückgängig zu machen" in capsys.readouterr().err


def _fabrique_de(url):
    from tableau.db.base import creer_moteur, fabrique_sessions

    return fabrique_sessions(creer_moteur(url))


def test_commande_de_lecture_et_annuler_hors_pile(base, capsys):  # noqa: F811
    url, projet = base
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "page", "lister", "demo", "P1"]) == 0
    assert main([*db, "projet", "creer", "demo", "P2", "Deux"]) == 0  # création d'un projet : pas annulable
    with ouvrir_session(_fabrique_de(url), "lecture") as s:
        assert s.scalar(select(func.count()).select_from(OperationAnnulation)) == 0


# --- imports qui écrivent dans un projet ----------------------------------------------------------------------


def test_fusion_xml_de_tout_un_projet_annulee_et_retablie(demo, fabrique, tmp_path, capsys):  # noqa: F811
    """La grosse opération : tout le projet de démonstration fusionné dans un projet vide, annulé, puis rétabli à
    l'identique (même export XML), sur SQLite et PostgreSQL."""
    p = _projet(demo, "DEMO")
    xml = exporter_xml(demo, p)
    creer_projet(demo, "demo", "CIBLE", "Cible")
    demo.commit()
    fichier = tmp_path / "demo.xml"
    fichier.write_bytes(xml)
    url = _url(fabrique)
    db = ["--db", url, "--acteur", "demo"]
    t0 = time.perf_counter()
    assert main([*db, "projet", "fusionner-xml", "demo", "CIBLE", str(fichier)]) == 0
    t_fusion = time.perf_counter() - t0
    capsys.readouterr()
    with ouvrir_session(fabrique, "lecture") as s:
        cible = _projet(s, "CIBLE")
        export_fusionne = exporter_xml(s, cible)
        n_pages = s.scalar(select(func.count()).select_from(Page).where(Page.projet_id == cible.id))
        op = s.scalars(select(OperationAnnulation).where(OperationAnnulation.projet_id == cible.id)).one()
        n_objets = len(op.changements)
        assert op.libelle["cle"] == "fusionner" and op.libelle["origine"] == "cli" and op.libelle["n"] > 100
    assert n_pages > 5 and n_objets > 300
    assert main([*db, "historique", "demo", "CIBLE"]) == 0
    assert "Fusionner" in capsys.readouterr().out

    t0 = time.perf_counter()
    assert main([*db, "annuler", "demo", "CIBLE"]) == 0
    t_annuler = time.perf_counter() - t0
    assert capsys.readouterr().out.startswith("Annulé : Fusionner ")
    with ouvrir_session(fabrique, "lecture") as s:
        cible = _projet(s, "CIBLE")
        assert s.scalar(select(func.count()).select_from(Page).where(Page.projet_id == cible.id)) == 0
        assert s.scalar(select(func.count()).select_from(Appareil).where(Appareil.projet_id == cible.id)) == 0
    t0 = time.perf_counter()
    assert main([*db, "retablir", "demo", "CIBLE"]) == 0
    t_retablir = time.perf_counter() - t0
    with ouvrir_session(fabrique, "lecture") as s:
        assert exporter_xml(s, _projet(s, "CIBLE")) == export_fusionne
    # durées bornées (poste de développement, base de test) : le rejeu ne fait pas une requête par objet
    print(f"\n{n_objets} objets : fusion {t_fusion:.1f} s, annuler {t_annuler:.1f} s, rétablir {t_retablir:.1f} s")
    assert t_annuler < max(30.0, 3 * t_fusion) and t_retablir < max(30.0, 3 * t_fusion)


def test_import_d_un_projet_entier_pas_annulable(demo, fabrique, tmp_path, capsys):  # noqa: F811
    xml = exporter_xml(demo, _projet(demo, "DEMO"))
    fichier = tmp_path / "demo.xml"
    fichier.write_bytes(xml)
    url = _url(fabrique)
    assert main(["--db", url, "--acteur", "demo", "projet", "importer-xml", "demo", "COPIE", str(fichier)]) == 0
    with ouvrir_session(fabrique, "lecture") as s:
        copie = _projet(s, "COPIE")
        assert s.scalar(select(func.count()).select_from(OperationAnnulation)
                        .where(OperationAnnulation.projet_id == copie.id)) == 0


def test_suivi_arrete_des_qu_un_projet_est_cree(fabrique):
    """Un import de tout un projet ne garde pas l'état de chaque objet en mémoire : le suivi s'arrête au premier
    flush qui crée le projet."""
    with ouvrir_session(fabrique, "test") as s:
        from .test_projets import charger_demo

        charger_demo(s)
        s.commit()
        s.info[annulation.DEMANDE] = {"cle": None, "groupe": None, "client": None, "origine": "cli"}
        p = creer_projet(s, "demo", "P9", "Neuf")
        s.flush()
        assert s.info.get(annulation.HORS) is True and not s.info.get(annulation.SUIVI)
        repere_structure(s, p, "+", "S00")
        s.flush()
        assert not s.info.get(annulation.SUIVI)
        s.commit()
        assert annulation.HORS not in s.info  # la transaction suivante est de nouveau suivie
        assert s.scalar(select(func.count()).select_from(OperationAnnulation)) == 0


def test_import_dxf_annule(demo, fabrique, tmp_path, capsys):  # noqa: F811
    url = _url(fabrique)
    db = ["--db", url, "--acteur", "demo"]
    assert main([*db, "page", "dxf", "demo", "DEMO", "=A1+S01/1", "--sortie", str(tmp_path)]) == 0
    fichier = tmp_path / "DEMO_A1_S01_1.dxf"
    assert main([*db, "page", "ajouter", "demo", "DEMO", "91", "--structure", "=A1+S01", "--type", "graphique"]) == 0

    def objets():
        with ouvrir_session(fabrique, "lecture") as s:
            p = _projet(s, "DEMO")
            pg = s.scalar(select(Page).where(Page.projet_id == p.id, Page.numero == "91"))
            return s.scalar(select(func.count()).select_from(ObjetGraphique).where(ObjetGraphique.page_id == pg.id))

    assert main([*db, "page", "importer-dxf", "demo", "DEMO", "=A1+S01/91", str(fichier), "--y", "297"]) == 0
    n = objets()
    assert n > 10
    capsys.readouterr()
    assert main([*db, "annuler", "demo", "DEMO"]) == 0
    assert capsys.readouterr().out.startswith("Annulé : Importer ")
    assert objets() == 0
    assert main([*db, "retablir", "demo", "DEMO"]) == 0
    assert objets() == n


def test_simulation_rien_dans_la_pile(demo, fabrique, tmp_path):  # noqa: F811
    p = _projet(demo, "DEMO")
    xml = exporter_xml(demo, p)
    creer_projet(demo, "demo", "CIBLE", "Cible")
    demo.commit()
    fichier = tmp_path / "demo.xml"
    fichier.write_bytes(xml)
    url = _url(fabrique)
    assert main(["--db", url, "--acteur", "demo", "projet", "fusionner-xml", "demo", "CIBLE", str(fichier), "--simuler"]) == 0
    with ouvrir_session(fabrique, "lecture") as s:
        assert s.scalar(select(func.count()).select_from(OperationAnnulation)) == 0


def test_operation_trop_grosse_ecrite_mais_pas_gardee(base, capsys, monkeypatch):  # noqa: F811
    url, projet = base
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "page", "ajouter", "demo", "P1", "1", "--structure", "=A1+S01"]) == 0
    monkeypatch.setattr(annulation, "TAILLE_MAX", 50)
    capsys.readouterr()
    assert main([*db, "appareil", "modifier", "demo", "P1", "--libelle", "Commande", "--", "-K1"]) == 0
    assert "trop grosse pour être annulable (1 objets)" in capsys.readouterr().err
    monkeypatch.setattr(annulation, "TAILLE_MAX", 64 * 1024 * 1024)
    monkeypatch.setattr(annulation, "MAX_OBJETS", 0)
    assert main([*db, "--langue", "de", "appareil", "modifier", "demo", "P1", "--libelle", "X", "--", "-G1"]) == 0
    assert "Aktion zu gross" in capsys.readouterr().err
    # écrite quand même ; l'opération d'avant reste la première à annuler
    h = _hist(_client(url, "DR"), projet)
    assert h["profondeur"] == 1 and h["annuler"]["libelle"]["type"] == "page"


def test_api_fusion_et_dxf_portent_leur_verbe(demo, fabrique):  # noqa: F811
    p = _projet(demo, "DEMO")
    xml = exporter_xml(demo, p)
    creer_projet(demo, "demo", "CIBLE", "Cible")
    demo.commit()
    cible = str(_projet(demo, "CIBLE").id)
    c = TestClient(creer_app(_url(fabrique), acteur="demo", ecriture=True))
    c.headers.update({"X-Tableau-Annulable": "1"})
    assert c.post(f"/projets/{cible}/projet.xml", content=xml, headers={"content-type": "application/xml"}).status_code == 200
    h = c.get(f"/projets/{cible}/historique").json()
    assert h["annuler"]["libelle"]["cle"] == "fusionner" and "origine" not in h["annuler"]["libelle"]
    assert c.post(f"/projets/{cible}/annuler").status_code == 200
    assert _pages(fabrique, "CIBLE") == 0


# --- lecture filtrée par structure (lot 4) ---------------------------------------------------------------------


@pytest.fixture
def projeteur_feld(demo, fabrique):  # noqa: F811
    """Démonstration ; `pf` projeteur de `=A1+FELD` seulement."""
    from tableau.db.acces import affecter_role, creer_utilisateur, role_par_code

    s = demo
    p = s.scalar(select(Projet).where(Projet.code == "DEMO"))
    pf = creer_utilisateur(s, "pf", "Paul F", "PF")
    s.flush()
    affecter_role(s, pf, role_par_code(s, "projeteur"), p, "=A1+FELD")
    feld = next(a for a in p.appareils if texte_structure(a) == "=A1+FELD")
    s.commit()
    return fabrique, feld.identifiant


def test_operation_devenue_illisible_refusee(projeteur_feld, capsys):
    from tableau.db.acces import affecter_role, retirer_role, role_par_code, utilisateur_par_identifiant

    fabrique, repere = projeteur_feld
    url = _url(fabrique)
    db = ["--db", url, "--acteur", "pf"]
    assert main([*db, "appareil", "modifier", "demo", "DEMO", "--structure", "=A1+FELD", "--libelle", "Terrain", "--",
                 repere]) == 0
    capsys.readouterr()
    assert main([*db, "historique", "demo", "DEMO"]) == 0
    assert repere in capsys.readouterr().out
    # pf ne lit plus =A1+FELD (projeteur de =A1+S01 à la place)
    with ouvrir_session(fabrique, "demo") as s:
        pf = utilisateur_par_identifiant(s, "pf")
        p = s.scalar(select(Projet).where(Projet.code == "DEMO"))
        retirer_role(s, pf, role_par_code(s, "projeteur"), p, "=A1+FELD")
        affecter_role(s, pf, role_par_code(s, "projeteur"), p, "=A1+S01")
        s.commit()
    assert main([*db, "historique", "demo", "DEMO"]) == 0
    sortie = capsys.readouterr().out
    assert repere not in sortie and "Modifier (ligne de commande)" in sortie  # le repère caché n'est pas montré
    c = TestClient(creer_app(url, acteur="pf", ecriture=True))
    pid = str(p.id)
    assert "objet" not in c.get(f"/projets/{pid}/historique").json()["annuler"]["libelle"]
    assert main([*db, "annuler", "demo", "DEMO"]) == 1
    err = capsys.readouterr().err
    assert "n'est plus lisible pour vous" in err and repere not in err and "FELD" not in err
    assert main([*db, "historique", "demo", "DEMO"]) == 0
    assert "0 opération(s) à annuler" in capsys.readouterr().out  # pile vidée, comme un conflit
    with ouvrir_session(fabrique, "demo") as s:  # rien n'a été annulé
        p = s.scalar(select(Projet).where(Projet.code == "DEMO"))
        ap = next(a for a in p.appareils if a.identifiant == repere and texte_structure(a) == "=A1+FELD")
        assert "Terrain" in str(ap.libelle)


def test_api_operation_illisible_409(projeteur_feld):
    from tableau.db.acces import affecter_role, retirer_role, role_par_code, utilisateur_par_identifiant

    fabrique, repere = projeteur_feld
    url = _url(fabrique)
    assert main(["--db", url, "--acteur", "pf", "appareil", "modifier", "demo", "DEMO", "--structure", "=A1+FELD",
                 "--libelle", "Terrain", "--", repere]) == 0
    with ouvrir_session(fabrique, "demo") as s:
        pf = utilisateur_par_identifiant(s, "pf")
        p = s.scalar(select(Projet).where(Projet.code == "DEMO"))
        pid = str(p.id)
        retirer_role(s, pf, role_par_code(s, "projeteur"), p, "=A1+FELD")
        affecter_role(s, pf, role_par_code(s, "projeteur"), p, "=A1+S01")
        s.commit()
    c = TestClient(creer_app(url, acteur="pf", ecriture=True))
    r = c.post(f"/projets/{pid}/annuler", headers={"Accept-Language": "en"})
    assert r.status_code == 409 and r.json()["conflit"] is True and r.json()["auteur"] is None
    assert r.json()["detail"] == "an object of this action is no longer readable for you: it can no longer be undone or redone"
    assert r.json()["historique"]["annuler"] is None


# --- textes et éditeur ---------------------------------------------------------------------------------------


def test_textes_au_catalogue():
    from tableau.constats import catalogue

    fr, de, en = (catalogue(x) for x in ("fr", "de", "en"))
    cles = [k for k in fr if k.startswith(("annulation.", "cli.annulation.", "aide.annuler", "aide.retablir",
                                           "aide.historique"))]
    assert len(cles) > 40
    for k in cles:
        assert k in de and k in en, k
        assert "ß" not in de[k], k
        assert " :" not in de[k] and " :" not in en[k], k
    for verbe in annulation.VERBES:
        assert f"annulation.verbe.{verbe}" in fr
    for t in set(annulation.TYPES_PAGE.values()):
        assert f"annulation.type.{t}" in fr


def test_libelle_dans_les_trois_langues():
    from tableau.constats import traduit

    lib = {"cle": "fusionner", "n": 12, "origine": "cli"}
    assert traduit(annulation.texte_operation(lib), "fr") == "Fusionner 12 objets (ligne de commande)"
    assert traduit(annulation.texte_operation(lib), "de") == "Zusammenführen 12 Objekte (Befehlszeile)"
    assert traduit(annulation.texte_operation(lib), "en") == "Merge 12 objects (command line)"
    assert traduit(annulation.texte_operation({"cle": "deplacer", "objet": "-K1"}), "en") == "Move -K1"
    assert traduit(annulation.texte_operation({"cle": "inconnu", "type": "fonction"}), "fr") == "Modifier Objet"
    assert traduit(annulation.texte_operation({"cle": "supprimer", "type": "placement"}), "de") == "Löschen Symbol"


def test_editeur_montre_l_origine_et_relit_la_pile():
    from pathlib import Path

    js = (Path(annulation.__file__).parents[1] / "editeur" / "editeur.js").read_text()
    assert 'op_cli: "{o} (ligne de commande)"' in js and 'op_cli: "{o} (Befehlszeile)"' in js
    assert 'op_cli: "{o} (command line)"' in js
    assert 'l.origine === "cli"' in js
    assert 'window.addEventListener("focus", relireHistorique)' in js
    for v in ("fusionner", "importer"):
        assert js.count(f"op_{v}:") == 3
