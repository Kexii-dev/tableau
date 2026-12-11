"""Suite de la recette du 2026-11-16 (docs/recette-2026-11-16.md, points A à H) : verrou de page limité au contenu
de la page, saisies par dialogues HTML (plus de prompt/confirm/alert), création de projet, repères de structure et
révisions depuis l'éditeur, double comptage des armoires en nomenclature, horodatages avec fuseau."""

from __future__ import annotations

import re
from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from tableau.api import creer_app
from tableau.cli import main
from tableau.db.acces import creer_utilisateur
from tableau.db.base import horodatage, ouvrir_session
from tableau.db.connexions import definir_mot_de_passe
from tableau.db.depot_implantation import ajouter_objet, controler_implantation
from tableau.db.depot_projets import ajouter_appareil, creer_projet
from tableau.db.depot_schemas import creer_page
from tableau.db.modeles import Utilisateur
from tableau.db.nomenclature import calculer

from .conftest import PROFIL_DEMO
from .test_droits_verrous import _preparer
from .test_projets import charger_demo

MDP = {"dr": "essai-dr-0001", "pj": "essai-pj-0001", "lc": "essai-lc-0001"}
CSRF = {"X-Tableau": "1"}
EDITEUR = PROFIL_DEMO.parents[1] / "src" / "tableau" / "editeur"


@pytest.fixture
def base(fabrique):
    """Projet P1 et sa page 1 ; dr administrateur, pj projeteur, lc lecteur (mode mot_de_passe)."""
    with ouvrir_session(fabrique, "ancien") as s:
        _preparer(s)
        us = [creer_utilisateur(s, "dr", "David R", "DR", roles=["administrateur"]),
              creer_utilisateur(s, "pj", "Paul J", "PJ", roles=["projeteur"]),
              creer_utilisateur(s, "lc", "Luc C", "LC", roles=["lecteur"])]
        s.commit()
    with ouvrir_session(fabrique, "dr") as s:
        for u in us:
            definir_mot_de_passe(s, s.get(Utilisateur, u.id), MDP[u.identifiant])
        s.commit()
    return fabrique


def _app(fabrique):
    return creer_app(fabrique.kw["bind"].url.render_as_string(hide_password=False), ecriture=True,
                     authentification="mot_de_passe")


def _client(app, qui: str) -> TestClient:
    c = TestClient(app)
    assert c.post("/connexion", json={"identifiant": qui, "mot_de_passe": MDP[qui]}).status_code == 200
    c.headers.update(CSRF)
    return c


def _avec_fuseau(texte: str) -> bool:
    return datetime.fromisoformat(texte).utcoffset() is not None


# --- A. verrou de page : seul le contenu de la page est refusé, et par le serveur ---------------------------


def test_verrou_de_page_ne_bloque_que_la_page(base):
    app = _app(base)
    dr, pj = _client(app, "dr"), _client(app, "pj")
    projet = dr.get("/profils/demo/projets").json()[0]["id"]
    page = dr.get(f"/projets/{projet}/schema").json()["pages"][0]["id"]
    assert dr.post(f"/pages/{page}/verrou", json={}).status_code == 200
    # pj : la page de dr lui est refusée (409 du serveur, détenteur, cible et heure avec fuseau)…
    r = pj.post(f"/pages/{page}/objets", json={"type": "texte", "contenu": "x", "x": 10, "y": 10})
    assert r.status_code == 409
    corps = r.json()
    assert corps["detenteur"] == "dr" and corps["cible"].startswith("page ") and _avec_fuseau(corps["pris_le"])
    # … mais pas ce qui ne touche pas cette page : autre page, numérotation, appareil, révision
    assert pj.post(f"/projets/{projet}/pages", json={"numero": "2", "structure": "=A1+S01&EFS"}).status_code == 200
    assert pj.post(f"/projets/{projet}/numeroter-liaisons", json={"mode": "manquants"}).status_code == 200
    assert pj.post(f"/projets/{projet}/appareils", json={"article": "volta:RL-24-1W", "structure": "=A1+S01"}).status_code == 200
    assert pj.post(f"/projets/{projet}/revisions", json={"description": "essai"}).status_code == 200
    # le schéma porte le verrou de la page (heure avec fuseau) : l'éditeur ne passe en lecture seule que cette page
    vue = pj.get(f"/projets/{projet}/schema").json()
    v = next(p for p in vue["pages"] if p["id"] == page)["verrou"]
    assert v["detenteur"] == "dr" and not v["a_moi"] and _avec_fuseau(v["pris_le"])
    assert all(_avec_fuseau(x["pris_le"]) and _avec_fuseau(x["expire_le"]) for x in pj.get(f"/projets/{projet}/verrous").json())


def test_horodatage_avec_fuseau():
    assert horodatage(datetime(2026, 11, 16, 9, 30)) == "2026-11-16T09:30:00+00:00"  # SQLite : sans fuseau, écrit en UTC
    assert horodatage(None) is None


# --- C. création de projet, repères de structure, révisions par l'API de l'éditeur ---------------------------


def test_creer_projet_structures_et_page_par_l_api(base):
    app = _app(base)
    pj, lc = _client(app, "pj"), _client(app, "lc")
    assert lc.post("/profils/demo/projets", json={"code": "REC", "titre": "Recette"}).status_code == 403  # droit projet.creer
    r = pj.post("/profils/demo/projets", json={"code": "REC", "titre": "Recette", "structures": "=A1+S01"})
    assert r.status_code == 200
    projet = r.json()["id"]
    assert pj.post("/profils/demo/projets", json={"code": "REC", "titre": "x"}).status_code == 422  # déjà présent
    assert pj.post(f"/projets/{projet}/structures", json={"repere": "=A2&EFS", "description": "Commande"}).status_code == 200
    assert pj.post(f"/projets/{projet}/structures", json={"repere": "A2"}).status_code == 422
    schema = pj.get(f"/projets/{projet}/schema").json()
    assert {x["texte"] for x in schema["structures"]} == {"=A1", "=A2", "+S01", "&EFS"}
    assert "rapport" not in schema["projet"]["types_page"] and "implantation" in schema["projet"]["types_page"]
    assert [v["code"] for v in schema["projet"]["visas"]]
    assert pj.post(f"/projets/{projet}/pages", json={"numero": "1", "nom": "Alimentation 24 V", "structure": "=A1+S01"}).status_code == 200
    pj.post(f"/projets/{projet}/appareils", json={"article": "volta:RL-24-1W", "structure": "=A1+S01", "identifiant": "-K1"})
    # renommer un repère : appareils et pages suivent
    r = pj.patch(f"/projets/{projet}/structures/%3DA1", json={"code": "B1", "description": "Groupe B"})
    assert r.status_code == 200 and r.json() == {"structure": "=B1"}
    schema = pj.get(f"/projets/{projet}/schema").json()
    assert [a["repere"] for a in schema["appareils"]] == ["=B1+S01-K1"]
    assert schema["pages"][0]["structure"] == "=B1+S01"
    assert next(x for x in schema["structures"] if x["texte"] == "=B1")["description"] == "Groupe B"
    assert pj.patch(f"/projets/{projet}/structures/%3DB1", json={"code": "A2"}).status_code == 422  # déjà présent


def test_revision_creer_figer_viser_par_l_api(base):
    app = _app(base)
    dr, pj = _client(app, "dr"), _client(app, "pj")
    projet = dr.get("/profils/demo/projets").json()[0]["id"]
    pj.post(f"/projets/{projet}/appareils", json={"identifiant": "-K9", "structure": "=A1+S01"})  # sans article : constat
    constats = pj.get(f"/projets/{projet}/schema").json()["constats"]
    c = constats[0]
    assert pj.post(f"/projets/{projet}/messages", json={"regle": c["regle"], "objet": c["objet"], "message": c["message"],
                                                          "commentaire": "voulu"}).status_code == 200
    r = pj.post(f"/projets/{projet}/revisions", json={"description": "Première émission", "evenement": "brouillon"})
    assert r.status_code == 200 and r.json()["statut"] == "brouillon"
    assert pj.post(f"/projets/{projet}/revisions", json={"description": "deux"}).status_code == 422  # déjà ouverte
    assert pj.post(f"/projets/{projet}/revisions", json={"description": "x", "evenement": "autre"}).status_code == 422
    rid = r.json()["id"]
    f = pj.post(f"/revisions/{rid}/figer")
    assert f.status_code == 200 and f.json()["revision"]["statut"] == "figee"
    traite = next(x for x in f.json()["constats"] if (x["regle"], x["objet"]) == (c["regle"], c["objet"]))
    assert traite["traite"] and traite["traite_par"] == "pj" and _avec_fuseau(traite["traite_le"])
    assert pj.post(f"/revisions/{rid}/viser", json={"etape": "verifie"}).status_code == 403  # droit revision.viser
    # Revue 21/11 b : un visa au nom d'un autre (ou antidaté) est refusé ; on vise en son nom, du jour.
    assert dr.post(f"/revisions/{rid}/viser", json={"etape": "verifie", "initiales": "PJ"}).status_code == 422
    assert dr.post(f"/revisions/{rid}/viser", json={"etape": "verifie", "le": "2020-01-01"}).status_code == 422
    v = dr.post(f"/revisions/{rid}/viser", json={"etape": "verifie"})
    assert v.status_code == 200 and v.json()["visas"]["verifie"]["par"] == "DR"
    assert dr.post(f"/revisions/{rid}/viser", json={"etape": "verifie"}).status_code == 422  # déjà apposé


def test_cli_revision_figer_marque_les_messages_traites(tmp_path, capsys):
    db = f"sqlite:///{tmp_path / 'f.db'}"
    a = ["--db", db, "--acteur", "moi"]
    assert main(["--db", db, "db", "migrer"]) == 0
    assert main([*a, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main([*a, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    assert main([*a, "structure", "ajouter", "demo", "P1", "=A1+S01"]) == 0
    assert main([*a, "appareil", "ajouter", "demo", "P1", "--structure", "=A1+S01", "--identifiant=-K9"]) == 0
    capsys.readouterr()
    assert main([*a, "message", "traiter", "demo", "P1", "--numero", "1", "--commentaire", "voulu"]) == 0
    assert main([*a, "revision", "creer", "demo", "P1", "essai"]) == 0
    capsys.readouterr()
    assert main([*a, "revision", "figer", "demo", "P1"]) == 0
    sortie = capsys.readouterr().out
    assert "[traité par moi le" in sortie and "dont 1 traité(s)" in sortie


# --- F. armoire : jamais recomptée (vue de côté, appareil d'armoire) ------------------------------------


def test_armoire_comptee_une_fois(session):
    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet un")
    face = creer_page(session, p, "31", "Implantation", "=A1+S01", type_="implantation", echelle="1:5")
    cote = creer_page(session, p, "33", "Côté", "=A1+S01", type_="implantation", echelle="1:5", vue="gauche")
    ajouter_objet(session, face, "armoire", 0, 0, article="acme:CF-600x800")
    ajouter_objet(session, cote, "armoire", 0, 0, article="acme:CF-600x800")  # avec son article : pas recomptée
    ajouter_objet(session, cote, "armoire", 700, 0)  # celle du lieu
    lignes = [l for l in calculer(session, p).lignes if l.article == "acme:CF-600x800"]
    assert [(l.repere, l.quantite) for l in lignes] == [("=A1+S01 A1", 1)]
    # Armoire créée comme appareil (« + Appareil depuis un article ») : l'armoire posée la représente
    ap = ajouter_appareil(session, p, "-U1", "=A1+S01", "acme:CF-600x800")
    lignes = [l for l in calculer(session, p).lignes if l.article == "acme:CF-600x800"]
    assert [(l.repere, l.quantite) for l in lignes] == [("=A1+S01-U1", 1)]
    assert not [c for c in controler_implantation(session, p) if c.regle == "implantation.non_place" and c.objet == ap.repere]


# --- B. éditeur : plus de prompt/confirm/alert, un seul dialogue, traductions complètes -----------------------


def _js() -> str:
    return (EDITEUR / "editeur.js").read_text(encoding="utf-8")


def test_editeur_sans_prompt_confirm_alert():
    """Le navigateur intégré de l'application de bureau refuse prompt() : tout passe par la fenêtre de saisie."""
    js = re.sub(r"//[^\n]*|/\*.*?\*/", "", _js(), flags=re.S)
    for appel in ("prompt(", "confirm(", "alert("):
        assert not re.search(rf"(?<![\w.]){re.escape(appel)}", js), appel
    html = (EDITEUR / "index.html").read_text(encoding="utf-8")
    assert '<dialog id="saisie" ' in html and "function saisir(" in js


def test_editeur_creer_une_page_un_seul_dialogue():
    js = _js()
    fonction = js[js.index("async function nouvellePage"):]
    fonction = fonction[:fonction.index("\n}\n")]
    assert fonction.count("await saisir(") == 1 and "demander(" not in fonction
    for champ in ('nom: "numero"', 'nom: "structure"', 'nom: "type", libelle: t("type_page"), type: "liste"', 'nom: "echelle"'):
        assert champ in fonction


def test_editeur_verrou_de_page_limite_au_contenu_de_la_page():
    """Plus de refus côté client sur un verrou supposé : seul le serveur refuse (409) ; la lecture seule d'une
    page verrouillée ne masque que ses outils (`ecriture-page`)."""
    js, css = _js(), (EDITEUR / "editeur.css").read_text(encoding="utf-8")
    ecrire = js[js.index("async function ecrire("):]
    assert "verrouAutre" not in ecrire[:ecrire.index("\n}\n")]
    assert "body.verrouillee .ecriture-page" in css and "body.verrouillee .ecriture " not in css
    html = (EDITEUR / "index.html").read_text(encoding="utf-8")
    for bouton in ("rev-verifier", "st-ajouter", "rev-figer"):
        ligne = next(l for l in html.splitlines() if f'id="{bouton}"' in l)
        assert "ecriture-page" not in ligne, bouton
    # Numérotation : action du registre (menu Projet), écriture du projet, pas de la page ; nouveau projet : écriture hors
    # projet (droit de créer, revue du 21/11 b, n° 25).
    for action in ("numeroter_reperes", "numeroter_liaisons", "nouveau_projet"):
        ligne = next(l for l in js.splitlines() if l.lstrip().startswith(f"{action}: {{"))
        voulu = 'ecriture: "global"' if action == "nouveau_projet" else "ecriture: true"
        assert voulu in ligne and 'ecriture: "page"' not in ligne, action


def test_editeur_traductions_completes():
    """Chaque clé employée (`t("…")`, `data-t`, `data-t-title`) existe en français, en allemand et en anglais, et les
    trois langues ont les mêmes clés."""
    js, html = _js(), (EDITEUR / "index.html").read_text(encoding="utf-8")
    bloc = js[js.index("const T = {"):js.index("\n};\n", js.index("const T = {"))]
    i, j = bloc.index("\n  de: {"), bloc.index("\n  en: {")
    cles = [set(re.findall(r'(?:^|[\s{,])(\w+): "', x)) for x in (bloc[:i], bloc[i:j], bloc[j:])]
    utilisees = (set(re.findall(r'\bt\("(\w+)"', js)) | set(re.findall(r'data-t="(\w+)"', html))
                 | set(re.findall(r'data-t-title="(\w+)"', html)))
    for langue in cles:
        assert utilisees - langue == set()
    assert cles[0] == cles[1] == cles[2]


def test_editeur_touches_sur_un_objet_d_implantation():
    """Rail, goulotte, chemin posés : l'outil se referme (comme un symbole posé), et R, Tab visent l'objet sélectionné
    (horizontal ↔ vertical) ; un appareil placé tourne aussi par Tab ; M dit qu'il n'y a pas de miroir."""
    js = _js()
    pose = js[js.index('    case "rail":\n    case "goulotte": {'):js.index('    case "entree_cable": {')]
    assert pose.count('choisirOutil("selection");') == 2  # rail ou goulotte, chemin
    tourner = js[js.index("async function tournerObjet("):]
    tourner = tourner[:tourner.index("\n}\n")]
    assert 'sel.type === "objet_implantation"' in tourner and "vertical: +el.dataset.largeur >= +el.dataset.hauteur" in tourner
    clavier = js[js.index("async function clavier("):]
    clavier = clavier[:clavier.index("\n}\n")]
    assert 'k === "tab" && ["implantation", "objet_implantation"].includes(sel.type) && tournable(sel)' in clavier
    assert 't("miroir_implantation")' in clavier
    assert 'const LINEAIRES_IMPLANTATION = ["rail", "goulotte", "chemin", "jeu_barres"];' in js
    menu = next(l for l in js.splitlines() if l.lstrip().startswith("objet_implantation: () => ["))
    suite = js[js.index(menu):js.index("accessoire_implantation: () =>", js.index(menu))]
    assert '"pivoter"' in suite


def test_editeur_article_d_un_objet_d_implantation():
    """Propriétés de l'objet › article (Pro Panel) : l'article d'un rail, d'une goulotte, d'une plaque se change après
    la pose, avec le sélecteur d'articles de la pose, par le PATCH de l'objet (annulable) ; dans le panneau
    Propriétés et au menu contextuel (« Changer l'article… »), pas sur un chemin, une plage ni une zone interdite."""
    js = _js()
    changer = js[js.index("async function changerArticleObjet("):]
    changer = changer[:changer.index("\n}\n")]
    assert "articles: true" in changer and 'ecrire(`/objets_implantation/${id}`, "PATCH", { article: v.article || null })' in changer
    panneau = js[js.index("function proprietesObjetImplantation("):]
    panneau = panneau[:panneau.index("\n}\n")]
    assert "changerArticleObjet(s.id, article, el.dataset.designation)" in panneau and "dataset.article" in panneau
    assert 'const SANS_ARTICLE_IMPLANTATION = ["chemin", "plage", "zone_interdite"];' in js
    menu = next(l for l in js.splitlines() if l.lstrip().startswith("objet_implantation: () => ["))
    assert '"article_objet"' in menu


def _fonction(js: str, debut: str) -> str:
    corps = js[js.index(debut):]
    return corps[:corps.index("\n}\n")]


def test_editeur_aimant_et_reperes_d_implantation():
    """Retour de recette (pose d'implantation pénible) : aimant et repères pendant la pose et le déplacement (Alt :
    sans aimant, grille seule) ; plaque cliquée dans une armoire centrée ; rail, goulotte, chemin : début accroché,
    longueur proposée jusqu'au bord opposé ou au premier profilé, longueur et écart au précédent au clavier."""
    js = _js()
    assert 'from "./aimant_implantation.js"' in js and (EDITEUR / "aimant_implantation.js").exists()
    for outil in ("rail", "goulotte", "chemin", "armoire", "plaque", "porte", "decoupe", "zone_interdite", "entree_cable",
                  "passage", "plage", "implanter"):
        assert f'"{outil}"' in js[js.index("const OUTILS_AIMANT = ["):js.index("];", js.index("const OUTILS_AIMANT = ["))]
    # pose : aperçu accroché sous le pointeur, puis le clic reprend la même pose
    assert "dessinerPose(calculerPose(ev));" in _fonction(js, "function fantome(")
    pose = js[js.index('    case "rail":\n    case "goulotte": {'):js.index('    case "coller":')]
    assert pose.count("calculerPose(ev)") == 7  # rail/goulotte, chemin, entrée, passage, plage, porte/découpe/zone, armoire/plaque
    assert pose.count("...champsPose(pose)") == 2 and pose.count("debutPose(pose, v)") == 2
    assert "centrer: true" in pose and "retenirTaillePose(" in pose
    calcul = _fonction(js, "function calculerPose(")
    assert "longueurLibre(rects, a.x, a.y, vertical, profil)" in calcul and "positionCentree(ar, l, h)" in calcul
    assert "const libre = !!ev.altKey;" in calcul
    assert "accrocher({ x: rx - w / 2, y: ry - h / 2, l: w, h }, rectsImplantation(), !!ev.altKey)" in _fonction(js, "async function implanter(")
    # Alt + clic pose sans aimant sur l'implantation (le bouton du milieu garde la vue)
    assert "(ev.button === 0 && ev.altKey && !poseAimantee() && !poseSchemaAimantee())) return panoramique(ev);" in js
    # déplacement : un objet, ou la sélection en bloc ; repères effacés au lâcher
    for debut in ("function selectionner(", "function deplacerSelection("):
        corps = _fonction(js, debut)
        assert "aimantDeplacement(" in corps and "aimant.decaler(e," in corps and "effacerReperes();" in corps
    assert "if (ev.altKey) raccourciClavier.alt = false;" in _fonction(js, "function aimantDeplacement(")
    assert "seuilAimant()" in _fonction(js, "function accrocher(")


def test_editeur_aligner_repartir_centrer():
    """Aligner, répartir (une requête, une opération annulable) et centrer dans l'armoire : registre d'actions, menu
    Édition et menus contextuels (objet d'implantation, sélection multiple)."""
    js = _js()
    aligner = _fonction(js, "async function alignerSelection(")
    assert 'enOperation(repartir ? "repartir" : "aligner", () => ecrire(`/pages/${etat.page}/implantation/aligner`, "POST",' in aligner
    centrer = _fonction(js, "async function centrerDansArmoire(")
    assert 'enOperation("centrer", () => ecrire(`/objets_implantation/${o.id}/centrer`, "POST", {}))' in centrer
    menu = next(l for l in js.splitlines() if l.lstrip().startswith("objet_implantation: () => ["))
    assert '"centrer_armoire"' in menu
    multiple = next(l for l in js.splitlines() if l.lstrip().startswith("selection_multiple: () => ["))
    assert "ALIGNER" in multiple


def test_editeur_reperes_d_alignement_du_schema():
    """Retour de recette (« un repère qui montre quand on est aligné, pour les liaisons ») : pendant la pose d'un
    symbole, d'une macro, d'un symbole de liaison ou d'une interruption, et pendant le déplacement d'un symbole ou
    d'une sélection, repères vers les points de connexion alignés (verts : se relieront) et aimant léger, Alt : grille
    seule ; le clic pose au point de l'aperçu."""
    js = _js()
    assert 'from "./aimant_schema.js"' in js and (EDITEUR / "aimant_schema.js").exists()
    outils = js[js.index("const OUTILS_REPERES_SCHEMA = ["):js.index("];", js.index("const OUTILS_REPERES_SCHEMA = ["))]
    for outil in ("placer", "macro", "angle", "t", "double", "interruption"):
        assert f'"{outil}"' in outils
    # aperçu et clic : même point d'insertion (aimant), repères dessinés sur la page
    fantome = _fonction(js, "function fantome(")
    assert "const pose = poseSchema(ev);" in fantome and "dessinerReperesSchema(pose.points, pose.reperes)" in fantome
    appui = _fonction(js, "async function appui(")
    assert "const [x, y] = pose ? [pose.x, pose.y] : coordonnees(ev);" in appui
    assert "!poseAimantee() && !poseSchemaAimantee())) return panoramique(ev);" in appui
    pose = _fonction(js, "function poseSchema(")
    assert "const libre = !!ev.altKey;" in pose and "seuilAimantSchema()" in pose and "reperesSchema(points, fixes, coupuresSchema())" in pose
    # points de coupure de la page (E-06-003) : une liaison coupée n'est pas annoncée en vert ; ceux de la sélection la suivent
    assert "reperesSchema(points, fixes, toutes)" in _fonction(js, "function aimantSchema(")
    assert '[data-type="coupure"]' in _fonction(js, "function coupuresSchema(")
    assert "pasGrille() / 2" in _fonction(js, "function seuilAimantSchema(")
    # points du symbole ou de la macro à poser : demandés au serveur, gardés par orientation
    assert "`/pages/${etat.page}/points_pose`" in _fonction(js, "function pointsAPoser(")
    # déplacement : un symbole, ou la sélection entière ; repères effacés au lâcher
    for debut in ("function selectionner(", "function deplacerSelection("):
        corps = _fonction(js, debut)
        assert "aimantSchema(" in corps and "aimantS.decaler(e, decalage," in corps and "effacerReperes();" in corps
    # aide de la barre d'état, dans les trois langues
    assert js.count("aide_reperes_schema:") == 3 and js.count("aide_selection_schema:") == 3
    css = (EDITEUR / "editeur.css").read_text(encoding="utf-8")
    assert ".reperes-schema line.repere-liaison" in css
