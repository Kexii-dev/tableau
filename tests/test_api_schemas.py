"""API des pages et de l'éditeur (écriture sur option)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from tableau.api import creer_app
from tableau.db.base import ouvrir_session
from tableau.db.depot_projets import (
    ajouter_appareil,
    ajouter_bornes,
    creer_projet,
    repere_structure,
)
from tableau.droits import TOUS

from .test_projets import charger_demo


@pytest.fixture
def base(fabrique, url_base):
    """Base du test (SQLite, et PostgreSQL avec TABLEAU_TEST_PG_URL), sans rejouer les migrations (revue du 21/11 b,
    n° 32) : P1 avec -G1, -K1, -X1."""
    url = url_base
    with ouvrir_session(fabrique, "test") as s:
        charger_demo(s)
        p = creer_projet(s, "demo", "P1", "Projet un")
        ajouter_appareil(s, p, identifiant="-G1", structure="=A1+S01", article="volta:PS-24-5")
        ajouter_appareil(s, p, identifiant="-K1", structure="=A1+S01", article="volta:RL-24-1W")
        ajouter_bornes(s, ajouter_appareil(s, p, identifiant="-X1", structure="=A1+S01"), "acme:TB-2.5-GR", 2)
        repere_structure(s, p, "+", "S00")  # ordre 1, après S01
        repere_structure(s, p, "#", "LIBRE")
        s.commit()
        return url, str(p.id)


def test_lecture_seule_refuse_l_ecriture(base):
    url, projet = base
    c = TestClient(creer_app(url))
    assert c.get("/config").json() == {"ecriture": False, "acteur": None, "gestion_droits": False,
                                      "utilisateur": None, "droits": [], "portees": []}
    assert c.post(f"/projets/{projet}/pages", json={"numero": "21"}).status_code == 403
    assert c.get("/editeur/").status_code == 200 and "editeur.js" in c.get("/editeur/").text
    schema = c.get(f"/projets/{projet}/schema").json()
    assert schema["projet"]["cartouches"] == ["a3-paysage"] and schema["pages"] == []
    assert [a["repere"] for a in schema["appareils"]] == ["=A1+S01-G1", "=A1+S01-K1", "=A1+S01-X1"]
    # Structures dans l'ordre des aspects, puis de l'ordre du repère, puis du code.
    assert [x["texte"] for x in schema["structures"]] == ["=A1", "+S01", "+S00", "#LIBRE"]
    assert c.get(f"/projets/{projet}/connexions").json() == []
    assert c.get("/projets/inconnu/schema").status_code == 404



def test_definition_de_potentiel_creee_avec_couleur_et_section(base):
    """La fenêtre de pose d'une définition de potentiel montre couleur et section (comme la modification) :
    l'API les enregistre à la création, relues par le navigateur des potentiels."""
    url, projet = base
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    page = c.post(f"/projets/{projet}/pages", json={"numero": "21", "structure": "=A1+S01&EFS"}).json()["id"]
    fn = {(a["repere"], f["nom"], f["designation"]): f for a in c.get(f"/projets/{projet}/schema").json()["appareils"]
          for f in a["fonctions"]}
    c.post(f"/pages/{page}/placements", json={"fonction": fn[("=A1+S01-G1", "sortie", None)]["id"], "x": 30, "y": 40})
    c.post(f"/pages/{page}/placements", json={"fonction": fn[("=A1+S01-K1", "bobine", None)]["id"], "x": 30, "y": 80})
    r = c.post(f"/pages/{page}/definitions", json={"x": 35, "y": 60, "nom": "24V", "tension": "+24VDC", "nature": "DC",
                                                  "role": "plus", "couleur": "OG", "section": "2.5"})
    assert r.status_code == 200
    p = next(x for x in c.get(f"/projets/{projet}/potentiels").json() if x["nom"] == "24V")
    assert (p["tension"], p["nature"], p["role"], p["couleur"], p["section"]) == ("+24VDC", "DC", "plus", "OG", 2.5)
    assert c.post(f"/pages/{page}/definitions", json={"x": 35, "y": 65, "couleur": "XX"}).status_code == 422

def test_edition_d_une_page(base):
    url, projet = base
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    assert c.get("/config").json() == {"ecriture": True, "acteur": "DR", "gestion_droits": False,
                                      "utilisateur": None, "droits": sorted(TOUS), "portees": []}
    page = c.post(f"/projets/{projet}/pages", json={"numero": "21", "nom": "Alimentation", "structure": "=A1+S01&EFS"}).json()["id"]
    r = c.post(f"/projets/{projet}/pages", json={"numero": "21", "structure": "=A1+S01&EFS"})
    assert r.status_code == 422 and "déjà présente" in r.json()["detail"]
    schema = c.get(f"/projets/{projet}/schema").json()
    assert [(p["nom_complet"], p["rang"]) for p in schema["pages"]] == [("=A1+S01&EFS/21", [1, 1])]
    fn = {(a["repere"], f["nom"], f["designation"]): f for a in schema["appareils"] for f in a["fonctions"]}
    assert [s["code"] for s in fn[("=A1+S01-K1", "contact", None)]["symboles"]] == ["inverseur"]

    g1 = c.post(f"/pages/{page}/placements", json={"fonction": fn[("=A1+S01-G1", "sortie", None)]["id"], "x": 30, "y": 40}).json()["id"]
    k1 = c.post(f"/pages/{page}/placements", json={"fonction": fn[("=A1+S01-K1", "bobine", None)]["id"], "x": 30, "y": 80}).json()["id"]
    # + (35, 55) bas face à A1 (35, 80) haut : une liaison par autoconnecting.
    connexions = c.get(f"/projets/{projet}/connexions").json()
    for x in connexions:  # champs du navigateur des connexions
        assert x.pop("pages") and x.pop("cible") and x.pop("numero_potentiel") == 1 and x.pop("definitions") == []
        assert (x.pop("de_appareil"), x.pop("vers_appareil")) == ("=A1+S01-G1", "=A1+S01-K1")  # vue arbre
    assert connexions == [
        {"numero": None, "potentiel": "P1", "type": "liaison", "de": "=A1+S01-G1:+", "vers": "=A1+S01-K1:A1", "couleur": None,
         "section": None, "type_conducteur": None, "section_alternative": None, "cable": None, "conducteur": None, "longueur": None, "chemin": None,
         "routage": None, "barre": None, "pont": None, "d_office": False, "garder_fil": False}]
    assert c.post(f"/pages/{page}/placements", json={"fonction": fn[("=A1+S01-G1", "sortie", None)]["id"], "x": "?", "y": 0}).status_code == 422

    # - (45, 55) bas vers A2 (35, 100) bas par deux angles.
    a1 = c.post(f"/pages/{page}/liaisons", json={"type": "angle", "x": 45, "y": 105, "rotation": 180}).json()["id"]
    a2 = c.post(f"/pages/{page}/liaisons", json={"type": "angle", "x": 35, "y": 105, "rotation": 270}).json()["id"]
    assert c.post(f"/pages/{page}/liaisons", json={"type": "croix", "x": 0, "y": 0}).status_code == 422
    d = c.post(f"/pages/{page}/definitions", json={"x": 35, "y": 60, "tension": "+24VDC", "nature": "DC", "role": "plus"})
    assert d.status_code == 200
    d = d.json()["id"]
    r = c.post(f"/pages/{page}/definitions", json={"x": 200, "y": 200, "tension": "+24VDC"})
    assert r.status_code == 422 and "liaison" in r.json()["detail"]
    dl = c.post(f"/pages/{page}/definitions_liaison", json={"x": 35, "y": 70, "numero": "101"}).json()["id"]
    # Un point de définition ne se déplace que le long d'une liaison, comme à la création.
    for chemin in (f"/definitions/{d}", f"/definitions_liaison/{dl}"):
        r = c.patch(chemin, json={"x": 200, "y": 200})
        assert r.status_code == 422 and "liaison" in r.json()["detail"]
    assert c.patch(f"/definitions/{d}", json={"y": 65}).status_code == 200
    assert c.patch(f"/definitions/{d}", json={"y": 60}).status_code == 200
    i = c.post(f"/pages/{page}/interruptions", json={"cle": "0V", "x": 200, "y": 50, "direction": "bas"}).json()["id"]
    o = c.post(f"/pages/{page}/objets", json={"type": "texte", "x": 20, "y": 20, "contenu": "Note"}).json()["id"]
    cadre = c.post(f"/pages/{page}/objets", json={"type": "cadre", "x": 300, "y": 20, "largeur": "60", "hauteur": 40}).json()["id"]
    r = c.post(f"/pages/{page}/objets", json={"type": "cadre", "x": 300, "y": 20, "largeur": "large"})
    assert r.status_code == 422 and "largeur" in r.json()["detail"]
    connexions = c.get(f"/projets/{projet}/connexions").json()
    assert {(x["potentiel"], x["de"], x["vers"], x["couleur"]) for x in connexions} == {
        ("+24VDC =A1+S01-G1", "=A1+S01-G1:+", "=A1+S01-K1:A1", "RD"), ("P2", "=A1+S01-G1:-", "=A1+S01-K1:A2", None)}
    # Numérotation des liaisons : la connexion du + porte déjà 101 (point manuel) ; celle du 0 V reçoit 1.
    assert {x["numero"] for x in connexions} == {"101", None}
    r = c.post(f"/projets/{projet}/numeroter-liaisons", json={"mode": "manquants"})
    assert r.status_code == 200 and [x["numero"] for x in r.json()["poses"]] == ["1"]
    assert c.post(f"/projets/{projet}/numeroter-liaisons", json={}).json()["poses"] == []
    auto = c.post(f"/projets/{projet}/numeroter-liaisons", json={"mode": "tout"}).json()["poses"]
    assert [x["numero"] for x in auto] == ["1"]
    assert c.post(f"/projets/{projet}/numeroter-liaisons", json={"mode": "rien"}).status_code == 422
    assert {x["numero"] for x in c.get(f"/projets/{projet}/connexions").json()} == {"101", "1"}
    assert 'data-automatique="true"' in c.get(f"/pages/{page}.svg").text

    # PATCH : déplacer, tourner, modifier une interruption ; DELETE d'un angle.
    assert c.delete(f"/liaisons/{a2}").status_code == 200
    assert c.patch(f"/placements/{k1}", json={"x": 120, "rotation": 90}).status_code == 200
    assert c.patch(f"/interruptions/{i}", json={"cle": "0VDC", "direction": "haut"}).status_code == 200
    assert c.patch(f"/interruptions/{i}", json={"direction": "nulle"}).status_code == 422
    assert c.patch(f"/placements/{k1}", json={"miroir": True}).status_code == 200  # miroir dérivé de A à D, comme EPLAN
    assert c.patch(f"/placements/{k1}", json={"miroir": False}).status_code == 200
    # Une page ne se déplace pas ; elle se renomme seulement (menu contextuel de l'arborescence, étape 5).
    assert c.patch(f"/pages/{page}", json={"x": 0}).status_code == 422
    svg = c.get(f"/pages/{page}.svg", params={"editeur": True})
    assert svg.headers["content-type"].startswith("image/svg") and "rotate(90)" in svg.text and ">0VDC<" in svg.text
    assert 'data-type="liaison"' in svg.text and "Note" in svg.text and 'data-port="A1"' in svg.text
    assert "data-port" not in c.get(f"/pages/{page}.svg").text
    # Position et orientation portées par le rendu : l'éditeur ne les déduit pas du dessin.
    assert f'data-id="{k1}" data-x="120" data-y="80" data-rotation="90" data-miroir="false"' in svg.text
    assert f'data-id="{a1}" data-x="45" data-y="105" data-rotation="180"' in svg.text
    assert f'data-id="{i}" data-x="200" data-y="50" data-direction="haut"' in svg.text
    assert f'data-id="{d}" data-x="35" data-y="60"' in svg.text and f'data-id="{dl}" data-x="35" data-y="70"' in svg.text
    assert f'data-id="{o}" data-x="20" data-y="20"' in svg.text
    assert f'data-id="{cadre}" data-x="300" data-y="20"' in svg.text and 'width="60" height="40"' in svg.text
    assert c.get(f"/projets/{projet}/connexions").json() == []  # la bobine a quitté l'aplomb de -G1

    # DELETE : une page non vide est refusée ; ses objets se suppriment un à un.
    r = c.delete(f"/pages/{page}")
    assert r.status_code == 422 and "non vide" in r.json()["detail"]
    for chemin in (f"/placements/{k1}", f"/placements/{g1}", f"/liaisons/{a1}", f"/interruptions/{i}"):
        assert c.delete(chemin).status_code == 200
    # Définitions et objets graphiques comptent aussi.
    for chemin in (f"/definitions/{d}", f"/definitions_liaison/{dl}", f"/definitions_liaison/{auto[0]['id']}", f"/objets/{o}",
                   f"/objets/{cadre}"):
        r = c.delete(f"/pages/{page}")
        assert r.status_code == 422 and "non vide" in r.json()["detail"]
        assert c.delete(chemin).status_code == 200
    assert c.delete(f"/placements/{k1}").status_code == 404
    assert c.delete(f"/inconnus/{k1}").status_code == 404
    assert c.delete(f"/pages/{page}").status_code == 200
    schema = c.get(f"/projets/{projet}/schema").json()
    assert schema["pages"] == [] and all(not f["placements"] for a in schema["appareils"] for f in a["fonctions"])

    # Bornes et appareils par l'API.
    x1 = next(a for a in schema["appareils"] if a["repere"] == "=A1+S01-X1")["id"]
    assert len(c.post(f"/appareils/{x1}/bornes", json={"article": "acme:TB-2.5-GR", "nombre": 3}).json()["ids"]) == 3
    assert c.post(f"/projets/{projet}/appareils", json={"structure": "=A1+S01", "article": "volta:RL-24-1W"}).status_code == 200
    reperes = [a["repere"] for a in c.get(f"/projets/{projet}/schema").json()["appareils"]]
    assert "=A1+S01-K2" in reperes
    assert c.post(f"/projets/{projet}/appareils", json={"identifiant": "21K5", "article": "volta:RL-24-1W"}).status_code == 422

    export = c.get("/profils/demo/projets/P1/exports/etiquettes-bornes", params={"structure": "+S01"})
    assert export.status_code == 200 and export.text.splitlines()[0].endswith("Largeur_mm") and len(export.text.splitlines()) == 6
