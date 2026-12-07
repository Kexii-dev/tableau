"""Bornes et liaisons, comme EPLAN : étages qui suivent l'article et édition en masse des propriétés des bornes,
appareils raccordés comme source et cible dans la fenêtre de bornier, le plan de bornes et la fenêtre de fiche,
représentation point / T propre à chaque nœud, numérotation des liaisons par réseau et par signal (extension de
réseau) et écrasement des interruptions (SQLite et PostgreSQL)."""

from __future__ import annotations

import pytest

from tableau.db.depot import ErreurDepot
from tableau.db.depot_borniers import (
    ajouter_pont,
    borne_par_repere,
    bornes_du_bornier,
    changer_article_bornes,
    lire_bornier,
    marquer_reserve,
    modifier_bornes,
)
from tableau.db.depot_cables import affecter_conducteurs, creer_cable, modifier_cable, poser_cable
from tableau.db.depot_fiches import apparier_fiches, creer_fiche, lire_fiche
from tableau.db.depot_liaisons import numeroter_liaisons, reseaux
from tableau.db.depot_projets import ajouter_bornes, creer_bornier, creer_projet
from tableau.db.depot_schemas import (
    ajouter_interruption,
    ajouter_liaison,
    calculer_schema,
    creer_page,
    placer,
    regler_representation_noeud,
)
from tableau.db.nomenclature import calculer
from tableau.schemas.rendu import rendre_page

from .test_boite_cables import profil, projet  # noqa: F401  (fixtures)
from .test_cables import _fonction as _fonction_ap
from .test_liaisons import _numeros, _regle
from .test_projets import charger_demo
from .test_schemas import DOC, S01, _schema, projet_demo

G1P, G1M, A1, A2, X1, K11 = (f"=A1+S01-{x}" for x in ("G1:+", "G1:-", "K1:A1", "K1:A2", "X1:1", "K1:11"))


# --- 1. bornes : étages qui suivent l'article, édition en masse ---------------------------------------------


@pytest.fixture
def x1(session):
    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet un")
    b = creer_bornier(session, p, "-X1", S01)
    ajouter_bornes(session, b, "acme:TB-2.5-GR", 3)
    return b


def _borne(x1, designation, niveau=None):
    return borne_par_repere(x1.projet, f"{S01}-X1:{designation}", niveau)


def test_les_etages_suivent_l_article(session, x1):
    marquer_reserve(session, _borne(x1, "2"))
    # Un article à deux étages : l'étage manquant est créé (non placé, auxiliaire, réserve gardée), à sa place.
    (borne,) = changer_article_bornes(session, [_borne(x1, "2")], "acme:DTB-2.5")
    assert [(f.designation, f.proprietes.get("niveau"), f.est_principale, f.proprietes.get("reserve")) for f in borne] == [
        ("2", 1, True, True), ("2", 2, False, True)]
    assert [f.placements for f in borne] == [[], []] and borne[1].articles == []
    assert [(g[0].designation, len(g)) for g in bornes_du_bornier(x1)] == [("1", 1), ("2", 2), ("3", 1)]
    assert [(x["borne"], x["niveau"]) for x in lire_bornier(session, x1)["bornes"]] == [("1", 1), ("2", 1), ("2", 2), ("3", 1)]
    assert [l.article for l in calculer(session, x1.projet).lignes if l.repere == f"{S01}-X1:2"] == ["acme:DTB-2.5"]
    # Retour à un étage : l'étage en trop disparaît ; ponté, il est refusé et rien ne change.
    autre = creer_bornier(session, x1.projet, "-X2", S01)
    ajouter_bornes(session, autre, "acme:DTB-2.5", 2)
    e1, e2 = bornes_du_bornier(autre)[0]
    f1, f2 = bornes_du_bornier(autre)[1]
    ajouter_pont(session, e2, f2)
    with pytest.raises(ErreurDepot, match="est pontée"):
        changer_article_bornes(session, [e1, f1], "acme:TB-2.5-GR")
    assert len(bornes_du_bornier(autre)[1]) == 2
    (borne,) = changer_article_bornes(session, [_borne(x1, "2")], "acme:TB-2.5-GR")
    assert [f.proprietes.get("niveau") for f in borne] == [1]
    assert [len(g) for g in bornes_du_bornier(x1)] == [1, 1, 1]


def test_edition_en_masse_des_bornes(session, x1):
    bornes = modifier_bornes(session, [_borne(x1, "1"), _borne(x1, "3")],
                             {"texte": "Pompe", "reserve": True, "proprietes": {"couleur": "gris"}})
    assert [g[0].designation for g in bornes] == ["1", "3"]
    lignes = lire_bornier(session, x1)["bornes"]
    assert [(x["borne"], x["texte"], x["reserve"]) for x in lignes] == [("1", "Pompe", True), ("2", None, False), ("3", "Pompe", True)]
    assert _borne(x1, "1").proprietes == {"niveau": 1, "reserve": True, "couleur": "gris"}
    # Valeur vide : effacée ; l'article change aussi le nombre d'étages.
    modifier_bornes(session, [_borne(x1, "1")], {"texte": "", "reserve": False, "proprietes": {"couleur": None},
                                                 "article": "acme:DTB-2.5"})
    assert [(x["borne"], x["niveau"], x["texte"], x["reserve"]) for x in lire_bornier(session, x1)["bornes"]][:2] == [
        ("1", 1, None, False), ("1", 2, None, False)]
    assert _borne(x1, "1").proprietes == {"niveau": 1}
    # Tout ou rien : un champ refusé n'écrit rien.
    for valeurs, motif in (({"designation": "9"}, "champ non modifiable en masse"), ({}, "aucune valeur"),
                           ({"reserve": "oui"}, "vrai ou faux"), ({"proprietes": {"niveau": 2}}, "tenue par le programme"),
                           ({"texte": "x", "article": "volta:RL-24-1W"}, "n'est pas une borne")):
        with pytest.raises(ErreurDepot, match=motif):
            modifier_bornes(session, [_borne(x1, "3")], valeurs)
    assert _borne(x1, "3").libelle == {"fr": "Pompe"}
    with pytest.raises(ErreurDepot, match="aucune borne"):
        modifier_bornes(session, [], {"reserve": True})


# --- 2. appareils raccordés comme source et cible : bornier, plan de bornes, fiche ------------------------------


def test_appareils_raccordes_dans_le_bornier_et_le_plan_de_bornes(session, projet):  # noqa: F811
    """-X1:1 → -X2:1 (fiche mâle) ; -X3:1 (fiche femelle, appariée à -X2) → -X5:1 coupée par le câble -W1."""
    from tableau.exports.contexte import contexte_schema

    p = projet
    x1 = creer_bornier(session, p, "-X1", S01)
    ajouter_bornes(session, x1, "acme:TB-2.5-GR", 1)
    x5 = creer_bornier(session, p, "-X5", S01)
    ajouter_bornes(session, x5, "acme:TB-2.5-GR", 1)
    x2 = creer_fiche(session, p, "acme:CON-M12-4M", "-X2", S01)
    x3 = creer_fiche(session, p, "acme:CON-M12-4F", "-X3", S01)
    apparier_fiches(session, x2, x3)
    page = creer_page(session, p, "1", "Fiches", DOC)
    placer(session, page, _fonction_ap(x1, "etage", "1"), 57.5, 60)
    placer(session, page, _fonction_ap(x2, "1", "1"), 57.5, 100)
    placer(session, page, _fonction_ap(x3, "1", "1"), 77.5, 100)
    placer(session, page, _fonction_ap(x5, "etage", "1"), 77.5, 140)
    w1 = creer_cable(session, p, "acme:CBL-4X0.5-CY", "-W1", S01)
    poser_cable(session, page, w1, 70, 125, 90, 125)
    affecter_conducteurs(session, w1)

    def cotes():
        x = lire_bornier(session, x5)["bornes"][0]
        return x["exterieur"] + x["interieur"]

    def plan():
        return [b for b in contexte_schema(session, p)["bornes"] if b["designation"] == f"{S01}-X5:1"]

    assert cotes() == [f"{S01}-X3:1"]
    modifier_cable(session, w1, raccordes=True)
    assert cotes() == [f"{S01}-X1:1"]  # la broche sautée : l'appareil raccordé au-delà de la fiche
    assert any(f"{S01}-X1:1" in (b["exterieur"] or "") + (b["interieur"] or "") for b in plan())
    # Sans câble entre eux, -X1 montre toujours la broche ; la liste de liaisons, toujours les broches.
    x = lire_bornier(session, x1)["bornes"][0]
    assert x["exterieur"] + x["interieur"] == [f"{S01}-X2:1"]
    assert any(f"{S01}-X3:1" in (c.a.designation, c.b.designation) for c in calculer_schema(session, p).connexions_listees())


def test_appareils_raccordes_dans_la_fiche(session, projet):  # noqa: F811
    """-X1:1 → -X2:1 / -X3:1 →(câble -W1)→ -X6:1 / -X7:1 → -X5:1 : la fenêtre de fiche de -X6 montre -X1 au-delà."""
    p = projet
    x1 = creer_bornier(session, p, "-X1", S01)
    ajouter_bornes(session, x1, "acme:TB-2.5-GR", 1)
    x5 = creer_bornier(session, p, "-X5", S01)
    ajouter_bornes(session, x5, "acme:TB-2.5-GR", 1)
    x2, x6 = (creer_fiche(session, p, "acme:CON-M12-4M", r, S01) for r in ("-X2", "-X6"))
    x3, x7 = (creer_fiche(session, p, "acme:CON-M12-4F", r, S01) for r in ("-X3", "-X7"))
    apparier_fiches(session, x2, x3)
    apparier_fiches(session, x6, x7)
    page = creer_page(session, p, "1", "Fiches", DOC)
    placer(session, page, _fonction_ap(x1, "etage", "1"), 57.5, 60)
    placer(session, page, _fonction_ap(x2, "1", "1"), 57.5, 100)
    placer(session, page, _fonction_ap(x3, "1", "1"), 77.5, 100)
    placer(session, page, _fonction_ap(x6, "1", "1"), 77.5, 140)
    placer(session, page, _fonction_ap(x7, "1", "1"), 97.5, 140)
    placer(session, page, _fonction_ap(x5, "etage", "1"), 97.5, 180)
    w1 = creer_cable(session, p, "acme:CBL-4X0.5-CY", "-W1", S01)
    poser_cable(session, page, w1, 70, 125, 90, 125)
    affecter_conducteurs(session, w1)

    def raccord():
        ligne = next(b for b in lire_fiche(session, x6)["broches"] if b["broche"] == "1")
        return next(r for r in ligne["raccords"] if r["cable"])

    r = raccord()
    assert (r["vers"], r.get("vers_broche")) == (f"{S01}-X3:1", None)
    modifier_cable(session, w1, raccordes=True)
    r = raccord()
    assert f"{S01}-X1:1" in r["vers"] and r["vers_broche"] == f"{S01}-X3:1"


# --- 3. représentation point / T propre à chaque nœud -----------------------------------------------------------


def test_representation_propre_au_noeud(session):
    from tableau.db.depot_projets import projet_par_code
    from tableau.db.depot_xml import importer_xml
    from tableau.db.instantane import instantane
    from tableau.exports.xml_projet import exporter_xml

    p = projet_demo(session)
    s = _schema(session, p)
    t = s["t"]

    def dessin():
        svg = rendre_page(s["p21"], calculer_schema(session, p))
        return ('class="noeud" cx="35" cy="65"' in svg, 'class="noeud-t"' in svg)

    assert dessin() == (True, False)  # réglage du projet : point
    regler_representation_noeud(session, t, "t")
    assert dessin() == (False, True)
    _regle_noeuds(p, "t")
    regler_representation_noeud(session, t, "point")
    assert dessin() == (True, False)  # le nœud l'emporte sur le projet
    regler_representation_noeud(session, t, None)
    assert dessin() == (False, True)
    regler_representation_noeud(session, t, "point")
    with pytest.raises(ErreurDepot, match="dérivation en T seulement"):
        regler_representation_noeud(session, s["a1"], "t")
    with pytest.raises(ErreurDepot, match="représentation d'un nœud"):
        regler_representation_noeud(session, t, "carre")
    with pytest.raises(ErreurDepot, match="dérivation en T seulement"):
        ajouter_liaison(session, s["p21"], "double", 200, 200, representation="point")
    # Échange XML et instantané la gardent.
    assert "#point" in str(instantane(session, p)["pages"])
    importer_xml(session, exporter_xml(session, p), "COPIE")
    copie = projet_par_code(session, p.profil, "COPIE")
    from tableau.db.depot_schemas import pages

    assert sorted(x.representation or "" for pg in pages(session, copie) for x in pg.liaisons) == ["", "", "", "point"]


def _regle_noeuds(projet, valeur):
    import copy

    from sqlalchemy.orm.attributes import set_committed_value

    vs = projet.version_standard
    contenu = copy.deepcopy(vs.contenu)
    contenu["standard"]["liaisons"]["noeuds"] = valeur
    set_committed_value(vs, "contenu", contenu)


# --- 4. numérotation par réseau et par signal, écrasement des interruptions --------------------------------------


def test_numerotation_par_reseau(session):
    p = projet_demo(session)
    _schema(session, p)
    _regle(p, type="reseau")
    numeroter_liaisons(session, p)
    sc = calculer_schema(session, p)
    # Le réseau s'arrête à la borne -X1:1 : ses deux côtés sont deux réseaux, au même potentiel.
    assert _numeros(sc) == {(G1P, A1): "1", (G1M, A2): "2", (A1, X1): "1", (X1, K11): "3"}
    assert not [c for c in sc.constats if c.regle == "liaison.doublon"]
    n = reseaux(sc)
    assert len(set(n.values())) == 3
    # Extension de réseau aux bornes : le réseau traverse -X1:1.
    _regle(p, type="reseau", extension_reseau=["bornes"])
    numeroter_liaisons(session, p, "tout")
    assert _numeros(calculer_schema(session, p)) == {(G1P, A1): "1", (G1M, A2): "2", (A1, X1): "1", (X1, K11): "1"}


def test_numerotation_par_signal(session):
    p = projet_demo(session)
    _schema(session, p)
    _regle(p, type="signal", gabarit="S{n}")
    numeroter_liaisons(session, p)
    assert _numeros(calculer_schema(session, p)) == {(G1P, A1): "S1", (G1M, A2): "S2", (A1, X1): "S1", (X1, K11): "S1"}


def test_ecrasement_des_interruptions(session):
    p = projet_demo(session)
    s = _schema(session, p)
    _regle(p, ecraser_interruptions=True)
    poses = numeroter_liaisons(session, p)
    assert poses.interruptions == [("+24VDC", "4")]
    assert (s["i21"].cle, s["i22"].cle) == ("4", "4")
    sc = calculer_schema(session, p)
    assert _numeros(sc)[(X1, K11)] == "4"  # toujours reliées
    # Le numéro déjà clé d'autres interruptions : la clé est gardée (elle réunirait deux potentiels).
    for i in (s["i21"], s["i22"]):
        i.cle = "+24VDC"
    ajouter_interruption(session, s["p22"], "4", 200, 200, "haut")
    poses = numeroter_liaisons(session, p, "tout")
    assert poses.interruptions == [] and poses.interruptions_gardees == [("+24VDC", "4")]
    assert s["i21"].cle == "+24VDC"
