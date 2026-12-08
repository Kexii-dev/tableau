"""Atelier d'articles (Outils › Atelier d'articles) : géométrie des gabarits et du profil dessiné (module pur
`tableau.bibliotheque.atelier`), glb relu par le lecteur sûr de la bibliothèque, écriture sûre dans le profil
(`depot_atelier`) et API (`api_atelier`), recette de l'éditeur (registre d'actions, textes fr/de/en). Exemples
génériques seulement (fabricant fictif)."""

from __future__ import annotations

import base64
import re
import shutil
from pathlib import Path

import pytest
import yaml

from tableau.bibliotheque import atelier
from tableau.bibliotheque.modeles_3d import boite, lire, matrice_modele

from .conftest import PROFIL_DEMO

EDITEUR = PROFIL_DEMO.parents[1] / "src" / "tableau" / "editeur"
DONNEES = Path(__file__).parent / "donnees"


# --- géométrie pure ---------------------------------------------------------------------------------------------


@pytest.mark.parametrize("code", sorted(atelier.GABARITS))
def test_chaque_gabarit_donne_un_glb_sur_aux_dimensions_de_l_article(code):
    """Le glb est relu par le lecteur sûr de la bibliothèque (aucune URI, accesseurs bornés) ; sa boîte englobante, en
    mm, est exactement le pavé de l'article (le contrôle `bibliotheque.modele_3d` reste muet) ; les points de
    raccordement sont dans le pavé."""
    r = atelier.dessiner(code)
    contenu = atelier.glb(r.corps, code)
    bmin, bmax = boite(lire(contenu, "glb"), matrice_modele(None, "glb", (0, 0, 0)))
    for i, cote in enumerate((r.largeur, r.hauteur, r.profondeur)):
        assert abs((bmax[i] - bmin[i]) - cote) < 0.05, (i, bmax[i] - bmin[i], cote)
    assert abs(bmax[2]) < 0.05 and abs(bmin[0]) < 0.05 and abs(bmin[1]) < 0.05  # face avant en z = 0, coin bas gauche
    for m, p in r.raccordements.items():
        assert 0 <= p["x"] <= r.largeur + 1e-6 and 0 <= p["y"] <= r.hauteur + 1e-6 and 0 <= p["z"] <= r.profondeur + 1e-6, m
    assert r.corps.sommets < atelier.SOMMETS_MAX


def test_borne_a_trois_conducteurs_comme_une_borne_de_passage_du_commerce():
    """Un point en haut (1), deux en bas (2, 3) : principale 1-2, auxiliaire 3 du même étage (comme EPLAN)."""
    r = atelier.dessiner("borne", {"largeur": 5.2, "hauteur": 59.2, "profondeur": 39.5, "points_haut": 1, "points_bas": 2})
    assert sorted(r.raccordements) == ["1", "2", "3"]
    assert r.raccordements["1"]["y"] == 59.2 and r.raccordements["2"]["y"] == r.raccordements["3"]["y"] == 0
    assert [f["nom"] for f in r.fonctions] == ["principale", "auxiliaire"]
    assert r.fonctions[0]["points"] == [{"marquage": "1", "rang": 0}, {"marquage": "2", "rang": 1}]
    assert r.fixation == "rail_din_35" and r.categorie == "borne/passage" and r.rail == pytest.approx(29.6)


def test_modulaire_un_pole_par_module_et_largeur_en_pas():
    r = atelier.dessiner("modulaire", {"modules": 3, "pas": "18", "hauteur": 90})
    assert (r.largeur, r.hauteur) == (54.0, 90.0)
    assert sorted(r.raccordements, key=int) == ["1", "2", "3", "4", "5", "6"]
    assert [f["principale"] for f in r.fonctions] == [True, False, False]
    assert r.categorie == "disjoncteur_modulaire"


def test_bouton_de_porte_et_presse_etoupe_portent_leur_decoupe():
    b = atelier.dessiner("bouton", {"blocs": 2})
    assert b.fixation == "porte" and b.percage["usinages"][0] == {"type": "decoupe_ronde", "diametre": 22.3, "x": 14.85, "y": 14.85}
    assert {"13", "14", "23", "24"} <= set(b.raccordements)
    p = atelier.dessiner("presse_etoupe", {"filetage": 20})
    assert p.percage["usinages"][0]["diametre"] == 20.5 and p.attributs["serrage"] == "6..12 mm"


def test_rail_et_goulotte_decrits_couches_avec_un_percage_repete():
    r = atelier.dessiner("rail", {"longueur": 500})
    assert (r.largeur, r.hauteur, r.profondeur, r.profil_couche) == (500, 35, 7.5, True)
    assert r.percage["usinages"][0]["pas"] == 250
    g = atelier.dessiner("goulotte", {"longueur": 300, "largeur": 40, "profondeur": 60})
    assert atelier.dimensions(g)["section_utile"] > 0


def test_parametres_controles():
    with pytest.raises(atelier.ErreurAtelier) as e:
        atelier.dessiner("borne", {"largeur": 0.5})
    assert "largeur" in str(e.value.args[0].texte())
    with pytest.raises(atelier.ErreurAtelier):
        atelier.dessiner("modulaire", {"type": "fusee"})
    with pytest.raises(atelier.ErreurAtelier):
        atelier.dessiner("inconnu")


def test_profil_dessine_controle_et_extrude():
    """Polygone simple de 3 à 200 sommets, ramené à (0, 0) ; un contour qui se croise ou plat est refusé ; le profil
    DIN par défaut (marches et encoche du rail) donne 17,5 × 85 × 69."""
    r = atelier.dessiner("profil", {"largeur": 17.5})
    assert (r.largeur, r.hauteur, r.profondeur) == (17.5, 85, 69) and len(r.profil) == 16
    decale = [(x + 10, y + 5) for x, y in [(0, 0), (40, 0), (40, 30), (20, 50), (0, 30)]]
    assert atelier.controler_profil(decale)[0] == (0, 0)
    with pytest.raises(atelier.ErreurAtelier):
        atelier.controler_profil([(0, 0), (10, 10), (10, 0), (0, 10)])  # nœud papillon
    with pytest.raises(atelier.ErreurAtelier):
        atelier.controler_profil([(0, 0), (10, 0), (20, 0)])
    with pytest.raises(atelier.ErreurAtelier):
        atelier.controler_profil([(0, 0), (1, 1)])
    r = atelier.dessiner("profil", {"largeur": 36, "points": decale, "face_avant": "bleu", "manette": True})
    bmin, bmax = boite(lire(atelier.glb(r.corps), "glb"), matrice_modele(None, "glb", (0, 0, 0)))
    assert [round(bmax[i] - bmin[i], 2) for i in range(3)] == [36, 50, 40]


def test_triangulation_d_un_contour_rentrant():
    contour = [(0, 0), (30, 0), (30, 10), (10, 10), (10, 20), (30, 20), (30, 30), (0, 30)]  # en C
    aire = sum(abs(atelier.aire([contour[a], contour[b], contour[c]])) for a, b, c in atelier.trianguler(contour))
    assert aire == pytest.approx(abs(atelier.aire(contour)))


# --- API : lecture, aperçu, validation, import, enregistrement -------------------------------------------------


@pytest.fixture
def api(fabrique, url_base, tmp_path):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session
    
    from .test_projets import charger_demo

    dossier = tmp_path / "profil"
    shutil.copytree(PROFIL_DEMO, dossier)
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        charger_demo(s, dossier)
        s.commit()
    return TestClient(creer_app(url, acteur="DR", ecriture=True)), dossier, url


ARTICLE = {"fabricant": "maison", "reference": "BP-ESSAI", "categorie": "borne/passage",
           "designation": {"fr": "Borne d'essai", "de": "Testklemme", "en": "Test terminal"}}


def test_api_atelier_lecture_et_apercu(api):
    c, _, _ = api
    info = c.get("/profils/demo/atelier").json()
    assert info["ecriture_profil"] and info["raison"] is None
    assert {g["code"] for g in info["gabarits"]} == set(atelier.GABARITS)
    assert any(d["code"] == "borne" and d["points"] == ["entree", "sortie"] for d in info["definitions"])
    r = c.post("/profils/demo/atelier/apercu", json={"gabarit": "borne", "parametres": {"points_bas": 2}}).json()
    assert r["dimensions"]["largeur"] == 5.2 and sorted(r["dimensions"]["raccordements"]) == ["1", "2", "3"]
    # fonctions rapprochées des définitions du profil (par type)
    assert r["fonctions"][0] == {"definition": "borne", "nom": "principale", "principale": True, "niveau": 1,
                                 "points": [{"marquage": "1", "point": "entree"}, {"marquage": "2", "point": "sortie"}]}
    lire(base64.b64decode(r["glb"]), "glb")
    r = c.post("/profils/demo/atelier/apercu", json={"gabarit": "profil", "parametres": {"points": [[0, 0], [1, 1]]}})
    assert r.status_code == 422 and "profil dessiné" in r.json()["detail"]
    f = c.get("/profils/demo/atelier/articles/acme:TB-2.5-GR").json()
    # article d'un autre fichier : modifiable par une surcharge dans atelier.yaml (gestion des articles)
    assert f["fichier"] == "articles/bornes.yaml" and f["article"]["reference"] == "TB-2.5-GR"
    assert f["modifiable"] is True and f["enregistrement"] == "surcharge" and f["nature"] == "fichier"


def test_api_valider_sans_rien_ecrire(api):
    c, dossier, _ = api
    r = c.post("/profils/demo/atelier/valider", json={"article": ARTICLE, "fabricant": {"code": "maison", "nom": "Maison"}}).json()
    assert r["valide"] and "reference: BP-ESSAI" in r["yaml"]
    r = c.post("/profils/demo/atelier/valider", json={"article": {**ARTICLE, "categorie": "Pas Bon"}}).json()
    assert not r["valide"] and "categorie" in r["erreurs"][0]
    assert not (dossier / "bibliotheque" / "articles" / "atelier.yaml").exists()


def test_api_enregistrer_dessin_puis_remplacer(api):
    c, dossier, _ = api
    corps = {"article": {**ARTICLE, "fixation": "rail_din_35"}, "dessin": {"gabarit": "borne", "parametres": {}},
             "fabricant": {"code": "maison", "nom": "Fabrication maison"}}
    r = c.post("/profils/demo/atelier/articles", json=corps)
    assert r.status_code == 200, r.text
    assert (r.json()["fichier"], r.json()["chargement"]) == ("bibliotheque/articles/atelier.yaml", "chargee")
    ecrit = yaml.safe_load((dossier / "bibliotheque" / "articles" / "atelier.yaml").read_text(encoding="utf-8"))
    assert ecrit["fabricants"] == [{"code": "maison", "nom": "Fabrication maison"}]
    a = ecrit["articles"][0]
    assert a["modele_3d"] == {"fichier": "modeles_3d/atelier/maison-BP-ESSAI.glb"}
    assert (dossier / "bibliotheque" / "modeles_3d" / "atelier" / "maison-BP-ESSAI.glb").is_file()
    assert '"gabarit": "borne"' in (dossier / "bibliotheque" / "articles" / "atelier.json").read_text(encoding="utf-8")
    # rechargé en base : posable tout de suite, avec son modèle 3D
    d = c.get("/profils/demo/articles/maison:BP-ESSAI").json()
    assert d["modele_3d"]["format"] == "glb" and d["dimensions"]["largeur"] == 5.2
    f = c.get("/profils/demo/atelier/articles/maison:BP-ESSAI").json()
    assert f["modifiable"] and f["dessin"]["gabarit"] == "borne" and f["modele"]["url"].startswith("/profils/demo/modeles-3d/")
    # déjà dans le fichier : 409, puis remplacé sur confirmation
    r = c.post("/profils/demo/atelier/articles", json=corps)
    assert r.status_code == 409 and r.json()["existe"]
    r = c.post("/profils/demo/atelier/articles", json={**corps, "remplacer": True,
                                                       "dessin": {"gabarit": "borne", "parametres": {"largeur": 6.2}}})
    assert r.status_code == 200 and r.json()["remplace"]
    assert c.get("/profils/demo/articles/maison:BP-ESSAI").json()["dimensions"]["largeur"] == 6.2


def test_api_refus_surs(api):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app

    c, dossier, url = api
    avant = (dossier / "bibliotheque" / "articles" / "bornes.yaml").read_bytes()
    # article d'un autre fichier du profil : jamais réécrit ; sans confirmation, rien n'est écrit (409), avec,
    # une surcharge dans atelier.yaml (tests/test_gestion_articles.py)
    r = c.post("/profils/demo/atelier/articles", json={"article": {**ARTICLE, "fabricant": "acme", "reference": "TB-2.5-GR"}})
    assert r.status_code == 409 and "jamais réécrit" in r.json()["detail"]
    assert not (dossier / "bibliotheque" / "articles" / "atelier.yaml").exists()
    assert (dossier / "bibliotheque" / "articles" / "bornes.yaml").read_bytes() == avant
    # fabricant inconnu sans nom : refusé
    r = c.post("/profils/demo/atelier/articles", json={"article": ARTICLE})
    assert r.status_code == 422 and "inconnu du profil" in r.json()["detail"]
    # article invalide : rien n'est écrit
    r = c.post("/profils/demo/atelier/articles", json={"article": {**ARTICLE, "categorie": "X Y"}, "fabricant": {"code": "maison", "nom": "M"}})
    assert r.status_code == 422 and not (dossier / "bibliotheque" / "articles" / "atelier.yaml").exists()
    # sans --ecriture : 403
    assert TestClient(creer_app(url)).post("/profils/demo/atelier/articles", json={"article": ARTICLE}).status_code == 403
    # profil en lecture seule sur le disque
    (dossier / "bibliotheque").chmod(0o555)
    try:
        info = c.get("/profils/demo/atelier").json()
        assert not info["ecriture_profil"] and info["raison"]
        assert str(dossier) not in info["raison"]  # jamais le chemin du serveur au client
    finally:
        (dossier / "bibliotheque").chmod(0o755)
    # dossier du profil disparu : refus sans chemin, par l'aperçu de l'atelier comme par l'écriture
    ailleurs = dossier.parent / "profil-deplace"
    dossier.rename(ailleurs)
    try:
        info = c.get("/profils/demo/atelier").json()
        assert not info["ecriture_profil"] and "introuvable" in info["raison"] and str(dossier) not in info["raison"]
        r = c.post("/profils/demo/atelier/articles", json={"article": ARTICLE, "fabricant": {"code": "maison", "nom": "M"}})
        assert r.status_code == 422 and str(dossier) not in r.text and str(dossier.parent) not in r.text
    finally:
        ailleurs.rename(dossier)


def test_api_importer_modele_et_catalogue(api):
    c, dossier, _ = api
    glb = (PROFIL_DEMO / "bibliotheque" / "modeles_3d" / "relais-6.2.glb").read_bytes()
    r = c.post("/profils/demo/atelier/importer?nom=relais.glb", content=glb, headers={"Content-Type": "application/octet-stream"})
    assert r.status_code == 200, r.text
    x = r.json()
    assert x["genre"] == "modele" and x["dimensions"] == {"largeur": 6.2, "hauteur": 90.0, "profondeur": 70.0}
    corps = {"article": {**ARTICLE, "reference": "RL-IMPORTE", "dimensions": x["dimensions"]}, "modele": {"jeton": x["jeton"]},
             "fabricant": {"code": "maison", "nom": "Maison"}}
    r = c.post("/profils/demo/atelier/articles", json=corps)
    assert r.status_code == 200, r.text
    assert (dossier / "bibliotheque" / "modeles_3d" / "atelier" / "maison-RL-IMPORTE.glb").read_bytes() == glb
    r = c.post("/profils/demo/atelier/articles", json={**corps, "modele": {"jeton": "0" * 64}, "remplacer": True})
    assert r.status_code == 422 and "plus en mémoire" in r.json()["detail"]
    # catalogue BMEcat : articles pré-remplis, rien d'écrit
    r = c.post("/profils/demo/atelier/importer?nom=cat.xml", content=(DONNEES / "bmecat-1.2.xml").read_bytes())
    assert r.status_code == 200, r.text
    assert r.json()["genre"] == "catalogue" and r.json()["articles"] and r.json()["articles"][0]["article"]["reference"]
    r = c.post("/profils/demo/atelier/importer?nom=x.pdf", content=b"%PDF")
    assert r.status_code == 422 and "format non reconnu" in r.json()["detail"]


# --- recette de l'éditeur ---------------------------------------------------------------------------------------


def _js(nom: str = "editeur.js") -> str:
    return (EDITEUR / nom).read_text(encoding="utf-8")


def test_editeur_atelier_dans_le_menu_outils_par_le_registre():
    js = _js()
    assert 'atelier_articles: { cle: "a_atelier", faire: () => ouvrirAtelierArticles() },' in js
    outils = next(l for l in js.splitlines() if l.lstrip().startswith('{ cle: "menu_outils"'))
    assert '"atelier_articles"' in outils
    for langue in ("Atelier d'articles…", "Artikelwerkstatt…", "Part workshop…"):
        assert langue in js
    assert 'await import("./atelier.js")' in js and "etat.atelier?.teinterAtelier?.()" in js
    assert "etat.atelier?.retraduireAtelier?.(langue)" in js
    assert '<dialog id="atelier" class="atelier"></dialog>' in (EDITEUR / "index.html").read_text(encoding="utf-8")


def test_atelier_textes_complets_en_trois_langues_et_sans_dialogue_du_navigateur():
    js = _js("atelier.js")
    bloc = js[js.index("const TEXTES = {"):js.index("\n};\n", js.index("const TEXTES = {"))]
    i, j = bloc.index("\n  de: {"), bloc.index("\n  en: {")
    cles = [set(re.findall(r'(?:^|[\s{,])(\w+): "', x)) for x in (bloc[:i], bloc[i:j], bloc[j:])]
    assert cles[0] == cles[1] == cles[2]
    utilisees = set(re.findall(r'\bta\("(\w+)"', js))
    # clés composées : préfixes suivis d'une valeur (`g_${code}`, `p_${nom}`…)
    for prefixe in re.findall(r'ta\(`(\w+)_\$\{', js):
        assert any(c.startswith(prefixe + "_") for c in cles[0]), prefixe
    assert utilisees - cles[0] == set()
    for code in atelier.GABARITS:
        assert f"g_{code}" in cles[0] and f"d_{code}" in cles[0]
    for g in atelier.GABARITS.values():
        for p in g.parametres:
            assert p.type == "profil" or f"p_{p.nom}" in cles[0], p.nom
    assert not re.search(r"\b(prompt|confirm|alert)\(", js)
    assert "ß" not in bloc[i:j]
    assert 'import * as THREE from "./vendor/three.module.min.js";' in js  # même three.js que la vue 3D de l'armoire
    assert 'import("./vendor/SVGRenderer.js")' in js  # sans WebGL, comme la visionneuse
