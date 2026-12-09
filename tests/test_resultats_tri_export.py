"""Lot V7-3 (grille d'écarts EPLAN, E-11-105 à E-11-107, E-11-044, E-11-045) : liste des résultats de la recherche
triée (objet, propriété, valeur, page, à l'envers) et exportée en CSV, comme les commandes de la liste des résultats
d'EPLAN ; table de remplacement `table()` des expressions de valeur (« Ersetzungstabelle »), qui écrit aussi un nombre
ou un booléen en texte."""

from __future__ import annotations

import csv
import io
import uuid

import pytest

from tableau.db.base import creer_moteur, fabrique_sessions, ouvrir_session
from tableau.db.depot import ErreurDepot
from tableau.db.depot_schemas import ajouter_objet, creer_page
from tableau.db.recherche import TRIS, en_csv, rechercher
from tableau.expressions import evaluer_valeur, verifier_valeur

from .test_edition_annuler_copier import base  # noqa: F401  (fixture)
from .test_schemas import DOC, projet_demo
from .test_ui_contextuels_accueil import registre  # noqa: F401  (fixture)


def _projet(session):
    projet = projet_demo(session)
    p1 = creer_page(session, projet, "1", "Commande", DOC)
    p2 = creer_page(session, projet, "2", "Puissance", DOC)
    ajouter_objet(session, p2, "texte", 10, 10, "pompe A10")
    ajouter_objet(session, p1, "texte", 10, 50, "pompe B2")
    ajouter_objet(session, p1, "texte", 10, 20, "Pompe A2")
    session.flush()
    return projet, p1, p2


def test_tri_des_resultats(session):
    projet, p1, p2 = _projet(session)
    valeurs = lambda tri: [r.valeur for r in rechercher(session, projet, "pompe", categories=["texte"], tri=tri).resultats]  # noqa: E731
    # ordre du projet : page 1 de haut en bas, puis page 2
    assert valeurs(None) == valeurs("lieu") == ["Pompe A2", "pompe B2", "pompe A10"]
    # valeur : sans casse, les nombres par valeur (A2 avant A10)
    assert valeurs("valeur") == ["Pompe A2", "pompe A10", "pompe B2"]
    assert valeurs("-valeur") == ["pompe B2", "pompe A10", "Pompe A2"]
    # page : dans l'ordre des pages, l'ordre du projet départage
    assert valeurs("-page") == ["pompe A10", "Pompe A2", "pompe B2"]
    assert set(TRIS) == {"lieu", "nom", "champ", "valeur", "page"}
    with pytest.raises(ErreurDepot):
        rechercher(session, projet, "pompe", tri="couleur")


def test_export_csv(session):
    projet, *_ = _projet(session)
    r = rechercher(session, projet, "pompe", categories=["texte"], tri="valeur")
    texte = en_csv(r.resultats, "de")
    assert texte.startswith("﻿")
    lignes = list(csv.reader(io.StringIO(texte.removeprefix("﻿")), delimiter=";"))
    assert lignes[0] == ["Objekt", "Eigenschaft", "Wert", "Seite", "Nicht änderbar"]
    assert [x[2] for x in lignes[1:]] == ["Pompe A2", "pompe A10", "pompe B2"]
    assert lignes[1][3] and lignes[1][4] == ""
    assert en_csv(r.resultats).startswith("﻿Objet;Propriété;Valeur;Page;")
    # recette n° 7 : la colonne « Propriété » porte le nom lisible de la liste, pas la clé interne
    assert {x[1] for x in lignes[1:]} == {"Text"}


def test_nom_lisible_des_champs():
    from tableau.db.recherche import libelle_champ

    assert libelle_champ("libelle.fr") == "Texte (fr)"
    assert libelle_champ("identifiant", "de") == "BMK"
    assert libelle_champ("proprietes.tension", "en") == "Property (tension)"
    assert libelle_champ("mnemonique", "en") == "Symbolic address"
    assert libelle_champ("inconnu.x") == "inconnu.x"


def test_noms_des_champs_comme_l_editeur(registre):  # noqa: F811
    from tableau.constats import catalogue

    for langue in ("fr", "de", "en"):
        js = {k.removeprefix("rch_"): v for k, v in registre["T"][langue].items() if k.startswith("rch_")}
        serveur = {k.removeprefix("recherche.champ."): v for k, v in catalogue(langue).items()
                   if k.startswith("recherche.champ.")}
        assert js == serveur, langue


def test_api_tri_et_csv(base):  # noqa: F811
    from .test_edition_annuler_copier import _client, _page

    url, projet = base
    c = _client(url)
    page = _page(c, projet)
    for y, texte in ((20, "pompe B"), (40, "pompe A")):
        assert c.post(f"/pages/{page}/objets", json={"type": "texte", "x": 20, "y": y, "contenu": texte}).status_code == 200
    q = {"terme": "pompe", "categories": "texte"}
    r = c.get(f"/projets/{projet}/rechercher", params=q).json()
    assert [x["valeur"] for x in r["resultats"]] == ["pompe B", "pompe A"] and "valeur" in r["tris"]
    r = c.get(f"/projets/{projet}/rechercher", params={**q, "tri": "valeur"}).json()
    assert [x["valeur"] for x in r["resultats"]] == ["pompe A", "pompe B"]
    assert c.get(f"/projets/{projet}/rechercher", params={**q, "tri": "faux"}).status_code == 422
    r = c.get(f"/projets/{projet}/rechercher.csv", params={**q, "tri": "-valeur"})
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    assert "attachment" in r.headers["content-disposition"] and "recherche.csv" in r.headers["content-disposition"]
    lignes = r.content.decode("utf-8-sig").splitlines()
    assert len(lignes) == 3 and lignes[1].split(";")[2] == "pompe B" and lignes[2].split(";")[2] == "pompe A"
    assert c.get(f"/projets/{projet}/rechercher.csv", params={"terme": ""}).status_code == 422


def test_cli_tri_et_csv(base, capsys):  # noqa: F811
    from tableau.cli import main

    url, projet = base
    with ouvrir_session(fabrique_sessions(creer_moteur(url)), "test") as s:
        from tableau.db.projets import Projet

        p = s.get(Projet, uuid.UUID(projet))
        page = creer_page(s, p, "5", "Essai", DOC)
        ajouter_objet(s, page, "texte", 10, 10, "vanne Z")
        ajouter_objet(s, page, "texte", 10, 30, "vanne Y")
        s.commit()
    assert main(["--db", url, "rechercher", "demo", "P1", "vanne", "--categorie", "texte", "--tri", "valeur", "--csv"]) == 0
    lignes = capsys.readouterr().out.splitlines()
    assert lignes[0].startswith("Objet;Propriété;Valeur") and [x.split(";")[2] for x in lignes[1:]] == ["vanne Y", "vanne Z"]
    assert main(["--db", url, "rechercher", "demo", "P1", "vanne", "--categorie", "texte", "--tri=-valeur"]) == 0
    sortie = capsys.readouterr().out
    assert sortie.index("vanne Z") < sortie.index("vanne Y")


def test_editeur_tri_et_export(registre):  # noqa: F811
    from .test_ui_barres_panneaux import _fonction, _html, _js

    a = registre["actions"]
    assert a["exporter_resultats"]["faire"] and not a["exporter_resultats"].get("ecriture")
    edition = next(m for m in registre["menus"] if m["cle"] == "menu_edition")
    assert "exporter_resultats" in edition["entrees"]
    for langue in ("fr", "de", "en"):
        t = registre["T"][langue]
        assert all(t.get(k) for k in ("a_exporter_resultats", "resultats_tri", "re_tri_lieu", "re_tri_nom", "re_tri_champ",
                                      "re_tri_valeur", "re_tri_page", "re_tri_envers", "r_sans_resultats"))
    html, js = _html(), _js()
    volet = html[html.index('id="volet-resultats"'):]
    assert 'id="re-tri"' in volet and 'id="re-envers"' in volet and 'data-action="exporter_resultats"' in volet
    assert "tri: triResultats()" in _fonction(js, "requeteRecherche")
    assert "/rechercher.csv?" in _fonction(js, "exporterResultats")


def test_table_de_remplacement():
    assert evaluer_valeur('table(a, 1, "un", 2, "deux", "?")', {"a": "2"}) == "deux"
    assert evaluer_valeur('table(a, 1, "un", 2, "deux", "?")', {"a": 3}) == "?"
    assert evaluer_valeur('table(a, "x", "y")', {"a": "z"}) == "z"  # sans défaut : la valeur telle quelle
    assert evaluer_valeur('table(a, True, "oui", False, "non")', {"a": False}) == "non"  # booléen écrit en texte
    assert evaluer_valeur('table(a, 1.5, "1,5 mm²")', {"a": 1.5}) == "1,5 mm²"
    assert evaluer_valeur('table(a, "", "vide")', {"a": None}) is None
    assert verifier_valeur('table(a, 1, "un")', {"a"}) == []


def test_editeur_vue_liste_des_pages():
    """E-02-001 : vue liste du navigateur de pages (bascule Arbre / Liste retenue, comme les autres navigateurs)."""
    from .test_ui_barres_panneaux import _fonction, _html, _js

    html, js = _html(), _js()
    volet = html[html.index('id="volet-projet"'):html.index('id="volet-navigateurs"')]
    assert 'class="vues" data-nav="pages"' in volet and 'id="pages-liste"' in volet and 'id="arbre-pages"' in volet
    arbre = _fonction(js, "afficherArbrePages")
    assert 'vueDe("pages") === "liste"' in arbre and "afficherListePages(" in arbre
    liste = _fonction(js, "afficherListePages")
    assert 'nav: "pages"' in liste and "vueListe(" in liste and 'type: "page"' in liste and "ouvrirPageOnglet(" in liste
    assert 'v.dataset.nav === "pages"' in js
