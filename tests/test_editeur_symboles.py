"""Éditeur de symboles (E-05-035, E-05-039, E-05-044, E-05-052) : dessin d'un symbole lu en formes et réécrit en SVG
(`bibliotheque.dessin_symbole` : ligne, rectangle, cercle, ellipse, arc, polyligne, courbe de Bézier, texte), dessin
propre à une variante et image des contacts écrits et relus de même, symboles de `symboles/editeur.yaml` qui l'emportent sur ceux d'un autre fichier
(`bibliotheque.lecture`), écriture dans le profil et rechargement (`depot_symboles`), API et éditeur. Le symbole
enregistré se pose et se raccorde. SQLite et PostgreSQL (`url_base`)."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from tableau.bibliotheque.dessin_symbole import (
    ErreurDessin,
    boite_englobante,
    ecrire_dessin,
    lire_dessin,
    symbole_yaml,
)
from tableau.bibliotheque.lecture import lire_bibliotheque
from tableau.bibliotheque.svg import contenu_sur
from tableau.profil import ErreurProfil

from .conftest import PROFIL_DEMO

EDITEUR = PROFIL_DEMO.parents[1] / "src" / "tableau" / "editeur"
SYMBOLES = Path("bibliotheque") / "symboles.yaml"
FICHIER = Path("bibliotheque") / "symboles" / "editeur.yaml"

DESSIN = {"boite": [0, 0, 10, 20], "formes": [
    {"type": "ligne", "x1": 5, "y1": 0, "x2": 5, "y2": 5, "attrs": {}},
    {"type": "cercle", "cx": 5, "cy": 10, "r": 5, "attrs": {"fill": "none"}},
    {"type": "arc", "cx": 5, "cy": 10, "r": 2.5, "a1": 180, "a2": 0, "attrs": {"fill": "none"}},
    {"type": "polyligne", "points": [[2.5, 12.5], [5, 10], [7.5, 12.5]], "ferme": False, "attrs": {"fill": "none"}},
    {"type": "texte", "x": 11, "y": 11, "texte": "H<1>", "taille": 2.5, "attrs": {}},
    {"type": "ligne", "x1": 5, "y1": 15, "x2": 5, "y2": 20, "attrs": {}},
]}
LAMPE = {"code": "lampe-essai", "definition": "voyant", "nom": {"fr": "Lampe d'essai", "de": "Prüflampe", "en": "Test lamp"},
         "ref_iec60617": "S00965", "variantes": ["A", "C"],
         "ports": [{"nom": "X1", "x": 5, "y": 0, "direction": "haut", "point": "X1"},
                   {"nom": "X2", "x": 5, "y": 20, "direction": "bas", "point": "X2"}]}


# --- dessin : SVG ↔ formes ---------------------------------------------------------------------------------------


def test_chaque_symbole_de_demonstration_se_lit_en_formes_et_se_reecrit():
    """Aucun symbole du profil de démonstration ne garde d'élément `brut` ; réécrit, il a le même cadre et se relit
    à l'identique (les tracés deviennent des arcs dans le sens des aiguilles ou des polylignes : même dessin)."""
    biblio = lire_bibliotheque(PROFIL_DEMO).bibliotheque
    assert len(biblio.symboles) > 20
    for s in biblio.symboles:
        d = lire_dessin(s.geometrie)
        assert d["formes"] and all(f["type"] != "brut" for f in d["formes"]), s.code
        ecrit = ecrire_dessin(d)
        assert lire_dessin(ecrit) == d, s.code
        assert ecrit.startswith('<svg xmlns="http://www.w3.org/2000/svg" viewBox="') and "\n" not in ecrit
        assert ecrire_dessin(lire_dessin(ecrit)) == ecrit, s.code  # stable dès la première écriture
        if "<path" not in s.geometrie:
            assert contenu_sur(ecrit) == contenu_sur(s.geometrie), s.code  # élément pour élément


def test_formes_ecrites_au_format_de_la_bibliotheque():
    svg = ecrire_dessin(DESSIN)
    assert svg == (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 20"><line x1="5" y1="0" x2="5" y2="5"/>'
        '<circle cx="5" cy="10" r="5" fill="none"/><path d="M2.5 10 A2.5 2.5 0 0 1 7.5 10" fill="none"/>'
        '<polyline points="2.5,12.5 5,10 7.5,12.5" fill="none"/><text x="11" y="11" font-size="2.5">H&lt;1&gt;</text>'
        '<line x1="5" y1="15" x2="5" y2="20"/></svg>')
    relu = lire_dessin(svg)
    assert relu == {"boite": [0, 0, 10, 20], "formes": DESSIN["formes"]}
    # sans cadre : la boîte englobante des formes et des ports
    sans = ecrire_dessin({"formes": DESSIN["formes"][:2]}, [{"x": 5, "y": 20}])
    assert 'viewBox="0 0 10 20"' in sans
    assert boite_englobante([{"type": "ligne", "x1": 0, "y1": 0, "x2": 0, "y2": 10}]) == [-0.5, 0, 1, 10]
    # arc de trois quarts de tour : drapeau « grand arc », toujours dans le sens des aiguilles
    arc = ecrire_dessin({"formes": [{"type": "arc", "cx": 0, "cy": 0, "r": 5, "a1": 0, "a2": 270}], "boite": [-5, -5, 10, 10]})
    assert '<path d="M5 0 A5 5 0 1 1 0 -5"/>' in arc and lire_dessin(arc)["formes"][0]["a2"] == 270
    assert boite_englobante(lire_dessin(arc)["formes"]) == [-5, -5, 10, 10]
    # arc écrit dans le sens trigonométrique (sweep 0) : le même arc, lu de l'autre bout
    f = lire_dessin('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 5 5"><path d="M0.5 1 A2 2 0 0 0 4.5 1"/></svg>')["formes"][0]
    assert (f["type"], f["cx"], f["cy"], f["r"], f["a1"], f["a2"]) == ("arc", 2.5, 1, 2, 0, 180)


def test_ellipse_et_courbe_libre_aller_retour():
    """Une ellipse et un tracé de Bézier se lisent en formes (plus en élément gardé tel quel) et se réécrivent."""
    source = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 12 6"><ellipse cx="6" cy="3" rx="4" ry="2" fill="none"/>'
              '<path d="M0 0 C1 1 2 2 3 3"/><path d="M0 0 Q5 10 10 0 L10 5 Z" stroke-dasharray="2 1"/></svg>')
    d = lire_dessin(source)
    assert d["formes"] == [
        {"type": "ellipse", "cx": 6, "cy": 3, "rx": 4, "ry": 2, "attrs": {"fill": "none"}},
        {"type": "courbe", "depart": [0, 0], "segments": [[[1, 1], [2, 2], [3, 3]]], "ferme": False, "attrs": {}},
        {"type": "courbe", "depart": [0, 0], "segments": [[[5, 10], [10, 0]], [[10, 5]]], "ferme": True,
         "attrs": {"stroke-dasharray": "2 1"}}]
    ecrit = ecrire_dessin(d)
    assert ecrit == source and lire_dessin(ecrit) == d  # à l'identique, dès la première écriture
    # tracé relatif, raccourcis H, V, S (cubique lisse) et T (quadratique lisse) : ramenés à L, Q, C en absolu
    relatif = lire_dessin('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 12 6">'
                          '<path d="m1 1 q2 0 2 2 t2 2 h3 v-1 c1 0 1 1 2 1 s1 1 2 0 z"/></svg>')["formes"][0]
    assert relatif == {"type": "courbe", "depart": [1, 1], "ferme": True, "attrs": {}, "segments": [
        [[3, 1], [3, 3]], [[3, 5], [5, 5]], [[8, 5]], [[8, 4]], [[9, 4], [9, 5], [10, 5]], [[11, 5], [11, 6], [12, 5]]]}
    reecrit = ecrire_dessin({"formes": [relatif], "boite": [0, 0, 12, 6]})
    assert '<path d="M1 1 Q3 1 3 3 Q3 5 5 5 L8 5 L8 4 C9 4 9 5 10 5 C11 5 11 6 12 5 Z"/>' in reecrit
    assert lire_dessin(reecrit)["formes"] == [relatif]
    # que des segments droits : une polyligne, comme avant (aussi en relatif)
    assert lire_dessin('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 5 5"><path d="m0 0 h5 v5 z"/></svg>')["formes"] == [
        {"type": "polyligne", "points": [[0, 0], [5, 0], [5, 5]], "ferme": True, "attrs": {}}]
    # boîte englobante : celle de la courbe (ses extrêmes), pas celle de ses points de contrôle
    cubique = {"type": "courbe", "depart": [0, 0], "segments": [[[0, 10], [10, 10], [10, 0]]], "ferme": False}
    assert boite_englobante([cubique]) == [0, 0, 10, 7.5]
    assert boite_englobante([{"type": "courbe", "depart": [0, 0], "segments": [[[5, 10], [10, 0]]], "ferme": False}]) == [0, 0, 10, 5]
    assert boite_englobante([{"type": "ellipse", "cx": 0, "cy": 0, "rx": 4, "ry": 2}]) == [-4, -2, 8, 4]
    assert 'viewBox="0 0 10 7.5"' in ecrire_dessin({"formes": [cubique]})


def test_ce_que_l_editeur_ne_sait_pas_redessiner_est_garde_tel_quel():
    source = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><g transform="rotate(45)"><line x1="0" y1="0" x2="5" y2="5"/></g>'
              '<rect x="0" y="0" width="5" height="5" rx="1"/><path d="M0 0 L1 1 A1 1 0 0 1 3 3"/><path d="M0 0 L1 1 M2 2 L3 3"/>'
              '<ellipse cx="1" cy="1" rx="2" ry="1" transform="rotate(30)"/>'
              '<line x1="0" y1="0" x2="1" y2="1" id="a"/><line x1="0" y1="0" x2="2" y2="2" stroke-width=".5"/></svg>')
    d = lire_dessin(source)
    assert [f["type"] for f in d["formes"]] == ["brut"] * 6 + ["ligne"]
    assert d["formes"][0]["svg"] == '<g transform="rotate(45)"><line x1="0" y1="0" x2="5" y2="5"/></g>'
    assert d["formes"][6]["attrs"] == {"stroke-width": ".5"}
    assert contenu_sur(ecrire_dessin(d)) == contenu_sur(source)
    # un dessin illisible se lit vide, comme le rendu
    assert lire_dessin("<svg") == {"formes": [], "boite": None} and lire_dessin(None)["formes"] == []
    # un élément brut reçu de l'éditeur repasse par la liste blanche : script et événement retirés
    piege = {"formes": [{"type": "brut", "svg": '<g onclick="x()"><script>alert(1)</script><line x1="0" y1="0" x2="1" y2="1"/></g>'}],
             "boite": [0, 0, 1, 1]}
    assert ecrire_dessin(piege).endswith('viewBox="0 0 1 1"><g><line x1="0" y1="0" x2="1" y2="1"/></g></svg>')


@pytest.mark.parametrize("dessin, attendu", [
    ({"formes": [{"type": "ligne", "x1": 0, "y1": 0, "x2": "x", "y2": 1}]}, "nombre invalide"),
    ({"formes": [{"type": "ligne", "x1": 0, "y1": 0, "x2": 0, "y2": 0}]}, "longueur nulle"),
    ({"formes": [{"type": "cercle", "cx": 0, "cy": 0, "r": 0}]}, "nombre invalide"),
    ({"formes": [{"type": "ellipse", "cx": 0, "cy": 0, "rx": 2, "ry": 0}]}, "ellipse.ry"),
    ({"formes": [{"type": "courbe", "depart": [0, 0], "segments": []}]}, "segments"),
    ({"formes": [{"type": "courbe", "depart": [0, 0], "segments": [[[1, 1], [2, 2], [3, 3], [4, 4]]]}]}, "segments"),
    ({"formes": [{"type": "courbe", "depart": [0, 0], "segments": [[[1, "x"]]]}]}, "courbe.y"),
    ({"formes": [{"type": "courbe", "depart": [1, 1], "segments": [[[1, 1], [1, 1]]]}]}, "longueur nulle"),
    ({"formes": [{"type": "rectangle", "x": 0, "y": 0, "l": 1e9, "h": 1}]}, "hors limites"),
    ({"formes": [{"type": "inconnue"}]}, "forme 1 refusée"),
    ({"formes": [{"type": "ligne", "x1": 0, "y1": 0, "x2": 1, "y2": 1, "attrs": {"onclick": "x()"}}]}, "attribut 'onclick'"),
    ({"formes": [{"type": "ligne", "x1": 0, "y1": 0, "x2": 1, "y2": 1, "attrs": {"fill": "url(http://x)"}}]}, "attribut 'fill'"),
    ({"formes": [{"type": "texte", "x": 0, "y": 0, "texte": " "}]}, "texte"),
    ({"formes": [{"type": "brut", "svg": "<g>"}]}, "svg"),
    ({"formes": [{"type": "brut", "svg": "<!DOCTYPE x><g/>"}]}, "svg"),
    ({"formes": [], "boite": [0, 0, 0, 5]}, "cadre du symbole"),
    ({"formes": "x"}, "liste de formes"),
])
def test_dessin_refuse(dessin, attendu):
    with pytest.raises(ErreurDessin, match=re.escape(attendu)):
        ecrire_dessin(dessin)


def test_forme_yaml_dans_l_ordre_des_fichiers_ecrits_a_la_main():
    biblio = lire_bibliotheque(PROFIL_DEMO).bibliotheque
    source = yaml.safe_load((PROFIL_DEMO / SYMBOLES).read_text(encoding="utf-8"))["symboles"]
    par_code = {s["code"]: s for s in source}
    for s in biblio.symboles:
        if s.code not in par_code:
            continue
        forme = symbole_yaml(s)
        assert list(forme)[:2] == ["code", "definition"] and "origine" not in forme
        attendu = {k: v for k, v in par_code[s.code].items() if not (k == "grille" and v == 2.5)}
        assert forme == attendu, s.code


# --- lecture -----------------------------------------------------------------------------------------------------


def _ecrire_fichier(dossier: Path, symboles: list[dict]) -> None:
    (dossier / FICHIER).parent.mkdir(parents=True, exist_ok=True)
    (dossier / FICHIER).write_text(yaml.safe_dump({"symboles": symboles}, allow_unicode=True, sort_keys=False), encoding="utf-8")


def test_lecture_le_symbole_de_l_editeur_remplace_celui_d_un_autre_fichier(copie_demo):
    avant = lire_bibliotheque(copie_demo)
    original = next(s for s in avant.bibliotheque.symboles if s.code == "bobine")
    bobine = {**symbole_yaml(original), "nom": {"fr": "Bobine maison"}}
    _ecrire_fichier(copie_demo, [bobine, {**LAMPE, "geometrie": ecrire_dessin(DESSIN)}])
    lu = lire_bibliotheque(copie_demo)
    codes = [s.code for s in lu.bibliotheque.symboles]
    assert codes == [s.code for s in avant.bibliotheque.symboles] + ["lampe-essai"]  # même place, le nouveau à la fin
    assert next(s for s in lu.bibliotheque.symboles if s.code == "bobine").nom == {"fr": "Bobine maison"}
    r = lu.surcharges_symboles["bobine"]
    assert r.original == original and r.origine.name == "symboles.yaml" and set(lu.surcharges_symboles) == {"bobine"}
    assert lu.origines["symboles bobine"].name == "symboles.yaml"  # l'origine reste le fichier d'origine
    assert lu.origines["symboles lampe-essai"] == copie_demo / FICHIER
    assert lu.empreinte != avant.empreinte
    # ailleurs, deux symboles de même code restent une erreur du contrôle
    from tableau.bibliotheque.controle import verifier_bibliotheque

    _ecrire_fichier(copie_demo, [bobine, bobine])
    doublons = [c for c in verifier_bibliotheque(lire_bibliotheque(copie_demo).bibliotheque) if "en double" in c.message]
    assert doublons
    _ecrire_fichier(copie_demo, [{"code": "x"}])
    with pytest.raises(ErreurProfil, match="symboles/editeur.yaml"):
        lire_bibliotheque(copie_demo)


# --- API ---------------------------------------------------------------------------------------------------------


@pytest.fixture
def api(fabrique, url_base, tmp_path):
    """Profil de démonstration copié, projet P1 avec une page de schéma."""
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session
    from tableau.db.depot_projets import creer_projet
    from tableau.db.depot_schemas import creer_page

    from .test_projets import charger_demo
    from .test_schemas import DOC

    dossier = tmp_path / "profil"
    shutil.copytree(PROFIL_DEMO, dossier)
    with ouvrir_session(fabrique, "test") as s:
        charger_demo(s, dossier)
        p = creer_projet(s, "demo", "P1", "Projet un")
        page = creer_page(s, p, "21", "x", DOC)
        s.commit()
        ids = str(p.id), str(page.id)
    return TestClient(creer_app(url_base, acteur="DR", ecriture=True)), dossier, ids, url_base


def test_api_contexte_et_fiche(api):
    c, dossier, _, _ = api
    r = c.get("/profils/demo/editeur-symboles")
    assert r.status_code == 200, r.text
    ctx = r.json()
    assert ctx["ecriture_profil"] and ctx["raison"] is None and ctx["fichier"] == "bibliotheque/symboles/editeur.yaml"
    assert "fr" in ctx["langues"]
    voyant = next(d for d in ctx["definitions"] if d["code"] == "voyant")
    assert voyant["points"] == ["X1", "X2"]
    bobine = next(x for x in ctx["symboles"] if x["code"] == "bobine")
    assert (bobine["nature"], bobine["fichier"], bobine["definition"]) == ("fichier", "symboles.yaml", "bobine")
    assert bobine["apercu"]["boite"] == [0, 0, 10, 20] and bobine["apercu"]["contenu"].startswith("<line ")
    f = c.get("/profils/demo/editeur-symboles/symboles/inverseur").json()
    assert f["symbole"]["variantes"] == ["miroir"] and f["admises"] == list("ABCDEFGH")
    assert (f["nature"], f["fichier"], f["enregistrement"], f["original"]) == ("fichier", "symboles.yaml", "surcharge", None)
    assert f["dessin"]["boite"] == [-5, 0, 10, 20] and len(f["dessin"]["formes"]) == 5
    assert [p["nom"] for p in f["symbole"]["ports"]] == ["11", "12", "14"]
    r = c.get("/profils/demo/editeur-symboles/symboles/inconnu", headers={"Accept-Language": "de"})
    assert r.status_code == 404 and "unbekannt" in r.json()["detail"]
    assert c.get("/profils/inconnu/editeur-symboles").status_code == 404


def test_api_creer_un_symbole_qui_se_pose_et_se_raccorde(api):
    c, dossier, (projet, page), _ = api
    corps = {"symbole": LAMPE, "dessin": DESSIN}
    v = c.post("/profils/demo/editeur-symboles/valider", json=corps).json()
    assert v["valide"] and v["erreurs"] == [] and v["geometrie"] == ecrire_dessin(DESSIN)
    assert yaml.safe_load(v["yaml"])["symboles"][0]["code"] == "lampe-essai"
    assert not (dossier / FICHIER).exists()  # la validation n'écrit rien
    r = c.post("/profils/demo/editeur-symboles/symboles", json=corps)
    assert r.status_code == 200, r.text
    assert (r.json()["code"], r.json()["action"], r.json()["fichier"], r.json()["chargement"], r.json()["remplace"]) == (
        "lampe-essai", "ecrit", "bibliotheque/symboles/editeur.yaml", "chargee", False)
    texte = (dossier / FICHIER).read_text(encoding="utf-8")
    assert texte.startswith("# Symboles dessinés dans l'éditeur de symboles")
    ecrit = yaml.safe_load(texte)["symboles"]
    assert ecrit == [{"code": "lampe-essai", "definition": "voyant", "nom": LAMPE["nom"], "ref_iec60617": "S00965",
                      "variantes": ["A", "C"], "geometrie": ecrire_dessin(DESSIN), "ports": LAMPE["ports"]}]
    # relecture : le fichier se relit par la bibliothèque, le symbole s'ouvre à nouveau dans l'éditeur, à l'identique
    lu = lire_bibliotheque(dossier)
    assert lu.origines["symboles lampe-essai"] == dossier / FICHIER
    f = c.get("/profils/demo/editeur-symboles/symboles/lampe-essai").json()
    assert f["dessin"] == {"boite": [0, 0, 10, 20], "formes": DESSIN["formes"]} and f["admises"] == ["A", "C", "E", "G"]
    assert (f["nature"], f["fichier"], f["enregistrement"]) == ("editeur", "symboles/editeur.yaml", "editeur")
    assert f["symbole"]["ports"] == LAMPE["ports"] and f["symbole"]["nom"] == LAMPE["nom"]
    liste = c.get("/profils/demo/symboles").json()
    assert next(x for x in liste if x["code"] == "lampe-essai")["variantes"] == ["A", "C", "E", "G"]
    # il se pose (« symbole d'abord ») et ses points de connexion sont ceux dessinés
    pts = c.post(f"/pages/{page}/points_pose", json={"symbole": "lampe-essai", "variante": "A"})
    assert pts.status_code == 200 and len(pts.json()["points"]) == 2
    r = c.post(f"/pages/{page}/placements", json={"symbole": "lampe-essai", "x": 100, "y": 50})
    assert r.status_code == 200, r.text
    # une bobine posée juste dessous, ports face à face : la connexion se fait toute seule (X2 de la lampe ↔ A1)
    r = c.post(f"/pages/{page}/placements", json={"symbole": "bobine", "x": 100, "y": 80})
    assert r.status_code == 200, r.text
    connexions = c.get(f"/projets/{projet}/connexions").json()
    bouts = {(x["de"], x["vers"]) for x in connexions}
    assert any(a.endswith(":X2") and b.endswith(":A1") or a.endswith(":A1") and b.endswith(":X2") for a, b in bouts), bouts
    svg = c.get(f"/pages/{page}.svg").text
    assert '<circle cx="5" cy="10" r="5" fill="none"/>' in svg and "H&lt;1&gt;" in svg
    # enregistrer à nouveau : confirmation, puis remplacement (la version du symbole avance)
    r = c.post("/profils/demo/editeur-symboles/symboles", json=corps)
    assert r.status_code == 409 and r.json()["existe"] and "déjà dans" in r.json()["detail"]
    modifie = {**corps, "symbole": {**LAMPE, "nom": {"fr": "Lampe"}}, "remplacer": True}
    r = c.post("/profils/demo/editeur-symboles/symboles", json=modifie)
    assert r.status_code == 200 and r.json()["remplace"] and r.json()["action"] == "ecrit", r.text
    assert len(yaml.safe_load((dossier / FICHIER).read_text(encoding="utf-8"))["symboles"]) == 1
    assert next(x for x in c.get("/profils/demo/symboles").json() if x["code"] == "lampe-essai")["nom"] == {"fr": "Lampe"}
    # supprimer un symbole posé : à confirmer ; il reste en base pour le projet
    r = c.post("/profils/demo/editeur-symboles/supprimer", json={"code": "lampe-essai"})
    assert r.status_code == 409 and r.json()["utilise"] == ["P1"]
    r = c.post("/profils/demo/editeur-symboles/supprimer", json={"code": "lampe-essai", "confirmer": True})
    assert r.status_code == 200 and r.json()["action"] == "supprime" and r.json()["projets"] == ["P1"], r.text
    assert not (dossier / FICHIER).exists()
    assert c.get(f"/pages/{page}.svg").status_code == 200


DESSIN_C = {"formes": [
    {"type": "ellipse", "cx": -5, "cy": -10, "rx": 5, "ry": 4, "attrs": {"fill": "none"}},
    {"type": "courbe", "depart": [-8, -10], "segments": [[[-6, -13], [-4, -7], [-2, -10]]], "ferme": False, "attrs": {"fill": "none"}},
    {"type": "ligne", "x1": -5, "y1": 0, "x2": -5, "y2": -6, "attrs": {}},
    {"type": "ligne", "x1": -5, "y1": -14, "x2": -5, "y2": -20, "attrs": {}},
]}
IMAGE = {"boite": [0, 0, 5, 2.5], "formes": [{"type": "ligne", "x1": 0, "y1": 1.25, "x2": 5, "y2": 1.25, "attrs": {}}]}


def test_api_dessin_propre_a_une_variante_ecrit_relu_et_rendu(api):
    """E-05-052 : le dessin propre à une variante (`dessins`), son point de transformation et l'image des contacts
    s'écrivent en formes, se relisent en formes et se voient sur la page ; sans dessin propre, la variante reste le
    dessin de base tourné."""
    c, dossier, (projet, page), _ = api
    lampe = {**LAMPE, "transformations": {"C": [0, -20]}}
    corps = {"symbole": lampe, "dessin": DESSIN, "dessins": {"C": DESSIN_C}, "image_contacts": IMAGE}
    v = c.post("/profils/demo/editeur-symboles/valider", json=corps).json()
    assert v["valide"] and v["erreurs"] == [], v
    r = c.post("/profils/demo/editeur-symboles/symboles", json=corps)
    assert r.status_code == 200, r.text
    ecrit = yaml.safe_load((dossier / FICHIER).read_text(encoding="utf-8"))["symboles"][0]
    # sans cadre donné : la boîte des formes et des ports orientés par la variante (C : tournée de 180°)
    svg_c = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="-10 -20 10 20"><ellipse cx="-5" cy="-10" rx="5" ry="4" fill="none"/>'
             '<path d="M-8 -10 C-6 -13 -4 -7 -2 -10" fill="none"/><line x1="-5" y1="0" x2="-5" y2="-6"/>'
             '<line x1="-5" y1="-14" x2="-5" y2="-20"/></svg>')
    assert ecrit["dessins"] == {"C": svg_c} and ecrit["transformations"] == {"C": [0, -20]}
    assert ecrit["image_contacts"] == '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 5 2.5"><line x1="0" y1="1.25" x2="5" y2="1.25"/></svg>'
    assert list(ecrit) == ["code", "definition", "nom", "ref_iec60617", "variantes", "geometrie", "dessins", "transformations",
                           "image_contacts", "ports"]
    # relu par la bibliothèque et par l'éditeur : les mêmes formes
    assert next(s for s in lire_bibliotheque(dossier).bibliotheque.symboles if s.code == "lampe-essai").dessins == {"C": svg_c}
    f = c.get("/profils/demo/editeur-symboles/symboles/lampe-essai").json()
    assert f["dessins"] == {"C": {"boite": [-10, -20, 10, 20], "formes": DESSIN_C["formes"]}}
    assert f["image_contacts"] == IMAGE and f["dessin"]["formes"] == DESSIN["formes"]
    assert f["symbole"]["transformations"] == {"C": [0, -20]} and f["symbole"]["dessins"] == {"C": svg_c}
    # rendu : la variante C montre son dessin propre, posé sans rotation ; la variante A le dessin de base
    r = c.post(f"/pages/{page}/placements", json={"symbole": "lampe-essai", "x": 100, "y": 100, "variante": "C"})
    assert r.status_code == 200, r.text
    r = c.post(f"/pages/{page}/placements", json={"symbole": "lampe-essai", "x": 150, "y": 50})
    assert r.status_code == 200, r.text
    svg = c.get(f"/pages/{page}.svg").text
    assert '<g class="sym" transform="translate(100 100)"><ellipse cx="-5" cy="-10" rx="5" ry="4" fill="none"/>' in svg
    assert '<path d="M-8 -10 C-6 -13 -4 -7 -2 -10" fill="none"/>' in svg
    assert '<g class="sym" transform="translate(150 50)"><line x1="5" y1="0" x2="5" y2="5"/><circle cx="5" cy="10" r="5" fill="none"/>' in svg
    # les ports de la variante C sont ceux du symbole, orientés : X1 (5 ; 0) passe en (95 ; 100)
    pts = c.post(f"/pages/{page}/points_pose", json={"symbole": "lampe-essai", "variante": "C"}).json()["points"]
    assert sorted((p["x"], p["y"]) for p in pts) == [(-5, -20), (-5, 0)], pts
    # retirer le dessin propre (`null`) : la variante redevient le dessin de base tourné
    sans = {"symbole": {**lampe, "dessins": {"C": svg_c}}, "dessin": DESSIN, "dessins": {"C": None}, "remplacer": True}
    r = c.post("/profils/demo/editeur-symboles/symboles", json=sans)
    assert r.status_code == 200, r.text
    ecrit = yaml.safe_load((dossier / FICHIER).read_text(encoding="utf-8"))["symboles"][0]
    assert "dessins" not in ecrit and "image_contacts" not in ecrit and ecrit["transformations"] == {"C": [0, -20]}
    f = c.get("/profils/demo/editeur-symboles/symboles/lampe-essai").json()
    assert f["dessins"] == {} and f["image_contacts"] is None
    svg = c.get(f"/pages/{page}.svg").text
    assert '<g class="sym" transform="translate(100 100) rotate(180)"><line x1="5" y1="0" x2="5" y2="5"/>' in svg
    # refus : variante non admise (contrôle de la bibliothèque), dessin propre à la variante A, lettre inconnue, forme refusée
    v = c.post("/profils/demo/editeur-symboles/valider", json={**corps, "dessins": {"B": DESSIN_C}}).json()
    assert not v["valide"] and any("variante B, non admise" in e for e in v["erreurs"]), v
    v = c.post("/profils/demo/editeur-symboles/valider", json={**corps, "dessins": {"A": DESSIN_C}}).json()
    assert not v["valide"] and any("variante A" in e for e in v["erreurs"]), v
    v = c.post("/profils/demo/editeur-symboles/valider", json={**corps, "dessins": {"Z": DESSIN_C}}).json()
    assert not v["valide"] and "dessins.Z" in v["erreurs"][0]
    v = c.post("/profils/demo/editeur-symboles/valider",
               json={**corps, "dessins": {"C": {"formes": [{"type": "ellipse", "cx": 0, "cy": 0, "rx": 0, "ry": 1}]}}}).json()
    assert not v["valide"] and v["erreurs"][0].startswith("C : ") and "ellipse.rx" in v["erreurs"][0]
    v = c.post("/profils/demo/editeur-symboles/valider", json={**corps, "symbole": {**lampe, "transformations": {"B": [1, 1]}}}).json()
    assert not v["valide"] and "transformations" in v["erreurs"][0]


def test_api_modifier_un_symbole_d_un_autre_fichier_puis_revenir_a_l_original(api):
    c, dossier, _, _ = api
    avant = (dossier / SYMBOLES).read_bytes()
    f = c.get("/profils/demo/editeur-symboles/symboles/bobine").json()
    dessin = {**f["dessin"], "formes": [*f["dessin"]["formes"], {"type": "ligne", "x1": 0, "y1": 15, "x2": 10, "y2": 5, "attrs": {}}]}
    corps = {"symbole": {**f["symbole"], "nom": {**f["symbole"]["nom"], "fr": "Bobine barrée"}}, "dessin": dessin}
    r = c.post("/profils/demo/editeur-symboles/symboles", json=corps)
    assert r.status_code == 409 and r.json()["existe"] and "jamais réécrit" in r.json()["detail"]
    r = c.post("/profils/demo/editeur-symboles/symboles", json={**corps, "remplacer": True})
    assert r.status_code == 200 and r.json()["action"] == "surcharge", r.text
    assert (dossier / SYMBOLES).read_bytes() == avant  # jamais réécrit
    f = c.get("/profils/demo/editeur-symboles/symboles/bobine").json()
    assert (f["nature"], f["fichier"], f["original"]) == ("surcharge", "symboles.yaml", "symboles.yaml")
    assert len(f["dessin"]["formes"]) == 4 and f["symbole"]["nom"]["fr"] == "Bobine barrée"
    assert next(x for x in c.get("/profils/demo/editeur-symboles").json()["symboles"] if x["code"] == "bobine")["nature"] == "surcharge"
    r = c.post("/profils/demo/editeur-symboles/symboles", json=corps)
    assert r.status_code == 409 and "déjà remplacé" in r.json()["detail"]
    # revenir à l'original : le symbole de symboles.yaml reprend effet, editeur.yaml (vide) disparaît
    r = c.post("/profils/demo/editeur-symboles/supprimer", json={"code": "bobine"})
    assert r.status_code == 200 and r.json()["action"] == "original", r.text
    assert not (dossier / FICHIER).exists()
    f = c.get("/profils/demo/editeur-symboles/symboles/bobine").json()
    assert f["nature"] == "fichier" and len(f["dessin"]["formes"]) == 3 and f["symbole"]["nom"]["fr"] == "Bobine"
    # un symbole d'un autre fichier ne se supprime pas d'ici
    r = c.post("/profils/demo/editeur-symboles/supprimer", json={"code": "bobine"})
    assert r.status_code == 422 and "jamais réécrit" in r.json()["detail"]
    r = c.post("/profils/demo/editeur-symboles/supprimer", json={"code": "inconnu"})
    assert r.status_code == 422 and "inconnu" in r.json()["detail"]


def test_api_refus(api, fabrique):
    c, dossier, _, url = api
    # symbole invalide : champ et raison ; dessin refusé
    v = c.post("/profils/demo/editeur-symboles/valider", json={"symbole": {**LAMPE, "code": "Pas Un Code"}, "dessin": DESSIN}).json()
    assert not v["valide"] and "symbole invalide, code" in v["erreurs"][0]
    v = c.post("/profils/demo/editeur-symboles/valider",
               json={"symbole": LAMPE, "dessin": {"formes": [{"type": "cercle", "cx": 0, "cy": 0, "r": -1}]}}).json()
    assert not v["valide"] and "cercle.r" in v["erreurs"][0]
    r = c.post("/profils/demo/editeur-symboles/symboles", json={"symbole": LAMPE})  # ni dessin ni géométrie
    assert r.status_code == 422 and "geometrie" in r.json()["detail"]
    # contrôles de la bibliothèque : port sur un point logique absent, ports superposés, port hors grille
    faux = {**LAMPE, "ports": [{"nom": "X1", "x": 5, "y": 0, "direction": "haut", "point": "A1"},
                               {"nom": "X2", "x": 5, "y": 0, "direction": "bas", "point": "X2"}]}
    v = c.post("/profils/demo/editeur-symboles/valider", json={"symbole": faux, "dessin": DESSIN}).json()
    assert not v["valide"] and any("'A1' absent" in e for e in v["erreurs"]) and any("au même endroit" in e for e in v["erreurs"])
    hors = {**LAMPE, "ports": [{**LAMPE["ports"][0], "x": 4.2}, LAMPE["ports"][1]]}
    v = c.post("/profils/demo/editeur-symboles/valider", json={"symbole": hors, "dessin": DESSIN}).json()
    assert v["valide"] and any("hors grille" in a for a in v["avertissements"])
    # l'écriture d'un symbole que la bibliothèque refuse : fichier remis en l'état, rien de chargé
    r = c.post("/profils/demo/editeur-symboles/symboles", json={"symbole": faux, "dessin": DESSIN})
    assert r.status_code == 422, r.text
    assert not (dossier / FICHIER).exists()
    assert all(x["code"] != "lampe-essai" for x in c.get("/profils/demo/symboles").json())
    r = c.post("/profils/demo/editeur-symboles/symboles", json={"symbole": {**LAMPE, "definition": "inconnue"}, "dessin": DESSIN})
    assert r.status_code == 422 and not (dossier / FICHIER).exists()
    # éditeur en lecture seule : 403 ; profil sans dossier inscriptible : refus clair, le contexte le dit
    from fastapi.testclient import TestClient

    from tableau.api import creer_app

    lecture = TestClient(creer_app(url))
    assert lecture.post("/profils/demo/editeur-symboles/symboles", json={"symbole": LAMPE, "dessin": DESSIN}).status_code == 403
    assert lecture.get("/profils/demo/editeur-symboles").status_code == 200
    shutil.move(dossier, dossier.with_name("ailleurs"))
    ctx = c.get("/profils/demo/editeur-symboles").json()
    assert not ctx["ecriture_profil"] and "lecture seule" in ctx["raison"]
    assert all(x["nature"] == "base" and x["fichier"] is None for x in ctx["symboles"])
    f = c.get("/profils/demo/editeur-symboles/symboles/bobine").json()  # la fiche de la base
    assert f["nature"] == "base" and len(f["dessin"]["formes"]) == 3 and len(f["symbole"]["ports"]) == 2
    r = c.post("/profils/demo/editeur-symboles/symboles", json={"symbole": LAMPE, "dessin": DESSIN})
    assert r.status_code == 422 and "lecture seule" in r.json()["detail"]


# --- éditeur -----------------------------------------------------------------------------------------------------


def _js(nom: str = "editeur.js") -> str:
    return (EDITEUR / nom).read_text(encoding="utf-8")


def test_editeur_de_symboles_dans_le_menu_outils_par_le_registre():
    js = _js()
    assert 'editeur_symboles: { cle: "a_editeur_symboles", faire: () => ouvrirEditeurSymboles() },' in js
    outils = next(l for l in js.splitlines() if l.lstrip().startswith('{ cle: "menu_outils"'))
    assert '"editeur_symboles"' in outils
    for texte in ("Éditeur de symboles…", "Symboleditor…", "Symbol editor…"):
        assert texte in js
    assert 'await import("./symboles.js")' in js and "etat.editeurSymboles?.retraduireSymboles?.(langue)" in js
    assert '<dialog id="editeur-symboles" class="atelier symboles"></dialog>' in (EDITEUR / "index.html").read_text(encoding="utf-8")
    assert '"editeur-symboles": "04-symboles-et-appareils#editeur-de-symboles"' in js  # touche F1 : le guide


def test_editeur_de_symboles_textes_en_trois_langues_registre_et_menus():
    js = _js("symboles.js")
    bloc = js[js.index("const TEXTES = {"):js.index("\n};\n", js.index("const TEXTES = {"))]
    i, j = bloc.index("\n  de: {"), bloc.index("\n  en: {")
    cles = [set(re.findall(r'(?:^|[\s{,])(\w+): "', x)) for x in (bloc[:i], bloc[i:j], bloc[j:])]
    assert cles[0] == cles[1] == cles[2] and len(cles[0]) > 80
    utilisees = set(re.findall(r'\bts\("(\w+)"', js))
    assert utilisees - cles[0] == set()
    for prefixe in re.findall(r'ts\(`(\w+)_\$\{', js):
        assert any(c.startswith(prefixe + "_") for c in cles[0]), prefixe
    assert not re.search(r"\b(prompt|confirm|alert)\(", js)
    assert "ß" not in bloc[i:j]
    # registre d'actions unique : menus, barre d'outils, menus contextuels et clavier le lisent
    registre = js[js.index("const ACTIONS = {"):js.index("\n};\n", js.index("const ACTIONS = {"))]
    actions = set(re.findall(r"^  (\w+): \{", registre, flags=re.M))
    assert {"nouveau", "enregistrer", "annuler", "retablir", "supprimer", "outil_ligne", "outil_rectangle", "outil_cercle",
            "outil_ellipse", "outil_arc", "outil_polyligne", "outil_courbe", "outil_texte", "outil_port", "ajuster", "fermer",
            "vue_contacts", "dessin_propre", "dessin_derive"} <= actions
    assert "...Object.fromEntries(LETTRES.map((l) => [`vue_${l}`, " in registre  # variante montrée : une action par lettre
    actions |= {f"vue_{lettre}" for lettre in "ABCDEFGH"}
    for cle in re.findall(r'cle: "(\w+)"', registre):
        assert cle in cles[0], cle
    cites = set(re.findall(r'"(\w+)"', js[js.index("const MENUS = ["):js.index("\n];\n", js.index("const MENUS = ["))]))
    cites |= set(re.findall(r'"(\w+)"', js[js.index("const BARRE = ["):js.index("\n];\n", js.index("const BARRE = ["))]))
    assert cites - actions - cles[0] - {"|"} == set(), cites - actions - cles[0]
    # menus de l'éditeur (un seul composant, `ouvrirMenu`), barre de menus de la fenêtre, clic droit et Maj+F10
    for role in ('role: "menubar"', "S.ouvrirMenu(", "contexte: true", '"contextmenu"', "F10", "barre-menus-fenetre"):
        assert role in js, role
    # chaque type de forme du serveur a son outil ou son libellé
    from tableau.bibliotheque.dessin_symbole import TYPES

    for t in TYPES:
        assert f"f_{t}" in cles[0], t
        if t != "brut":
            assert f'case "{t}": return sv(' in js or f'case "{t}": {{' in js, t  # chaque forme se dessine
    # indicateur « Modifié » : comparé à l'empreinte de l'état enregistré, pas un drapeau levé à la première modification
    assert "S.modifie = empreinte() !== S.reference;" in js and js.count("S.reference = empreinte();") == 2
    assert "majModifie();" in js[js.index("function rafraichir()"):js.index("function afficherBarres()")]
    assert not re.search(r"function restaurer\(.*?S\.modifie = true", js, flags=re.S)


def _node(tmp_path, script: str):
    """Résultat JSON de `script` (module ES) qui importe l'éditeur de symboles sous le nom `E`."""
    module = tmp_path / "symboles.mjs"
    shutil.copy(EDITEUR / "symboles.js", module)
    r = subprocess.run(["node", "--input-type=module", "-e", f'import {{ _essai as E }} from "{module.as_uri()}";\n{script}'],
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@pytest.mark.skipif(shutil.which("node") is None, reason="node absent")
def test_editeur_variante_sans_dessin_propre_comme_le_rendu(tmp_path):
    """Le dessin de base que l'éditeur montre pour une variante (et dont part un dessin propre) est celui du rendu :
    mêmes points que `geometrie.transformer`, pour les huit variantes ; l'arc garde son sens, l'ellipse ses axes."""
    from tableau.bibliotheque.dessin_symbole import boite_englobante, normaliser_forme
    from tableau.schemas.geometrie import VARIANTES, transformer

    formes = [
        {"type": "ligne", "x1": 1, "y1": 2, "x2": 6, "y2": 3, "attrs": {}},
        {"type": "rectangle", "x": 1, "y": 2, "l": 4, "h": 7, "attrs": {"fill": "none"}},
        {"type": "ellipse", "cx": 3, "cy": 1, "rx": 4, "ry": 2, "attrs": {}},
        {"type": "arc", "cx": 2, "cy": 5, "r": 3, "a1": 0, "a2": 90, "attrs": {}},
        {"type": "polyligne", "points": [[0, 0], [2, 5], [4, 1]], "ferme": False, "attrs": {}},
        {"type": "courbe", "depart": [0, 0], "segments": [[[0, 10], [10, 10], [10, 0]], [[12, 3], [14, 0]], [[15, 1]]], "ferme": False, "attrs": {}},
        {"type": "texte", "x": 3, "y": 4, "texte": "K", "taille": 2.5, "attrs": {}},
    ]
    lu = _node(tmp_path, f"""const formes = {json.dumps(formes)};
console.log(JSON.stringify(Object.fromEntries("ABCDEFGH".split("").map((l) => [l, E.transformerFormes(formes, l)]))));""")
    for lettre, (rotation, miroir) in VARIANTES.items():
        t = lambda x, y: list(transformer(x, y, 0, 0, rotation, miroir))  # noqa: E731, B023
        ligne, rect, ellipse, arc, poly, courbe, texte = lu[lettre]
        assert [ligne["x1"], ligne["y1"]] == t(1, 2) and [ligne["x2"], ligne["y2"]] == t(6, 3), lettre
        (xa, ya), (xb, yb) = t(1, 2), t(5, 9)
        assert [rect["x"], rect["y"], rect["l"], rect["h"]] == [min(xa, xb), min(ya, yb), abs(xb - xa), abs(yb - ya)], lettre
        assert [ellipse["cx"], ellipse["cy"]] == t(3, 1), lettre
        assert (ellipse["rx"], ellipse["ry"]) == ((2, 4) if rotation in (90, 270) else (4, 2)), lettre
        assert poly["points"] == [t(0, 0), t(2, 5), t(4, 1)] and courbe["depart"] == t(0, 0), lettre
        assert courbe["segments"] == [[t(0, 10), t(10, 10), t(10, 0)], [t(12, 3), t(14, 0)], [t(15, 1)]], lettre
        assert [texte["x"], texte["y"]] == t(3, 4) and texte["texte"] == "K", lettre
        assert texte["attrs"] == ({"text-anchor": "end"} if miroir else {}), lettre
        # l'arc couvre le même quart de cercle : ses bouts sont ceux de l'arc de base, orientés, et sa boîte aussi
        assert [arc["cx"], arc["cy"]] == t(2, 5) and (arc["a2"] - arc["a1"]) % 360 == 90, lettre
        base = boite_englobante([formes[3]])
        x0, y0, x1, y1 = *t(base[0], base[1]), *t(base[0] + base[2], base[1] + base[3])
        attendu = [min(x0, x1), min(y0, y1), abs(x1 - x0), abs(y1 - y0)]
        assert boite_englobante([arc]) == pytest.approx(attendu), lettre
        for f in lu[lettre]:  # chaque forme transformée est admise par le serveur
            normaliser_forme(f)
    assert lu["A"] == formes


@pytest.mark.skipif(shutil.which("node") is None, reason="node absent")
def test_editeur_courbe_lisse_et_boite_comme_le_serveur(tmp_path):
    """L'outil courbe donne des cubiques qui passent par les points cliqués ; la boîte de l'éditeur est celle du serveur."""
    from tableau.bibliotheque.dessin_symbole import normaliser_forme, points_courbe

    lu = _node(tmp_path, """const ouverte = E.courbeLisse([[0, 0], [5, 5], [10, 0]], false, { fill: "none" });
const fermee = E.courbeLisse([[0, 0], [5, 5], [10, 0]], true, {});
const droite = E.courbeLisse([[0, 0], [9, 3]], false, {});
console.log(JSON.stringify({ ouverte, fermee, droite, points: E.pointsCourbe(ouverte) }));""")
    ouverte, fermee, droite = lu["ouverte"], lu["fermee"], lu["droite"]
    assert ouverte["type"] == "courbe" and ouverte["depart"] == [0, 0] and not ouverte["ferme"] and ouverte["attrs"] == {"fill": "none"}
    assert [len(sg) for sg in ouverte["segments"]] == [3, 3] and [sg[-1] for sg in ouverte["segments"]] == [[5, 5], [10, 0]]
    assert ouverte["segments"][0][1] == [3.333, 5] and ouverte["segments"][1][0] == [6.667, 5]  # tangente horizontale au sommet
    assert fermee["ferme"] and [sg[-1] for sg in fermee["segments"]] == [[5, 5], [10, 0], [0, 0]]
    assert droite["segments"] == [[[3, 1], [6, 2], [9, 3]]]
    for f in (ouverte, fermee, droite):
        normaliser_forme(f)
    plat = lambda pts: [v for q in sorted(map(tuple, pts)) for v in q]  # noqa: E731
    assert plat(lu["points"]) == pytest.approx(plat(points_courbe(ouverte)))
