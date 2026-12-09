"""Non-régression des défauts moyens et bas de la deuxième revue de code du 21/11/2026
(`docs/revues/revue-code-2026-11-21-b.md`), un test (au moins) par numéro."""

from __future__ import annotations

import xml.etree.ElementTree as ET

import pytest

from tableau.db.base import ouvrir_session
from tableau.db.depot import ErreurDepot, profil_par_code
from tableau.db.depot_projets import modifier_appareil, projet_par_code
from tableau.db.depot_xml import importer_xml
from tableau.exports.xml_projet import exporter_xml


@pytest.fixture
def demo(fabrique):
    with ouvrir_session(fabrique, "demo") as s:
        yield s


def _projet(s, code="DEMO", profil="demo"):
    return projet_par_code(s, profil_par_code(s, profil), code)


# --- n° 10 : caractères de contrôle dans les exports XML et AML --------------------------------------------------


def test_10_caractere_de_controle_export_xml(demo):
    p = _projet(demo)
    a = sorted(p.appareils, key=lambda a: a.identifiant)[0]
    modifier_appareil(demo, a, libelle={"fr": "Ligne 1\x0bLigne 2\x01"})
    demo.flush()
    xml = exporter_xml(demo, p)
    ET.fromstring(xml)  # relisible
    r = importer_xml(demo, xml, "COPIE-CTRL")
    assert r["ecrit"]
    copie = next(x for x in _projet(demo, "COPIE-CTRL").appareils if x.identifiant == a.identifiant)
    assert copie.libelle["fr"] == "Ligne 1\nLigne 2"


def test_10_caractere_de_controle_export_aml(session):
    from tableau.db.depot_automates import cartes, modifier_point_automate, point_automate_par_repere
    from tableau.exports.aml import exporter_aml, lire_aml

    from .test_automates import _scene

    sc = _scene(session)
    p = sc["projet"]
    assert cartes(p)
    modifier_point_automate(session, point_automate_par_repere(p, "-A1:I0"), mnemonique="Mar\x0bche\x1f")
    lu = lire_aml(exporter_aml(session, p))
    i0 = next(x for c in lu["cartes"] if c["repere"] == "=A1+S01-A1" for x in c["points"] if x["designation"] == "I0")
    assert i0["mnemonique"] == "Mar\nche"


# --- n° 12 : AML imbriqué sans fin -------------------------------------------------------------------------------


def test_12_aml_imbrication_bornee():
    from tableau.exports.aml import CAEX, lire_aml

    n = 3000
    corps = "".join(f'<InternalElement Name="E{i}" ID="{i}">' for i in range(n)) + "</InternalElement>" * n
    xml = f'<CAEXFile xmlns="{CAEX}" SchemaVersion="3.0"><InstanceHierarchy Name="H">{corps}</InstanceHierarchy></CAEXFile>'
    with pytest.raises(ErreurDepot, match="niveaux"):
        lire_aml(xml)
    classes = "".join(f'<SystemUnitClass Name="C{i}">' for i in range(n)) + "</SystemUnitClass>" * n
    xml = f'<CAEXFile xmlns="{CAEX}" SchemaVersion="3.0"><SystemUnitClassLib Name="L">{classes}</SystemUnitClassLib></CAEXFile>'
    with pytest.raises(ErreurDepot, match="niveaux"):
        lire_aml(xml)


# --- n° 11 : nan / inf -------------------------------------------------------------------------------------------


@pytest.mark.parametrize("valeur", ["nan", "inf", "-inf", "NaN m", float("nan"), float("inf")])
def test_11_longueur_non_finie(valeur):
    from tableau.db.depot_cables import lire_longueur, verifier_longueur

    assert lire_longueur(valeur) is None
    with pytest.raises(ErreurDepot):
        verifier_longueur(valeur)


def test_11_nombres_non_finis_xml_et_catalogue(demo):
    from tableau.bibliotheque.catalogues import _nombre

    assert _nombre("nan") is None and _nombre("Infinity") is None and _nombre("2,5") == 2.5
    xml = exporter_xml(demo, _projet(demo)).decode()
    import re

    modifie, n = re.subn(r'(<symbole [^>]*\bx=")[^"]*"', r'\1nan"', xml, count=1)
    assert n == 1
    with pytest.raises(ErreurDepot, match="nan"):
        importer_xml(demo, modifie.encode(), "COPIE-NAN")


# --- n° 13 : article BMEcat invalide -----------------------------------------------------------------------------


def test_13_bmecat_prix_invalide_n_arrete_pas_l_import(copie_demo, tmp_path):
    from pathlib import Path

    import yaml

    from tableau.bibliotheque.catalogues import importer_catalogue

    donnees = Path(__file__).resolve().parent / "donnees"
    source = (donnees / "bmecat-1.2.xml").read_text(encoding="utf-8")
    assert "<PRICE_AMOUNT>14.20</PRICE_AMOUNT>" in source
    fichier = tmp_path / "b.xml"
    fichier.write_text(source.replace("<PRICE_AMOUNT>14.20</PRICE_AMOUNT>",
                                      "<PRICE_AMOUNT>-14.20</PRICE_AMOUNT><PRICE_CURRENCY>chf</PRICE_CURRENCY>"),
                       encoding="utf-8")
    r = importer_catalogue(copie_demo, fichier, categories=donnees / "correspondance.yaml")
    assert r.ecrit
    assert any(c.regle == "import.prix" and "-14" in str(c) for c in r.constats)
    articles = {a["reference"]: a for a in yaml.safe_load(r.fichier.read_text(encoding="utf-8"))["articles"]}
    assert set(articles) == {"RL-230-1W", "SK-1"}  # l'article garde tout, sauf le prix
    assert "prix" not in articles["RL-230-1W"]["offres"][0]
    # Devise en minuscules : reprise en majuscules (code ISO 4217).
    fichier.write_text(source.replace("<PRICE_AMOUNT>14.20</PRICE_AMOUNT>",
                                      "<PRICE_AMOUNT>14.20</PRICE_AMOUNT><PRICE_CURRENCY>eur</PRICE_CURRENCY>"),
                       encoding="utf-8")
    r = importer_catalogue(copie_demo, fichier, categories=donnees / "correspondance.yaml", remplacer=True)
    articles = {a["reference"]: a for a in yaml.safe_load(r.fichier.read_text(encoding="utf-8"))["articles"]}
    assert articles["RL-230-1W"]["offres"][0]["devise"] == "EUR"


# --- n° 14 : adresses manquantes ---------------------------------------------------------------------------------


def test_14_adresses_manquantes_prennent_une_adresse_libre(session):
    from tableau.db.depot_automates import adresser, modifier_point_automate, point_automate_par_repere

    from .test_automates import _adresses, _scene

    sc = _scene(session)
    p, a1 = sc["projet"], sc["a1"]
    adresser(session, [a1])
    assert _adresses(a1)[2:6] == [("I0", "%I0.0"), ("I1", "%I0.1"), ("I2", "%I0.2"), ("I3", "%I0.3")]
    # I1 perd son adresse, I2 prend la sienne : l'adresse de rang de I1 (%I0.1) est prise, %I0.2 est libre.
    modifier_point_automate(session, point_automate_par_repere(p, "-A1:I1"), adresse="")
    modifier_point_automate(session, point_automate_par_repere(p, "-A1:I2"), adresse="%I0.1")
    changements = adresser(session, [a1], manquants=True)
    assert [(f.designation, avant, apres) for f, avant, apres in changements] == [("I1", None, "%I0.2")]
    assert _adresses(a1)[2:6] == [("I0", "%I0.0"), ("I1", "%I0.2"), ("I2", "%I0.1"), ("I3", "%I0.3")]


# --- n° 16 : copier-coller d'un contact seul, d'une borne --------------------------------------------------------


def test_16_contact_seul_colle_sans_article(session):
    from tableau.db.depot_presse_papiers import coller, extraire
    from tableau.db.depot_schemas import creer_page

    from .test_schemas import DOC, _schema, projet_demo

    projet = projet_demo(session)
    s = _schema(session, projet)
    e = extraire(session, s["p22"], [s["contact"].id])
    r = coller(session, creer_page(session, projet, "23", "Copie", DOC), e, 100, 40)
    assert r.renumerotations == [("=A1+S01-K1", "=A1+S01-K2")]
    (k2,) = r.appareils
    # Le contact seul, devenu fonction principale de -K2 : ni bobine ni article du relais en plus.
    assert [(f.nom, f.est_principale) for f in k2.fonctions] == [("contact", True)]
    assert all(not f.articles for f in k2.fonctions)
    marquages = sorted(pt.marquage for pt in k2.fonctions[0].points)
    k1 = next(a for a in projet.appareils if a.identifiant == "-K1")
    assert marquages == sorted(pt.marquage for f in k1.fonctions if f.nom == "contact" for pt in f.points)
    # La bobine copiée : l'appareil complet, avec son article.
    e = extraire(session, s["p21"], [s["k1"].id])
    r = coller(session, creer_page(session, projet, "24", "Copie", DOC), e, 30, 80)
    (k3,) = r.appareils
    assert any(f.articles for f in k3.fonctions) and {f.nom for f in k3.fonctions} >= {"bobine", "contact"}


def test_16_borne_collee_a_la_suite_du_bornier(session):
    from tableau.db.depot_presse_papiers import coller, extraire
    from tableau.db.depot_projets import creer_projet
    from tableau.db.depot_schemas import creer_page

    from .test_schemas import DOC, _schema, projet_demo

    projet = projet_demo(session)
    s = _schema(session, projet)
    x1 = next(a for a in projet.appareils if a.identifiant == "-X1")
    avant = sorted(f.designation for f in x1.fonctions if f.type == "borne")
    e = extraire(session, s["p21"], [s["x1"].id])
    r = coller(session, creer_page(session, projet, "23", "Copie", DOC), e, 97.5, 80)
    assert r.appareils == [] and not any(a.identifiant == "-X2" for a in projet.appareils)
    nouvelle = str(max(int(d) for d in avant) + 1)
    assert sorted(f.designation for f in x1.fonctions if f.type == "borne") == sorted([*avant, nouvelle])
    (pose,) = [p for p in r.poses if hasattr(p, "fonction")]
    assert pose.fonction.appareil is x1 and pose.fonction.designation == nouvelle
    # Dans un autre projet sans -X1 : le bornier est créé, la borne garde son numéro.
    p2 = creer_projet(session, "demo", "P2", "Projet deux")
    r = coller(session, creer_page(session, p2, "1", "Copie", DOC), e, 97.5, 80)
    (b,) = r.appareils
    assert b.identifiant == "-X1" and [f.designation for f in b.fonctions if f.type == "borne"] == ["1"]


# --- n° 17 et 18 : doublons de repère ----------------------------------------------------------------------------


def test_17_manquants_garde_l_original(session):
    from tableau.db.depot_projets import ajouter_appareil
    from tableau.db.depot_reperes import numeroter_reperes

    from .test_schemas import S01, _schema, projet_demo

    projet = projet_demo(session)
    _schema(session, projet)
    for ap in projet.appareils:
        ap.repere_manuel = False
    k1 = next(a for a in projet.appareils if a.identifiant == "-K1")
    k1.identifiant = "-K5"  # l'original, posé et câblé sur la page 21
    copie = ajouter_appareil(session, projet, identifiant="-K9", structure=S01, manuel=False, article="volta:RL-24-1W")
    copie.identifiant = "-K5"  # doublon, comme après un copier-coller
    session.flush()
    r = numeroter_reperes(session, projet, mode="manquants")
    assert [(c.avant, c.apres) for c in r.changements] == [("=A1+S01-K5", "=A1+S01-K1")]
    assert k1.identifiant == "-K5" and copie.identifiant == "-K1"


def _portee_projet(projet):
    import copy

    from sqlalchemy.orm.attributes import set_committed_value

    vs = projet.version_standard
    contenu = copy.deepcopy(vs.contenu)
    contenu["standard"]["reperage"]["portee_unicite"] = "projet"
    set_committed_value(vs, "contenu", contenu)


def test_18_portee_projet_doublon_signale(session):
    from tableau.db.controles import controler_appareils, controler_doublons
    from tableau.db.depot_projets import ajouter_appareil

    from .test_schemas import projet_demo

    projet = projet_demo(session)
    a1 = ajouter_appareil(session, projet, identifiant="-K7", structure="=A1+S01", article="volta:RL-24-1W")
    a2 = ajouter_appareil(session, projet, identifiant="-K7", structure="=A2+S01", article="volta:RL-24-1W")
    regles = lambda cs: sorted(c.objet for c in cs if c.regle == "reperage.doublon")  # noqa: E731
    assert regles(controler_doublons(session, projet)) == []  # portée par structure (démo) : pas un doublon
    _portee_projet(projet)
    assert regles(controler_doublons(session, projet)) == [a1.repere, a2.repere]
    assert regles(controler_appareils(session, projet, [a2])) == [a2.repere]  # vérification en ligne


# --- n° 19 et 20 : nombres et durées bornés ----------------------------------------------------------------------


def _api_p1(fabrique):
    from tableau.db.depot_projets import ajouter_appareil, creer_projet

    from .test_projets import charger_demo

    with ouvrir_session(fabrique, "test") as s:
        charger_demo(s)
        p = creer_projet(s, "demo", "P1", "Projet un")
        x1 = ajouter_appareil(s, p, identifiant="-X1", structure="=A1+S01")
        s.commit()
        return str(p.id), str(x1.id)


def test_19_nombre_borne(session, fabrique, url_base):
    import time

    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.depot_automates import ajouter_points_automate, creer_carte
    from tableau.db.depot_fiches import ajouter_broches
    from tableau.db.depot_projets import NOMBRE_MAX, ajouter_appareil, ajouter_bornes, creer_bornier, creer_projet

    from .test_projets import charger_demo

    charger_demo(session)
    p = creer_projet(session, "demo", "P9", "Projet")
    x1 = creer_bornier(session, p, "-X1", "=A1+S01")
    with pytest.raises(ErreurDepot, match="au plus"):
        ajouter_bornes(session, x1, "acme:TB-2.5-GR", 200_000)
    debut = time.monotonic()
    assert len({f.designation for f in ajouter_bornes(session, x1, "acme:TB-2.5-GR", NOMBRE_MAX)}) == NOMBRE_MAX
    assert time.monotonic() - debut < 30  # linéaire : quelques secondes au plus
    fiche = ajouter_appareil(session, p, identifiant="-X9", structure="=A1+S01")
    with pytest.raises(ErreurDepot, match="au plus"):
        ajouter_broches(session, fiche, "male", NOMBRE_MAX + 1)
    carte = creer_carte(session, p, None, "-A5", "=A1+S01")
    with pytest.raises(ErreurDepot, match="au plus"):
        ajouter_points_automate(session, carte, "DI", NOMBRE_MAX + 1)
    session.rollback()

    projet, bornier = _api_p1(fabrique)
    c = TestClient(creer_app(url_base, acteur="DR", ecriture=True))
    r = c.post(f"/appareils/{bornier}/bornes", json={"article": "acme:TB-2.5-GR", "nombre": 200000})
    assert r.status_code == 422 and "au plus" in r.json()["detail"]
    for faux in ("abc", "nan", "1e400"):
        r = c.post(f"/appareils/{bornier}/bornes", json={"article": "acme:TB-2.5-GR", "nombre": faux})
        assert r.status_code == 422, faux


def test_20_duree_de_verrou_bornee(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app

    projet, _ = _api_p1(fabrique)
    c = TestClient(creer_app(url_base, acteur="DR", ecriture=True))
    for faux in (5_000_000, 1e12, "abc", -5, "nan"):
        r = c.post(f"/projets/{projet}/verrou", json={"duree": faux})
        assert r.status_code == 422, faux
    v = c.post(f"/projets/{projet}/verrou", json={"duree": 60}).json()
    assert v["detenteur"] == "DR" and not v["expire"]


# --- n° 22 : enfant en attente d'un parent supprimé --------------------------------------------------------------


def test_22_enfant_en_attente_emporte_avec_son_parent(fabrique):
    from tableau.db.depot_projets import ajouter_appareil, creer_projet
    from tableau.db.projets import Appareil, Fonction

    from .test_projets import charger_demo

    with ouvrir_session(fabrique, "test") as s:
        charger_demo(s)
        p = creer_projet(s, "demo", "P1", "Projet un")
        aid = ajouter_appareil(s, p, identifiant="-K1", structure="=A1+S01", article="volta:RL-24-1W").id
        s.commit()
    with ouvrir_session(fabrique, "test") as s:
        a = s.get(Appareil, aid)
        enfant = Fonction(nom="libre", est_principale=False, ordre=99, appareil=a)  # collection non chargée
        s.add(enfant)
        s.delete(a)
        s.commit()
    with ouvrir_session(fabrique, "test") as s:
        assert s.get(Appareil, aid) is None
        assert s.query(Fonction).filter(Fonction.nom == "libre").count() == 0


# --- n° 24 à 27 : éditeur ----------------------------------------------------------------------------------------


EDITEUR_DIR = __import__("pathlib").Path(__file__).resolve().parents[1] / "src" / "tableau" / "editeur"


def _editeur_js() -> str:
    from .test_ui_contextuels_accueil import _js

    return _js()


def _fonction_js(js: str, nom: str) -> str:
    debut = js.index(f"function {nom}(")
    if js[debut - 6:debut] == "async ":
        debut -= 6
    return js[debut:js.index("\n}\n", debut) + 3]


def _node_js(script: str):
    from .test_ui_contextuels_accueil import NODE, _node

    if NODE is None:
        pytest.skip("node absent")
    return _node(script)


def test_24_action_d_un_dialogue_ferme_ouvre_le_dialogue():
    js = _editeur_js()
    ligne = js[js.index("const boutonPanneau = "):js.index("});", js.index("const boutonPanneau = ")) + 3]
    r = _node_js("""
const projetOuvert = () => true;
let ouvert = false, faits = [], ouvertures = [];
const bouton = { closest: (s) => s === "dialog" ? { open: ouvert, id: "revisions" } : null };
const $ = () => bouton;
const ouvrirDialogue = (sel, focus) => ouvertures.push([sel, focus]);
""" + ligne + """
const a = boutonPanneau("#rev-valider", "valider_revision", () => faits.push("signe"));
a.faire();              // Ctrl+K, dialogue fermé : le dialogue s'ouvre, rien n'est signé
ouvert = true;
a.faire();              // dialogue ouvert (clic sur son bouton) : l'action agit
console.log(JSON.stringify({ faits, ouvertures, actif: a.actif() }));""")
    assert r == {"faits": ["signe"], "ouvertures": [["#revisions", "#rev-valider"]], "actif": True}


def test_25_actions_globales_suivent_le_droit_de_creer_pas_le_projet_ouvert():
    js = _editeur_js()
    textes = js[js.index("const T = {"):js.index("\n};\n", js.index("const T = {")) + 3]
    bloc = js[js.index("const projetOuvert = "):js.index("const NS = ")]
    r = _node_js(textes + bloc + _fonction_js(js, "etatAction") + _fonction_js(js, "tenuParAutre") + """
const etat = { langue: "fr", ecriture: false, projet: "p", projets: [{ id: "p" }], profils: [],
  config: { ecriture: true, gestion_droits: true, droits: ["projet.creer"] } };
const t = (cle) => T.fr[cle] ?? cle;
const surAccueil = () => false, pageCourante = () => null, ecriturePage = () => false, verrouAutre = () => null, $ = () => null;
const ids = ["nouveau_projet", "nouveau_depuis_modele", "importer_projet_xml", "nouvelle_page"];
const r = {};
r.lecteur_du_projet = Object.fromEntries(ids.map((i) => [i, etatAction(ACTIONS[i]).actif]));
etat.ecriture = true; etat.config.droits = ["projet.ecrire"];  // écrit le projet ouvert, ne crée pas de projet
r.sans_creer = Object.fromEntries(ids.map((i) => [i, etatAction(ACTIONS[i]).actif]));
console.log(JSON.stringify(r));""")
    # Lecteur du projet ouvert, mais droit de créer : les actions globales restent actives, la page nouvelle non.
    assert r["lecteur_du_projet"] == {"nouveau_projet": True, "nouveau_depuis_modele": True,
                                      "importer_projet_xml": True, "nouvelle_page": False}
    assert r["sans_creer"] == {"nouveau_projet": False, "nouveau_depuis_modele": False, "importer_projet_xml": False,
                               "nouvelle_page": True}


def test_26_verrou_de_page_rendu_sur_l_accueil():
    js = _editeur_js()
    accueil = _fonction_js(js, "montrerAccueil")
    assert "rendreVerrou();" in accueil and "prendreVerrou(p.id)" in accueil
    actualiser = js[js.index("function actualiser() {"):js.index("\n}\n", js.index("function actualiser() {"))]
    assert "!surAccueil()) await prendreVerrou(p.id)" in actualiser


def test_27_ecriture_reussie_meme_si_le_rechargement_echoue():
    js = _editeur_js()
    r = _node_js(_fonction_js(js, "ecrire") + """
const etat = { ecriture: true }, messages = [];
let actualise = 0;
const t = (c) => c, heureLocale = (x) => x, afficherEnLigne = () => {}, resoudreConflit = async () => false;
const message = (m, erreur) => messages.push([typeof m === "function" ? m() : m, !!erreur]);
const actualiser = () => { actualise += 1; };
const api = async () => ({ id: "nouveau" });
const recharger = async () => { throw new Error("réseau coupé"); };
ecrire("/x", "POST", {}).then((r) => console.log(JSON.stringify({ r, messages, actualise })));""")
    assert r == {"r": {"id": "nouveau"}, "messages": [["réseau coupé", True]], "actualise": 1}


# --- n° 30 à 32 : outillage des tests ----------------------------------------------------------------------------


def test_31_sans_xdist_et_garde_des_bases_pg(monkeypatch, request):
    import os
    import subprocess
    import sys
    from pathlib import Path

    from .conftest import BanquePG, url_pg_worker

    racine = Path(__file__).resolve().parent.parent
    r = subprocess.run([sys.executable, "-m", "pytest", "-p", "no:xdist", "--collect-only", "-q", "tests/test_cli.py"],
                       cwd=racine, capture_output=True, text=True, timeout=120,
                       env={**os.environ, "TABLEAU_TEST_PG_URL": ""})
    assert r.returncode == 0, r.stdout + r.stderr
    # Une URL qui ne désigne pas une base de test : arrêt avant toute connexion (la base ne serait pas vidée).
    monkeypatch.setenv("TABLEAU_TEST_PG_URL", "postgresql+psycopg://x:y@127.0.0.1:1/tableau")
    with pytest.raises(pytest.exit.Exception, match="test"):
        url_pg_worker()
    monkeypatch.undo()
    if not os.environ.get("TABLEAU_TEST_PG_URL"):
        return
    # Deux suites sur la même base de worker : la seconde s'arrête, rien n'est vidé.
    request.getfixturevalue("_banque_pg")
    with pytest.raises(pytest.exit.Exception, match="déjà utilisée"):
        BanquePG()


# --- basses -------------------------------------------------------------------------------------------------------


def test_basse_hote_autorise_donne_en_adresse():
    from tableau.api_connexion import hotes_autorises, nom_hote

    hotes = hotes_autorises(["https://Tableau.Exemple.ch/editeur/", "atelier:8000"])
    assert {"tableau.exemple.ch", "atelier"} <= hotes and "https" not in hotes
    assert nom_hote("tableau.exemple.ch:443") == "tableau.exemple.ch"


def test_basse_pages_10a_entre_10_et_11():
    from tableau.db.depot_schemas import _cle_numero

    numeros = ["11", "10a", "2", "10", "A", "10b", "2.10", "2.9", ""]
    assert sorted(numeros, key=_cle_numero) == ["", "2", "2.9", "2.10", "10", "10a", "10b", "11", "A"]


def test_basse_csv_sans_injection_de_formule():
    from tableau.traduction import exporter_csv, importer_csv

    csv = exporter_csv([("fr", "-K1 moteur", {"de": "=HYPERLINK(\"x\")"}), ("fr", "Moteur", {})], ["de"])
    lignes = csv.splitlines()
    assert lignes[1] == "fr;'-K1 moteur;\"'=HYPERLINK(\"\"x\"\")\"" and lignes[2] == "fr;Moteur;"
    (e, _) = importer_csv(csv)
    assert e.source == "-K1 moteur" and e.textes == {"de": "=HYPERLINK(\"x\")"}


def test_basse_gltf_bornes_egales_aux_float32_ecrits():
    """min/max d'un accesseur glTF : exactement les valeurs float32 du binaire (le validateur les compare)."""
    import struct

    from tableau.exports.gltf import _accesseur, _fils

    gltf = {"bufferViews": [], "accessors": [], "materials": [], "meshes": [], "nodes": [], "buffers": [{}]}
    points = [[0.1, 123.456789, -7.3], [1001.7, 0.3, 2.2]]
    binaire = _fils(gltf, {"children": []}, [{"points": points, "de": "-K1:A1", "vers": "-X1:1"}], b"")
    tampon = bytearray()
    _accesseur(gltf, tampon, [[0.1, 0.7, 1e-3], [0.3, -0.9, 3.3]], 34962, avec_bornes=True)
    for acc, donnees in ((gltf["accessors"][0], binaire), (gltf["accessors"][1], bytes(tampon))):
        vue = gltf["bufferViews"][acc["bufferView"]]
        v = struct.unpack(f"<{3 * acc['count']}f", donnees[vue["byteOffset"]:vue["byteOffset"] + vue["byteLength"]])
        assert acc["min"] == [min(v[i::3]) for i in range(3)] and acc["max"] == [max(v[i::3]) for i in range(3)]


def test_basse_verifier_svg_signale_ce_que_le_rendu_retire():
    from tableau.bibliotheque.controle import svg_omis, verifier_svg
    from tableau.bibliotheque.svg import PROFONDEUR_MAX, contenu_sur

    s = ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:i="urn:i" viewBox="0 0 10 10" width="10">'
         '<g i:label="calque"><path d="M0 0" marker-end="url(#m)" stroke="#000"/></g></svg>')
    assert verifier_svg(s) == []  # rien de dangereux : le dessin se charge
    assert svg_omis(s) == ["attributs retirés au rendu : label, marker-end"]
    assert "marker-end" not in contenu_sur(s) and "stroke" in contenu_sur(s)
    profond = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1">' + "<g>" * (PROFONDEUR_MAX + 1) \
        + "</g>" * (PROFONDEUR_MAX + 1) + "</svg>"
    assert svg_omis(profond) == [f"imbrication au-delà de {PROFONDEUR_MAX} niveaux, retirée au rendu"]


def test_basse_nomenclature_recapitulative_par_unite():
    """Un même câble compté en mètres (longueur saisie) et en pièces (longueur manquante) : deux lignes, pas une
    somme de mètres et de pièces."""
    from tableau.db.nomenclature import LigneNomenclature, _regrouper

    def ligne(repere, quantite, unite):
        return LigneNomenclature(structure="=A1", repere=repere, type="article", quantite=quantite, unite=unite,
                                 article="acme:CABLE-3G1.5", reference="3G1.5", reperes=[repere])

    r = _regrouper([ligne("-W1", 12.5, "m"), ligne("-W2", 1, None), ligne("-W3", 3, "m")])
    assert [(l.quantite, l.unite, l.reperes) for l in r] == [(1, None, ["-W2"]), (15.5, "m", ["-W1", "-W3"])]


def test_basse_corps_trop_gros_refuse_des_le_depassement(monkeypatch):
    """Un corps plus gros que la limite de sa route : 413, par `Content-Length` sans rien lire, sinon dès que le
    flux dépasse (les morceaux suivants ne sont pas lus) ; un corps admis arrive entier à la route."""
    import asyncio

    from tableau import api

    monkeypatch.setattr(api, "CORPS_MAX", 10)
    recus, envoyes = [], []

    async def route(scope, receive, send):
        m = await receive()
        recus.append(m["body"])
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    def flux(morceaux):
        lus = []

        async def receive():
            lus.append(1)
            return {"type": "http.request", "body": morceaux[len(lus) - 1], "more_body": len(lus) < len(morceaux)}
        return receive, lus

    async def send(m):
        envoyes.append(m)

    def appeler(entetes, morceaux):
        envoyes.clear()
        receive, lus = flux(morceaux)
        scope = {"type": "http", "method": "POST", "path": "/pages/x/objets", "headers": entetes, "query_string": b""}
        asyncio.run(api.LimiteCorps(route)(scope, receive, send))
        return envoyes[0]["status"], len(lus)

    assert appeler([(b"content-length", b"11")], [b"x" * 11]) == (413, 0)  # rien lu
    assert appeler([], [b"x" * 6, b"x" * 6, b"x" * 6, b"x" * 6]) == (413, 2)  # arrêt au 2e morceau
    assert appeler([], [b"abc", b"def"]) == (200, 2) and recus == [b"abc"]
    assert api.limite_corps("/profils/demo/projets.xml") > api.limite_corps("/pages/x/objets")


def test_basse_corps_trop_gros_api(fabrique, url_base, monkeypatch):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.exports import xml_projet

    monkeypatch.setattr(xml_projet, "TAILLE_MAX", 100)
    c = TestClient(creer_app(url_base, acteur="DR", ecriture=True))
    r = c.post("/profils/demo/projets.xml?code_projet=GROS", content=b"<" * 101, headers={"Content-Type": "application/xml"})
    assert r.status_code == 413 and "au plus 100 octets" in r.json()["detail"]


def test_basse_champ_absent_refuse_en_422(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app

    _, bornier = _api_p1(fabrique)
    c = TestClient(creer_app(url_base, acteur="DR", ecriture=True))
    r = c.post(f"/appareils/{bornier}/bornes", json={"nombre": 2})  # `article` manque : avant, KeyError → 500
    assert r.status_code == 422 and "'article'" in r.json()["detail"]
    assert c.post(f"/appareils/{bornier}/verrou").status_code == 200  # corps facultatif : toujours admis


def test_basse_docs_et_openapi_derriere_la_garde(url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app

    c = TestClient(creer_app(url_base, ecriture=True, authentification="mot_de_passe"))
    for chemin in ("/docs", "/openapi.json", "/redoc"):
        assert c.get(chemin).status_code in (401, 404), chemin
    assert c.get("/docs").status_code == 401 and c.get("/openapi.json").status_code == 401
    libre = TestClient(creer_app(url_base, acteur="DR"))
    assert libre.get("/openapi.json").json()["info"]["title"] == "tableau"
    assert "swagger" in libre.get("/docs").text.lower()
    assert libre.get("/docs", headers={"Host": "ailleurs.example"}).status_code == 400  # hôte contrôlé aussi


# --- basses : éditeur ---------------------------------------------------------------------------------------------


def _registre_js(js: str) -> str:
    textes = js[js.index("const T = {"):js.index("\n};\n", js.index("const T = {")) + 3]
    return textes + js[js.index("const projetOuvert = "):js.index("const NS = ")]


def test_basse_entrees_grisees_sur_page_ou_bornier_tenus_par_un_autre():
    js = _editeur_js()
    r = _node_js(_registre_js(js) + _fonction_js(js, "etatAction") + _fonction_js(js, "tenuParAutre") + """
const etat = { langue: "fr", ecriture: true, projet: "p", projets: [{ id: "p" }], profils: [], config: { ecriture: true } };
const t = (cle, p = {}) => (T.fr[cle] ?? cle).replace("{q}", p.q);
const surAccueil = () => false, pageCourante = () => null, ecriturePage = () => true, verrouAutre = () => null;
let bornier = { dataset: {} };
const $ = (sel) => (sel === "#bornier" ? bornier : null);
const page = (verrou) => ({ type: "page", page: { id: "p1", verrou } });
const ap = (verrou) => ({ type: "appareil", genre: "bornier", ap: { id: "x1", verrou, fonctions: [] } });
const borne = { type: "borne", borne: { id: "b1", rang: 2, principale: false }, rangs: 3 };
const r = {
  page_autre: etatAction(ACTIONS.renommer_page, page({ detenteur: "PJ", a_moi: false })),
  page_moi: etatAction(ACTIONS.renommer_page, page({ detenteur: "DR", a_moi: true })).actif,
  ouvrir_page_autre: etatAction(ACTIONS.ouvrir_page, page({ detenteur: "PJ", a_moi: false })).actif,
  bornier_autre: etatAction(ACTIONS.ajouter_bornes, ap({ detenteur: "PJ", a_moi: false })),
  bornier_libre: etatAction(ACTIONS.ajouter_bornes, ap(null)).actif,
};
bornier = { dataset: { reservePar: "PJ" } };
r.borne_reservee = etatAction(ACTIONS.borne_monter, borne).raison;
bornier = { dataset: { refus: "écriture refusée : droit projet.ecrire" } };
r.borne_refus = etatAction(ACTIONS.borne_monter, borne).raison;
console.log(JSON.stringify(r));""")
    assert r["page_autre"] == {"visible": True, "actif": False, "raison": "Réservé par PJ"}
    assert r["page_moi"] and r["ouvrir_page_autre"] and r["bornier_libre"]
    assert r["bornier_autre"]["raison"] == "Réservé par PJ"
    assert r["borne_reservee"] == "Réservé par PJ" and r["borne_refus"] == "écriture refusée : droit projet.ecrire"


def test_basse_refus_de_reservation_affiche_tel_quel():
    js = _editeur_js()
    r = _node_js(_fonction_js(js, "marquerReserve") + _fonction_js(js, "ecritureSur") + _fonction_js(js, "reserver")
                 + _fonction_js(js, "rendreReserve") + """
const reservations = new Map(), messages = [];
const etat = { ecriture: true };
const t = (cle, p) => `${cle}:${p.q}`, message = (m) => messages.push(m);
const note = { hidden: true, textContent: "" };
const hote = { dataset: {}, classList: { toggle: () => {} }, querySelector: () => note, prepend: () => {} };
const refus = (statut, detenteur) => async () => { const e = new Error(`refus ${statut}`); e.statut = statut; e.detenteur = detenteur; throw e; };
let api = refus(403, null);
(async () => {
  await reserver(hote, ["x1"]);
  const r403 = { note: note.textContent, ecriture: ecritureSur(hote), messages: [...messages] };
  api = refus(409, "PJ");
  await reserver(hote, ["x2"]);
  console.log(JSON.stringify({ r403, r409: { note: note.textContent, ecriture: ecritureSur(hote) } }));
})();""")
    assert r["r403"] == {"note": "refus 403", "ecriture": False, "messages": ["refus 403"]}  # plus « Réservé par ? »
    assert r["r409"] == {"note": "reserve_par:PJ", "ecriture": False}


def test_basse_simulation_pas_annoncee_enregistree():
    js = _editeur_js()
    r = _node_js(_fonction_js(js, "estSimulation") + _fonction_js(js, "api") + """
const enregistrement = { enCours: 0, erreur: null, le: null }, operation = {};
let affichages = 0;
const afficherEnregistrement = () => { affichages += 1; };
const appelApi = async (chemin, options) => ({ chemin, entetes: options.entetes || null });
(async () => {
  const sim1 = await api("/pages/p/dxf?simuler=true", { method: "POST", body: "x", type: "application/dxf" });
  const sim2 = await api("/projets/p/numeroter-reperes", { method: "POST", body: { simuler: true } });
  const avant = { affichages, le: enregistrement.le };
  await api("/projets/p/numeroter-reperes", { method: "POST", body: { simuler: false } });
  console.log(JSON.stringify({ sim1: sim1.entetes, sim2: sim2.entetes, avant, apres: affichages, le: !!enregistrement.le }));
})();""")
    assert r == {"sim1": None, "sim2": None, "avant": {"affichages": 0, "le": None}, "apres": 2, "le": True}


def test_basse_deplacement_avec_dialogue_de_conflit():
    js = _editeur_js()
    corps = _fonction_js(js, "deplacerSelection")
    assert "resoudreConflit(e)" in corps and "texteRefus(e)" in corps
    assert "texteRefus(e)" in _fonction_js(js, "ecrire")


def test_basse_dialogues_titres_et_boucle_de_focus():
    import re

    from .test_ui_contextuels_accueil import _html

    html = _html()
    js = _editeur_js()
    ids = set(re.findall(r'\bid="([^"]+)"', html))
    for d in re.finditer(r"<dialog\b([^>]*)>", html):
        attrs = d.group(1)
        if 'id="atelier"' in attrs:
            assert 'setAttribute("aria-labelledby", "at-titre")' in (EDITEUR_DIR / "atelier.js").read_text(encoding="utf-8")
            continue
        if 'id="editeur-symboles"' in attrs:  # titre posé par symboles.js, comme l'atelier
            assert 'setAttribute("aria-labelledby", "es-titre")' in (EDITEUR_DIR / "symboles.js").read_text(encoding="utf-8")
            continue
        m = re.search(r'aria-labelledby="([^"]+)"', attrs)
        assert m and m.group(1) in ids, attrs
    assert 'document.addEventListener("keydown", boucleFocus, true)' in js
    r = _node_js(_fonction_js(js, "boucleFocus") + """
const el = (nom) => ({ nom, disabled: false, getClientRects: () => [1], closest: () => null, focus() { document.activeElement = this; } });
const a = el("a"), b = el("b"), c = el("c");
const dialogue = { contains: (x) => [a, b, c].includes(x), querySelectorAll: () => [a, b, c] };
const document = { activeElement: c, querySelectorAll: () => [dialogue] };
const tab = (shiftKey) => { const ev = { key: "Tab", shiftKey, preventDefault() { this.fait = true; } }; boucleFocus(ev); return [document.activeElement.nom, !!ev.fait]; };
const r = [tab(false)];            // dernier → premier
r.push(tab(true));                 // premier, Maj+Tab → dernier
document.activeElement = b; r.push(tab(false));  // au milieu : le navigateur fait
console.log(JSON.stringify(r));""")
    assert r == [["a", True], ["c", True], ["b", False]]


def test_basse_maj_f10_pendant_un_outil_arme_vise_la_page():
    js = _editeur_js()
    r = _node_js(_fonction_js(js, "contexteClavier") + """
const document = { activeElement: null, body: { classList: { contains: () => false } } };
const etat = { page: "p", outil: "placer", selection: { id: "s1", type: "placement" } };
const contexteZone = () => ({ type: "page_vide" }), centreZone = () => ({ x: 1, y: 2 });
const selectionCourante = () => [etat.selection];
const svg = () => ({ querySelector: () => ({ getBoundingClientRect: () => ({ left: 0, top: 0, width: 0, height: 0 }) }) });
const contexteObjetPage = () => ({ type: "placement" }), contexteDe = () => null;
const arme = contexteClavier().c.type;
etat.outil = "selection";
console.log(JSON.stringify([arme, contexteClavier().c.type]));""")
    assert r == ["page_vide", "placement"]


def test_basse_nouveau_projet_alt_n():
    js = _editeur_js()
    ligne = js[js.index("  nouveau_projet: {"):js.index("\n", js.index("faire: () => nouveauProjet()"))]
    assert 'touche: "Ctrl+N"' in ligne and 'autres: ["Alt+N"]' in ligne


# --- basses : outillage (routes jamais appelées par l'API dans les tests) -----------------------------------------


def _base_api(tmp_path, preparer):
    from tableau.db.base import creer_moteur, fabrique_sessions

    from .conftest import migrer_modele

    url = f"sqlite:///{tmp_path / 'api.db'}"
    migrer_modele(url)
    with ouvrir_session(fabrique_sessions(creer_moteur(url)), "test") as s:
        ids = preparer(s)
        s.commit()
    return url, ids


def test_basse_api_article_cable_lu_et_ecrit_dans_le_profil(tmp_path, copie_demo):
    import yaml
    from fastapi.testclient import TestClient

    from tableau.api import creer_app

    from .test_cables import _scene
    from .test_cables_fiches_finitions import _fiches_croisees
    from .test_projets import charger_demo

    def preparer(s):
        sc = _scene(s)
        charger_demo(s, copie_demo)  # même profil, dossier de la copie (écrivable)
        w6, _, _, _ = _fiches_croisees(sc, s)
        return str(w6.id)

    url, w6 = _base_api(tmp_path, preparer)
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    lu = c.get(f"/appareils/{w6}/article_cable", params={"reference": "CBL-LU"}).json()
    assert lu["cle"] == "acme:CBL-LU" and yaml.safe_load(lu["yaml"])["articles"][0]["reference"] == "CBL-LU"
    assert c.post(f"/appareils/{w6}/article_cable", json={}).status_code == 422  # référence requise
    r = c.post(f"/appareils/{w6}/article_cable", json={"reference": "CBL-API"})
    assert r.status_code == 200 and r.json()["cle"] == "acme:CBL-API" and r.json()["chargement"] == "chargee"
    assert (copie_demo / "bibliotheque" / "catalogues" / "articles-crees.yaml").read_text(encoding="utf-8").count("CBL-API") == 1
    assert c.post(f"/appareils/{w6}/article_cable", json={"reference": "CBL-API"}).status_code == 409  # déjà écrit
    assert c.post(f"/appareils/{w6}/article_cable", json={"reference": "CBL-API", "remplacer": True}).json()["remplace"]
    assert TestClient(creer_app(url)).post(f"/appareils/{w6}/article_cable", json={"reference": "X"}).status_code == 403


def test_basse_api_actualiser_toutes_les_insertions(tmp_path):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import creer_moteur, fabrique_sessions
    from tableau.db.depot_projets import creer_projet
    from tableau.db.depot_schemas import creer_page
    from tableau.db.schemas import InsertionMacro

    from .test_projets import charger_demo

    def preparer(s):
        charger_demo(s)
        p = creer_projet(s, "demo", "P1", "Projet un")
        page = creer_page(s, p, "1", "Départs", "=A1+S01")
        s.flush()
        return str(p.id), str(page.id)

    url, (projet, page) = _base_api(tmp_path, preparer)
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    assert c.post(f"/pages/{page}/macros", json={"code": "depart-relais", "x": 50, "y": 40}).status_code == 200
    assert c.post(f"/projets/{projet}/insertions/actualiser", json={}).json() == []  # rien de périmé
    with ouvrir_session(fabrique_sessions(creer_moteur(url)), "test") as s:  # la macro du profil « a changé »
        for ins in s.query(InsertionMacro):
            ins.empreinte = "0" * 64
        s.commit()
    assert c.get(f"/projets/{projet}/insertions").json()[0]["etat"] == "perimee"
    sim = c.post(f"/projets/{projet}/insertions/actualiser", json={"simulation": True}).json()
    assert [x["etat"] for x in sim] == ["simulation"]
    assert c.get(f"/projets/{projet}/insertions").json()[0]["etat"] == "perimee"  # rien d'écrit
    assert len(c.post(f"/projets/{projet}/insertions/actualiser", json={}).json()) == 1
    assert c.get(f"/projets/{projet}/insertions").json()[0]["etat"] == "a_jour"
    assert TestClient(creer_app(url)).post(f"/projets/{projet}/insertions/actualiser", json={}).status_code == 403


def test_basse_api_lignes_de_rapport_d_un_appareil(tmp_path):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.depot_rapports import actualiser, ajouter_rapport

    from .test_cables import _scene

    def preparer(s):
        sc = _scene(s)
        p = sc["projet"]
        ajouter_rapport(s, p, "nomenclature", "100", structure="=A1&RAP")
        actualiser(s, p)
        x1 = next(a for a in p.appareils if a.repere == "=A1+S01-X1")
        return str(x1.id)

    url, x1 = _base_api(tmp_path, preparer)
    c = TestClient(creer_app(url, acteur="DR"))
    lignes = c.get(f"/appareils/{x1}/lignes_rapport").json()  # une par article de ses bornes
    assert {(x["formulaire"], x["nom"]) for x in lignes} == {("nomenclature", "=A1&RAP/100")} and lignes[0]["ligne"] == 0
    assert c.get("/appareils/00000000-0000-0000-0000-000000000000/lignes_rapport").status_code == 404


def test_32_texte_multilingue_dans_la_langue_pas_le_premier():
    """Sous PostgreSQL (JSONB), un texte multilingue revient les clés triées (« de » avant « fr ») : la ligne de
    commande ne prend plus « le premier » mais la langue d'affichage, à défaut le français."""
    from tableau.constats import LANGUE, dans_la_langue

    jsonb = {"de": "Relaisabgang", "fr": "Départ relais"}
    assert dans_la_langue(jsonb) == "Départ relais" and dans_la_langue(jsonb, "de") == "Relaisabgang"
    jeton = LANGUE.set("en")
    try:
        assert dans_la_langue(jsonb) == "Départ relais" and dans_la_langue({"en": "Relay"}) == "Relay"
    finally:
        LANGUE.reset(jeton)
    assert dans_la_langue({}) == "" and dans_la_langue(None, defaut="x") == "x"


def test_32b_dernier_recours_francais_puis_ordre_alphabetique():
    """Hors ligne de commande aussi, un texte multilingue absent dans la langue visée se lit en français, puis dans
    la première langue par ordre alphabétique : plus « le premier » du dictionnaire, qui dépend de la base."""
    from tableau.constats import dans_les_langues
    from tableau.db.nomenclature import texte_langue

    jsonb = {"de": "Relaisabgang", "fr": "Départ relais"}  # l'ordre des clés rendu par JSONB
    assert dans_les_langues(jsonb, "en") == "Départ relais" and dans_les_langues(jsonb, None, "de") == "Relaisabgang"
    assert dans_les_langues({"it": "Uscita", "en": "Relay"}, "es") == "Relay"  # trié, pas l'ordre d'écriture
    assert dans_les_langues({"de": "", "en": "Relay"}, "de") == "Relay" and dans_les_langues({}, defaut=None) is None
    assert texte_langue(jsonb, "en", "it") == "Départ relais"


def test_32b_nom_de_page_en_francais_si_absent_dans_la_langue_du_projet(session, fabrique, url_base):
    """Page nommée en allemand et en français (dans cet ordre, celui de JSONB) d'un projet en anglais : l'éditeur et
    le cartouche montrent le nom français, plus l'allemand."""
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.depot_projets import creer_projet
    from tableau.db.depot_schemas import calculer_schema, creer_page
    from tableau.schemas.rendu import valeurs_cartouche

    from .test_projets import charger_demo

    charger_demo(session)
    p = creer_projet(session, "demo", "P32", "Projet", langue="en")
    page = creer_page(session, p, "1", nom={"de": "Übersicht", "fr": "Synoptique"})
    session.commit()
    assert valeurs_cartouche(page, calculer_schema(session, p))["page.nom"] == "Synoptique"
    projet = str(p.id)
    c = TestClient(creer_app(url_base, acteur="DR"))
    pages = c.get(f"/projets/{projet}/schema").json()["pages"]
    assert [x["nom"] for x in pages] == ["Synoptique"]


def test_32b_editeur_texte_dans_la_langue_puis_francais():
    """Éditeur : même règle que le serveur (JSON de PostgreSQL aux clés triées, « de » avant « fr »)."""
    r = _node_js("const etat = { langue: 'en' };\n" + _fonction_js(_editeur_js(), "texteLangue") + """
console.log(JSON.stringify([texteLangue({ de: "Übersicht", fr: "Synoptique" }), texteLangue({ en: "Overview", fr: "Synoptique" }),
  texteLangue({ it: "Sinottico", de: "Übersicht" }), texteLangue({ de: "", it: "x" }), texteLangue("brut"), texteLangue(null)]));""")
    assert r == ["Synoptique", "Overview", "Übersicht", "x", "brut", ""]
