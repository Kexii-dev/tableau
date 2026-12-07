"""Types de page, comme EPLAN : schéma unifilaire (symboles unifilaires, nombre de conducteurs, renvois
croisés avec le multipolaire), page de garde (formulaire du standard, ni grille ni schéma) et dessin libre
(ligne, rectangle, cercle, ellipse, polyligne) posable sur toute page."""

from __future__ import annotations

import pytest

from tableau.cli import main
from tableau.db.depot import ErreurDepot
from tableau.db.depot_boites_noires import poser_boite_noire
from tableau.db.depot_projets import ajouter_appareil, creer_projet, repere_structure
from tableau.db.depot_rapports import calculer_garde, formulaire
from tableau.db.depot_schemas import (
    ajouter_liaison,
    ajouter_objet,
    calculer_schema,
    conducteurs_unifilaire,
    creer_page,
    deplacer,
    est_unifilaire,
    nom_page,
    placer,
    regler_conducteurs,
    supprimer,
    symboles_pour,
)
from tableau.schemas.rendu import rendre_page
from tableau.standard.moteur import verifier_profil
from tableau.standard.schema import ChampFormulaire, ColonneFormulaire, Formulaire

from .test_cables import S01, _fonction
from .test_projets import charger_demo


def _projet(session):
    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet un")
    repere_structure(session, p, "+", "S01", "Coffret")
    return p


@pytest.fixture
def scene(session):
    """Un disjoncteur tripolaire -F3 : trois pôles en multipolaire, un seul trait en unifilaire."""
    p = _projet(session)
    f3 = ajouter_appareil(session, p, "-F3", S01, "volta:MCB-C16-3P", libelle="Départ moteur")
    multi = creer_page(session, p, "1", "Multipolaire", S01)
    uni = creer_page(session, p, "2", "Unifilaire", S01, type_="unifilaire")
    return {"projet": p, "f3": f3, "multi": multi, "uni": uni}


def _regles(constats, prefixe):
    return sorted({(c.regle, c.objet) for c in constats if c.regle.startswith(prefixe)})


# --- schéma unifilaire ---------------------------------------------------------------------------


def test_symboles_par_representation(scene, session):
    f = _fonction(scene["f3"], "pole-1")
    tous = {s.code for s in symboles_pour(session, f)}
    assert {"disjoncteur", "disjoncteur-unifilaire"} <= tous
    assert [s.code for s in symboles_pour(session, f, "unifilaire")] == ["disjoncteur-unifilaire"]
    assert "disjoncteur-unifilaire" not in {s.code for s in symboles_pour(session, f, "multipolaire")}


def test_placement_suit_le_type_de_page(scene, session):
    f = _fonction(scene["f3"], "pole-1")
    assert placer(session, scene["multi"], f, 50, 50).symbole.code == "disjoncteur"
    assert placer(session, scene["uni"], f, 50, 50).symbole.code == "disjoncteur-unifilaire"
    with pytest.raises(ErreurDepot, match="symbole unifilaire attendu|unifilaire"):
        placer(session, scene["uni"], f, 80, 50, symbole="disjoncteur")
    with pytest.raises(ErreurDepot, match="multipolaire"):
        placer(session, scene["multi"], f, 80, 50, symbole="disjoncteur-unifilaire")


def test_aucun_symbole_unifilaire(session):
    """Une fonction sans symbole unifilaire ne se pose pas sur une page unifilaire."""
    p = _projet(session)
    k1 = ajouter_appareil(session, p, "-K1", S01, "volta:RL-24-1W")
    uni = creer_page(session, p, "1", "Unifilaire", S01, type_="unifilaire")
    with pytest.raises(ErreurDepot, match="aucun symbole unifilaire"):
        placer(session, uni, _fonction(k1, "bobine"), 50, 50)


def test_nombre_de_conducteurs(scene, session):
    f = _fonction(scene["f3"], "pole-1")
    place = placer(session, scene["uni"], f, 50, 50)
    assert place.conducteurs is None and conducteurs_unifilaire(place) == 3  # les trois pôles de l'appareil
    regler_conducteurs(session, place, 4)
    assert conducteurs_unifilaire(place) == 4
    regler_conducteurs(session, place, "")
    assert place.conducteurs is None and conducteurs_unifilaire(place) == 3
    with pytest.raises(ErreurDepot, match="au moins 1"):
        regler_conducteurs(session, place, 0)
    multi = placer(session, scene["multi"], f, 50, 50)
    with pytest.raises(ErreurDepot, match="unifilaire"):
        regler_conducteurs(session, multi, 2)
    with pytest.raises(ErreurDepot, match="unifilaire"):
        placer(session, scene["multi"], _fonction(scene["f3"], "pole-2"), 80, 50, conducteurs=2)


def test_renvois_croises_unifilaire(scene, session):
    """Comme la vue d'ensemble automate : chaque représentation renvoie à l'autre."""
    f = _fonction(scene["f3"], "pole-1")
    multi = placer(session, scene["multi"], f, 50, 50)
    uni = placer(session, scene["uni"], f, 50, 50)
    assert est_unifilaire(uni) and not est_unifilaire(multi)
    sc = calculer_schema(session, scene["projet"])
    assert [r.page for r in sc.renvois_unifilaire[uni.id]] == [nom_page(scene["multi"])]
    assert [r.page for r in sc.renvois_unifilaire[multi.id]] == [nom_page(scene["uni"])]
    svg = rendre_page(scene["uni"], sc)
    assert 'data-unifilaire="true"' in svg and 'data-conducteurs="3"' in svg
    assert f'data-lien-page="{nom_page(scene["multi"])}"' in svg
    assert f'data-lien-page="{nom_page(scene["uni"])}"' in rendre_page(scene["multi"], sc)


def test_controles_unifilaire(scene, session):
    f1, f2 = _fonction(scene["f3"], "pole-1"), _fonction(scene["f3"], "pole-2")
    uni = placer(session, scene["uni"], f1, 50, 50)
    constats = calculer_schema(session, scene["projet"]).constats
    assert ("unifilaire.sans_multipolaire", "=A1+S01-F3 (pole-1)") in _regles(constats, "unifilaire.")

    placer(session, scene["multi"], f1, 50, 50)
    placer(session, scene["multi"], f2, 80, 50)
    # Un symbole unifilaire représente tous les pôles : pole-2 sans unifilaire n'est pas un constat.
    assert _regles(calculer_schema(session, scene["projet"]).constats, "unifilaire.") == []

    placer(session, scene["uni"], f1, 100, 50)  # deux fois la même fonction en unifilaire
    assert ("unifilaire.doublon", "=A1+S01-F3 (pole-1)") in _regles(calculer_schema(session, scene["projet"]).constats, "unifilaire.")
    supprimer(session, uni)


# --- page de garde -------------------------------------------------------------------------------


def test_page_de_garde_du_profil_demo(profil_demo):
    f = next(x for x in profil_demo.profil.standard.formulaires if x.code == "garde")
    assert f.usage == "garde" and not f.colonnes and f.logo
    assert not [c for c in verifier_profil(profil_demo.profil) if c.regle.startswith(("formulaire.", "standard."))]


def test_formulaire_de_garde_refuse_des_colonnes():
    with pytest.raises(ValueError, match="pas de colonnes"):
        Formulaire(code="g", usage="garde", type="projet", colonnes=[ColonneFormulaire(entete="A", texte="x")])
    with pytest.raises(ValueError, match="source"):
        Formulaire(code="r", type="projet", colonnes=[ColonneFormulaire(entete="A", texte="x")])
    with pytest.raises(ValueError, match="colonne"):
        Formulaire(code="r", type="projet", source="pages")
    assert Formulaire(code="g", usage="garde", type="projet", entete=[ChampFormulaire(libelle="A", texte="x")]).source is None


def test_creer_page_de_garde(session):
    p = _projet(session)
    page = creer_page(session, p, "0", "Page de garde", S01, type_="garde")
    assert page.formulaire == "garde"  # le premier `usage: garde` du standard
    assert creer_page(session, p, "01", "Autre", S01, type_="garde", formulaire="garde").formulaire == "garde"
    with pytest.raises(ErreurDepot, match="absent du standard"):
        creer_page(session, p, "02", "", S01, type_="garde", formulaire="sommaire")  # formulaire de rapport
    with pytest.raises(ErreurDepot, match="page de garde"):
        creer_page(session, p, "03", "", S01, formulaire="garde")  # page multipolaire


def test_contenu_et_rendu_de_la_page_de_garde(session):
    p = _projet(session)
    p.proprietes = {"client": "Client X"}
    page = creer_page(session, p, "0", "Page de garde", S01, type_="garde")
    session.flush()
    contenu = calculer_garde(session, page)
    champs = dict(contenu["champs"])
    assert contenu["titre"] == "P1 — Projet un" and champs["Client"] == "Client X"
    assert champs["Pages"] == "1" and champs["Indice"] == "-"
    sc = calculer_schema(session, p)
    assert sc.gardes[page.id]["titre"] == contenu["titre"]
    svg = rendre_page(page, sc)
    assert 'class="garde"' in svg and "P1 — Projet un" in svg and "Client X" in svg
    assert 'class="grille"' not in svg  # ni grille ni colonnes, comme la page de garde d'EPLAN
    # Le contenu n'est pas figé : il se relit du projet (contrairement à une page de rapport).
    p.titre = "Projet deux"
    session.flush()
    assert "Projet deux" in rendre_page(page, calculer_schema(session, p))


def test_page_de_garde_sans_schema(scene, session):
    p = scene["projet"]
    page = creer_page(session, p, "0", "Page de garde", S01, type_="garde")
    f = _fonction(scene["f3"], "pole-1")
    for pose in (lambda: placer(session, page, f, 50, 50),
                 lambda: ajouter_liaison(session, page, "angle", 50, 50),
                 lambda: poser_boite_noire(session, page, f, 50, 50)):
        with pytest.raises(ErreurDepot, match="page de garde"):
            pose()
    # Le dessin libre, lui, est admis partout (EPLAN).
    assert ajouter_objet(session, page, "texte", 50, 50, "note du dessinateur").type == "texte"


# --- dessin libre --------------------------------------------------------------------------------


def test_formes_du_dessin_libre(scene, session):
    page = scene["multi"]
    ligne = ajouter_objet(session, page, "ligne", 20, 20, x2=60, y2=40, epaisseur=0.7, style="tirets")
    rect = ajouter_objet(session, page, "rectangle", 20, 60, largeur=40, hauteur=20)
    cercle = ajouter_objet(session, page, "cercle", 80, 60, largeur=20)
    ellipse = ajouter_objet(session, page, "ellipse", 120, 60, largeur=40, hauteur=20, style="mixte")
    poly = ajouter_objet(session, page, "polyligne", 20, 100, points=[(40, 120), (60, 100)], ferme=True)
    assert ligne.sommets == [(20, 20), (60, 40)] and ligne.style == "tirets" and ligne.epaisseur == 0.7
    assert (rect.largeur, rect.hauteur) == (40, 20) and (cercle.largeur, cercle.hauteur) == (20, 20)
    assert poly.sommets == [(20, 100), (40, 120), (60, 100)] and poly.ferme
    assert ajouter_objet(session, page, "rectangle", 200, 60).largeur == 50  # taille par défaut
    svg = rendre_page(page, calculer_schema(session, scene["projet"]))
    assert '<line class="dessin"' in svg and 'stroke-dasharray="4 2"' in svg and 'stroke-width="0.7"' in svg
    assert '<rect class="dessin"' in svg and '<circle class="dessin"' in svg and '<ellipse class="dessin"' in svg
    assert '<polygon class="dessin"' in svg and 'data-objet="polyligne"' in svg
    assert ellipse.type == "ellipse"


def test_dessin_libre_refuse(scene, session):
    page = scene["multi"]
    with pytest.raises(ErreurDepot, match="type d'objet"):
        ajouter_objet(session, page, "patatoide", 10, 10)
    with pytest.raises(ErreurDepot, match="second point"):
        ajouter_objet(session, page, "ligne", 10, 10)
    with pytest.raises(ErreurDepot, match="longueur nulle"):
        ajouter_objet(session, page, "ligne", 10, 10, x2=10, y2=10)
    with pytest.raises(ErreurDepot, match="au moins un point"):
        ajouter_objet(session, page, "polyligne", 10, 10)
    with pytest.raises(ErreurDepot, match="style de trait"):
        ajouter_objet(session, page, "rectangle", 10, 10, style="ondule")
    with pytest.raises(ErreurDepot, match="porte un texte"):
        ajouter_objet(session, page, "texte", 10, 10)
    with pytest.raises(ErreurDepot, match="X, Y|\\[x, y\\]"):
        ajouter_objet(session, page, "polyligne", 10, 10, points=[(1, 2, 3)])


def test_deplacer_un_dessin(scene, session):
    page = scene["multi"]
    ligne = ajouter_objet(session, page, "ligne", 20, 20, x2=60, y2=40)
    poly = ajouter_objet(session, page, "polyligne", 20, 100, points=[(40, 120)])
    deplacer(session, ligne, 30, 25)
    deplacer(session, poly, 30, 105)
    assert ligne.sommets == [(30, 25), (70, 45)]  # le second point suit
    assert poly.sommets == [(30, 105), (50, 125)]


# --- ligne de commande ----------------------------------------------------------------------------


def test_cli_page_garde_et_dessin(tmp_path, capsys):
    from .conftest import PROFIL_DEMO

    db = ["--db", f"sqlite:///{tmp_path / 'c.db'}", "--acteur", "moi"]
    assert main([*db, "db", "migrer"]) == 0
    assert main([*db, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    assert main([*db, "structure", "ajouter", "demo", "P1", "=A1"]) == 0
    assert main([*db, "structure", "ajouter", "demo", "P1", "+S01"]) == 0
    assert main([*db, "page", "ajouter", "demo", "P1", "0", "--structure", S01, "--type", "garde"]) == 0
    assert "formulaire garde" in capsys.readouterr().out
    assert main([*db, "page", "ajouter", "demo", "P1", "9", "--structure", S01, "--type", "unifilaire"]) == 0
    assert main([*db, "page", "dessin", "demo", "P1", "9", "ligne", "20", "20", "--x2", "60", "--y2", "40",
                 "--style", "tirets"]) == 0
    assert main([*db, "page", "dessin", "demo", "P1", "9", "polyligne", "20", "100", "--point", "40,120",
                 "--point", "60,100"]) == 0
    assert main([*db, "page", "dessin", "demo", "P1", "0", "texte", "40", "40", "--texte", "Note"]) == 0
    assert main([*db, "page", "dessin", "demo", "P1", "9", "ligne", "20", "20"]) == 1
    capsys.readouterr()
    assert main([*db, "page", "lister", "demo", "P1"]) == 0
    sortie = capsys.readouterr().out
    assert "garde" in sortie and "formulaire garde" in sortie and "unifilaire" in sortie and "2 dessin(s)" in sortie


# --- API ------------------------------------------------------------------------------------------


def test_api_types_de_page(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session
    
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        p = _projet(s)
        f3 = ajouter_appareil(s, p, "-F3", S01, "volta:MCB-C16-3P")
        multi = creer_page(s, p, "1", "Multipolaire", S01)
        uni = creer_page(s, p, "2", "Unifilaire", S01, type_="unifilaire")
        projet, fonction_id, multi_id, uni_id = str(p.id), str(_fonction(f3, "pole-1").id), str(multi.id), str(uni.id)
        s.commit()
    client = TestClient(creer_app(url, acteur="moi", ecriture=True))
    assert client.post(f"/projets/{projet}/pages", json={"numero": "0", "structure": S01, "type": "garde"}).status_code == 200
    place = client.post(f"/pages/{uni_id}/placements", json={"fonction": fonction_id, "x": 50, "y": 50, "conducteurs": 2})
    assert place.status_code == 200
    assert client.patch(f"/placements/{place.json()['id']}", json={"conducteurs": ""}).status_code == 200
    objet = client.post(f"/pages/{multi_id}/objets",
                        json={"type": "polyligne", "x": 20, "y": 100, "points": [[40, 120], [60, 100]], "style": "mixte"})
    assert objet.status_code == 200
    assert client.patch(f"/objets/{objet.json()['id']}", json={"style": "tirets", "epaisseur": 0.5}).status_code == 200
    assert client.patch(f"/objets/{objet.json()['id']}", json={"style": "ondule"}).status_code == 422
    schema = client.get(f"/projets/{projet}/schema").json()
    page_garde = next(x for x in schema["pages"] if x["type"] == "garde")
    assert page_garde["formulaire"] == "garde"
    assert {"code": "disjoncteur-unifilaire", "representation": "unifilaire",
            "variantes": ["A", "B", "C", "D", "E", "F", "G", "H"]} in [
        {k: v for k, v in sy.items() if k != "nom"} for ap in schema["appareils"] for fn in ap["fonctions"] for sy in fn["symboles"]]
    assert client.get(f"/pages/{page_garde['id']}.svg").status_code == 200


def test_formulaire_de_garde_hors_rapport(session):
    p = _projet(session)
    assert formulaire(p, "garde", "garde").code == "garde"
    with pytest.raises(ErreurDepot, match="absent du standard"):
        formulaire(p, "garde")  # un formulaire de garde n'est pas un rapport
