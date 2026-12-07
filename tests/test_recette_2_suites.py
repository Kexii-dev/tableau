"""Suites de la recette n° 2 (docs/recette-2026-11-16-n2.md, décisions de l'architecte) : éditeur en anglais, noms des
données du profil dans la langue de l'interface, saisie qui ne dépend plus de l'événement `close`, ligne de liaison
tracée par-dessus des points de connexion qu'elle ne raccorde pas, défauts mineurs."""

from __future__ import annotations

import json
import re
import shutil
import subprocess

import pytest
from fastapi.testclient import TestClient

from tableau.api import creer_app
from tableau.bibliotheque.schema import GabaritFonction
from tableau.cli import main
from tableau.db.base import ouvrir_session
from tableau.db.depot_projets import ajouter_appareil
from tableau.db.depot_schemas import (
    constats_lignes_liaison,
    creer_page,
    dessiner_liaison,
    placer,
)
from tableau.regles import CATALOGUE, VERIFIABLES_EN_LIGNE

from .conftest import PROFIL_DEMO
from .test_schemas import DOC, _fonction, projet_demo

EDITEUR = PROFIL_DEMO.parents[1] / "src" / "tableau" / "editeur"
NODE = shutil.which("node")


def _js() -> str:
    return (EDITEUR / "editeur.js").read_text(encoding="utf-8")


def _fonction_js(js: str, nom: str) -> str:
    debut = re.search(rf"^(?:async )?function {nom}\(", js, re.M)
    assert debut, nom
    return js[debut.start():js.index("\n}\n", debut.start()) + 3]


def _textes(js: str) -> dict[str, dict[str, str]]:
    """Blocs fr, de, en de `const T`, évalués par node."""
    bloc = js[js.index("const T = {"):js.index("\n};\n", js.index("const T = {")) + 3]
    sortie = subprocess.run([NODE], input=bloc + "\nconsole.log(JSON.stringify(T));", capture_output=True, text=True,
                            timeout=30, check=True).stdout
    return json.loads(sortie)


# --- 1. éditeur en anglais ------------------------------------------------------------------------------------


@pytest.mark.skipif(NODE is None, reason="node absent")
def test_editeur_en_anglais_complet():
    """Trois langues, mêmes clés, mêmes paramètres `{x}` ; l'anglais est proposé et n'est pas une copie du français."""
    t = _textes(_js())
    assert set(t) == {"fr", "de", "en"}
    assert set(t["fr"]) == set(t["de"]) == set(t["en"]) and len(t["en"]) > 570
    for cle, fr in t["fr"].items():
        for lg in ("de", "en"):
            assert sorted(re.findall(r"\{(\w+)\}", t[lg][cle])) == sorted(re.findall(r"\{(\w+)\}", fr)), (lg, cle)
    pareils = [c for c, v in t["en"].items() if v == t["fr"][c] and re.search(r"[a-zéèà]{4}", v)]
    assert len(pareils) < 40, pareils  # mots identiques dans les deux langues (« Description », « Page »…) seulement
    assert not [c for c, v in t["en"].items() if re.search(r"[éèàçù]", v)]
    html = (EDITEUR / "index.html").read_text(encoding="utf-8")
    # Langue : Affichage › Langue (actions du registre), plus la liste `#langue` du bandeau.
    assert 'langue_en: { cle: "langue_en", groupe: "langue"' in _js() and "English" in t["en"]["langue_en"]
    # Infobulles traduites aussi (plus de « Page précédente » en dur).
    assert not re.search(r'\stitle="[^"]*[a-zé]{3}', html)
    assert 'el.title = t(el.dataset.tTitle)' in _fonction_js(_js(), "traduire")


def test_api_controles_en_anglais(fabrique, url_base):
    """L'éditeur envoie `Accept-Language: en` : les contrôles arrivent en anglais, les libellés des règles aussi."""
    assert all(r.libelle.get("en") for r in CATALOGUE.values())
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "ancien") as s:
        p = projet_demo(s)
        ajouter_appareil(s, p, identifiant="-K9", structure="=A1+S01")  # sans article : appareil.article
        s.commit()
    c = TestClient(creer_app(url))
    constats = c.get("/profils/demo/projets/P1/controles", headers={"Accept-Language": "en"}).json()
    assert constats and all(x["texte"] == x["message"] for x in c.get("/profils/demo/projets/P1/controles").json())
    traduits = [x for x in constats if x["texte"] != x["message"]]
    assert traduits and not [x["texte"] for x in constats if re.search(r"[éèàç]", x["texte"])]
    regles = {r["code"]: r["libelle"] for r in c.get("/regles").json()}
    assert regles["schema.ligne_sur_point"]["en"].startswith("connection line")


# --- 2. noms des données du profil dans la langue de l'interface ----------------------------------------------


def test_nom_de_fonction_multilingue_dans_le_profil():
    g = GabaritFonction(definition="bobine", nom={"fr": "bobine", "de": "Spule", "en": "coil"})
    assert g.nom == "bobine" and g.noms == {"fr": "bobine", "de": "Spule", "en": "coil"}  # le premier : identifiant
    simple = GabaritFonction(definition="bobine", nom="bobine")  # compatibilité : une chaîne simple reste admise
    assert simple.nom == "bobine" and simple.noms is None and "noms" not in simple.model_dump()
    with pytest.raises(ValueError):
        GabaritFonction(definition="bobine", nom={"fr": " "})


def test_api_noms_du_profil_dans_la_langue_de_l_interface(fabrique, url_base):
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "ancien") as s:
        p = projet_demo(s)
        s.commit()
        ident = str(p.id)
    c = TestClient(creer_app(url))

    def lire(langue):
        sc = c.get(f"/projets/{ident}/schema", headers={"Accept-Language": langue}).json()
        k1 = next(a for a in sc["appareils"] if a["repere"].endswith("-K1"))
        x1 = next(a for a in sc["appareils"] if a["repere"].endswith("-X1"))
        return ({f["nom"]: f["nom_affiche"] for f in k1["fonctions"]}, {f["nom_affiche"] for f in x1["fonctions"]},
                {x["code"]: x["libelle"] for x in sc["controles"]["schemas"]})

    k1, x1, schemas = lire("de")
    assert k1 == {"bobine": "Spule", "contact": "Kontakt"}  # `nom` reste l'identifiant
    assert "Etage" in x1 and "Klemmenleistendefinition" in x1  # nom du profil ; défaut : libellé de la définition
    assert schemas["complet"] == "Alle Prüfungen" and schemas["etude"] == "In Bearbeitung"
    k1, x1, schemas = lire("en")
    assert k1 == {"bobine": "coil", "contact": "contact"} and "Terminal strip definition" in x1
    assert schemas["complet"] == "All checks"
    k1, _, schemas = lire("fr")
    assert k1 == {"bobine": "bobine", "contact": "contact"} and schemas["complet"] == "Toutes les vérifications"
    js = _js()
    assert "nomAffiche(f)" in _fonction_js(js, "nomFonction")
    assert "texteLangue(s.libelle)" in _fonction_js(js, "remplirSchemasControle")


# --- 3. saisie résolue sans l'événement `close` ---------------------------------------------------------------


@pytest.mark.skipif(NODE is None, reason="node absent")
def test_saisie_resolue_sans_evenement_close():
    """Un navigateur dont la vue n'est pas rendue ne délivre pas `close` : la saisie restait en attente et les
    écritures partaient plus tard d'un coup. Elle se résout dès la validation ; une double soumission ne compte
    qu'une fois ; l'annulation résout `null`."""
    js = _js()
    dom = r"""
    const elements = {};
    function element(id) {
      if (!elements[id]) elements[id] = { id, textContent: "", hidden: false, value: "", children: [], style: {},
        open: false, focus() {}, select() {}, append(...x) { this.children.push(...x); }, replaceChildren() { this.children = []; },
        setAttribute() {}, removeAttribute() {}, addEventListener(ev, f) { (this.ecoutes ||= {})[ev] = f; },
        showModal() { this.open = true; }, close() { this.open = false; /* pas d'événement close */ },
        requestSubmit() { this.onsubmit({ preventDefault() {} }); } };
      return elements[id];
    }
    const $ = (s) => element(s.replace("#", ""));
    const document = { activeElement: null, createElement: (tag) => ({ tagName: tag.toUpperCase(), value: "", type: "",
      append() {}, addEventListener(ev, f) { (this.ecoutes ||= {})[ev] = f; }, setAttribute() {}, removeAttribute() {},
      focus() {}, select() {}, replaceChildren() {} }) };
    const t = (c) => c;
    """
    script = "\n".join([dom, _fonction_js(js, "saisir"), r"""
    (async () => {
      const r = [];
      const p1 = saisir({ champs: [{ nom: "n", libelle: "N" }] });
      const champ = $("#saisie-champs").children.find((x) => x.tagName === "LABEL") || null;
      $("#saisie-formulaire").onsubmit({ preventDefault() {} });
      $("#saisie-formulaire").onsubmit({ preventDefault() {} });  // double soumission
      r.push(await p1);
      r.push($("#saisie").open);
      const p2 = saisir({ texte: "?" });
      $("#saisie-annuler").onclick();
      r.push(await p2);
      const p3 = saisir({ texte: "?" });
      $("#saisie").oncancel({ preventDefault() {} });  // Échap
      r.push(await p3);
      console.log(JSON.stringify(r));
    })();
    """])
    sortie = subprocess.run([NODE], input=script, capture_output=True, text=True, timeout=30, check=True).stdout
    assert json.loads(sortie) == [{"n": ""}, False, None, None]
    corps = _fonction_js(js, "saisir")
    assert "resoudre(resultat)" in corps and "if (fini) return;" in corps and "d.onclose = () => { if (!d.open) terminer(null); };" in corps


# --- 4. ligne de liaison tracée par-dessus d'autres points de connexion -----------------------------------------


def _bornes_alignees(session, projet):
    """-X1:3 : points (150, 80) haut et (150, 90) bas ; -X1:4 : (150, 120) haut et (150, 130) bas."""
    page = creer_page(session, projet, "21", "Bornes", DOC)
    placer(session, page, _fonction(projet, "-X1", designation="3"), 147.5, 80)
    placer(session, page, _fonction(projet, "-X1", designation="4"), 147.5, 120)
    return page


def test_ligne_qui_passe_sur_des_points_sans_les_raccorder(session):
    projet = projet_demo(session)
    page = _bornes_alignees(session, projet)
    dessiner_liaison(session, page, 150, 80, 150, 130)  # en droite par-dessus -X1:3 (bas) et -X1:4 (haut)
    sur = [c for c in constats_lignes_liaison(page) if c.regle == "schema.ligne_sur_point"]
    assert [str(c.message) for c in sur] == [
        "ligne de liaison : la ligne passe sur le point =A1+S01-X1:3 sans le raccorder",
        "ligne de liaison : la ligne passe sur le point =A1+S01-X1:4 sans le raccorder"]
    assert sur[0].gravite.value == "avertissement" and sur[0].objet.startswith("=A1+S01&EFS/21.")
    assert sur[0].message.texte("en") == "connection line: the line runs over connection point =A1+S01-X1:3 without connecting it"
    assert sur[0].message.texte("de") == "Verbindungslinie: die Linie läuft über den Anschluss =A1+S01-X1:3, verbindet ihn aber nicht"
    assert "schema.ligne_sur_point" in VERIFIABLES_EN_LIGNE and CATALOGUE["schema.ligne_sur_point"].en_ligne
    # Une ligne qui aboutit sur un point ne le « traverse » pas.
    page2 = creer_page(session, projet, "22", "Bornes", DOC)
    placer(session, page2, _fonction(projet, "-X1", designation="3"), 147.5, 80)
    dessiner_liaison(session, page2, 150, 90, 200, 90)
    assert not [c for c in constats_lignes_liaison(page2) if c.regle == "schema.ligne_sur_point"]


def test_api_ligne_sur_point_signalee_a_la_pose_en_anglais(fabrique, url_base):
    """Vérifiée en ligne (schéma du standard de démonstration) : l'avertissement arrive avec la réponse de la pose,
    dans la langue de l'interface."""
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "ancien") as s:
        page = _bornes_alignees(s, projet_demo(s))
        s.commit()
        ident = str(page.id)
    c = TestClient(creer_app(url, acteur="dr", ecriture=True))
    r = c.post(f"/pages/{ident}/lignes_liaison", json={"x1": 150, "y1": 80, "x2": 150, "y2": 130},
               headers={"Accept-Language": "en"})
    assert r.status_code == 200
    constats = [x for x in json.loads(r.headers["X-Tableau-Constats"]) if x["regle"] == "schema.ligne_sur_point"]
    assert [x["texte"] for x in constats] == [
        "connection line: the line runs over connection point =A1+S01-X1:3 without connecting it",
        "connection line: the line runs over connection point =A1+S01-X1:4 without connecting it"]


# --- 5. défauts mineurs -----------------------------------------------------------------------------------------


def test_editeur_defauts_mineurs():
    js = _js()
    # Butée posée depuis la liste d'accessoires du rail : « rail R1 », « accessoire de R1 » (plus « R1 · … · R1 »).
    assert 't("acc_sur_rail", { r: a.rail })' in js and 't("acc_source", { s: a.source })' in js
    # Appareil de porte : l'aide ne parle plus du rail.
    corps = _fonction_js(js, "cleAideImplanter")
    assert '"porte"' in corps and "aide_implanter_porte" in corps and "aide_implanter_libre" in corps
    # « + bornes » : l'article du bornier est proposé.
    assert "valeur: ap.article || etat.articleBorne" in _fonction_js(js, "ajouterBornes")
    # Changement de langue : le message affiché est réécrit dans la nouvelle langue.
    assert "message.source()" in _fonction_js(js, "retraduireMessage") and "retraduireMessage();" in js
    assert not re.search(r"\bmessage\(t\(", js)  # les messages traduits passent une fonction (`() => t(…)`)


def test_cli_implantation_montrer_colonne_du_type(fabrique, url_base, capsys):
    """« zone interdite au perçage » débordait de la colonne du type : les colonnes suivantes restent alignées."""
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "ancien") as s:
        projet_demo(s)
        s.commit()
    base = ["--db", url, "--acteur", "dr"]
    assert main([*base, "page", "ajouter", "demo", "P1", "31", "--structure", "=A1+S01", "--type", "implantation"]) == 0
    assert main([*base, "implantation", "objet", "demo", "P1", "31", "plaque", "0", "0", "--article", "acme:MP-600x800"]) == 0
    assert main([*base, "implantation", "objet", "demo", "P1", "31", "zone_interdite", "40", "470", "--largeur", "520",
                 "--hauteur", "40"]) == 0
    capsys.readouterr()
    assert main([*base, "implantation", "montrer", "demo", "P1"]) == 0
    lignes = [x for x in capsys.readouterr().out.splitlines() if re.match(r"\s+[PZ]\d ", x)]
    assert len(lignes) == 2
    assert len({re.search(r"\d+(?:\.\d+)? × ", x).start() for x in lignes}) == 1, lignes
