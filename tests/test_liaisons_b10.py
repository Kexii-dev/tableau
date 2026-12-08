"""Lot B10, liaisons et numérotation comme EPLAN : aperçu et portée (pages) de la numérotation des liaisons, nombre de
points par connexion, remise à zéro du compteur, renvois d'interruption en étoile ou par paires, navigateur des
connexions (propriétés écrites sur les points de définition) et navigateur des interruptions ; API et ligne de
commande."""

from __future__ import annotations

import copy

import pytest

from tableau.db.depot import ErreurDepot
from tableau.db.depot_liaisons import (
    connexion_par_bouts,
    interruptions_du_projet,
    modifier_connexion,
    numeroter_liaisons,
    place_connexion,
)
from tableau.db.depot_schemas import ajouter_interruption, calculer_schema, definir_liaison, placer
from tableau.standard.moteur import verifier_profil

from .test_liaisons import A1, A2, G1M, G1P, K11, X1, _connexion, _numeros, _regle
from .test_schemas import _fonction, _schema, projet_demo

X3, X4 = "=A1+S01-X1:3", "=A1+S01-X1:4"


@pytest.fixture
def projet(session):
    return projet_demo(session)


def _liaison_p22(session, projet, page):
    """-X1:3 (150, 40)/(150, 50) et -X1:4 (150, 80)/(150, 90) sur la page 22 : une connexion -X1:3 → -X1:4."""
    placer(session, page, _fonction(projet, "-X1", designation="3"), 147.5, 40)
    placer(session, page, _fonction(projet, "-X1", designation="4"), 147.5, 80)


def _standard(projet, **liaisons):
    from sqlalchemy.orm.attributes import set_committed_value

    vs = projet.version_standard
    contenu = copy.deepcopy(vs.contenu)
    contenu["standard"]["liaisons"].update(liaisons)
    set_committed_value(vs, "contenu", contenu)


def _points(page):
    return sorted((d.x, d.y, d.numero) for d in page.definitions_liaison if d.automatique)


# --- numérotation : aperçu, portée, points, remise à zéro --------------------------------------------------------


def test_apercu_n_ecrit_rien(session, projet):
    s = _schema(session, projet)
    r = numeroter_liaisons(session, projet, simuler=True)
    assert r.simulation and not list(r) and r.points
    assert not s["p21"].definitions_liaison and not s["p22"].definitions_liaison
    assert all(v is None for v in _numeros(calculer_schema(session, projet)).values())
    apercu = {(x["de"], x["vers"]): x["apres"] for x in r.changements}
    assert apercu[(G1P, A1)] and apercu[(X1, K11)] and all(x["avant"] is None for x in r.changements)
    reel = numeroter_liaisons(session, projet)
    assert {(x["de"], x["vers"]): x["apres"] for x in reel.changements} == apercu
    assert {k: v for k, v in _numeros(calculer_schema(session, projet)).items() if v} == apercu
    # Tout renuméroter : l'aperçu donne le numéro d'avant.
    _regle(projet, debut=10)
    r = numeroter_liaisons(session, projet, "tout", simuler=True)
    assert {x["avant"] for x in r.changements} == set(apercu.values())
    assert all(int(x["apres"]) >= 10 for x in r.changements)
    assert {k: v for k, v in _numeros(calculer_schema(session, projet)).items() if v} == apercu  # rien n'a changé


def test_portee_par_pages(session, projet):
    s = _schema(session, projet)
    _liaison_p22(session, projet, s["p22"])
    r = numeroter_liaisons(session, projet, pages_choisies=[s["p22"]])
    assert r.pages == ["=A1+S01&EFS/22"]
    assert {(x["de"], x["vers"]) for x in r.changements} == {(X1, K11), (X3, X4)}  # celles qui passent par la page 22
    assert not s["p21"].definitions_liaison and len(s["p22"].definitions_liaison) == 2
    numeros = _numeros(calculer_schema(session, projet))
    assert numeros[(G1P, A1)] is None and numeros[(X1, K11)]
    # `tout` sur la page 21 : les points automatiques de la page 22 restent.
    numeroter_liaisons(session, projet, "tout", [s["p21"]])
    assert len(s["p22"].definitions_liaison) == 2 and s["p21"].definitions_liaison


@pytest.mark.parametrize("points, attendus", [("connexion", 1), ("segment", 3), ("extremites", 2), ("page", 1)])
def test_points_par_connexion(session, projet, points, attendus):
    s = _schema(session, projet)
    _regle(projet, points=points)
    numeroter_liaisons(session, projet)
    sc = calculer_schema(session, projet)
    c = _connexion(sc, G1M, A2)  # trois tronçons propres sur la page 21
    poses = [d for d in s["p21"].definitions_liaison if sc.segment_definition[d.id] in sc.chemins[c]]
    assert len(poses) == attendus and len({d.numero for d in poses}) == 1
    assert not [x for x in sc.constats if x.regle == "liaison.contradiction"]
    traversante = _connexion(sc, X1, K11)  # par l'interruption : un tronçon sur chaque page
    pages = {sc.segment_definition[d.id][0] for pg in (s["p21"], s["p22"]) for d in pg.definitions_liaison
             if sc.segment_definition[d.id] in sc.chemins[traversante]}
    assert len(pages) == (1 if points == "connexion" else 2)


def test_remise_a_zero_du_compteur(session, projet):
    s = _schema(session, projet)
    _liaison_p22(session, projet, s["p22"])
    _regle(projet, gabarit="{page}.{n}")
    numeroter_liaisons(session, projet)
    sans = _numeros(calculer_schema(session, projet))[(X3, X4)]
    assert sans.startswith("22.") and sans != "22.1"  # un compteur pour tout le projet
    _regle(projet, gabarit="{page}.{n}", remise_a_zero=["page"])
    numeroter_liaisons(session, projet, "tout")
    numeros = _numeros(calculer_schema(session, projet))
    assert numeros[(X3, X4)] == "22.1"
    assert sorted(v for v in numeros.values() if v and v.startswith("21."))[0] == "21.1"


def test_reglages_du_standard(profil_demo):
    from pydantic import ValidationError

    from tableau.standard.schema import RegleLiaisons, RegleNumerotationLiaisons

    p = profil_demo.profil

    def avec(**regle):
        standard = p.standard.model_copy(update={"liaisons": p.standard.liaisons.model_copy(
            update={"numerotation": RegleNumerotationLiaisons(**regle)})})
        return [c for c in verifier_profil(p.model_copy(update={"standard": standard})) if c.regle == "liaisons.gabarit"]

    assert any("remise à zéro" in c.message for c in avec(remise_a_zero=["page"], points="extremites"))  # {n} sans {page}
    assert not avec(remise_a_zero=["page"], gabarit="{page}-{n}")
    assert RegleNumerotationLiaisons(type="page_colonne").formats()[-1].remise_effective == ("page", "colonne")
    assert RegleNumerotationLiaisons(remise_a_zero=["page", "structure"]).formats()[-1].remise_effective == ("structure", "page")
    with pytest.raises(ValidationError):
        RegleNumerotationLiaisons(points="partout")
    with pytest.raises(ValidationError):
        RegleLiaisons(interruptions="chaine")


# --- renvois d'interruption en étoile ou par paires ---------------------------------------------------------------


def _trois_interruptions(session, projet):
    s = _schema(session, projet)
    i3 = ajouter_interruption(session, s["p22"], "+24VDC", 200, 70, "haut")
    return s, i3


def test_renvois_interruption_tous(session, projet):
    s, i3 = _trois_interruptions(session, projet)
    sc = calculer_schema(session, projet)
    assert len(sc.renvois_interruption[s["i21"].id]) == 2 and len(sc.renvois_interruption[i3.id]) == 2


def test_renvois_interruption_etoile(session, projet):
    s, i3 = _trois_interruptions(session, projet)
    _standard(projet, interruptions="etoile")
    sc = calculer_schema(session, projet)
    assert len(sc.renvois_interruption[s["i21"].id]) == 2  # la source de l'étoile : la première (page 21)
    assert [r.page for r in sc.renvois_interruption[s["i22"].id]] == [r.page for r in sc.renvois_interruption[i3.id]]
    assert len(sc.renvois_interruption[i3.id]) == 1


def test_renvois_interruption_paires(session, projet):
    s, i3 = _trois_interruptions(session, projet)
    _standard(projet, interruptions="paires")
    sc = calculer_schema(session, projet)
    assert len(sc.renvois_interruption[s["i21"].id]) == len(sc.renvois_interruption[s["i22"].id]) == 1
    assert sc.renvois_interruption[i3.id] == []  # sans partenaire : signalée
    assert [c for c in sc.constats if c.regle == "schema.interruption"]


# --- navigateur des connexions ---------------------------------------------------------------------------------


def test_place_d_une_connexion(session, projet):
    s = _schema(session, projet)
    d = definir_liaison(session, s["p21"], 100, 95, numero="W1")
    sc = calculer_schema(session, projet)
    c = connexion_par_bouts(sc, "-X1:1", "-K1:11")
    assert c is _connexion(sc, X1, K11) and connexion_par_bouts(sc, K11, X1) is c
    place = place_connexion(sc, c)
    assert [p["nom_page"] for p in place["pages"]] == ["=A1+S01&EFS/21", "=A1+S01&EFS/22"]
    assert place["cible"]["page"] == str(s["p21"].id)
    assert place["definitions"] == [{"id": str(d.id), "page": str(s["p21"].id), "automatique": False}]
    with pytest.raises(ErreurDepot, match="aucune connexion"):
        connexion_par_bouts(sc, G1P, K11)


def test_modifier_une_connexion(session, projet):
    s = _schema(session, projet)
    # Sans point : un point posé sur un tronçon propre.
    ecrits = modifier_connexion(session, projet, G1M, A2, numero="W5", couleur="bu", section="1,5")
    assert len(ecrits) == 1 and not ecrits[0].automatique
    c = _connexion(calculer_schema(session, projet), G1M, A2)
    assert (c.numero, c.couleur, c.section) == ("W5", "BU", 1.5)
    # Avec des points (deux, posés par la numérotation par tronçon) : tous écrits, devenus manuels.
    _regle(projet, points="segment")
    numeroter_liaisons(session, projet)
    sc = calculer_schema(session, projet)
    n = len([d for d in s["p21"].definitions_liaison if sc.segment_definition[d.id] in sc.chemins[_connexion(sc, X1, K11)]])
    ecrits = modifier_connexion(session, projet, X1, K11, numero="W6")
    assert len(ecrits) == 2 and n == 1 and all(not d.automatique and d.numero == "W6" for d in ecrits)
    sc = calculer_schema(session, projet)
    assert _connexion(sc, X1, K11).numero == "W6" and not [x for x in sc.constats if x.regle == "liaison.contradiction"]
    # Effacer : le point qui ne porte plus rien est retiré.
    assert modifier_connexion(session, projet, G1M, A2, numero="", couleur="", section="") == []
    assert _connexion(calculer_schema(session, projet), G1M, A2).numero is None
    with pytest.raises(ErreurDepot, match="XX"):
        modifier_connexion(session, projet, G1M, A2, couleur="XX")
    with pytest.raises(ErreurDepot):
        modifier_connexion(session, projet, G1M, A2, longueur=3)
    with pytest.raises(ErreurDepot):
        modifier_connexion(session, projet, G1M, A2, section="-1")


# --- navigateur des interruptions ------------------------------------------------------------------------------


def test_navigateur_des_interruptions(session, projet):
    s, i3 = _trois_interruptions(session, projet)
    ajouter_interruption(session, s["p22"], "SEULE", 250, 70, "haut")
    liste = {i["id"]: i for i in interruptions_du_projet(session, projet)}
    i21 = liste[str(s["i21"].id)]
    assert (i21["cle"], i21["nom_page"], i21["nombre"], i21["seule"]) == ("+24VDC", "=A1+S01&EFS/21", 3, False)
    assert i21["potentiel"] and len(i21["renvois"]) == 2
    seule = next(i for i in liste.values() if i["cle"] == "SEULE")
    assert seule["seule"] and seule["nombre"] == 1 and seule["renvois"] == []


# --- API et ligne de commande ------------------------------------------------------------------------------------


def test_api(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session

    with ouvrir_session(fabrique, "test") as s:
        projet = projet_demo(s)
        sc = _schema(s, projet)
        s.commit()
        ids = {"projet": str(projet.id), "p22": str(sc["p22"].id)}
    c = TestClient(creer_app(url_base, acteur="DR", ecriture=True))
    url = f"/projets/{ids['projet']}"
    r = c.post(f"{url}/numeroter-liaisons", json={"simuler": True, "pages": ["22"]})
    assert r.status_code == 200, r.text
    apercu = r.json()
    assert apercu["simulation"] and apercu["pages"] == ["=A1+S01&EFS/22"]
    assert [(x["de"], x["vers"]) for x in apercu["changements"]] == [(X1, K11)]
    assert all(x["numero"] is None for x in c.get(f"{url}/connexions").json())
    r = c.post(f"{url}/numeroter-liaisons", json={"mode": "manquants"}).json()
    assert not r["simulation"] and all("id" in x for x in r["poses"]) and len(r["changements"]) >= 3
    nav = {(x["de"], x["vers"]): x for x in c.get(f"{url}/connexions").json()}
    assert nav[(X1, K11)]["cible"] and len(nav[(X1, K11)]["pages"]) == 2 and nav[(X1, K11)]["definitions"]
    r = c.patch(f"{url}/connexions", json={"connexions": [[G1M, A2], ["-X1:1", "-K1:11"]], "couleur": "BU"})
    assert r.status_code == 200, r.text
    assert len(r.json()["definitions"]) == 2
    nav = {(x["de"], x["vers"]): x for x in c.get(f"{url}/connexions").json()}
    assert nav[(G1M, A2)]["couleur"] == nav[(X1, K11)]["couleur"] == "BU"
    assert c.patch(f"{url}/connexions", json={"connexions": [[G1M, K11]], "couleur": "BU"}).status_code == 422
    assert c.patch(f"{url}/connexions", json={"couleur": "BU"}).status_code == 422
    liste = c.get(f"{url}/interruptions").json()
    assert {i["cle"] for i in liste} == {"+24VDC"} and all(not i["seule"] for i in liste)


def test_cli(tmp_path, capsys):
    from tableau.cli import main
    from tableau.db.base import creer_moteur, fabrique_sessions, ouvrir_session

    url = f"sqlite:///{tmp_path / 'cli.db'}"
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    with ouvrir_session(fabrique_sessions(creer_moteur(url)), "test") as s:
        projet = projet_demo(s)
        _schema(s, projet)
        s.commit()
    capsys.readouterr()
    assert main([*db, "liaisons", "numeroter", "demo", "P1", "--simuler", "--pages", "22"]) == 0
    sortie = capsys.readouterr().out
    assert "Aperçu" in sortie and f"{X1} → {K11}" in sortie
    assert main([*db, "liaisons", "lister", "demo", "P1"]) == 0
    assert all(l.startswith("—") for l in capsys.readouterr().out.splitlines() if "=A1" in l)
    assert main([*db, "liaisons", "modifier", "demo", "P1", "--numero", "W9", "--", "-G1:-", "-K1:A2"]) == 0
    assert "1 point(s) de définition écrit(s)" in capsys.readouterr().out
    assert main([*db, "liaisons", "lister", "demo", "P1"]) == 0
    assert any(l.startswith("W9") for l in capsys.readouterr().out.splitlines())
    assert main([*db, "liaisons", "interruptions", "demo", "P1"]) == 0
    assert "+24VDC" in capsys.readouterr().out
    assert main([*db, "liaisons", "modifier", "demo", "P1", "--numero", "W9", "--", "-G1:-", "-K1:11"]) == 1
