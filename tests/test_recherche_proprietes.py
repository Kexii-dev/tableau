"""Lot « propriétés affichées et rechercher/remplacer » (grille d'écarts EPLAN, E-11-055, E-11-082, E-11-087, E-11-089) :
bloc de propriétés écrit près du symbole (onglet « Anzeige » d'EPLAN : texte de fonction, caractéristiques techniques,
désignations des points, propriétés libres, ordre, place et alignement), rechercher dans le projet (« Suchen ») et
remplacer (« Ersetzen ») en une opération annulable, sous les droits, les verrous et les révisions figées."""

from __future__ import annotations

import uuid

import pytest

from tableau.db.base import creer_moteur, fabrique_sessions, ouvrir_session
from tableau.db.depot import ErreurDepot
from tableau.db.depot_projets import figer_revision, nouvelle_revision
from tableau.db.depot_schemas import (
    ajouter_objet,
    calculer_schema,
    creer_page,
    placer,
)
from tableau.db.recherche import CATEGORIES, motif, rechercher, remplacer
from tableau.db.schemas import DefinitionLiaison, DefinitionPotentiel, PlacementSymbole
from tableau.schemas.rendu import disposition_textes, lignes_fonction, rendre_page
from tableau.schemas.textes import regler_textes
from tableau.standard.schema import Standard

from .test_edition_annuler_copier import base  # noqa: F401  (fixture)
from .test_schemas import DOC, _fonction, projet_demo
from .test_ui_contextuels_accueil import registre  # noqa: F401  (fixture)


def _bloc(svg: str, p) -> str:
    return svg.split(f'data-textes="{p.id}"', 1)[1].split("</g>", 1)[0]


def _relais(session, projet):
    """-K1 sur une page, avec un texte de fonction, des caractéristiques techniques et une propriété libre."""
    page = creer_page(session, projet, "40", "Commande pompe", DOC)
    bobine = _fonction(projet, "-K1", nom="bobine")
    bobine.libelle = {"fr": "Pompe principale", "de": "Hauptpumpe"}
    bobine.appareil.proprietes = {**bobine.appareil.proprietes, "technique": "24 V DC", "tension": "230 V"}
    pl = placer(session, page, bobine, 100, 80)
    session.flush()
    return page, pl


# --- propriétés affichées (E-11-055) -------------------------------------------------------------------------------


def test_reglage_du_standard():
    a = Standard().affichage
    assert a.proprietes == ["repere", "adresse", "article", "renvois"] and a.position == "droite" and a.alignement is None
    s = Standard.model_validate({"affichage": {"proprietes": ["repere", "libelle", "prop.tension"], "position": "haut"}})
    assert s.affichage.proprietes == ["repere", "libelle", "prop.tension"] and s.affichage.position == "haut"
    for faux in ({"proprietes": ["couleur"]}, {"proprietes": ["repere", "repere"]}, {"position": "dessous"},
                 {"alignement": "justifie"}, {"proprietes": ["prop."]}):
        with pytest.raises(ValueError):
            Standard.model_validate({"affichage": faux})


def test_bloc_par_defaut_inchange(session):
    projet = projet_demo(session)
    page, pl = _relais(session, projet)
    svg = rendre_page(page, calculer_schema(session, projet))
    bloc = _bloc(svg, pl)
    assert ">-K1</text>" in bloc and "RL-24-1W" in bloc
    assert "Pompe principale" not in svg and "24 V DC" not in svg and 'class="fct"' not in svg
    assert disposition_textes(pl)["proprietes"] == ["repere", "adresse", "article", "renvois"]


def test_proprietes_choisies_dans_l_ordre(session):
    projet = projet_demo(session)
    page, pl = _relais(session, projet)
    regler_textes(session, pl, {"proprietes": ["libelle", "repere", "technique", "prop.tension", "points"]})
    assert pl.textes == {"proprietes": "libelle;repere;technique;prop.tension;points"}
    sc = calculer_schema(session, projet)
    textes = [t for t, _c, _r in lignes_fonction(pl.fonction, page, pl, sc, proprietes=disposition_textes(pl)["proprietes"])]
    assert textes == ["Pompe principale", "-K1", "24 V DC", "230 V", "A1 A2"]
    bloc = _bloc(rendre_page(page, sc), pl)
    assert bloc.index("Pompe principale") < bloc.index(">-K1<") < bloc.index("24 V DC") < bloc.index("230 V")
    assert 'class="fct"' in bloc and "RL-24-1W" not in bloc  # l'article n'est plus dans la liste
    assert 'data-reglage-proprietes="libelle;repere;technique;prop.tension;points"' in rendre_page(page, sc)
    # langue du projet : le texte allemand quand le projet est en allemand
    projet.langue = "de"
    assert "Hauptpumpe" in rendre_page(page, calculer_schema(session, projet))
    projet.langue = "fr"
    # liste vide : aucun texte ; None : retour au standard
    regler_textes(session, pl, {"proprietes": []})
    bloc = _bloc(rendre_page(page, calculer_schema(session, projet)), pl)
    assert pl.textes == {"proprietes": "-"} and "-K1" not in bloc and "RL-24-1W" not in bloc  # l'image des contacts reste
    regler_textes(session, pl, {"proprietes": None})
    assert pl.textes == {}
    for faux in ({"proprietes": ["couleur"]}, {"proprietes": ["repere", "repere"]}, {"proprietes": 3},
                 {"position": "dessous"}, {"alignement": "milieu"}):
        with pytest.raises(ErreurDepot):
            regler_textes(session, pl, faux)


def test_texte_multiligne_et_propriete_de_la_fonction(session):
    projet = projet_demo(session)
    page, pl = _relais(session, projet)
    pl.fonction.libelle = {"fr": "Pompe¶principale"}
    pl.fonction.proprietes = {**pl.fonction.proprietes, "tension": "400 V"}  # la fonction avant l'appareil
    regler_textes(session, pl, {"proprietes": "libelle;prop.tension"})
    sc = calculer_schema(session, projet)
    assert [t for t, _c, _r in lignes_fonction(pl.fonction, page, pl, sc, proprietes=["libelle", "prop.tension"])] == [
        "Pompe", "principale", "400 V"]


@pytest.mark.parametrize(("position", "alignement", "ancre"), [
    ("droite", None, "start"), ("gauche", None, "end"), ("haut", None, "middle"), ("bas", None, "middle"),
    ("droite", "droite", "end"), ("haut", "gauche", "start")])
def test_place_et_alignement_du_bloc(session, position, alignement, ancre):
    projet = projet_demo(session)
    page, pl = _relais(session, projet)
    regler_textes(session, pl, {"proprietes": ["repere", "libelle"], "position": position, "alignement": alignement})
    sc = calculer_schema(session, projet)
    bloc = _bloc(rendre_page(page, sc), pl)
    assert f'text-anchor="{ancre}"' in bloc and "Pompe principale" in bloc
    from tableau.schemas.rendu import boite_symbole
    from tableau.schemas.textes import lire_elements

    xmin, ymin, xmax, ymax = boite_symbole(pl)
    boites = [t.boite for t in lire_elements(rendre_page(page, sc)).textes if t.bloc == str(pl.id)]
    assert boites
    if position == "droite":
        assert all(b[0] >= xmax for b in boites)
    elif position == "gauche":
        assert all(b[2] <= xmin for b in boites)
    elif position == "haut":
        assert all(b[3] <= ymin for b in boites)
    else:
        assert all(b[1] >= ymax for b in boites)


def test_dxf_garde_le_bloc_et_son_alignement(session):
    pytest.importorskip("ezdxf")
    import io

    import ezdxf

    from tableau.exports.dxf import exporter_dxf_page

    projet = projet_demo(session)
    page, pl = _relais(session, projet)
    regler_textes(session, pl, {"proprietes": ["repere", "technique"], "position": "gauche"})
    doc = ezdxf.read(io.StringIO(exporter_dxf_page(session, page).decode("cp1252", errors="replace")))
    textes = {e.dxf.text: e for e in doc.modelspace().query("TEXT")}
    assert "24 V DC" in textes and "-K1" in textes
    assert textes["24 V DC"].dxf.halign == 2  # aligné à droite, comme le SVG (text-anchor="end")


# --- rechercher (E-11-082, E-11-087) --------------------------------------------------------------------------------


def _projet_textes(session):
    projet = projet_demo(session)
    page, pl = _relais(session, projet)
    p2 = creer_page(session, projet, "41", "Pompe de secours", DOC)
    ajouter_objet(session, p2, "texte", 50, 50, "Démarrage pompe", textes={"de": "Pumpe starten"})
    session.add_all([DefinitionLiaison(page=p2, x=40, y=100, numero="P-101"),  # points de définition (sans liaison)
                     DefinitionPotentiel(page=p2, x=60, y=100, nom="POMPE-L1")])
    session.flush()
    return projet, page, pl, p2


def test_motif():
    assert motif("pompe").search("Démarrage POMPE") and not motif("pompe", casse=True).search("POMPE")
    assert motif("pomp*").search("pompes ici").group(0) == "pompes"
    assert motif("h?t").search("hut") and not motif("h?t").search("ht")
    assert motif("[*]").search("a*b") and not motif("[*]").search("ab")
    assert motif("pompe", mot_entier=True).search("la pompe") and not motif("pompe", mot_entier=True).search("pompes")
    with pytest.raises(ErreurDepot):
        motif("  ")


def test_rechercher_partout_et_par_categorie(session):
    projet, page, pl, p2 = _projet_textes(session)
    r = rechercher(session, projet, "pompe")
    vus = {(x.type, x.champ) for x in r.resultats}
    assert ("fonction", "libelle.fr") in vus and ("objet", "contenu") in vus and ("page", "nom.fr") in vus
    assert ("definition_potentiel", "nom") in vus
    # ordre du projet : page 40 avant la page 41
    pages = [x.page.numero for x in r.resultats if x.page is not None]
    assert pages == sorted(pages)
    # catégories
    r = rechercher(session, projet, "P-101", categories=["liaison"])
    (x,) = r.resultats
    assert x.type == "definition_liaison" and x.page is p2 and x.en_dict()["cible_type"] == "definition_liaison"
    assert rechercher(session, projet, "P-101", categories=["texte"]).resultats == []
    with pytest.raises(ErreurDepot):
        rechercher(session, projet, "x", categories=["inconnue"])
    # repère, saut à son symbole
    (x,) = rechercher(session, projet, "-K1", categories=["repere"]).resultats
    d = x.en_dict()
    assert d["cible"] == str(pl.id) and d["cible_type"] == "placement" and d["page"] == str(page.id) and d["modifiable"]
    # casse, mot entier, langue
    assert rechercher(session, projet, "Pompe", casse=True, categories=["libelle"]).resultats
    assert not rechercher(session, projet, "POMPE", casse=True, categories=["libelle"]).resultats
    assert [y.champ for y in rechercher(session, projet, "pumpe", categories=["texte"]).resultats] == ["textes.de"]
    assert not rechercher(session, projet, "pomp", mot_entier=True, categories=["texte"]).resultats
    # propriétés, pages choisies
    assert [y.champ for y in rechercher(session, projet, "230", categories=["proprietes"]).resultats] == ["proprietes.tension"]
    assert {y.page.numero for y in rechercher(session, projet, "pompe", pages=[p2]).resultats} == {"41"}
    assert set(CATEGORIES) >= {"repere", "libelle", "proprietes", "texte", "liaison", "page"}


def test_revision_figee_trouvee_non_modifiable(session):
    projet, *_ = _projet_textes(session)
    r = nouvelle_revision(session, projet, "Pompe ajoutée")
    figer_revision(session, r)
    (x,) = [y for y in rechercher(session, projet, "pompe").resultats if y.type == "revision"]
    assert x.en_dict()["modifiable"] is False and "figée" in x.en_dict()["raison"]
    rapport = remplacer(session, projet, "pompe", "pompe", categories=["revision"])
    assert not rapport.remplaces and [str(y) for _x, y in rapport.refuses] == [str(x.raison)]
    assert r.description == "Pompe ajoutée"


# --- remplacer (E-11-089) ---------------------------------------------------------------------------------------------


def test_remplacer_tout_ou_la_selection(session):
    projet, page, pl, p2 = _projet_textes(session)
    tous = rechercher(session, projet, "pompe", categories=["libelle", "texte"]).resultats
    texte = next(x for x in tous if x.type == "objet")
    rapport = remplacer(session, projet, "pompe", "vanne", categories=["libelle", "texte"], ids=[texte.id])
    assert [(x.champ, v) for x, v in rapport.remplaces] == [("contenu", "Démarrage vanne")] and not rapport.refuses
    assert pl.fonction.libelle == {"fr": "Pompe principale", "de": "Hauptpumpe"}  # pas choisi
    rapport = remplacer(session, projet, "pompe", "Vanne", categories=["libelle"])
    assert pl.fonction.libelle == {"fr": "Vanne principale", "de": "Hauptpumpe"}  # la langue trouvée seulement
    assert rapport.en_dict()["remplaces"][0]["avant"] == "Pompe principale"


def test_remplacer_un_repere(session):
    projet, page, pl, p2 = _projet_textes(session)
    rapport = remplacer(session, projet, "-K1", "-K7", categories=["repere"])
    assert [v for _x, v in rapport.remplaces] == ["-K7"] and pl.fonction.appareil.identifiant == "-K7"
    rapport = remplacer(session, projet, "-K7", "-G1", categories=["repere"])  # déjà pris
    assert not rapport.remplaces and "déjà pris" in str(rapport.refuses[0][1])
    assert pl.fonction.appareil.identifiant == "-K7"


def test_remplacer_respecte_les_verrous(session):
    from tableau.db.verrous import prendre

    projet, page, pl, p2 = _projet_textes(session)
    prendre(session, p2, "AUTRE")
    rapport = remplacer(session, projet, "pompe", "vanne", categories=["texte", "page", "libelle"])
    refuses = {x.type for x, _r in rapport.refuses}
    assert "objet" in refuses and all(x.page is p2 or x.objet is p2 for x, _r in rapport.refuses)
    assert any(x.type == "fonction" for x, _v in rapport.remplaces)  # la page 40 est libre
    assert "AUTRE" in str(rapport.refuses[0][1])
    assert next(o for o in p2.objets).contenu == "Démarrage pompe"


# --- API, annulation, CLI ------------------------------------------------------------------------------------------


def test_api_rechercher_remplacer_annuler(base):  # noqa: F811
    from .test_edition_annuler_copier import _client, _fonctions, _page, _svg

    url, projet = base
    c = _client(url)
    page = _page(c, projet)
    bobine = _fonctions(c, projet)[("=A1+S01-K1", "bobine")]
    pl = c.post(f"/pages/{page}/placements", json={"fonction": bobine["id"], "x": 60, "y": 80}).json()["id"]
    assert c.post(f"/pages/{page}/objets", json={"type": "texte", "x": 20, "y": 20, "contenu": "Pompe P1"}).status_code == 200
    assert c.post(f"/pages/{page}/objets", json={"type": "texte", "x": 20, "y": 40, "contenu": "pompe P2"}).status_code == 200
    r = c.get(f"/projets/{projet}/rechercher", params={"terme": "pompe", "categories": "texte"})
    assert r.status_code == 200 and len(r.json()["resultats"]) == 2 and r.json()["tronquee"] is False
    premier = r.json()["resultats"][0]
    assert premier["page"] == page and premier["cible_type"] == "objet" and premier["valeur"] == "Pompe P1"
    assert c.get(f"/projets/{projet}/rechercher", params={"terme": ""}).status_code == 422
    assert c.get(f"/projets/{projet}/rechercher", params={"terme": "x", "categories": "faux"}).status_code == 422
    r = c.post(f"/projets/{projet}/remplacer", json={"terme": "pompe", "remplacement": "vanne", "categories": ["texte"]},
               headers={"X-Tableau-Annulable": "remplacer"})
    assert r.status_code == 200 and len(r.json()["remplaces"]) == 2 and r.json()["refuses"] == []
    svg = _svg(c, page)
    assert "vanne P1" in svg and "vanne P2" in svg
    h = c.get(f"/projets/{projet}/historique").json()
    assert h["annuler"]["libelle"]["cle"] == "remplacer"
    assert c.post(f"/projets/{projet}/annuler").status_code == 200  # les deux en une fois
    svg = _svg(c, page)
    assert "Pompe P1" in svg and "pompe P2" in svg
    assert c.post(f"/projets/{projet}/remplacer", json={"terme": "pompe", "remplacement": "x",
                                                       "resultats": ["pas-un-id"]}).status_code == 422
    # propriétés affichées : lecture et réglage du symbole
    d = c.get(f"/placements/{pl}/proprietes_affichees").json()
    assert d["proprietes"] == ["repere", "adresse", "article", "renvois"] and d["reglees"] is None
    assert {x["cle"] for x in d["disponibles"]} >= {"repere", "libelle", "technique", "points"}
    assert c.patch(f"/placements/{pl}", json={"textes": {"proprietes": ["libelle", "repere"], "position": "gauche"}}
                   ).status_code == 200
    d = c.get(f"/placements/{pl}/proprietes_affichees").json()
    assert d["reglees"] == ["libelle", "repere"] and d["position"] == "gauche" and d["alignement"] == "droite"
    assert c.patch(f"/placements/{pl}", json={"textes": {"proprietes": ["inconnue"]}}).status_code == 422
    with ouvrir_session(fabrique_sessions(creer_moteur(url)), "test") as s:
        assert s.get(PlacementSymbole, uuid.UUID(pl)).textes == {"proprietes": "libelle;repere", "position": "gauche"}


def test_cli_rechercher_remplacer(base, capsys):  # noqa: F811
    from tableau.cli import main

    url, projet = base
    with ouvrir_session(fabrique_sessions(creer_moteur(url)), "test") as s:
        from tableau.db.projets import Projet

        p = s.get(Projet, uuid.UUID(projet))
        page = creer_page(s, p, "5", "Pompe", DOC)
        ajouter_objet(s, page, "texte", 10, 10, "Pompe de relevage")
        s.commit()
    assert main(["--db", url, "rechercher", "demo", "P1", "pompe", "--categorie", "texte", "--ids"]) == 0
    sortie = capsys.readouterr().out
    assert "Pompe de relevage" in sortie and "1 résultat(s)" in sortie and "objet:" in sortie
    assert main(["--db", url, "--acteur", "DR", "remplacer", "demo", "P1", "pompe", "vanne", "--simuler"]) == 0
    assert "simulation" in capsys.readouterr().out
    assert main(["--db", url, "--acteur", "DR", "remplacer", "demo", "P1", "pompe", "vanne"]) == 0
    sortie = capsys.readouterr().out
    assert "vanne de relevage" in sortie and "2 valeur(s) remplacée(s)" in sortie
    assert main(["--db", url, "rechercher", "demo", "P1", "pompe"]) == 0
    assert "aucun résultat" in capsys.readouterr().out
    assert main(["--db", url, "--acteur", "DR", "annuler", "demo", "P1"]) == 0
    capsys.readouterr()
    assert main(["--db", url, "rechercher", "demo", "P1", "pompe"]) == 0
    assert "2 résultat(s)" in capsys.readouterr().out


# --- éditeur ------------------------------------------------------------------------------------------------------------


def test_editeur_rechercher_et_proprietes_affichees(registre):  # noqa: F811
    a = registre["actions"]
    assert a["rechercher_projet"]["touche"] == "Ctrl+F" and a["rechercher_projet"]["faire"]
    assert a["remplacer_projet"]["ecriture"] is True
    assert a["remplacer_projet"]["touche"] == "Ctrl+H"
    assert a["rechercher"]["touche"] == "Ctrl+K"  # Ctrl+K reste la recherche rapide
    edition = next(m for m in registre["menus"] if m["cle"] == "menu_edition")
    assert "rechercher_projet" in edition["entrees"] and "remplacer_projet" in edition["entrees"]
    assert "disposition_textes" in registre["contextuels"]["placement"]
    for langue in ("fr", "de", "en"):
        t = registre["T"][langue]
        assert all(t.get(k) for k in ("a_rechercher_projet", "a_remplacer_projet", "onglet_resultats", "recherche_terme",
                                      "recherche_casse", "recherche_mot_entier", "recherche_aucun", "remplacer_par",
                                      "remplacer_bilan", "aff_repere", "aff_libelle", "aff_technique", "aff_points", "op_remplacer",
                                      "position_bloc", "alignement_bloc", "proprietes_affichees"))


def test_editeur_panneau_resultats_et_champ_ordre():
    from .test_ui_barres_panneaux import _fonction, _html, _js

    html, js = _html(), _js()
    assert 'role="tab" id="onglet-resultats" data-onglet="resultats" aria-controls="volet-resultats"' in html
    volet = html[html.index('id="volet-resultats"'):html.index("</aside>", html.index('id="volet-resultats"'))]
    for x in ('id="re-terme"', 'id="re-casse"', 'id="re-mot"', 'id="re-page"', 'id="re-liste"', 'data-action="remplacer_projet"',
              *(f'id="re-cat-{c}"' for c in CATEGORIES)):
        assert x in volet, x
    assert 'const ONGLETS = ["projet", "navigateurs", "macros", "insertion", "resultats"];' in js
    assert "/rechercher?" in _fonction(js, "chercherDansProjet")
    remplacer_js = _fonction(js, "remplacerDansProjet")
    assert 'enOperation("remplacer"' in remplacer_js and "/remplacer`" in remplacer_js
    assert "allerRepresentation(" in _fonction(js, "allerResultat")
    assert "proprietes_affichees" in _fonction(js, "dispositionTextes")
    assert '"ArrowUp"' in _fonction(js, "champOrdre")
