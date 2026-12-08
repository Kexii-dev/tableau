"""Pose « symbole d'abord » (E-04-001, E-04-076, E-05-011, E-05-012, E-25-032) : poser un symbole sans appareil crée la
fonction et l'appareil, avec le repère de la numérotation en ligne, comme EPLAN (`tableau.db.depot_pose`)."""

from __future__ import annotations

import pytest
import yaml
from fastapi.testclient import TestClient

from tableau.constats import texte_erreur
from tableau.db.base import ouvrir_session
from tableau.db.depot import ErreurDepot
from tableau.db.depot_pose import apercu_symbole, lettre_pour_definition, poser_symbole, proposer_repere
from tableau.db.depot_projets import ajouter_appareil, creer_projet
from tableau.db.depot_schemas import creer_page, placer

from .test_projets import charger_demo
from .test_schemas import DOC, S01


@pytest.fixture
def projet(session, copie_demo):
    charger_demo(session, copie_demo)
    p = creer_projet(session, "demo", "P1", "Projet un")
    ajouter_appareil(session, p, identifiant="-K1", structure=S01, article="volta:RL-24-1W")
    return p


def _ap(projet, repere):
    return next(a for a in projet.appareils if a.repere == repere)


def test_poser_un_symbole_cree_fonction_et_appareil(session, projet):
    page = creer_page(session, projet, "21", "x", DOC)
    # Numérotation en ligne : lettre de la définition (bobine : articles « relais » → K), numéro suivant dans la
    # structure de la page (=A1+S01 a déjà -K1).
    prop = proposer_repere(session, page, "bobine", x=100, y=50)
    assert (prop.repere, prop.identifiant, prop.structure, prop.lettre) == ("=A1+S01-K2", "-K2", "=A1+S01", "K")
    p = poser_symbole(session, page, 100, 50, "bobine", texte="Pompe 1")
    f = p.fonction
    assert f.appareil.repere == "=A1+S01-K2" and not f.appareil.repere_manuel
    assert f.definition.code == "bobine" and f.est_principale and p.symbole.code == "bobine" and p.principal
    assert f.libelle == {projet.langue: "Pompe 1"}
    # Pose en série : chaque pose prend le repère suivant.
    assert poser_symbole(session, page, 140, 50, "bobine").fonction.appareil.identifiant == "-K3"
    assert proposer_repere(session, page, "bobine").identifiant == "-K4"
    # Repère saisi, différent de la proposition : posé à la main (gardé par la numérotation d'ensemble).
    ap = poser_symbole(session, page, 180, 50, "bobine", repere="-K10").fonction.appareil
    assert ap.repere == "=A1+S01-K10" and ap.repere_manuel
    # Voyant : lettre H (articles « voyant »).
    assert poser_symbole(session, page, 220, 50, "voyant").fonction.appareil.identifiant == "-H1"


def test_repere_existant_ajoute_la_fonction(session, projet):
    page = creer_page(session, projet, "21", "x", DOC)
    k1 = _ap(projet, "=A1+S01-K1")
    nb = len(k1.fonctions)
    # -K1 a un article (relais) : sa bobine non représentée est reprise, pas une nouvelle fonction.
    p = poser_symbole(session, page, 100, 50, "bobine", repere="-K1")
    assert p.fonction.appareil is k1 and p.fonction.gabarit is not None and len(k1.fonctions) == nb
    # Contact du modèle de fonctions de l'article : repris aussi ; quand il n'en reste plus, une fonction auxiliaire.
    contacts = [f for f in k1.fonctions if f.definition and f.definition.code in ("contact_no", "contact_inverseur")]
    assert contacts
    d = contacts[0].definition.code
    symbole = "contact_no" if d == "contact_no" else "inverseur"
    for i, _ in enumerate(contacts):
        assert poser_symbole(session, page, 140 + 20 * i, 50, symbole, repere="=A1+S01-K1").fonction.appareil is k1
    p = poser_symbole(session, page, 300, 50, "contact_no", repere="-K1")
    assert p.fonction.appareil is k1 and p.fonction.gabarit is None and not p.fonction.est_principale
    # Un article ne se pose pas sur un appareil existant.
    with pytest.raises(ErreurDepot, match="existe déjà"):
        poser_symbole(session, page, 300, 100, article="volta:RL-24-1W", repere="-K1")


def test_poser_un_article(session, projet):
    page = creer_page(session, projet, "21", "x", DOC)
    p = poser_symbole(session, page, 100, 50, article="volta:RL-24-1W")
    ap = p.fonction.appareil
    assert ap.identifiant == "-K2" and p.fonction.est_principale and p.fonction.articles
    assert p.fonction.definition.code == "bobine"
    # Article et symbole : la fonction de l'article que le symbole représente.
    p = poser_symbole(session, page, 140, 50, "contact_no", article="volta:RL-24-1W")
    assert p.fonction.appareil.identifiant == "-K3" and p.fonction.definition.code == "contact_no"


def test_lettre_inconnue_et_refus(session, projet, monkeypatch):
    page = creer_page(session, projet, "21", "x", DOC)
    import tableau.db.depot_pose as dpo

    monkeypatch.setattr(dpo, "lettre_pour_definition", lambda *a: None)
    with pytest.raises(ErreurDepot) as exc:
        poser_symbole(session, page, 100, 50, "bobine")
    assert "lettre de classe inconnue pour la définition bobine" in str(exc.value)
    assert "Kennbuchstabe" in texte_erreur(exc.value, "de")
    assert poser_symbole(session, page, 100, 50, "bobine", lettre="K").fonction.appareil.identifiant == "-K2"
    assert poser_symbole(session, page, 140, 50, "bobine", repere="K7").fonction.appareil.repere == "=A1+S01-K7"
    with pytest.raises(ErreurDepot, match="symbole inconnu"):
        poser_symbole(session, page, 100, 50, "nimporte")
    with pytest.raises(ErreurDepot, match="donner le symbole"):
        poser_symbole(session, page, 100, 50)
    # Symbole d'une autre bibliothèque que celle de la page (unifilaire) : refusé, rien n'est créé (une seule écriture).
    uni = creer_page(session, projet, "22", "u", DOC, "unifilaire")
    with pytest.raises(ErreurDepot):
        poser_symbole(session, uni, 100, 50, "bobine")


def test_lettre_par_definition_et_numero_marque(session, copie_demo):
    lettres = copie_demo / "standard" / "lettres.yaml"
    d = yaml.safe_load(lettres.read_text())
    for l in d["lettres"]:
        if l["lettre"] == "Q":
            l["definitions"] = ["bobine"]
    lettres.write_text(yaml.safe_dump(d, allow_unicode=True))
    reperage = copie_demo / "standard" / "reperage.yaml"
    r = yaml.safe_load(reperage.read_text())
    r["numerotation_reperes"]["a_la_pose"] = "marque"
    reperage.write_text(yaml.safe_dump(r, allow_unicode=True))
    charger_demo(session, copie_demo)
    p = creer_projet(session, "demo", "P1", "Projet un")
    page = creer_page(session, p, "21", "x", DOC)
    from tableau.db.bibliotheque import DefinitionFonction

    bobine = session.query(DefinitionFonction).filter_by(code="bobine").one()
    assert lettre_pour_definition(session, p, bobine) == "Q"  # la table des lettres l'emporte sur les articles
    ap = poser_symbole(session, page, 100, 50, "bobine").fonction.appareil
    assert ap.identifiant == "-?Q1" and not ap.repere_manuel


def test_apercu_sans_repere(session, projet):
    page = creer_page(session, projet, "21", "x", DOC)
    p = apercu_symbole(session, page, 100, 100, "contact_no", variante="B")
    assert p.symbole.code == "contact_no" and p.rotation == 270


def test_chemin_appareil_d_abord_intact(session, projet):
    page = creer_page(session, projet, "21", "x", DOC)
    k1 = _ap(projet, "=A1+S01-K1")
    p = placer(session, page, next(f for f in k1.fonctions if f.nom == "bobine"), 100, 50)
    assert p.fonction.appareil is k1


# --- API et ligne de commande -----------------------------------------------------------------------------------


@pytest.fixture
def base(fabrique, url_base, copie_demo):
    with ouvrir_session(fabrique, "test") as s:
        charger_demo(s, copie_demo)
        p = creer_projet(s, "demo", "P1", "Projet un")
        ajouter_appareil(s, p, identifiant="-K1", structure=S01, article="volta:RL-24-1W")
        page = creer_page(s, p, "21", "x", DOC)
        s.commit()
        return url_base, str(p.id), str(page.id)


def test_api(base):
    from tableau.api import creer_app

    url, projet, page = base
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    r = c.get(f"/pages/{page}/repere_propose", params={"symbole": "bobine", "x": 100, "y": 50})
    assert r.status_code == 200 and r.json()["repere"] == "=A1+S01-K2" and r.json()["lettre"] == "K"
    # Points de connexion de l'aperçu, sans rien écrire.
    r = c.post(f"/pages/{page}/points_pose", json={"symbole": "bobine", "variante": "A"})
    assert r.status_code == 200 and len(r.json()["points"]) == 2
    c.headers.update({"X-Tableau-Annulable": "1"})
    r = c.post(f"/pages/{page}/placements", json={"symbole": "bobine", "x": 100, "y": 50, "texte": "Pompe"})
    assert r.status_code == 200, r.text
    appareils = {a["repere"] for a in c.get(f"/projets/{projet}/schema").json()["appareils"]}
    assert "=A1+S01-K2" in appareils
    # Une seule opération : Ctrl+Z retire symbole, fonction et appareil.
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    appareils = {a["repere"] for a in c.get(f"/projets/{projet}/schema").json()["appareils"]}
    assert "=A1+S01-K2" not in appareils
    r = c.post(f"/pages/{page}/placements", json={"symbole": "contact_no", "x": 100, "y": 50, "repere": "-K1"})
    assert r.status_code == 200
    r = c.post(f"/pages/{page}/placements", json={"symbole": "inconnu", "x": 100, "y": 50},
               headers={"Accept-Language": "de"})
    assert r.status_code == 422 and "Symbol unbekannt" in r.json()["detail"]
    # Lecture seule : refusé.
    assert TestClient(creer_app(url)).post(f"/pages/{page}/placements", json={"symbole": "bobine", "x": 1, "y": 1}).status_code == 403


def test_cli(base, capsys):
    from tableau.cli import main

    url, _, _ = base
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "symbole", "placer", "demo", "P1", "21", "100", "50", "--symbole", "bobine", "--texte", "Pompe"]) == 0
    assert "=A1+S01-K2" in capsys.readouterr().out
    assert main([*db, "symbole", "placer", "demo", "P1", "21", "140", "50", "--symbole", "bobine"]) == 0
    assert "=A1+S01-K3" in capsys.readouterr().out
    assert main([*db, "symbole", "placer", "demo", "P1", "21", "180", "50", "=A1+S01-K3", "--symbole", "contact_no"]) == 0
    assert "=A1+S01-K3" in capsys.readouterr().out
    assert main([*db, "symbole", "placer", "demo", "P1", "21", "220", "50", "--article", "volta:RL-24-1W"]) == 0
    assert "=A1+S01-K4" in capsys.readouterr().out
    # Chemin appareil d'abord : inchangé.
    assert main([*db, "symbole", "placer", "demo", "P1", "21", "260", "50", "=A1+S01-K1"]) == 0
    assert main([*db, "symbole", "placer", "demo", "P1", "21", "300", "50"]) == 1


# --- éditeur : centre d'insertion, pose en série ----------------------------------------------------------------


def test_editeur_centre_d_insertion_et_pose_en_serie():
    from .test_editeur_recette import EDITEUR, _js

    html, js = (EDITEUR / "index.html").read_text(encoding="utf-8"), _js()
    # Quatrième onglet du panneau gauche (§ 3 de la refonte), ARIA comme les autres.
    assert 'role="tab" id="onglet-insertion" data-onglet="insertion" aria-controls="volet-insertion"' in html
    assert 'id="volet-insertion" class="volet" role="tabpanel" aria-labelledby="onglet-insertion"' in html
    for i in ("ci-filtre", "ci-genre", "ci-categorie", "ci-liste"):
        assert f'id="{i}"' in html, i
    assert 'const ONGLETS = ["projet", "navigateurs", "macros", "insertion", "resultats"];' in js
    # Registre d'actions et menu Insertion.
    assert "inserer_symbole: { cle: \"a_inserer_symbole\"" in js and "centre_insertion: { cle: \"a_centre_insertion\"" in js
    assert '"inserer_symbole", "centre_insertion", "nouvel_appareil", "macro"] }' in js
    # Clic sur la page : propriétés (repère proposé), pose sans fonction, l'outil reste armé (pas de retour à la sélection).
    pose = js[js.index("async function poserNouveau"):js.index("const MEMO_FAVORIS")]
    assert "/repere_propose?" in pose and "/placements`, \"POST\"" in pose and 'choisirOutil("selection")' not in pose
    appui = js[js.index("    case \"placer\":"):js.index("    case \"boite_noire\": {")]
    assert appui.index("etat.fonction?.nouveau") < appui.index('choisirOutil("selection")')
    # Aperçu (points de connexion) sans fonction : symbole ou article seulement.
    assert "f.nouveau ? { variante: etat.variante, ...corpsNouveau(f) }" in js
