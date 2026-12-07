"""Variantes de symbole A à H nommées, comme EPLAN : correspondance avec (rotation, miroir), variantes
admises par la bibliothèque, dessin propre à une variante, sens des ports et autoconnecting, contrôles,
macros, API, ligne de commande et éditeur."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from tableau.api import creer_app
from tableau.bibliotheque.controle import verifier_bibliotheque, verifier_macro
from tableau.bibliotheque.lecture import lire_bibliotheque
from tableau.bibliotheque.schema import LiaisonMacro, Macro, PlacementMacro, Symbole
from tableau.cli import main
from tableau.db.base import ouvrir_session
from tableau.db.depot import ErreurDepot
from tableau.db.depot_macros import inserer_macro
from tableau.db.depot_projets import ajouter_appareil, ajouter_bornes, creer_projet
from tableau.db.depot_schemas import (
    ajouter_liaison,
    calculer_schema,
    controler_schema,
    creer_page,
    directions_liaison,
    placer,
    points_graphiques,
    position_port,
    segments_page,
    tourner,
)
from tableau.profil import lire_profil
from tableau.regles import regle
from tableau.schemas.geometrie import (
    LETTRES_VARIANTES,
    VARIANTES,
    direction,
    lire_variante,
    orientation,
    transformer,
    variante,
    variante_suivante,
    variantes_admises,
)
from tableau.schemas.rendu import rendre_page
from tableau.standard.moteur import MoteurStandard

from .test_bibliotheque import _modifier
from .test_projets import charger_demo

S01 = "=A1+S01"
DOC = "=A1+S01&EFS"
SVG_C = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="-10 -20 10 20"><rect x="-10" y="-15" width="10" height="10" fill="none"/><text x="-8" y="-9" font-size="3">K</text></svg>'


# --- correspondance, une seule table -----------------------------------------------------------


def test_table_des_variantes():
    assert LETTRES_VARIANTES == ("A", "B", "C", "D", "E", "F", "G", "H")
    # Bijection : huit (rotation, miroir) distincts, relus à l'identique.
    assert len(set(VARIANTES.values())) == 8
    assert all(variante(*orientation(v)) == v for v in LETTRES_VARIANTES)
    # A à D sans miroir, E à H avec, dans le même ordre de rotation.
    assert [VARIANTES[v][1] for v in LETTRES_VARIANTES] == [False] * 4 + [True] * 4
    assert [VARIANTES[v][0] for v in "ABCD"] == [VARIANTES[v][0] for v in "EFGH"]
    # EPLAN tourne dans le sens trigonométrique : B a son haut à gauche (rotation SVG de 270°).
    assert (variante(0), variante(270), variante(180), variante(90)) == ("A", "B", "C", "D")
    assert variante(-90) == "B" and variante(90, True) == "H"
    assert lire_variante(" f ") == "F"
    with pytest.raises(ValueError, match="variante 'Z'"):
        lire_variante("Z")
    with pytest.raises(ValueError, match="rotation 45"):
        variante(45)


def test_sens_des_ports_selon_la_variante():
    """Port du haut (5, 0) d'un symbole posé en (100, 100), dans chaque variante."""
    attendu = {
        "A": ((105, 100), "haut"), "B": ((100, 95), "gauche"), "C": ((95, 100), "bas"), "D": ((100, 105), "droite"),
        "E": ((95, 100), "haut"), "F": ((100, 105), "gauche"), "G": ((105, 100), "bas"), "H": ((100, 95), "droite"),
    }
    for v, (position, sens) in attendu.items():
        r, m = orientation(v)
        assert (transformer(5, 0, 100, 100, r, m), direction("haut", r, m)) == (position, sens), v
    # Miroir autour de l'axe Y du symbole : la gauche devient la droite, le haut reste en haut.
    assert direction("gauche", *orientation("E")) == "droite" and direction("gauche", *orientation("G")) == "gauche"


def test_variantes_admises():
    # Comme EPLAN, tout symbole a ses huit variantes : E à H non déclarées sont dérivées de A à D par miroir.
    assert variantes_admises([]) == LETTRES_VARIANTES
    assert variantes_admises(["miroir"]) == LETTRES_VARIANTES
    assert variantes_admises(["rotation_90"]) == LETTRES_VARIANTES
    assert variantes_admises(["C"]) == ("A", "C", "E", "G")  # A toujours admise, miroirs dérivés
    assert variantes_admises(["E", "a"]) == ("A", "E")  # une variante miroir déclarée : la déclaration l'emporte
    assert variantes_admises(["B", "C", "G"]) == ("A", "B", "C", "G")
    assert variante_suivante("A", ("A", "C", "E")) == "C" and variante_suivante("E", ("A", "C", "E")) == "A"
    assert variante_suivante("A", ("A", "C", "E"), -1) == "E" and variante_suivante("B", ("A", "C")) == "A"


def test_bibliotheque_declare_variantes_et_dessins():
    base = {"code": "k", "definition": "bobine", "geometrie": "<svg/>"}
    assert Symbole(**base, variantes=["A", "C"]).admises == ("A", "C", "E", "G")
    with pytest.raises(ValidationError, match="pas les deux"):
        Symbole(**base, variantes=["miroir", "C"])
    with pytest.raises(ValidationError):
        Symbole(**base, variantes=["Z"])
    # Sans dessin propre, le champ n'entre pas dans l'empreinte : les symboles existants ne changent pas de version.
    assert "dessins" not in Symbole(**base).model_dump()
    assert Symbole(**base, variantes=["C"], dessins={"C": SVG_C}).model_dump()["dessins"] == {"C": SVG_C}


# --- bibliothèque d'essai : bobine restreinte à A, B, C et G (la macro de démonstration la pose en B), dessin propre pour C


def _bobine_restreinte(dossier, **champs):
    def changer(d):
        bobine = next(s for s in d["symboles"] if s["code"] == "bobine")
        bobine.update({"variantes": ["B", "C", "G"], "dessins": {"C": SVG_C}, **champs})
    _modifier(dossier, "symboles.yaml", changer)


@pytest.fixture
def projet(session, copie_demo):
    _bobine_restreinte(copie_demo)
    charger_demo(session, copie_demo)
    p = creer_projet(session, "demo", "P1", "Projet un")
    ajouter_appareil(session, p, identifiant="-K1", structure=S01, article="volta:RL-24-1W")
    ajouter_bornes(session, ajouter_appareil(session, p, identifiant="-X1", structure=S01), "acme:TB-2.5-GR", 2)
    return p


def _fonction(projet, identifiant, nom=None, designation=None):
    ap = next(x for x in projet.appareils if x.identifiant == identifiant)
    return next(f for f in ap.fonctions if (nom is None or f.nom == nom) and (designation is None or f.designation == designation))


def test_controle_de_bibliotheque(copie_demo):
    moteur = MoteurStandard.depuis_profil(lire_profil(copie_demo).profil)
    _bobine_restreinte(copie_demo, dessins={"A": SVG_C, "D": SVG_C, "C": "<svg/>"})
    constats = [c for c in verifier_bibliotheque(lire_bibliotheque(copie_demo).bibliotheque, moteur) if c.regle == "bibliotheque.variante"]
    messages = sorted(c.message for c in constats if c.objet == "bobine")
    assert not [c for c in constats if c.objet.startswith("macro")]  # la macro pose la bobine en B, admise
    assert "dessin propre de la variante A : c'est `geometrie`" in messages
    assert "dessin propre de la variante D, non admise (variantes admises A B C G)" in messages
    assert "variante C : <svg> sans viewBox" in messages
    assert regle("bibliotheque.variante").portee == "bibliotheque" and regle("schema.variante").portee == "projet"


def test_placement_refuse_une_variante_non_admise(session, projet):
    page = creer_page(session, projet, "21", "Relais", DOC)
    bobine, contact = _fonction(projet, "-K1", "bobine"), _fonction(projet, "-K1", "contact")
    with pytest.raises(ErreurDepot, match=r"n'admet pas la variante H \(miroir\) : variantes admises A B C G"):
        placer(session, page, bobine, 100, 100, variante="H")
    with pytest.raises(ErreurDepot, match="variante D"):
        placer(session, page, bobine, 100, 100, rotation=90)  # la restriction vaut aussi pour la rotation saisie
    with pytest.raises(ErreurDepot, match="miroir"):
        placer(session, page, bobine, 100, 100, miroir=True)
    with pytest.raises(ErreurDepot, match="contraire"):
        placer(session, page, contact, 100, 100, rotation=90, variante="B")
    with pytest.raises(ErreurDepot, match="variante 'Z'"):
        placer(session, page, contact, 100, 100, variante="Z")
    k = placer(session, page, bobine, 100, 100, variante="c")
    assert (k.rotation, k.miroir) == (180, False) and position_port(k, "A1") == (95, 100)
    with pytest.raises(ErreurDepot, match="variante E"):
        tourner(session, k, variante="E")
    tourner(session, k, variante="A")
    assert (k.rotation, k.miroir) == (0, False)
    # Le contact (ancienne forme [miroir]) prend les huit variantes.
    c = placer(session, page, contact, 150, 100, variante="F")
    assert (c.rotation, c.miroir) == (270, True)
    tourner(session, c, rotation=90)  # rotation seule : le miroir reste (F → H)
    assert variante(c.rotation, c.miroir) == "H"


def test_autoconnecting_suit_la_variante(session, copie_demo):
    charger_demo(session, copie_demo)
    p = creer_projet(session, "demo", "P1", "Projet un")
    ajouter_appareil(session, p, identifiant="-K1", structure=S01, article="volta:RL-24-1W")
    ajouter_bornes(session, ajouter_appareil(session, p, identifiant="-X1", structure=S01), "acme:TB-2.5-GR", 2)
    page = creer_page(session, p, "21", "Relais", DOC)
    bobine = placer(session, page, _fonction(p, "-K1", "bobine"), 100, 100)  # A : verticale
    borne = placer(session, page, _fonction(p, "-X1", designation="1"), 150, 97.5, variante="B")  # 1 (150, 95) gauche
    assert segments_page(session, page) == []

    def relies():
        return sorted((s.a[2], s.b[2]) for s in segments_page(session, page))

    tourner(session, bobine, variante="B")  # A1 (100, 95) gauche, A2 (120, 95) droite : A2 face à la borne
    assert {pt.id[2]: pt.direction for pt in points_graphiques(page) if pt.id[1] == bobine.id} == {"A1": "gauche", "A2": "droite"}
    assert relies() == [("A2", "1")]
    tourner(session, bobine, variante="D")  # A1 (100, 105) droite : hors de la ligne de la borne
    assert relies() == []
    bobine.y = 90
    session.flush()
    assert relies() == [("A1", "1")]  # A1 (100, 95) droite : c'est lui qui regarde la borne
    tourner(session, borne, variante="D")  # la borne regarde maintenant vers la droite : plus face à face
    assert relies() == []
    connexions = {c.cle for c in calculer_schema(session, p).resultat.connexions}
    assert connexions == set()


def test_symbole_de_liaison_variantes_a_d(session, projet):
    page = creer_page(session, projet, "21", "Relais", DOC)
    t = ajouter_liaison(session, page, "t", 50, 50, variante="B")
    assert t.rotation == 270 and directions_liaison(t) == ["bas", "haut", "droite"]
    with pytest.raises(ErreurDepot, match="n'admet que A B C D"):
        ajouter_liaison(session, page, "angle", 50, 50, variante="E")
    tourner(session, t, variante="C")
    assert t.rotation == 180
    with pytest.raises(ErreurDepot, match="miroir"):
        tourner(session, t, miroir=True)


def test_rendu_et_dessin_propre(session, projet):
    page = creer_page(session, projet, "21", "Relais", DOC)
    k = placer(session, page, _fonction(projet, "-K1", "bobine"), 100, 100, variante="C")
    c = placer(session, page, _fonction(projet, "-K1", "contact"), 150, 100, variante="E")
    svg = rendre_page(page, calculer_schema(session, page.projet), editeur=True)
    assert f'data-id="{k.id}" data-x="100" data-y="100" data-rotation="180" data-miroir="false" data-variante="C" data-variantes="A B C G"' in svg
    assert f'data-variante="E" data-variantes="A B C D E F G H" data-fonction="{c.fonction.id}"' in svg
    # Dessin propre de C : posé tel quel (ni rotation ni miroir), le texte reste lisible.
    assert '<g class="sym" transform="translate(100 100)"><rect x="-10" y="-15"' in svg and "rotate(180)" not in svg
    assert 'transform="translate(150 100) scale(-1 1)"' in svg  # contact en E : dessin de base retourné
    tourner(session, k, variante="A")
    assert '<g class="sym" transform="translate(100 100)"><line' in rendre_page(page, calculer_schema(session, page.projet), editeur=True)


def test_controle_variante_retiree_par_la_bibliotheque(session, projet):
    page = creer_page(session, projet, "21", "Relais", DOC)
    c = placer(session, page, _fonction(projet, "-K1", "contact"), 100, 100, variante="G")
    c.symbole.variantes = ["A", "B"]  # la bibliothèque a retiré G depuis le placement
    session.flush()
    constats = [x for x in controler_schema(session, projet) if x.regle == "schema.variante"]
    assert [x.message for x in constats] == ["variante G de =A1+S01-K1 (contact) non admise par le symbole inverseur : variantes admises A B E F"]


# --- macros ----------------------------------------------------------------------------------------


def test_macro_saisit_la_variante():
    p = PlacementMacro(appareil="-K1", x=0, y=0, variante="f")
    assert (p.rotation, p.miroir, p.variante) == (270, True, "F") and "variante" not in p.model_dump()
    assert PlacementMacro(appareil="-K1", x=0, y=0, rotation=90, variante="D").rotation == 90
    with pytest.raises(ValidationError, match="contraire"):
        PlacementMacro(appareil="-K1", x=0, y=0, rotation=90, variante="B")
    assert LiaisonMacro(type="t", x=0, y=0, variante="B").rotation == 270
    with pytest.raises(ValidationError, match="miroir"):
        LiaisonMacro(type="t", x=0, y=0, variante="E")


def test_macro_controle_et_insertion(session, copie_demo, profil_demo):
    _bobine_restreinte(copie_demo)
    b = lire_bibliotheque(copie_demo).bibliotheque
    moteur = MoteurStandard.depuis_profil(profil_demo.profil)
    m = Macro.model_validate({"code": "essai", "appareils": [{"identifiant": "-K1", "article": "volta:RL-24-1W"}],
                              "variantes": [{"code": "A", "placements": [{"appareil": "-K1", "fonction": "bobine", "x": 0, "y": 0,
                                                                          "variante": "E"}]}]})
    assert [(c.regle, c.message) for c in verifier_macro(m, b, moteur) if c.regle == "bibliotheque.variante"] == [
        ("bibliotheque.variante", "variante E non admise par le symbole bobine (variantes admises A B C G)")]

    def en_lettres(d):  # la variante B de la macro, saisie en lettres plutôt qu'en rotation
        for pl in d["macros"][0]["variantes"][1]["placements"]:
            del pl["rotation"]
            pl["variante"] = "B"
    _modifier(copie_demo, "macros/depart-relais.yaml", en_lettres)
    charger_demo(session, copie_demo)
    p = creer_projet(session, "demo", "P1", "Projet un")
    page = creer_page(session, p, "21", "Départs", DOC)
    inserer_macro(session, page, "depart-relais", 100, 40, variante="B")
    assert {variante(x.rotation, x.miroir) for x in page.placements} == {"B"}
    assert len(calculer_schema(session, p).resultat.connexions) >= 2  # horizontale, de gauche à droite


# --- API, ligne de commande ----------------------------------------------------------------------------


def test_api_variantes(fabrique, url_base, copie_demo):
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    _bobine_restreinte(copie_demo)
    with ouvrir_session(fabrique, "test") as s:
        charger_demo(s, copie_demo)
        p = creer_projet(s, "demo", "P1", "Projet un")
        ajouter_appareil(s, p, identifiant="-K1", structure=S01, article="volta:RL-24-1W")
        s.commit()
        projet = str(p.id)
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    page = c.post(f"/projets/{projet}/pages", json={"numero": "21", "structure": DOC}).json()["id"]
    schema = c.get(f"/projets/{projet}/schema").json()
    fonctions = {f["nom"]: f for ap in schema["appareils"] for f in ap["fonctions"]}
    assert fonctions["bobine"]["symboles"][0]["variantes"] == ["A", "B", "C", "G"]
    assert fonctions["contact"]["symboles"][0]["variantes"] == list("ABCDEFGH")
    assert c.post(f"/pages/{page}/placements", json={"fonction": fonctions["bobine"]["id"], "x": 100, "y": 100, "variante": "D"}).status_code == 422
    k = c.post(f"/pages/{page}/placements", json={"fonction": fonctions["bobine"]["id"], "x": 100, "y": 100, "variante": "C"}).json()["id"]
    contact = c.post(f"/pages/{page}/placements", json={"fonction": fonctions["contact"]["id"], "x": 150, "y": 100, "variante": "H"}).json()["id"]
    svg = c.get(f"/pages/{page}.svg", params={"editeur": "true"}).text
    assert f'data-id="{k}" data-x="100" data-y="100" data-rotation="180" data-miroir="false" data-variante="C"' in svg
    assert f'data-id="{contact}" data-x="150" data-y="100" data-rotation="90" data-miroir="true" data-variante="H"' in svg
    assert c.patch(f"/placements/{k}", json={"variante": "E"}).status_code == 422
    assert c.patch(f"/placements/{contact}", json={"variante": "B"}).status_code == 200
    assert 'data-rotation="270" data-miroir="false" data-variante="B"' in c.get(f"/pages/{page}.svg").text
    t = c.post(f"/pages/{page}/liaisons", json={"type": "t", "x": 50, "y": 50, "variante": "D"})
    assert t.status_code == 200
    assert c.patch(f"/liaisons/{t.json()['id']}", json={"variante": "F"}).status_code == 422
    assert c.post(f"/pages/{page}/liaisons", json={"type": "angle", "x": 60, "y": 50, "variante": "E"}).status_code == 422


def test_cli_variantes(tmp_path, copie_demo, capsys):
    _bobine_restreinte(copie_demo)
    db = ["--db", f"sqlite:///{tmp_path / 'cli.db'}", "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    assert main([*db, "profil", "charger", str(copie_demo), "--publier"]) == 0
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    assert main([*db, "appareil", "ajouter", "demo", "P1", "--structure", S01, "--article", "volta:RL-24-1W"]) == 0
    assert main([*db, "page", "ajouter", "demo", "P1", "21", "--structure", DOC]) == 0
    capsys.readouterr()
    assert main([*db, "symbole", "variantes", "demo"]) == 0
    sortie = capsys.readouterr().out
    assert "bobine                   multipolaire A B C G  [dessin propre : C]" in sortie
    assert "contact_no               multipolaire A B C D E F G H" in sortie
    assert main([*db, "symbole", "variantes", "demo", "contact_no"]) == 0
    assert "    F : rotation 270, miroir" in capsys.readouterr().out
    assert main([*db, "symbole", "placer", "demo", "P1", "21", "100", "100", "--variante", "D", "--", "-K1"]) == 1
    assert "n'admet pas la variante D" in capsys.readouterr().err
    assert main([*db, "symbole", "placer", "demo", "P1", "21", "150", "100", "--fonction", "contact", "--variante", "F", "--", "-K1"]) == 0
    assert "=A1+S01-K1 (contact) : symbole inverseur sur =A1+S01&EFS/21 en 150, 100, variante F (rotation 270, miroir)" in capsys.readouterr().out
    assert main([*db, "symbole", "variante", "demo", "P1", "21", "g", "--fonction", "contact", "--", "-K1"]) == 0
    assert "variante G (rotation 180, miroir)" in capsys.readouterr().out
    assert main([*db, "symbole", "variante", "demo", "P1", "21", "C", "--", "-K1"]) == 1  # bobine non placée
    assert "aucun symbole" in capsys.readouterr().err
