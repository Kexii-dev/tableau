"""Lot B4 : organiser les projets (renommer, supprimer, passer au standard récent) et les repères de structure
(supprimer un repère inutilisé, ordonner), comme la gestion de projets et la gestion des structures d'EPLAN ; cadre
de structure (Strukturkasten). SQLite et PostgreSQL."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from tableau.api import creer_app
from tableau.cli import main
from tableau.db.acces import ErreurDroit, affecter_role, creer_utilisateur, role_par_code
from tableau.db.base import ouvrir_session
from tableau.db.depot import ErreurDepot
from tableau.db.depot_organiser import (
    bilan_suppression,
    deplacer_repere_structure,
    passer_standard,
    renommer_projet,
    supprimer_projet,
    supprimer_repere_structure,
    supprimer_reperes_inutilises,
    trier_reperes_structure,
    usages_repere,
)
from tableau.db.depot_projets import ajouter_appareil, creer_projet, projet_par_code, repere_structure
from tableau.db.depot_schemas import ajouter_objet, creer_page, nom_page, pages
from tableau.db.modeles import Journal, OperationAnnulation, Profil
from tableau.db.projets import Appareil, Fonction, Projet, RepereStructure
from tableau.db.schemas import Page, PlacementSymbole
from tableau.db.verrous import liberer_tout, prendre

from . import test_schemas


def _url(fabrique) -> str:
    return fabrique.kw["bind"].url.render_as_string(hide_password=False)


def _p(s, code="P1") -> Projet:
    return s.scalar(select(Projet).where(Projet.code == code))


@pytest.fixture
def base(fabrique):
    """P1 : le schéma de deux pages de `test_schemas` ; P2 : un projet voisin, qui ne doit pas bouger."""
    with ouvrir_session(fabrique, "test") as s:
        p = test_schemas.projet_demo(s)
        test_schemas._schema(s, p)
        p2 = creer_projet(s, "demo", "P2", "Projet deux")
        ajouter_appareil(s, p2, identifiant="-K1", structure="=A1+S01", article="volta:RL-24-1W")
        creer_page(s, p2, "1", structure="=A1+S01&EFS")
        s.commit()
    return fabrique


# --- renommer ------------------------------------------------------------------------------------


def test_renommer_projet(base):
    with ouvrir_session(base, "dr") as s:
        p = _p(s)
        with pytest.raises(ErreurDepot, match="déjà présent"):
            renommer_projet(s, p, "P2")
        with pytest.raises(ErreurDepot, match="invalide"):
            renommer_projet(s, p, "P 1")
        renommer_projet(s, p, "P1-neuf")
        s.commit()
    with ouvrir_session(base, "dr") as s:
        assert projet_par_code(s, s.scalar(select(Profil)), "P1-neuf").titre == "Projet un"


# --- supprimer -----------------------------------------------------------------------------------


def test_supprimer_projet_tout_efface_le_voisin_intact(base):
    with ouvrir_session(base, "dr") as s:
        p, p2 = _p(s), _p(s, "P2")
        avant_p2 = (len(p2.appareils), s.scalar(select(func.count()).select_from(Page).where(Page.projet_id == p2.id)))
        prendre(s, p, "dr")  # son propre verrou ne gêne pas
        bilan = bilan_suppression(s, p).en_dict()
        assert bilan["pages"] == 2 and bilan["appareils"] == 3 and bilan["objets"] > 10
        with pytest.raises(ErreurDepot, match="non confirmée"):
            supprimer_projet(s, p, "P2")
        pid = p.id
        supprimer_projet(s, p, "P1")
        s.commit()
    with ouvrir_session(base, "lecture") as s:
        assert _p(s) is None
        for modele in (Page, Appareil, RepereStructure, OperationAnnulation):
            assert s.scalar(select(func.count()).select_from(modele).where(modele.projet_id == pid)) == 0
        assert s.scalar(select(func.count()).select_from(Fonction)) == len(_p(s, "P2").appareils[0].fonctions)
        assert s.scalar(select(func.count()).select_from(PlacementSymbole)) == 0
        p2 = _p(s, "P2")
        assert (len(p2.appareils), s.scalar(select(func.count()).select_from(Page).where(Page.projet_id == p2.id))) == avant_p2
        j = s.scalar(select(Journal).where(Journal.entite == "projet", Journal.action == "suppression"))
        assert j.entite_id == str(pid) and j.avant["code"] == "P1" and j.acteur == "dr" and "objet" in j.raison


def test_supprimer_projet_verrou_d_un_autre_et_droit(base):
    with ouvrir_session(base, "ancien") as s:
        creer_utilisateur(s, "dr", "David R", "DR", roles=["administrateur"])
        u = creer_utilisateur(s, "pb", "Paul B", "PB")
        s.flush()
        affecter_role(s, u, role_par_code(s, "projeteur"), _p(s))
        s.commit()
    with ouvrir_session(base, "pb") as s:
        prendre(s, s.scalar(select(Page).where(Page.projet_id == _p(s).id, Page.numero == "22")), "pb")
        s.commit()
        with pytest.raises(ErreurDroit):  # projeteur : écrire, pas supprimer le projet
            supprimer_projet(s, _p(s), "P1")
    with ouvrir_session(base, "dr") as s:
        with pytest.raises(ErreurDepot, match="en cours d'utilisation"):
            supprimer_projet(s, _p(s), "P1")


@pytest.fixture
def demo(fabrique):
    """La base de démonstration complète (`conftest.construire_demo`) ; « demo » l'administre."""
    return fabrique


def test_supprimer_le_projet_complet_de_demonstration(fabrique, demo):
    """Projet DEMO complet (bornier, câbles, fiches, automates, implantation, macros, rapports, révisions figées…) :
    toutes les tables du projet vidées, la bibliothèque et le profil gardés."""
    from tableau.db.depot_organiser import _condition, _tables_du_projet
    from tableau.db.bibliotheque import Article

    with ouvrir_session(fabrique, "demo") as s:
        articles = s.scalar(select(func.count()).select_from(Article))
        p = _p(s, "DEMO")
        pid = p.id
        assert p.revisions and bilan_suppression(s, p).en_dict()["pages"] > 5
        with pytest.raises(ErreurDepot, match="en cours d'utilisation : paul"):
            supprimer_projet(s, p, "DEMO")
        liberer_tout(s, p, "paul")
        supprimer_projet(s, p, "DEMO")
        s.commit()
    with ouvrir_session(fabrique, "lecture") as s:
        assert s.scalar(select(func.count()).select_from(Projet)) == 0
        tables = _tables_du_projet()
        for t, _ in tables:  # (les rôles donnés pour tout, sans projet, restent)
            assert s.scalar(select(func.count()).select_from(t).where(_condition(t, dict(tables), pid))) == 0, t.name
            if t.name != "affectation_role":
                assert s.scalar(select(func.count()).select_from(t)) == 0, t.name
        assert s.scalar(select(func.count()).select_from(Article)) == articles


# --- passer au standard actif ----------------------------------------------------------------------


def _publier(s, dossier, numero, cartouche="a3-paysage"):
    from tableau.db.depot import charger_profil
    from tableau.profil import lire_profil

    f = dossier / "profil.yaml"
    f.write_text(f.read_text(encoding="utf-8").replace('version: "1"', f'version: "{numero}"'), encoding="utf-8")
    c = dossier / "standard" / "cartouche.yaml"
    c.write_text(c.read_text(encoding="utf-8").replace("a3-paysage", cartouche).replace("a3-autre", cartouche),
                 encoding="utf-8")
    charger_profil(s, lire_profil(dossier), publier=True)
    f.write_text(f.read_text(encoding="utf-8").replace(f'version: "{numero}"', 'version: "1"'), encoding="utf-8")


def test_passer_standard(base, copie_demo):
    with ouvrir_session(base, "dr") as s:
        r = passer_standard(s, _p(s), simuler=True)
        assert r.en_dict()["a_jour"] and not r.bloquants
        _publier(s, copie_demo, "2", cartouche="a3-autre")
        s.commit()
    with ouvrir_session(base, "dr") as s:
        p = _p(s)
        r = passer_standard(s, p, simuler=True)
        assert (r.de, r.vers, r.applique) == ("1", "2", False)
        assert any("a3-paysage" in b for b in r.bloquants)
        with pytest.raises(ErreurDepot, match="refusé"):
            passer_standard(s, p)
        _publier(s, copie_demo, "3")
        s.commit()
    with ouvrir_session(base, "dr") as s:
        p = _p(s)
        r = passer_standard(s, p)
        assert r.applique and p.version_standard.numero == "3"
        s.commit()
        with pytest.raises(ErreurDepot, match="non publiée"):
            passer_standard(s, p, "9")


# --- repères de structure ------------------------------------------------------------------------


def test_supprimer_repere_inutilise_et_ordonner(base):
    with ouvrir_session(base, "dr") as s:
        p = _p(s)
        for code in ("S10", "S2", "S03"):
            repere_structure(s, p, "+", code)
        s01 = repere_structure(s, p, "+", "S01", creer=False)
        assert usages_repere(s, s01)["appareil"] == 3
        with pytest.raises(ErreurDepot, match="utilisé"):
            supprimer_repere_structure(s, p, "+", "S01")
        supprimer_repere_structure(s, p, "+", "S2")
        assert [r.code for r in sorted((r for r in p.structures if r.aspect == "+"), key=lambda r: r.ordre)] == ["S01", "S10", "S03"]
        trier_reperes_structure(s, p, "+")
        assert [r.code for r in sorted((r for r in p.structures if r.aspect == "+"), key=lambda r: r.ordre)] == ["S01", "S03", "S10"]
        assert deplacer_repere_structure(s, p, "+", "S10", 0) == 0
        assert [r.code for r in sorted((r for r in p.structures if r.aspect == "+"), key=lambda r: r.ordre)] == ["S10", "S01", "S03"]
        assert supprimer_reperes_inutilises(s, p, simuler=True) == ["+S10", "+S03"]
        assert supprimer_reperes_inutilises(s, p) == ["+S10", "+S03"]
        assert [r.texte for r in p.structures if r.aspect == "+"] == ["+S01"]
        s.commit()


def test_ordre_des_structures_ordonne_les_pages(base):
    with ouvrir_session(base, "dr") as s:
        p = _p(s)
        creer_page(s, p, "1", structure="=B1+S01&EFS")
        repere_structure(s, p, "=", "B1")
        noms = lambda: [nom_page(x) for x in pages(s, p)]  # noqa: E731
        assert noms()[0].startswith("=A1")
        deplacer_repere_structure(s, p, "=", "B1", 0)
        assert noms()[0].startswith("=B1")
        s.commit()


# --- ligne de commande -----------------------------------------------------------------------------


def test_cli_organiser(base, capsys):
    url = _url(base)
    db = ["--db", url, "--acteur", "dr"]
    assert main([*db, "structure", "ajouter", "demo", "P1", "+S09"]) == 0
    assert main([*db, "structure", "ajouter", "demo", "P1", "+S02"]) == 0
    assert main(["--db", url, "structure", "lister", "demo", "P1"]) == 0
    sortie = capsys.readouterr().out
    assert "+S09" in sortie and "(inutilisé)" in sortie
    assert main([*db, "structure", "deplacer", "demo", "P1", "+S09", "1"]) == 0
    assert "ordre + : +S09 +S01 +S02" in capsys.readouterr().out
    assert main([*db, "structure", "trier", "demo", "P1", "+"]) == 0
    assert "ordre + : +S01 +S02 +S09" in capsys.readouterr().out
    assert main([*db, "structure", "modifier", "demo", "P1", "+S09", "--code", "S08", "--description", "Réserve"]) == 0
    assert main([*db, "structure", "supprimer", "demo", "P1", "+S01"]) == 1
    assert "utilisé" in capsys.readouterr().err
    assert main([*db, "structure", "supprimer", "demo", "P1", "--inutilises"]) == 0
    assert "2 repère(s) inutilisé(s) : +S02 +S08" in capsys.readouterr().out
    assert main([*db, "projet", "renommer", "demo", "P2", "P3"]) == 0
    assert "projet P2 renommé P3" in capsys.readouterr().out
    assert main([*db, "projet", "standard", "demo", "P1"]) == 0
    assert "déjà sur le standard 1" in capsys.readouterr().out
    assert main([*db, "projet", "supprimer", "demo", "P3"]) == 1
    sortie = capsys.readouterr()
    assert "1 page(s), 1 appareil(s)" in sortie.out and "--confirmer P3" in sortie.err
    assert main([*db, "projet", "supprimer", "demo", "P3", "--confirmer", "P1"]) == 1
    assert main([*db, "projet", "supprimer", "demo", "P3", "--confirmer", "P3"]) == 0
    assert "projet P3 supprimé" in capsys.readouterr().out
    with ouvrir_session(base, "lecture") as s:
        assert _p(s, "P3") is None and _p(s, "P1") is not None


# --- API HTTP ------------------------------------------------------------------------------------

PLUS = "%2B"  # « + » dans un chemin


def test_api_organiser(base, url_base):
    c = TestClient(creer_app(url_base, acteur="DR", ecriture=True))
    with ouvrir_session(base, "lecture") as s:
        pid, pid2 = str(_p(s).id), str(_p(s, "P2").id)
    for code in ("S09", "S02"):
        assert c.post(f"/projets/{pid}/structures", json={"repere": f"+{code}"}).status_code == 200
    st = {x["texte"]: x for x in c.get(f"/projets/{pid}/schema").json()["structures"]}
    assert st["+S01"]["utilise"] and not st["+S09"]["utilise"] and st["+S09"]["rang"] == 1
    r = c.post(f"/projets/{pid}/structures/{PLUS}S09/deplacer", json={"position": 0})
    assert r.status_code == 200 and r.json()["rang"] == 0
    ordre = lambda: [x["texte"] for x in c.get(f"/projets/{pid}/schema").json()["structures"] if x["aspect"] == "+"]  # noqa: E731
    assert ordre() == ["+S09", "+S01", "+S02"]
    assert c.post(f"/projets/{pid}/structures/{PLUS}S09/deplacer", json={"position": 0.5}).status_code == 422
    assert c.post(f"/projets/{pid}/structures-trier", json={"aspect": "+"}).status_code == 200
    assert ordre() == ["+S01", "+S02", "+S09"]
    r = c.delete(f"/projets/{pid}/structures/{PLUS}S01")
    assert r.status_code == 422 and "utilisé" in r.json()["detail"]
    assert c.delete(f"/projets/{pid}/structures/{PLUS}S09").json() == {"supprime": "+S09"}
    assert c.post(f"/projets/{pid}/structures-inutilisees", json={"simuler": True}).json()["structures"] == ["+S02"]
    assert c.post(f"/projets/{pid}/structures-inutilisees", json={}).json()["structures"] == ["+S02"]
    assert ordre() == ["+S01"]
    # Renommer, passer au standard
    r = c.patch(f"/projets/{pid2}", json={"code": "P3"})
    assert r.status_code == 200 and r.json()["code"] == "P3"
    assert c.patch(f"/projets/{pid2}", json={"code": "P1"}).status_code == 422
    assert c.get(f"/projets/{pid}/standard").json()["a_jour"] is True
    assert c.post(f"/projets/{pid}/standard", json={}).json()["applique"] is False
    # Supprimer : aperçu, confirmation, suppression
    assert c.get(f"/projets/{pid2}/suppression").json()["pages"] == 1
    assert c.request("DELETE", f"/projets/{pid2}", json={}).status_code == 422
    r = c.request("DELETE", f"/projets/{pid2}", json={"confirmation": "P2"})
    assert r.status_code == 422 and "P3" in r.json()["detail"]
    r = c.request("DELETE", f"/projets/{pid2}", json={"confirmation": "P3"})
    assert r.status_code == 200 and r.json()["supprime"] is True
    assert [p["code"] for p in c.get("/profils/demo/projets").json()] == ["P1"]
    assert c.get(f"/projets/{pid2}/schema").status_code == 404


def test_api_annuler_suppression_et_ordre_des_reperes(base, url_base):
    """Supprimer ou déplacer un repère depuis l'éditeur s'annule (Ctrl+Z) ; supprimer un projet, non."""
    c = TestClient(creer_app(url_base, acteur="DR", ecriture=True))
    c.headers.update({"X-Tableau-Annulable": "1"})
    with ouvrir_session(base, "lecture") as s:
        pid = str(_p(s).id)
    ordre = lambda: [x["texte"] for x in c.get(f"/projets/{pid}/schema").json()["structures"] if x["aspect"] == "+"]  # noqa: E731
    c.post(f"/projets/{pid}/structures", json={"repere": "+S09"})
    c.post(f"/projets/{pid}/structures/{PLUS}S09/deplacer", json={"position": 0})
    assert ordre() == ["+S09", "+S01"]
    assert c.post(f"/projets/{pid}/annuler").status_code == 200
    assert ordre() == ["+S01", "+S09"]
    c.delete(f"/projets/{pid}/structures/{PLUS}S09")
    assert ordre() == ["+S01"]
    assert c.post(f"/projets/{pid}/annuler").status_code == 200
    assert ordre() == ["+S01", "+S09"]


def test_api_suppression_refusee_sans_droit(base, url_base):
    with ouvrir_session(base, "ancien") as s:
        creer_utilisateur(s, "dr", "David R", "DR", roles=["administrateur"])
        u = creer_utilisateur(s, "pb", "Paul B", "PB")
        s.flush()
        affecter_role(s, u, role_par_code(s, "projeteur"), _p(s, "P2"))
        pid2 = str(_p(s, "P2").id)
        s.commit()
    c = TestClient(creer_app(url_base, acteur="pb", ecriture=True))
    assert c.request("DELETE", f"/projets/{pid2}", json={"confirmation": "P2"}).status_code == 403
    c = TestClient(creer_app(url_base, acteur="dr", ecriture=True))
    assert c.request("DELETE", f"/projets/{pid2}", json={"confirmation": "P2"}).status_code == 200


# --- cadre de structure (Strukturkasten) -----------------------------------------------------------


def test_cadre_de_structure(base):
    from tableau.db.depot_pose import poser_symbole, proposer_repere
    from tableau.db.depot_projets import modifier_repere_structure
    from tableau.db.depot_schemas import calculer_schema, modifier_texte
    from tableau.schemas.rendu import rendre_page

    with ouvrir_session(base, "dr") as s:
        p = _p(s)
        page = s.scalar(select(Page).where(Page.projet_id == p.id, Page.numero == "22"))
        with pytest.raises(ErreurDepot, match="structure attendue"):
            ajouter_objet(s, page, "structure", 200, 20, "")
        with pytest.raises(ErreurDepot, match="non admis"):
            ajouter_objet(s, page, "structure", 200, 20, "&EFS")
        cadre = ajouter_objet(s, page, "structure", 200, 20, "+S02=A1", largeur=100, hauteur=80)
        assert cadre.contenu == "=A1+S02" and repere_structure(s, p, "+", "S02", creer=False)
        # Posé dans le cadre : la structure du cadre ; dehors : celle de la page.
        assert proposer_repere(s, page, "bobine", x=250, y=60).structure == "=A1+S02"
        assert proposer_repere(s, page, "bobine", x=100, y=60).structure == "=A1+S01"
        ap = poser_symbole(s, page, 250, 60, "bobine").fonction.appareil
        assert ap.repere == "=A1+S02-K1"
        assert poser_symbole(s, page, 260, 60, "bobine", repere="-K7").fonction.appareil.repere == "=A1+S02-K7"
        # Le cadre cite +S02 : le repère ne se supprime pas ; renommé, le cadre suit.
        assert usages_repere(s, repere_structure(s, p, "+", "S02", creer=False))["cadre_structure"] == 1
        modifier_repere_structure(s, p, "+", "S02", "S05")
        assert cadre.contenu == "=A1+S05" and ap.repere == "=A1+S05-K1"
        modifier_texte(s, cadre, "+S06")
        assert cadre.contenu == "+S06"
        svg = rendre_page(page, calculer_schema(s, p))
        assert 'class="cadre-structure"' in svg and "+S06" in svg
        s.commit()
