"""Textes des pages de schéma qui se chevauchent (retour de l'électricien, POMPE-01 page =A1+FELD/3) : repère du bornier à la
première borne d'une suite seulement, article des bornes masqué par défaut, texte vertical, contrôle `schema.textes`
et « Décaler les textes » (une seule opération annulable)."""

from __future__ import annotations

import uuid

import pytest

from tableau.db.base import creer_moteur, fabrique_sessions, ouvrir_session
from tableau.db.depot import ErreurDepot
from tableau.db.schemas import PlacementSymbole
from tableau.db.depot_schemas import calculer_schema, controler_schema, creer_page, dessiner_liaison, placer
from tableau.regles import CATALOGUE
from tableau.schemas.rendu import disposition_textes, rendre_page, suite_de_bornes
from tableau.schemas.textes import (
    conflits,
    constats_textes,
    decaler_textes,
    lire_elements,
    regler_textes,
    traces_chemin,
)
from tableau.standard.schema import Standard

from .test_edition_annuler_copier import base  # noqa: F401  (fixture)
from .test_schemas import DOC, _fonction, projet_demo
from .test_ui_contextuels_accueil import registre  # noqa: F401  (fixture)


def _bornes(session, projet, pas=5.0, rotation=0):
    """Trois bornes -X1:1, :2, :3 côte à côte, au pas de `pas` mm, comme la page 3 de POMPE-01."""
    page = creer_page(session, projet, "30", "Terrain", DOC)
    pls = [placer(session, page, _fonction(projet, "-X1", designation=str(n)), 147.5 + pas * (n - 1), 80, rotation=rotation)
           for n in (1, 2, 3)]
    return page, pls


def _bloc(svg: str, p) -> str:
    return svg.split(f'data-textes="{p.id}"', 1)[1].split("</g>", 1)[0]


def test_repere_complet_a_la_premiere_borne_seulement(session):
    projet = projet_demo(session)
    page, (b1, b2, b3) = _bornes(session, projet)
    assert [suite_de_bornes(p) for p in (b1, b2, b3)] == [False, True, True]
    svg = rendre_page(page, calculer_schema(session, projet))
    assert ">-X1:1</text>" in _bloc(svg, b1)
    assert ">:2</text>" in _bloc(svg, b2) and ">:3</text>" in _bloc(svg, b3) and "-X1:2" not in svg
    # article des bornes masqué par défaut (EPLAN : la référence n'est pas une propriété affichée de la borne)
    assert "TB-2.5-GR" not in svg
    # une borne isolée (plus de 15 mm) ou séparée par un autre symbole reprend le repère complet
    b3.x = 147.5 + 40
    assert not suite_de_bornes(b3)
    b3.x = 157.5
    k1 = placer(session, page, _fonction(projet, "-K1", nom="bobine"), 155, 80)
    assert not suite_de_bornes(b3) and suite_de_bornes(b2)
    del k1


def test_reglage_du_standard_et_du_symbole(session):
    assert Standard().affichage.bornes.model_dump() == {"repere": "premiere", "article": False, "vertical": False}
    assert Standard.model_validate({"affichage": {"bornes": {"repere": "toutes", "article": True}}}).affichage.bornes.repere == "toutes"
    with pytest.raises(ValueError):
        Standard.model_validate({"affichage": {"bornes": {"repere": "parfois"}}})
    projet = projet_demo(session)
    page, (b1, b2, _b3) = _bornes(session, projet)
    regler_textes(session, b1, {"article": True, "vertical": True})
    regler_textes(session, b2, {"dx": 2.5, "dy": "-1"})
    assert b1.textes == {"article": "oui", "vertical": "oui"} and b2.textes == {"dx": "2.5", "dy": "-1"}
    svg = rendre_page(page, calculer_schema(session, projet))
    bloc = _bloc(svg, b1)
    assert "TB-2.5-GR" in bloc and 'transform="rotate(-90' in bloc and 'data-reglage-vertical="oui"' in svg
    assert disposition_textes(b2)["dx"] == 2.5 and 'data-textes-dx="2.5"' in svg
    regler_textes(session, b1, {"article": None, "vertical": None})
    regler_textes(session, b2, {"dx": None, "dy": 0})
    assert b1.textes == {} and b2.textes == {}
    for faux in ({"taille": 3}, {"dx": "loin"}, {"dy": 1e9}):
        with pytest.raises(ErreurDepot):
            regler_textes(session, b1, faux)


def test_controle_textes_qui_se_chevauchent(session):
    projet = projet_demo(session)
    page, (b1, b2, b3) = _bornes(session, projet)
    sc = calculer_schema(session, projet)
    c = constats_textes(page, sc)
    assert CATALOGUE["schema.textes"].gravite.value == "avertissement"
    assert c and {x.regle for x in c} == {"schema.textes"} and all(x.objet.startswith("=A1+S01&EFS/30.") for x in c)
    messages = [str(x.message) for x in c]
    # « -X1:1 » (9,6 mm de large) passe sur le trait de la borne suivante, à 5 mm
    assert 'le texte "-X1:1" touche le trait de =A1+S01-X1' in messages
    x = next(x for x in c if str(x.message) == 'le texte "-X1:1" touche le trait de =A1+S01-X1')
    assert x.parametres["cible"] == str(b1.id) and x.parametres["cible_type"] == "placement"
    assert x.message.texte("de") == 'der Text "-X1:1" berührt die Linie von =A1+S01-X1'
    assert x.message.texte("en") == 'text "-X1:1" touches the line of =A1+S01-X1'
    # au contrôle du projet aussi
    assert any(k.regle == "schema.textes" for k in controler_schema(session, projet, filtrer=False))
    # au pas de 15 mm, plus rien
    b2.x, b3.x = 147.5 + 15, 147.5 + 30
    assert constats_textes(page, calculer_schema(session, projet)) == []


def test_texte_sur_une_liaison_et_texte_sur_texte(session):
    projet = projet_demo(session)
    page = creer_page(session, projet, "31", "Relais", DOC)
    k1 = placer(session, page, _fonction(projet, "-K1", nom="bobine"), 100, 80)
    dessiner_liaison(session, page, 112.5, 60, 112.5, 120)  # verticale à travers le repère -K1, écrit à droite du symbole
    e = lire_elements(rendre_page(page, calculer_schema(session, projet)))
    rep = next(t for t in e.textes if t.texte == "-K1")
    assert rep.bloc == str(k1.id)
    assert any(x.texte is rep and x.trait is not None and x.trait.type == "ligne_liaison" for x in conflits(e))
    c = constats_textes(page, calculer_schema(session, projet))
    assert 'le texte "-K1" touche une liaison' in [str(x.message) for x in c]
    # une borne posée sur les textes de -K1 : textes qui se chevauchent (et la désignation de son point)
    placer(session, page, _fonction(projet, "-X1", designation="1"), 104, 81)
    c = [str(x.message) for x in constats_textes(page, calculer_schema(session, projet))]
    assert any(m.startswith("textes qui se chevauchent : ") and '"-K1"' in m for m in c), c


def test_decaler_les_textes(session):
    projet = projet_demo(session)
    page, (b1, b2, b3) = _bornes(session, projet, pas=10)
    k1 = placer(session, page, _fonction(projet, "-K1", nom="bobine"), 100, 80)
    dessiner_liaison(session, page, 112.5, 60, 112.5, 120)
    sc = calculer_schema(session, projet)
    avant = constats_textes(page, sc)
    assert avant
    bouges = decaler_textes(session, page, sc)
    assert k1 in bouges and b1 in bouges
    assert set(k1.textes) <= {"dx", "dy", "vertical"} and k1.textes
    restants = [str(x.message) for x in constats_textes(page, sc)]
    assert not [m for m in restants if "-K1" in m or "-X1" in m or ":2" in m or ":3" in m], restants
    # rien à faire une deuxième fois ; un symbole hors conflit ne bouge pas
    assert decaler_textes(session, page, sc) == []
    assert b3.textes == {}


def test_decaler_seulement_la_selection(session):
    projet = projet_demo(session)
    page, (b1, b2, b3) = _bornes(session, projet)
    sc = calculer_schema(session, projet)
    assert decaler_textes(session, page, sc, {b3.id}) == []  # :3 n'est pas en conflit
    assert decaler_textes(session, page, sc, {b1.id}) == [b1]
    assert b2.textes == {}


def test_chemins_svg():
    (l,) = traces_chemin("M3 5 L3 2.5 L7 2.5 L7 5")
    assert l == [(3, 5), (3, 2.5), (7, 2.5), (7, 5)]
    (a,) = traces_chemin("M2.5 15 A7.5 7.5 0 0 1 17.5 15")
    assert min(y for _, y in a) == pytest.approx(7.5) and a[-1] == pytest.approx((17.5, 15))
    (r,) = traces_chemin("m1 1 h2 v2 z")
    assert r == [(1, 1), (3, 1), (3, 3), (1, 1)]


def test_api_decaler_les_textes_une_operation_annulable(base):  # noqa: F811
    from .test_edition_annuler_copier import _client, _page, _svg

    url, projet = base
    c = _client(url)
    page = _page(c, projet)
    x1 = next(a for a in c.get(f"/projets/{projet}/schema").json()["appareils"] if a["repere"] == "=A1+S01-X1")
    bornes = sorted(x1["fonctions"], key=lambda f: f.get("designation") or "")
    ids = [c.post(f"/pages/{page}/placements", json={"fonction": b["id"], "x": 147.5 + 5 * k, "y": 80}).json()["id"]
           for k, b in enumerate(bornes)]
    liste = c.get("/profils/demo/projets/P1/controles").json()
    assert any(x["regle"] == "schema.textes" and x["parametres"].get("cible") == ids[0] for x in liste)
    assert c.post(f"/pages/{page}/decaler_textes", json={"objets": ["inconnu"]}).status_code == 422
    r = c.post(f"/pages/{page}/decaler_textes", json={}, headers={"X-Tableau-Annulable": "decaler_textes"})
    assert r.status_code == 200 and ids[0] in r.json()["ids"] and r.json()["restants"] == 0
    historique = c.get(f"/projets/{projet}/historique").json()
    assert historique["annuler"]["libelle"]["cle"] == "decaler_textes"
    assert 'data-textes-' in _svg(c, page)
    assert c.patch(f"/placements/{ids[1]}", json={"textes": {"vertical": True}}).status_code == 200
    assert c.patch(f"/placements/{ids[1]}", json={"textes": {"police": 3}}).status_code == 422
    assert c.post(f"/projets/{projet}/annuler").status_code == 200  # le texte vertical
    assert c.post(f"/projets/{projet}/annuler").status_code == 200  # le décalage, en une fois
    svg = _svg(c, page)
    assert 'data-textes-dx' not in svg and 'data-textes-dy' not in svg and 'data-textes-vertical' not in svg
    with ouvrir_session(fabrique_sessions(creer_moteur(url)), "test") as s:
        assert s.get(PlacementSymbole, uuid.UUID(ids[0])).textes == {}


def test_editeur_decaler_textes(registre):  # noqa: F811
    a = registre["actions"]
    assert a["decaler_textes"]["ecriture"] == "page" and a["decaler_textes"]["raison"] == "r_page_schema"
    assert a["disposition_textes"]["contexte"]
    for langue in ("fr", "de", "en"):
        t = registre["T"][langue]
        assert all(t.get(k) for k in ("a_decaler_textes", "a_decaler_textes_titre", "op_decaler_textes", "textes_decales",
                                      "a_disposition_textes", "textes_vertical", "textes_article", "aucun_texte_decale"))
    menus = registre["contextuels"]
    for type_ in ("placement", "selection_multiple", "page_vide", "page"):
        assert "decaler_textes" in menus[type_], type_
    assert "disposition_textes" in menus["placement"]
    edition = next(m for m in registre["menus"] if m["cle"] == "menu_edition")
    assert "decaler_textes" in edition["entrees"]
