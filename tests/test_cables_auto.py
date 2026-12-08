"""Lot B6 : câbles automatiques (« Kabel automatisch erzeugen » d'EPLAN : générer, numéroter, choisir l'article ;
supprimer les câbles automatiques, convertir en manuel) et section ou diamètre alternatif (AWG à côté des mm²)."""

from __future__ import annotations

import pytest

from tableau.db.depot import ErreurDepot
from tableau.db.depot_cables import (
    conducteur_par_designation,
    creer_cable,
    lire_cable,
    lire_section_alternative,
    modifier_cable,
    poser_cable,
    regler_conducteur,
)
from tableau.db.depot_cables_auto import cables_automatiques, generer_cables, supprimer_cables_automatiques
from tableau.db.depot_projets import ajouter_appareil
from tableau.db.depot_schemas import calculer_schema, creer_page, placer
from tableau.exports.contexte import contexte_schema

from .test_cables import _affectations, _fonction, _scene


@pytest.fixture
def scene(session):
    return _scene(session)


# --- section alternative ----------------------------------------------------------------------------------------------


@pytest.mark.parametrize(("saisie", "attendu"), [
    ("14 AWG", ("14", "AWG")), ("14AWG", ("14", "AWG")), ("AWG 14", ("14", "AWG")), ("14", ("14", "AWG")),
    ("1/0 AWG", ("1/0", "AWG")), ("250 kcmil", ("250", "kcmil")), ("0,8 mm", ("0.8", "mm")), ("", None), (None, None)])
def test_lire_section_alternative(saisie, attendu):
    assert lire_section_alternative(saisie) == attendu


@pytest.mark.parametrize("saisie", ["AWG", "14 AWG x", "quatorze", "14 A2"])
def test_section_alternative_illisible(saisie):
    with pytest.raises(ErreurDepot, match="section alternative"):
        lire_section_alternative(saisie)


def test_section_alternative_du_cable_et_du_conducteur(scene, session):
    p = scene["projet"]
    w = creer_cable(session, p, "acme:CBL-5G1.5", structure="=A1")
    modifier_cable(session, w, section_alt="16 AWG")
    regler_conducteur(session, conducteur_par_designation(w, "BK"), "16")
    x = lire_cable(session, w)
    assert x["section_alternative"] == {"valeur": "16", "unite": "AWG", "texte": "16 AWG"}
    assert [c["section_alternative"] for c in x["conducteurs"]][:2] == [{"valeur": "16", "unite": "AWG", "texte": "16 AWG"}, None]
    # Gardée au changement d'article (hors gestion des articles, comme EPLAN).
    from tableau.db.depot_cables import changer_article_cable

    changer_article_cable(session, w, "acme:CBL-5G2.5")
    assert conducteur_par_designation(w, "BK").proprietes["section_alternative"] == "16"
    # Rapports : liste de câbles et plan de câble.
    ctx = contexte_schema(session, p)
    assert next(c for c in ctx["cables"] if c["cable"] == w.repere)["section_alternative"] == "16 AWG"
    assert next(c for c in ctx["conducteurs"] if c["cable"] == w.repere and c["conducteur"] == "BK")["section_alternative"] == "16 AWG"
    modifier_cable(session, w, section_alt="")
    assert lire_cable(session, w)["section_alternative"] is None
    with pytest.raises(ErreurDepot, match="conducteur de câble"):
        regler_conducteur(session, _fonction(scene["x1"], "etage", "1"), "14")


# --- génération automatique -------------------------------------------------------------------------------------------


def test_generer_un_cable_entre_armoire_et_terrain(scene, session):
    p = scene["projet"]
    r = generer_cables(session, p)
    assert len(r.crees) == 1 and not r.completes and not r.laissees
    w = next(a for a in p.appareils if a.repere == r.crees[0]["repere"])
    # Article choisi : 4 conducteurs + PE (connexion PE comprise), sans blindage, le plus petit.
    assert r.crees[0]["article"] == "acme:CBL-5G1.5" and w.repere == "=A1+S01-W1" and w.proprietes["automatique"] is True
    x = lire_cable(session, w)
    assert x["automatique"] is True and len(x["traits"]) == 1  # un seul trait en travers des cinq liaisons
    aff = _affectations(session, p)
    assert sorted(v for v in aff.values() if v[0]) == sorted((w.repere, c) for c in ("BK", "BN", "GY", "BU", "GNYE"))
    assert not [c for c in calculer_schema(session, p).constats if c.regle.startswith("cable.")
                and c.regle not in ("cable.role",)]
    # Une deuxième passe ne fait rien : les connexions sont déjà dans un câble.
    r2 = generer_cables(session, p)
    assert not r2.crees and not r2.completes
    assert cables_automatiques(p) == [w]
    # Converti en manuel : la suppression des câbles automatiques le laisse.
    modifier_cable(session, w, automatique=False)
    assert supprimer_cables_automatiques(session, p) == []
    modifier_cable(session, w, automatique=True)
    assert supprimer_cables_automatiques(session, p) == [w.repere]
    assert not any(a.repere == "=A1+S01-W1" for a in p.appareils)
    assert not any(v[0] for v in _affectations(session, p).values())


def test_generer_avec_article_impose_et_completer(scene, session):
    p = scene["projet"]
    with pytest.raises(ErreurDepot, match="n'est pas un câble"):
        generer_cables(session, p, article="acme:TB-2.5-GR")
    # Seulement compléter : aucun câble existant, rien n'est créé.
    r = generer_cables(session, p, seulement_completer=True)
    assert not r.crees and len(r.laissees) == 5
    # Un câble existant entre -X1 et -B1 (deux connexions coupées) est complété par les trois autres.
    w = creer_cable(session, p, "acme:CBL-5G1.5", structure="=A1+S01")
    poser_cable(session, scene["page"], w, 55, 112.5, 75, 107.5)
    from tableau.db.depot_cables import affecter_conducteurs

    affecter_conducteurs(session, w)
    r = generer_cables(session, p)
    assert not r.crees and [c["repere"] for c in r.completes] == [w.repere] and len(r.completes[0]["connexions"]) == 3
    assert len([v for v in _affectations(session, p).values() if v[0] == w.repere]) == 5


def test_generer_connexions_choisies_et_article(scene, session):
    p = scene["projet"]
    r = generer_cables(session, p, connexions=[("-X1:1", "-B1:1"), ("-X1:2", "-B1:2")], article="acme:CBL-7G0.75-NR")
    assert [c["article"] for c in r.crees] == ["acme:CBL-7G0.75-NR"] and len(r.crees[0]["connexions"]) == 2
    w = next(a for a in p.appareils if a.repere == r.crees[0]["repere"])
    assert len([v for v in _affectations(session, p).values() if v[0] == w.repere]) == 2


def test_meme_lieu_pas_de_cable(session):
    from .test_projets import charger_demo
    from tableau.db.depot_projets import ajouter_bornes, creer_bornier, creer_projet

    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet un")
    x1 = creer_bornier(session, p, "-X1", "=A1+S01")
    ajouter_bornes(session, x1, "acme:TB-2.5-GR", 1)
    k1 = ajouter_appareil(session, p, "-B1", "=A1+S01", "acme:SNS-PNP-M18")
    page = creer_page(session, p, "1", "Page", "=A1+S01")
    placer(session, page, _fonction(x1, "etage", "1"), 57.5, 60)
    assert k1 is not None
    assert generer_cables(session, p).crees == []


# --- API et ligne de commande -----------------------------------------------------------------------------------------


def test_api_cables_automatiques(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session

    with ouvrir_session(fabrique, "test") as s:
        sc = _scene(s)
        s.commit()
        projet = str(sc["projet"].id)
    lecture = TestClient(creer_app(url_base))
    assert lecture.post(f"/projets/{projet}/generer-cables", json={}).status_code == 403
    c = TestClient(creer_app(url_base, acteur="DR", ecriture=True))
    c.headers.update({"X-Tableau-Annulable": "1"})
    assert c.post(f"/projets/{projet}/generer-cables", json={"connexions": "x"}).status_code == 422
    assert c.post(f"/projets/{projet}/generer-cables", json={"article": "acme:TB-2.5-GR"}).status_code == 422
    r = c.post(f"/projets/{projet}/generer-cables", json={"pages": ["1"]}).json()
    assert [x["repere"] for x in r["crees"]] == ["=A1+S01-W1"] and r["laissees"] == [] and r["crees"][0]["pages"] == ["=A1+S01/1"]
    w = r["crees"][0]["id"]
    cable = c.get(f"/appareils/{w}/cable").json()
    assert cable["automatique"] is True and sum(1 for x in cable["conducteurs"] if x["affecte"]) == 5
    # Une seule opération annulable : annuler retire le câble, ses traits et ses affectations.
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    assert c.get(f"/projets/{projet}/cables").json() == []
    assert c.post(f"/projets/{projet}/retablir").status_code == 200
    assert [x["automatique"] for x in c.get(f"/projets/{projet}/cables").json()] == [True]
    # Section alternative du câble et d'un conducteur ; conversion en manuel.
    assert c.patch(f"/appareils/{w}/cable", json={"section_alternative": "14 AWG", "automatique": False}).status_code == 200
    assert c.patch(f"/appareils/{w}/cable", json={"section_alternative": "AWG"}).status_code == 422
    bk = cable["conducteurs"][0]["id"]
    assert c.patch(f"/conducteurs/{bk}", json={"section_alternative": "16"}).json() == {"id": bk}
    cable = c.get(f"/appareils/{w}/cable").json()
    assert cable["section_alternative"]["texte"] == "14 AWG" and cable["automatique"] is False
    assert cable["conducteurs"][0]["section_alternative"]["texte"] == "16 AWG"
    assert c.post(f"/projets/{projet}/supprimer-cables-automatiques", json={}).json() == {"supprimes": []}
    assert c.patch(f"/appareils/{w}/cable", json={"automatique": True}).status_code == 200
    assert c.post(f"/projets/{projet}/supprimer-cables-automatiques", json={"cables": [w]}).json() == {"supprimes": ["=A1+S01-W1"]}
    assert c.get(f"/projets/{projet}/cables").json() == []


def test_cli_cables_automatiques(tmp_path, capsys):
    from tableau.cli import main

    from .conftest import PROFIL_DEMO

    db = ["--db", f"sqlite:///{tmp_path / 'cli.db'}", "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    assert main([*db, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    assert main([*db, "bornier", "bornes", "demo", "P1", "--", "=A1+S01-X1", "acme:TB-2.5-GR", "2"]) == 0
    assert main([*db, "appareil", "ajouter", "demo", "P1", "--structure", "=A1+FELD", "--article", "acme:SNS-PNP-M18"]) == 0
    assert main([*db, "page", "ajouter", "demo", "P1", "1", "--structure", "=A1+S01"]) == 0
    assert main([*db, "boite-noire", "poser", "demo", "P1", "1", "50", "150", "--pas", "10", "--", "=A1+FELD-B1"]) == 0
    from tableau.db.base import creer_moteur, fabrique_sessions, ouvrir_session
    from tableau.db.depot import profil_par_code
    from tableau.db.depot_projets import appareil_par_repere, projet_par_code
    from tableau.db.depot_schemas import page_par_nom

    with ouvrir_session(fabrique_sessions(creer_moteur(db[1])), "DR") as s:
        p = projet_par_code(s, profil_par_code(s, "demo"), "P1")
        x1 = appareil_par_repere(p, "-X1")
        for i in (1, 2):
            placer(s, page_par_nom(s, p, "1"), _fonction(x1, "etage", str(i)), 47.5 + 10 * i, 60)
        s.commit()
    capsys.readouterr()
    assert main([*db, "cable", "generer", "demo", "P1", "--seulement-completer"]) == 0
    assert "laissée" in capsys.readouterr().out
    assert main([*db, "cable", "generer", "demo", "P1", "--pages", "1", "--article", "acme:CBL-7G0.75-NR"]) == 0
    assert "=A1+S01-W1 créé (acme:CBL-7G0.75-NR) : 2 connexion(s), trait sur =A1+S01/1" in capsys.readouterr().out
    assert main([*db, "cable", "generer", "demo", "P1"]) == 0
    assert "aucune connexion à câbler" in capsys.readouterr().out
    assert main([*db, "cable", "regler", "demo", "P1", "--section-alternative", "18 AWG", "--", "-W1"]) == 0
    assert "section alternative 18 AWG ; généré automatiquement" in capsys.readouterr().out
    assert main([*db, "cable", "regler", "demo", "P1", "--conducteur", "1", "--section-alternative", "20", "--", "-W1"]) == 0
    assert "-W1:1 : section alternative 20 AWG" in capsys.readouterr().out
    assert main([*db, "cable", "supprimer-automatiques", "demo", "P1"]) == 0
    assert "1 câble(s) automatique(s) supprimé(s) : =A1+S01-W1" in capsys.readouterr().out
