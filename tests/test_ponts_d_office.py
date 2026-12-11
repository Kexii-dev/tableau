"""Pont créé d'office (E-08-048, règle d'EPLAN) : une liaison du schéma entre deux bornes d'un même bornier devient un
pont à étrier (bornes voisines, toutes deux aptes), un pont câblé (sinon) ou une liaison directe sans fil (paire PE/PEN) ;
la règle est rejouée à chaque calcul (SQLite et PostgreSQL)."""

from __future__ import annotations

import pytest

from tableau.db.depot_borniers import (
    ajouter_accessoire,
    ajouter_pont,
    apte_pont_etrier,
    borne_de,
    borne_par_repere,
    lire_bornier,
    modifier_bornes,
)
from tableau.db.depot_projets import ajouter_appareil, ajouter_bornes, creer_bornier, creer_projet
from tableau.db.depot_schemas import calculer_schema, creer_page, dessiner_liaison, placer

from .test_projets import charger_demo
from .test_xml_projet import demo  # noqa: F401  (fixture)

S01 = "=A1+S01"


@pytest.fixture
def projet(session):
    charger_demo(session)
    return creer_projet(session, "demo", "P1", "Projet un")


@pytest.fixture
def x1(session, projet):
    b = creer_bornier(session, projet, "-X1", S01)
    ajouter_bornes(session, b, "acme:TB-2.5-GR", 6)
    return b


def _b(projet, designation):
    return borne_par_repere(projet, f"{S01}-X1:{designation}")


def _page(session, projet):
    """Bornes 1 à 6 côte à côte : point haut (x, 70), point bas (x, 80), x = 35, 45 … 85."""
    page = creer_page(session, projet, "21", "Bornier", S01 + "&EFS")
    for i in range(1, 7):
        placer(session, page, _b(projet, str(i)), 22.5 + 10 * i, 70)
    return page


def _genres(sc):
    return sorted((c.a.designation.rsplit(":", 1)[1], c.b.designation.rsplit(":", 1)[1], c.type, c.pont, c.d_office)
                  for c in sc.resultat.connexions)


def test_regle_d_eplan(session, projet, x1):
    page = _page(session, projet)
    dessiner_liaison(session, page, 35, 80, 45, 80)                          # 1-2 voisines → pont à étrier
    dessiner_liaison(session, page, 35, 70, 55, 70, [[35, 60], [55, 60]])    # 1-3 non voisines → pont câblé
    modifier_bornes(session, [_b(projet, "5"), _b(projet, "6")], {"categorie": "terre"})
    dessiner_liaison(session, page, 75, 80, 85, 80)                          # 5-6 PE/PE → liaison directe
    sc = calculer_schema(session, projet)
    assert _genres(sc) == [("1", "2", "pont", "a_vis", True), ("1", "3", "pont", "fil", True), ("5", "6", "directe", None, True)]
    # Même potentiel : la liaison relie toujours les bornes.
    p = sc.potentiel_point(_b(projet, "1").points[0].id)
    assert p is sc.potentiel_point(_b(projet, "3").points[0].id) is sc.potentiel_point(_b(projet, "2").points[1].id)
    # Rejouée à chaque calcul : idempotente.
    assert _genres(calculer_schema(session, projet)) == _genres(sc)

    # Plan de bornier : les ponts d'office (pas la liaison directe), ni comme cibles ; pas d'identifiant.
    b = lire_bornier(session, x1, sc)
    assert sorted((p["de"], p["vers"], p["type"], p["d_office"]) for p in b["ponts"]) == [
        (f"{S01}-X1:1", f"{S01}-X1:2", "a_vis", True), (f"{S01}-X1:1", f"{S01}-X1:3", "fil", True)]
    ligne1 = next(x for x in b["bornes"] if x["borne"] == "1")
    assert [(p["vers_borne"], p["type"], p["id"]) for p in ligne1["ponts"]] == [("2", "a_vis", None), ("3", "fil", None)]
    assert ligne1["exterieur"] == [] and ligne1["interieur"] == []
    assert next(x for x in b["bornes"] if x["borne"] == "5")["interieur"] == []

    # Liste de liaisons : le type et le genre de pont ; étiquettes d'extrémité pour le seul pont câblé.
    from tableau.exports.contexte import contexte_schema

    ctx = contexte_schema(session, projet)
    assert sorted((c["type"], c["pont"]) for c in ctx["connexions"]) == [("directe", None), ("pont", "a_vis"), ("pont", "fil")]
    assert sorted({(e["ici"].rsplit(":", 1)[1], e["texte"].rsplit(":", 1)[1]) for e in ctx["extremites"]}) == [("1", "3"), ("3", "1")]


def test_capacite_pont_etrier(session, projet, x1):
    page = _page(session, projet)
    dessiner_liaison(session, page, 35, 80, 45, 80)
    assert apte_pont_etrier(borne_de(_b(projet, "2")))
    # Propriété de la borne : non apte → pont câblé.
    modifier_bornes(session, [_b(projet, "2")], {"proprietes": {"pont_etrier": False}})
    assert not apte_pont_etrier(borne_de(_b(projet, "2")))
    assert _genres(calculer_schema(session, projet)) == [("1", "2", "pont", "fil", True)]
    modifier_bornes(session, [_b(projet, "2")], {"proprietes": {"pont_etrier": "oui"}})
    assert _genres(calculer_schema(session, projet)) == [("1", "2", "pont", "a_vis", True)]
    # Accessoire alignable entre les deux bornes : plus voisines dans la rangée → pont câblé.
    ajouter_accessoire(session, [_b(projet, "1")], "acme:EP-2.5", "apres")
    assert _genres(calculer_schema(session, projet)) == [("1", "2", "pont", "fil", True)]


def test_hors_regle(session, projet, x1):
    """Restent des liaisons : vers un autre appareil, vers un autre bornier ; un pont saisi l'emporte au plan."""
    page = _page(session, projet)
    x2 = creer_bornier(session, projet, "-X2", S01)
    ajouter_bornes(session, x2, "acme:TB-2.5-GR", 1)
    placer(session, page, borne_par_repere(projet, f"{S01}-X2:1"), 22.5, 100)    # haut (25, 100)
    dessiner_liaison(session, page, 35, 80, 25, 100, [[25, 80]])
    ajouter_appareil(session, projet, identifiant="-G1", structure=S01, article="volta:PS-24-5")
    g1 = next(f for a in projet.appareils if a.identifiant == "-G1" for f in a.fonctions if f.nom == "sortie")
    placer(session, page, g1, 40, 40)                                            # + (45, 55), - (55, 55)
    sc = calculer_schema(session, projet)
    assert {(c.type, c.d_office) for c in sc.resultat.connexions} == {("liaison", False)}
    assert len(sc.resultat.connexions) == 3  # -X1:1 → -X2:1, -G1:+ → -X1:2, -G1:- → -X1:3
    # Pont saisi entre les mêmes bornes qu'une liaison : une seule ligne de pont au plan.
    dessiner_liaison(session, page, 55, 80, 65, 80)
    ajouter_pont(session, _b(projet, "3"), _b(projet, "4"), "enfichable")
    b = lire_bornier(session, x1)
    assert [(p["type"], p.get("d_office", False)) for p in b["ponts"]] == [("enfichable", False)]


# --- base de démonstration : conversion par le recalcul ------------------------------------------------


def _demo_projet(demo):
    from tableau.db.depot import profil_par_code
    from tableau.db.depot_projets import projet_par_code

    return projet_par_code(demo, profil_par_code(demo, "demo"), "DEMO")


def test_conversion_base_de_demo(demo):
    """La démonstration n'a aucune liaison entre deux bornes d'un même bornier : rien ne change. Deux liaisons ajoutées
    (-X1:1 → -X1:2 voisines, -X1:2 → -X1:17 éloignées) deviennent des ponts ; le calcul rejoué rend le même résultat."""
    projet = _demo_projet(demo)

    def etat(sc):
        return sorted((c.a.designation, c.b.designation, c.type, c.pont, c.d_office) for c in sc.resultat.connexions)

    avant = etat(calculer_schema(demo, projet))
    assert not any(x[4] for x in avant) and {x[2] for x in avant} <= {"liaison", "barre"}
    assert etat(calculer_schema(demo, projet)) == avant  # idempotent
    page = borne_par_repere(projet, f"{S01}-X1:17").placements[0].page  # page 2 : -X1:1, -X1:2, -X1:17
    dessiner_liaison(demo, page, 80, 90, 75, 150, [[100, 90], [100, 140], [75, 140]])
    dessiner_liaison(demo, page, 75, 160, 120, 160, [[75, 170], [120, 170]])
    apres = etat(calculer_schema(demo, projet))
    nouvelles = [x for x in apres if x[4]]
    assert nouvelles == [(f"{S01}-X1:1", f"{S01}-X1:2", "pont", "a_vis", True),
                         (f"{S01}-X1:2", f"{S01}-X1:17", "pont", "fil", True)]
    assert [x for x in apres if not x[4]] == avant  # les autres connexions ne bougent pas
    assert etat(calculer_schema(demo, projet)) == apres
