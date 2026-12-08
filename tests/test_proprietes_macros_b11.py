"""Lot B11 : propriétés définies par l'utilisateur (type, nom affiché, objets, liste de choix) et macros posées dont on
échange la variante ou le jeu de valeurs (objet de remplacement d'EPLAN)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from tableau.db.base import ouvrir_session
from tableau.db.depot import ErreurDepot
from tableau.db.depot_macros import actualiser_insertion, choix_insertion, inserer_macro
from tableau.db.depot_navigateurs import modifier_appareils
from tableau.db.depot_pages import modifier_page
from tableau.db.depot_projets import ajouter_appareil, creer_projet, modifier_appareil, modifier_projet
from tableau.db.depot_schemas import creer_page
from tableau.db.projets import Appareil
from tableau.standard.proprietes import controler_proprietes
from tableau.standard.schema import DefinitionPropriete, Standard

from .test_macros import S01
from .test_projets import charger_demo


# --- propriétés définies ----------------------------------------------------------------------------------------


def test_definitions_et_conversion():
    st = Standard(proprietes=[
        {"nom": "n", "type": "entier"}, {"nom": "x", "type": "nombre"}, {"nom": "ok", "type": "booleen"},
        {"nom": "le", "type": "date"}, {"nom": "ip", "choix": ["IP20", "IP54"], "objets": ["appareil"]},
        {"nom": "u", "choix": ["24VDC"], "saisie_libre": True}, {"nom": "l", "objets": ["cable"]}])
    assert controler_proprietes(st, "appareil", {"n": "3", "x": "2,5", "ok": "oui", "le": "08.12.2026", "ip": "IP54",
                                                 "u": "12VDC", "libre": "rien", "vide": ""}) == {
        "n": 3, "x": 2.5, "ok": True, "le": "2026-12-08", "ip": "IP54", "u": "12VDC", "libre": "rien", "vide": ""}
    assert controler_proprietes(st, "appareil", {"x": "4.0", "ok": "nein"}) == {"x": 4, "ok": False}
    for props, motif in (({"n": "2.5"}, "entier attendu"), ({"x": "beaucoup"}, "nombre attendu"),
                         ({"ok": "peut-être"}, "pas oui ou non"), ({"le": "demain"}, "date attendue"),
                         ({"ip": "IP67"}, "hors de la liste de choix")):
        with pytest.raises(ValueError, match=motif):
            controler_proprietes(st, "appareil", props)
    with pytest.raises(ValueError, match="pas pour un objet projet"):
        controler_proprietes(st, "projet", {"ip": "IP20"})
    with pytest.raises(ValueError, match="pas pour un objet appareil"):
        controler_proprietes(st, "appareil", {"l": "5"})
    assert controler_proprietes(st, "appareil", {"l": "5"}, est_cable=True) == {"l": "5"}
    # Définitions refusées au chargement du profil.
    for d in ({"nom": "1x"}, {"nom": "b", "type": "booleen", "choix": ["oui"]}, {"nom": "c", "type": "entier", "choix": ["un"]},
              {"nom": "c", "choix": ["a", "a"]}):
        with pytest.raises(ValidationError):
            DefinitionPropriete.model_validate(d)
    with pytest.raises(ValidationError, match="définie deux fois"):
        Standard(proprietes=[{"nom": "a"}, {"nom": "a"}])


def test_ecritures_controlees(session):
    charger_demo(session)  # le profil de démonstration définit date_livraison, indice_protection, exemplaires…
    with pytest.raises(ErreurDepot, match="date attendue"):
        creer_projet(session, "demo", "P0", "Refusé", proprietes={"date_livraison": "bientôt"})
    projet = creer_projet(session, "demo", "P1", "Projet", proprietes={"date_livraison": "24.12.2026", "client": "X"})
    assert projet.proprietes == {"date_livraison": "2026-12-24", "client": "X"}
    modifier_projet(session, projet, proprietes={"installation_existante": "oui"})
    assert projet.proprietes["installation_existante"] is True
    with pytest.raises(ErreurDepot, match="pas pour un objet projet"):
        modifier_projet(session, projet, proprietes={"indice_protection": "IP54"})
    page = creer_page(session, projet, "1", "Puissance", S01)
    modifier_page(session, page, proprietes={"exemplaires": "2"})
    assert page.proprietes == {"exemplaires": 2}
    with pytest.raises(ErreurDepot, match="entier attendu"):
        modifier_page(session, page, proprietes={"exemplaires": "deux"})
    k1 = ajouter_appareil(session, projet, identifiant="-K1", structure=S01, article="volta:RL-24-1W")
    k2 = ajouter_appareil(session, projet, identifiant="-K2", structure=S01, article="volta:RL-24-1W")
    modifier_appareil(session, k1, proprietes={"indice_protection": "IP65", "tension_commande": "110VAC"})
    assert (k1.proprietes["indice_protection"], k1.proprietes["tension_commande"]) == ("IP65", "110VAC")
    with pytest.raises(ErreurDepot, match="hors de la liste de choix"):
        modifier_appareil(session, k1, proprietes={"indice_protection": "IP99"})
    # Édition en masse : tout ou rien.
    with pytest.raises(ErreurDepot, match="hors de la liste de choix"):
        modifier_appareils(session, projet, [k1.id, k2.id], {"proprietes": {"indice_protection": "IP99"}})
    modifier_appareils(session, projet, [k1.id, k2.id], {"proprietes": {"indice_protection": "IP20"}})
    assert {k1.proprietes["indice_protection"], k2.proprietes["indice_protection"]} == {"IP20"}


# --- échanger la variante, changer de jeu de valeurs -----------------------------------------------------------


def _positions(session, ins):
    from tableau.db.schemas import PlacementSymbole

    return sorted((round(o.x, 1), round(o.y, 1)) for t, i in ins.objets if t == PlacementSymbole.__tablename__
                  for o in [session.get(PlacementSymbole, __import__("uuid").UUID(i))])


def test_echanger_variante_et_jeu(session):
    charger_demo(session)
    projet = creer_projet(session, "demo", "P1", "Projet")
    page = creer_page(session, projet, "1", "Départs", S01)
    r = inserer_macro(session, page, "depart-relais", 60, 40, jeu="24V", valeurs={"libelle": "Pompe"})
    ins = r.insertion
    k1 = next(a for a in r.appareils if a.identifiant == "-K1")
    verticale = _positions(session, ins)
    modifier_appareil(session, k1, libelle="Pompe principale")  # changé dans le projet : gardé
    c = choix_insertion(session, ins, "fr")
    assert [v["code"] for v in c["variantes"]] == ["A", "B"] and [j["nom"] for j in c["jeux"]] == ["24V", "48V"]
    assert next(v for v in c["variables"] if v["nom"] == "libelle")["valeur"] == "Pompe"

    # Simulation : rien n'est écrit.
    s = actualiser_insertion(session, ins, simulation=True, variante="B")
    assert s.etat == "simulation" and (s.variante_avant, ins.variante) == ("A", "A")
    # Échange de variante : mêmes appareils, mêmes repères, représentation horizontale.
    e = actualiser_insertion(session, ins, variante="B")
    assert e.etat == "actualisee" and ins.variante == "B" and e.variante_avant == "A"
    assert "variante A → B" in str(e.resume())
    assert _positions(session, ins) != verticale
    assert sorted(e.conserves) == ["=A1+S01-F1", "=A1+S01-K1", "=A1+S01-X1"]
    assert session.get(Appareil, k1.id).libelle["fr"] == "Pompe principale"
    with pytest.raises(ErreurDepot, match="variante 'Z' absente"):
        actualiser_insertion(session, ins, variante="Z")

    # Autre jeu de valeurs : le relais 48 V remplace le 24 V (appareil refait, repère gardé) ; les valeurs saisies à
    # l'insertion s'effacent (libellé par défaut), sauf le libellé changé dans le projet.
    j = actualiser_insertion(session, ins, jeu="48V")
    assert (ins.jeu, ins.valeurs, j.jeu_avant) == ("48V", {}, "24V")
    k1 = next(a for a in projet.appareils if a.identifiant == "-K1")
    assert k1.fonctions[0].articles[0].article.cle == "volta:RL-48-1W" and "=A1+S01-K1" in j.refaits
    assert k1.libelle["fr"] == "Pompe principale"
    assert next(a for a in projet.appareils if a.identifiant == "-F1").libelle["fr"] == "Protection Départ"
    # Valeurs des variables seules.
    actualiser_insertion(session, ins, valeurs={"libelle": "Ventilateur"})
    assert ins.valeurs == {"libelle": "Ventilateur"} and ins.jeu == "48V"
    assert next(a for a in projet.appareils if a.identifiant == "-F1").libelle["fr"] == "Protection Ventilateur"
    # Rien demandé, macro à jour : rien à faire.
    assert actualiser_insertion(session, ins).etat == "a_jour"
    with pytest.raises(ErreurDepot, match="jeu de valeurs 'zz' absent"):
        actualiser_insertion(session, ins, jeu="zz")


# --- API et ligne de commande ----------------------------------------------------------------------------------


@pytest.fixture
def base(fabrique, url_base):
    with ouvrir_session(fabrique, "test") as s:
        charger_demo(s)
        p = creer_projet(s, "demo", "P1", "Projet un")
        page = creer_page(s, p, "1", "Départs", S01)
        ins = inserer_macro(s, page, "depart-relais", 60, 40).insertion
        k = ajouter_appareil(s, p, identifiant="-K9", structure=S01, article="volta:RL-24-1W")
        s.commit()
        return url_base, str(p.id), str(page.id), str(ins.id), str(k.id)


def test_api(base):
    from tableau.api import creer_app

    url, projet, page, ins, k = base
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    defs = c.get(f"/projets/{projet}/schema").json()["projet"]["proprietes_definies"]
    ip = next(d for d in defs if d["nom"] == "indice_protection")
    assert (ip["libelle"], ip["choix"], ip["saisie_libre"], ip["objets"]) == ("Indice de protection", ["IP20", "IP54", "IP65"],
                                                                             False, ["appareil"])
    de = TestClient(creer_app(url, acteur="DR", ecriture=True), headers={"Accept-Language": "de"})
    assert next(d for d in de.get(f"/projets/{projet}/schema").json()["projet"]["proprietes_definies"]
                if d["nom"] == "indice_protection")["libelle"] == "Schutzart"
    r = c.patch(f"/projets/{projet}/appareils", json={"appareils": [k], "valeurs": {"proprietes": {"indice_protection": "IP99"}}})
    assert r.status_code == 422 and "hors de la liste de choix" in r.text
    r = c.patch(f"/pages/{page}", json={"proprietes": {"exemplaires": "3"}})
    assert r.status_code == 200, r.text
    assert next(x for x in c.get(f"/projets/{projet}/schema").json()["pages"] if x["id"] == page)["proprietes"] == {"exemplaires": 3}

    ch = c.get(f"/insertions/{ins}/choix").json()
    assert [v["code"] for v in ch["variantes"]] == ["A", "B"] and ch["variante"] == "A"
    r = c.post(f"/insertions/{ins}/actualiser", json={"variante": "B", "jeu": "48V"})
    assert r.status_code == 200, r.text
    assert (r.json()["variante"], r.json()["jeu"], r.json()["variante_avant"]) == ("B", "48V", "A")
    r = c.post(f"/insertions/{ins}/actualiser", json={"jeu": None})
    assert r.json()["jeu"] is None and r.json()["jeu_avant"] == "48V"
    assert c.post(f"/insertions/{ins}/actualiser", json={"variante": "Z"}).status_code == 422
    assert c.post(f"/insertions/{ins}/actualiser", json={"valeurs": [1]}).status_code == 422
    assert TestClient(creer_app(url)).post(f"/insertions/{ins}/actualiser", json={"variante": "A"}).status_code == 403


def test_cli(base, capsys):
    from tableau.cli import main

    url, _, _, ins, _ = base
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "macro", "changer", "demo", "P1", ins[:8]]) == 1
    assert "rien à changer" in capsys.readouterr().out
    assert main([*db, "macro", "changer", "demo", "P1", ins[:8], "--variante", "B", "--simulation"]) == 0
    assert "variante A → B" in capsys.readouterr().out
    assert main([*db, "macro", "changer", "demo", "P1", ins[:8], "--jeu", "48V", "--valeur", "n=1"]) == 0
    assert "jeu de valeurs — → 48V" in capsys.readouterr().out
    assert main([*db, "macro", "inserees", "demo", "P1"]) == 0
    assert "48V" in capsys.readouterr().out
    assert main([*db, "projet", "modifier", "demo", "P1", "--propriete", "date_livraison=demain"]) == 1
    assert "date attendue" in capsys.readouterr().err
    assert main([*db, "projet", "modifier", "demo", "P1", "--propriete", "date_livraison=1.2.2027"]) == 0


# --- propriétés de bloc (E-11-029, E-11-051) ----------------------------------------------------------------------


def test_proprietes_de_bloc(session):
    from tableau.db.depot_schemas import calculer_schema, placer
    from tableau.schemas.rendu import lignes_fonction, rendre_page, valeur_bloc
    from tableau.schemas.textes import regler_textes

    from .test_schemas import DOC, _fonction, projet_demo

    projet = projet_demo(session)
    page = creer_page(session, projet, "40", "Commande pompe", DOC)
    bobine = _fonction(projet, "-K1", nom="bobine")
    bobine.libelle = {"fr": "Pompe"}
    modifier_appareil(session, bobine.appareil, proprietes={"tension_commande": "24VDC", "indice_protection": "IP54"})
    pl = placer(session, page, bobine, 100, 80)
    session.flush()
    assert valeur_bloc(bobine, page, "commande") == "24VDC / IP54"
    assert valeur_bloc(bobine, page, "inconnu") == ""
    regler_textes(session, pl, {"proprietes": ["bloc.repere_texte", "bloc.commande"]})
    sc = calculer_schema(session, projet)
    assert [t for t, _c, _r in lignes_fonction(bobine, page, pl, sc, proprietes=["bloc.repere_texte", "bloc.commande"])] == [
        "-K1 Pompe", "24VDC / IP54"]
    assert "24VDC / IP54" in rendre_page(page, sc)
    # Bloc vide (aucune des propriétés) : rien n'est écrit.
    modifier_appareil(session, bobine.appareil, proprietes={"tension_commande": "", "indice_protection": ""})
    assert valeur_bloc(bobine, page, "commande") == ""
    # Définitions contrôlées au chargement du standard.
    for faux in ({"blocs": [{"nom": "a", "valeur": "inconnu.x"}]}, {"blocs": [{"nom": "a", "valeur": "__import__('os')"}]},
                 {"proprietes": ["bloc.absent"]}, {"blocs": [{"nom": "a", "valeur": "repere"}, {"nom": "a", "valeur": "repere"}]}):
        with pytest.raises(ValidationError):
            Standard.model_validate({"affichage": faux})
    assert Standard.model_validate({"affichage": {"blocs": [{"nom": "a", "valeur": "repere"}], "proprietes": ["bloc.a"]}})


def test_api_proprietes_de_bloc(base, fabrique):
    from sqlalchemy import select

    from tableau.api import creer_app
    from tableau.db.schemas import PlacementSymbole

    url, projet, page, _, _ = base
    with ouvrir_session(fabrique, "test") as s:
        pl = str(s.scalars(select(PlacementSymbole.id).where(PlacementSymbole.page_id == __import__("uuid").UUID(page))).first())
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    d = c.get(f"/placements/{pl}/proprietes_affichees").json()
    bloc = next(x for x in d["disponibles"] if x["cle"] == "bloc.commande")
    assert bloc["libelle"] == "Commande (tension / IP)"
    r = c.patch(f"/placements/{pl}", json={"textes": {"proprietes": ["repere", "bloc.repere_texte"]}})
    assert r.status_code == 200, r.text
    assert c.get(f"/placements/{pl}/proprietes_affichees").json()["proprietes"] == ["repere", "bloc.repere_texte"]
