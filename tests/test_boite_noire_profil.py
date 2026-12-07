"""Boîte noire, points de connexion et écriture dans le profil, comme EPLAN : sens de reprise du repère GOST (depuis la
droite, le dessous) et « Nur aus Kästen » (fonction et cadre), symbole d'alimentation à deux « + » choisi d'office, macro
créée et article de câble confectionné écrits dans le dossier du profil puis rechargés (confirmation avant de
remplacer, droit `bibliotheque.ecrire`, profil en lecture seule ou publié modifié refusé) ; API, ligne de commande."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
import yaml
from fastapi.testclient import TestClient

from tableau.constats import texte_erreur
from tableau.db.acces import ErreurDroit, creer_utilisateur
from tableau.db.base import ouvrir_session
from tableau.db.depot import ErreurDepot
from tableau.db.depot_bibliotheque import macro_par_code
from tableau.db.depot_boites_noires import appareil_a_reprendre, poser_boite_noire, poser_symbole_sans_repere
from tableau.db.depot_ecriture_profil import ErreurExiste, ecrire_article_dans_profil, ecrire_macro_dans_profil
from tableau.db.depot_macros import creer_macro
from tableau.db.depot_projets import ajouter_appareil, creer_projet
from tableau.db.depot_schemas import calculer_schema, creer_page, placer, point_du_port

from .test_projets import charger_demo
from .test_schemas import DOC, S01


@pytest.fixture
def projet(session, copie_demo):
    charger_demo(session, copie_demo)
    p = creer_projet(session, "demo", "P1", "Projet un")
    ajouter_appareil(session, p, identifiant="-A9", structure=S01, lettre="A")
    ajouter_appareil(session, p, identifiant="-K1", structure=S01, article="volta:RL-24-1W")
    ajouter_appareil(session, p, identifiant="-G1", structure=S01, article="volta:PS-24-5")
    ajouter_appareil(session, p, identifiant="-G2", structure=S01, article="volta:PS-24-10-2X")
    return p


def _ap(projet, identifiant):
    return next(a for a in projet.appareils if a.identifiant == identifiant)


def _f(ap, nom):
    return next(f for f in ap.fonctions if f.nom == nom)


# --- 1. reprise du repère : GOST et « Nur aus Kästen » ----------------------------------------------------------


def test_reprise_depuis_la_droite_et_le_dessous(session, projet):
    page = creer_page(session, projet, "21", "x", DOC)
    k1 = _ap(projet, "-K1")
    placer(session, page, _f(k1, "bobine"), 200, 150)
    # IEC : rien à gauche ; GOST : le symbole à droite à la même hauteur, ou au-dessous à la même abscisse.
    assert appareil_a_reprendre(page, 140, 150) is None
    assert appareil_a_reprendre(page, 140, 150, "droite") is k1
    assert appareil_a_reprendre(page, 200, 100, "dessous") is k1 and appareil_a_reprendre(page, 200, 100, "dessus") is None
    p = poser_symbole_sans_repere(session, page, 140, 150, symbole="contact_no", nom="aux", direction="droite")
    assert p.fonction.appareil is k1
    with pytest.raises(ErreurDepot) as exc:
        poser_symbole_sans_repere(session, page, 140, 300, symbole="contact_no", direction="dessous")
    assert "au-dessous, à la même abscisse" in str(exc.value)
    assert "darunter, auf gleicher X-Position" in texte_erreur(exc.value, "de")
    with pytest.raises(ErreurDepot, match="gauche, dessus, droite, dessous"):
        appareil_a_reprendre(page, 0, 0, "travers")


def test_reprise_seulement_depuis_les_boites(session, projet):
    page = creer_page(session, projet, "21", "x", DOC)
    a9, k1 = _ap(projet, "-A9"), _ap(projet, "-K1")
    b = poser_boite_noire(session, page, a9.fonctions[0], 100, 140, largeur=80, hauteur=30, designations=["1"])
    placer(session, page, _f(k1, "bobine"), 120, 150)  # dans la boîte : -K1 y est imbriqué
    # Sans réglage : le symbole de la boîte à gauche ; « Nur aus Kästen » : la boîte elle-même.
    assert appareil_a_reprendre(page, 160, 150) is k1
    assert appareil_a_reprendre(page, 160, 150, boites_seulement=True) is a9
    # Hors d'une boîte : rien à reprendre, même avec un voisin à gauche.
    placer(session, page, _f(k1, "contact"), 40, 250)
    assert appareil_a_reprendre(page, 80, 250) is k1 and appareil_a_reprendre(page, 80, 250, boites_seulement=True) is None
    with pytest.raises(ErreurDepot) as exc:
        poser_symbole_sans_repere(session, page, 80, 250, symbole="contact_no", boites_seulement=True)
    assert "seulement depuis les boîtes" in str(exc.value) and "nur aus Kästen" in texte_erreur(exc.value, "de")
    assert b.fonction.appareil is a9


def test_reglage_du_cadre_gost_et_boites(session, copie_demo):
    """Les propriétés du cadre d'EPLAN (« Suchrichtung GOST-konform », « Nur aus Kästen ») : `reprise` du gabarit de
    cartouche du standard, pour toutes les pages de ce cadre."""
    f = copie_demo / "standard" / "cartouche.yaml"
    f.write_text(f.read_text(encoding="utf-8").replace(
        "    orientation: paysage\n", "    orientation: paysage\n    reprise: {gost: true}\n", 1), encoding="utf-8")
    charger_demo(session, copie_demo)
    p = creer_projet(session, "demo", "P1", "Projet un")
    k1 = ajouter_appareil(session, p, identifiant="-K1", structure=S01, article="volta:RL-24-1W")
    page = creer_page(session, p, "21", "x", DOC)
    placer(session, page, _f(k1, "bobine"), 200, 150)
    assert appareil_a_reprendre(page, 140, 150) is k1  # GOST : depuis la droite par défaut
    assert appareil_a_reprendre(page, 260, 150) is None and appareil_a_reprendre(page, 260, 150, "gauche") is k1
    assert appareil_a_reprendre(page, 200, 100) is None and appareil_a_reprendre(page, 200, 100, "dessous") is k1


def test_cadre_nur_aus_kaesten(session, copie_demo):
    f = copie_demo / "standard" / "cartouche.yaml"
    f.write_text(f.read_text(encoding="utf-8").replace(
        "    orientation: paysage\n", "    orientation: paysage\n    reprise: {boites_seulement: true}\n", 1), encoding="utf-8")
    charger_demo(session, copie_demo)
    p = creer_projet(session, "demo", "P1", "Projet un")
    k1 = ajouter_appareil(session, p, identifiant="-K1", structure=S01, article="volta:RL-24-1W")
    page = creer_page(session, p, "21", "x", DOC)
    placer(session, page, _f(k1, "bobine"), 100, 150)
    assert appareil_a_reprendre(page, 140, 150) is None
    assert appareil_a_reprendre(page, 140, 150, boites_seulement=False) is k1  # la fonction l'emporte sur le cadre


# --- 2. symbole à deux « + » ----------------------------------------------------------------------------------


def test_symbole_a_deux_plus_choisi_d_office(session, projet):
    page = creer_page(session, projet, "21", "x", DOC)
    g1, g2 = _ap(projet, "-G1"), _ap(projet, "-G2")
    p1 = placer(session, page, g1.fonctions[0], 40, 30)
    p2 = placer(session, page, g2.fonctions[0], 120, 30)
    # Comme la sélection de symboles d'EPLAN : le symbole dont les ports conviennent aux points de la fonction.
    assert (p1.symbole.code, p2.symbole.code) == ("alimentation-dc", "alimentation-dc-2x")
    points = [point_du_port(p2, port.nom) for port in p2.symbole.ports]
    assert [pt.marquage for pt in points] == ["+", "+", "-", "-"] and len({pt.id for pt in points}) == 4
    # Tous les points sont représentés par le symbole : quatre ports de connexion sur la page.
    sc = calculer_schema(session, projet)
    assert len([pt for pt in points if sc.representations.get(pt.fonction_id)]) == 4
    # Choisi à la main, le symbole simple reste possible (le second « + » n'est alors pas représenté).
    p3 = placer(session, creer_page(session, projet, "22", "y", DOC), g2.fonctions[0], 40, 30, symbole="alimentation-dc")
    assert [point_du_port(p3, port.nom).marquage for port in p3.symbole.ports] == ["+", "-"]


# --- 3. écriture dans le profil -------------------------------------------------------------------------------


def _bord(session, projet):
    from tableau.db.depot_macros import poser_bord_macro

    page = creer_page(session, projet, "21", "x", DOC)
    placer(session, page, _f(_ap(projet, "-K1"), "bobine"), 60, 50)
    return poser_bord_macro(session, page, 40, 30, 60, 60, "relais-cree", insertion=(60, 40))


def test_macro_ecrite_dans_le_profil_et_rechargee(session, projet, copie_demo):
    from tableau.db.depot_macros import creer_macro_depuis_bords

    _bord(session, projet)
    m = creer_macro_depuis_bords(session, projet, "relais-cree")
    r = ecrire_macro_dans_profil(session, projet.profil, m, projet="P1")
    fichier = copie_demo / "bibliotheque" / "macros" / "relais-cree.yaml"
    assert (r.fichier, r.relatif, r.remplace, r.chargement) == (fichier, "bibliotheque/macros/relais-cree.yaml", False, "chargee")
    texte = fichier.read_text(encoding="utf-8")
    assert texte.startswith("# Macro « relais-cree » créée depuis le projet P1 (« Makro erstellen » d'EPLAN).\n")
    assert yaml.safe_load(texte)["macros"][0]["code"] == "relais-cree"
    # Rechargée : la macro est dans la bibliothèque du profil en base, prête à l'insertion.
    assert macro_par_code(session, projet.profil, "relais-cree") is not None
    # Déjà écrite : refus sans confirmation, puis remplacée avec `remplacer`.
    with pytest.raises(ErreurExiste, match="confirmer pour la remplacer") as exc:
        ecrire_macro_dans_profil(session, projet.profil, {**m, "nom": {"fr": "autre"}})
    assert exc.value.fichier == "bibliotheque/macros/relais-cree.yaml"
    r = ecrire_macro_dans_profil(session, projet.profil, {**m, "nom": {"fr": "Relais créé"}}, remplacer=True)
    assert r.remplace and yaml.safe_load(fichier.read_text(encoding="utf-8"))["macros"][0]["nom"] == {"fr": "Relais créé"}
    # Une macro définie dans un fichier écrit à la main n'est jamais réécrite d'ici (ses commentaires restent).
    avant = (copie_demo / "bibliotheque" / "macros" / "depart-relais.yaml").read_text(encoding="utf-8")
    with pytest.raises(ErreurDepot, match="déjà définie dans bibliotheque/macros/depart-relais.yaml"):
        ecrire_macro_dans_profil(session, projet.profil, {**m, "code": "depart-relais"}, remplacer=True)
    assert (copie_demo / "bibliotheque" / "macros" / "depart-relais.yaml").read_text(encoding="utf-8") == avant
    with pytest.raises(ErreurDepot, match="invalide pour un nom de fichier"):
        ecrire_macro_dans_profil(session, projet.profil, {**m, "code": "../hors"})


def test_rechargement_refuse_remet_le_fichier(session, projet, copie_demo):
    m = {"code": "cassee", "type": "fenetre", "appareils": [{"identifiant": "-K1", "article": "zz:INCONNU"}],
         "variantes": [{"code": "A", "placements": [{"appareil": "-K1", "x": 0, "y": 0}]}]}
    with pytest.raises(ErreurDepot):
        ecrire_macro_dans_profil(session, projet.profil, m)
    assert not (copie_demo / "bibliotheque" / "macros" / "cassee.yaml").exists()


def test_profil_en_lecture_seule_ou_publie_modifie(session, projet, copie_demo):
    m = creer_macro(session, creer_page(session, projet, "21", "x", DOC), "vide", (0, 0, 10, 10))
    # Aucun dossier connu.
    dossier, projet.profil.dossier = projet.profil.dossier, None
    with pytest.raises(ErreurDepot, match="lecture seule : aucun dossier"):
        ecrire_macro_dans_profil(session, projet.profil, m)
    projet.profil.dossier = str(copie_demo / "absent")
    with pytest.raises(ErreurDepot, match="introuvable") as exc:
        ecrire_macro_dans_profil(session, projet.profil, m)
    assert str(copie_demo) not in texte_erreur(exc.value)  # refus montré aux clients de l'API : pas de chemin du serveur
    projet.profil.dossier = dossier
    # Dossier protégé en écriture sur le disque.
    biblio = copie_demo / "bibliotheque"
    mode = biblio.stat().st_mode
    biblio.chmod(0o555)
    try:
        if not os.access(biblio, os.W_OK):  # (inopérant sous root)
            with pytest.raises(ErreurDepot, match="protégé en écriture") as exc:
                ecrire_macro_dans_profil(session, projet.profil, m)
            assert "schreibgeschützt" in texte_erreur(exc.value, "de")
            assert str(copie_demo) not in texte_erreur(exc.value)
    finally:
        biblio.chmod(mode)
    # Version publiée dont le standard a changé sur le disque : elle ne se rechargerait plus.
    f = copie_demo / "standard" / "cartouche.yaml"
    f.write_text(f.read_text(encoding="utf-8").replace("orientation: paysage", "orientation: portrait", 1), encoding="utf-8")
    with pytest.raises(ErreurDepot, match="version 1 est publie et ses fichiers ont changé"):
        ecrire_macro_dans_profil(session, projet.profil, m)
    assert not (biblio / "macros" / "vide.yaml").exists()


def test_droit_bibliotheque_exige(session, projet, copie_demo):
    m = creer_macro(session, creer_page(session, projet, "21", "x", DOC), "vide", (0, 0, 10, 10))
    creer_utilisateur(session, "dr", "David R", "DR", roles=["administrateur"])
    creer_utilisateur(session, "pj", "Paul J", "PJ", roles=["projeteur"])
    session.flush()
    session.info["acteur"] = "pj"
    try:
        with pytest.raises(ErreurDroit, match="bibliotheque.ecrire"):
            ecrire_macro_dans_profil(session, projet.profil, m)
    finally:
        session.info["acteur"] = "dr"
    assert not (copie_demo / "bibliotheque" / "macros" / "vide.yaml").exists()


def test_article_de_cable_ecrit_dans_le_profil(session, copie_demo):
    from .test_cables import _scene
    from .test_cables_fiches_finitions import _fiches_croisees

    sc = _scene(session)
    charger_demo(session, copie_demo)  # même profil, dossier de la copie
    w6, _, _, _ = _fiches_croisees(sc, session)
    from tableau.db.depot_cables import article_depuis_cable

    a = article_depuis_cable(session, w6, "CBL-PROFIL")
    r = ecrire_article_dans_profil(session, w6.projet.profil, a)
    assert r.relatif == "bibliotheque/catalogues/articles-crees.yaml" and r.chargement == "chargee"
    from tableau.db.bibliotheque import Article

    assert session.query(Article).filter_by(reference="CBL-PROFIL").one().fiches
    with pytest.raises(ErreurExiste, match="article acme:CBL-PROFIL déjà dans bibliotheque/catalogues/articles-crees.yaml"):
        ecrire_article_dans_profil(session, w6.projet.profil, a)
    assert ecrire_article_dans_profil(session, w6.projet.profil, a, remplacer=True).remplace
    # Article d'un autre fichier du profil : jamais réécrit.
    with pytest.raises(ErreurDepot, match="jamais réécrit"):
        ecrire_article_dans_profil(session, w6.projet.profil, article_depuis_cable(session, w6, "CBL-4X0.5-CY"), remplacer=True)


# --- API et ligne de commande -----------------------------------------------------------------------------------


@pytest.fixture
def base(fabrique, url_base, copie_demo):
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        charger_demo(s, copie_demo)
        p = creer_projet(s, "demo", "P1", "Projet un")
        ajouter_appareil(s, p, identifiant="-K1", structure=S01, article="volta:RL-24-1W")
        a9 = ajouter_appareil(s, p, identifiant="-A9", structure=S01, lettre="A")
        b = _bord(s, p)
        boite = poser_boite_noire(s, b.page, a9.fonctions[0], 200, 150, designations=["1"])
        s.commit()
        return url, str(b.id), str(boite.id), str(b.page_id)


def test_api(base, copie_demo):
    from tableau.api import creer_app

    url, bord, boite, page = base
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    r = c.post(f"/bords_macro/{bord}/macro", json={})
    assert r.status_code == 200, r.text
    x = r.json()
    assert (x["fichier"], x["remplace"], x["chargement"]) == ("bibliotheque/macros/relais-cree.yaml", False, "chargee")
    assert "relais-cree" in [m["code"] for m in c.get("/profils/demo/macros").json()]
    r = c.post(f"/bords_macro/{bord}/macro", json={})
    assert r.status_code == 409 and r.json()["existe"] and r.json()["fichier"] == "bibliotheque/macros/relais-cree.yaml"
    r = c.post(f"/bords_macro/{bord}/macro", json={"remplacer": True}, headers={"Accept-Language": "de"})
    assert r.status_code == 200 and r.json()["remplace"]
    r = c.post(f"/boites_noires/{boite}/macro", json={"code": "boite-a9"})
    assert r.status_code == 200 and (copie_demo / "bibliotheque" / "macros" / "boite-a9.yaml").is_file()
    # Lecture seule : l'API en lecture refuse, le refus du profil est en clair.
    assert TestClient(creer_app(url)).post(f"/bords_macro/{bord}/macro", json={}).status_code == 403
    r = c.post(f"/pages/{page}/symboles_sans_repere", json={"x": 100, "y": 50, "symbole": "contact_no", "boites_seulement": True})
    assert r.status_code == 422 and "seulement depuis les boîtes" in r.json()["detail"]
    r = c.post(f"/pages/{page}/symboles_sans_repere", json={"x": 100, "y": 50, "symbole": "contact_no", "direction": "gauche"})
    assert r.status_code == 200, r.text


def test_cli(base, capsys, copie_demo):
    from tableau.cli import main

    url, _, _, _ = base
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "macro", "generer", "demo", "P1", "relais-cree", "--dans-profil"]) == 0
    sortie = capsys.readouterr().out
    assert "relais-cree.yaml (créée, bibliothèque chargee)" in sortie
    assert main([*db, "macro", "generer", "demo", "P1", "relais-cree", "--dans-profil"]) == 1
    assert "confirmer pour la remplacer" in capsys.readouterr().err
    assert main([*db, "macro", "generer", "demo", "P1", "relais-cree", "--dans-profil", "--remplacer"]) == 0
    assert "(remplacée" in capsys.readouterr().out
    assert main([*db, "macro", "creer", "demo", "P1", "21", "--zone", "40,30,100,90", "--code", "zone-k1", "--dans-profil"]) == 0
    assert Path(copie_demo / "bibliotheque" / "macros" / "zone-k1.yaml").is_file()
    assert main([*db, "symbole", "reprendre", "demo", "P1", "21", "100", "50", "--symbole", "contact_no", "--direction", "gauche"]) == 0
    assert "repère repris" in capsys.readouterr().out
    assert main([*db, "symbole", "reprendre", "demo", "P1", "21", "100", "300", "--symbole", "contact_no", "--boites-seulement"]) == 1
