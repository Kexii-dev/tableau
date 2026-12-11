"""Articles du projet sans appareil (fournitures, E-13-080 : les « Projektartikel » d'EPLAN) et navigateur de
nomenclature (E-13-077, le « Stückliste-Navigator ») : création, structure de rattachement, remarque, unicité par
structure, unité (mètres pour câble, rail, goulotte, barre), nomenclature et rapports, échange XML, instantané,
annulation, API, ligne de commande, contrôles, migration, éditeur (SQLite et PostgreSQL)."""

from __future__ import annotations

from pathlib import Path

import pytest

from tableau.db import depot_fournitures as dfo
from tableau.db.depot import ErreurDepot
from tableau.db.depot_projets import ajouter_appareil, ajouter_article
from tableau.db.depot_schemas import controler_schema
from tableau.db.nomenclature import calculer, numeroter_positions

from .test_schemas import _fonction, projet_demo

S01 = "=A1+S01"
PG, CABLE, KIT = "acme:PG-M20", "acme:CBL-5G1.5", "acme:KIT-X10"
RAIL, GOULOTTE, BARRE = "acme:TS35-7.5", "acme:GT-40x60", "acme:CU-30x10"
EDITEUR = Path(__file__).parents[1] / "src" / "tableau" / "editeur"


@pytest.fixture
def projet(session):
    return projet_demo(session)


def _fournitures(session, projet):
    return [(x["article"], x["quantite"], x["unite"]) for x in dfo.lire_fournitures(session, projet)]


# --- modèle : création, modification, refus ---------------------------------------------------------------------------


def test_ajouter_modifier_supprimer(session, projet):
    f = dfo.ajouter_fourniture(session, projet, PG, 12)
    assert (f.article.cle, f.quantite, f.projet) == (PG, 12, projet)
    # La référence seule suffit quand elle est unique ; la quantité se saisit avec une virgule.
    dfo.ajouter_fourniture(session, projet, "CBL-5G1.5", "2,5")
    assert _fournitures(session, projet) == [(CABLE, 2.5, "m"), (PG, 12, None)]
    # Plusieurs d'un coup (la sélection multiple d'EPLAN), quantité 1 par défaut.
    assert [x.article.cle for x in dfo.ajouter_fournitures(session, projet, ["volta:PK-3P-12", {"article": KIT, "quantite": 3}])] == [
        "volta:PK-3P-12", KIT]
    assert dfo.fourniture_par_article(session, projet, "PG-M20") is f
    # Quantité, puis échange de l'article : la quantité reste (« Artikel austauschen » d'EPLAN).
    dfo.modifier_fourniture(session, f, quantite=20)
    dfo.modifier_fourniture(session, f, article="acme:SV-AD-63")
    assert (f.article.cle, f.quantite) == ("acme:SV-AD-63", 20)
    dfo.supprimer_fourniture(session, f)
    assert "acme:SV-AD-63" not in [x[0] for x in _fournitures(session, projet)]


@pytest.mark.parametrize("quantite", [0, -1, "abc", "", None, "nan", True, 1e9])
def test_quantite_invalide_refusee(session, projet, quantite):
    with pytest.raises(ErreurDepot, match="quantité positive"):
        dfo.ajouter_fourniture(session, projet, PG, quantite)
    f = dfo.ajouter_fourniture(session, projet, PG)
    with pytest.raises(ErreurDepot, match="quantité positive"):
        dfo.modifier_fourniture(session, f, quantite=quantite)
    assert f.quantite == 1


def test_article_inconnu_ou_en_double_refuse(session, projet):
    with pytest.raises(ErreurDepot, match="acme:INCONNU"):
        dfo.ajouter_fourniture(session, projet, "acme:INCONNU")
    with pytest.raises(ErreurDepot, match="article attendu"):
        dfo.ajouter_fourniture(session, projet, "  ")
    with pytest.raises(ErreurDepot, match="article attendu"):
        dfo.ajouter_fournitures(session, projet, [])
    f = dfo.ajouter_fourniture(session, projet, PG)
    with pytest.raises(ErreurDepot, match="déjà une fourniture"):
        dfo.ajouter_fourniture(session, projet, PG, 3)
    autre = dfo.ajouter_fourniture(session, projet, KIT)
    with pytest.raises(ErreurDepot, match="déjà une fourniture"):
        dfo.modifier_fourniture(session, autre, article=PG)
    with pytest.raises(ErreurDepot, match="acme:INCONNU"):
        dfo.modifier_fourniture(session, f, article="acme:INCONNU")
    with pytest.raises(ErreurDepot, match="aucune fourniture"):
        dfo.fourniture_par_article(session, projet, "volta:PS-24-5")
    assert (f.article.cle, autre.article.cle) == (PG, KIT)


# --- nomenclature et rapports -----------------------------------------------------------------------------------------


def test_nomenclature(session, projet):
    avant = calculer(session, projet)
    assert not any(l.fourniture for l in avant.lignes)
    dfo.ajouter_fourniture(session, projet, PG, 12)
    dfo.ajouter_fourniture(session, projet, CABLE, 30)
    n = calculer(session, projet)
    # Les fournitures ferment la nomenclature, sans repère ni structure ; un câble se compte en mètres.
    assert [(l.repere, l.article) for l in n.lignes[:len(avant.lignes)]] == [(l.repere, l.article) for l in avant.lignes]
    assert [(l.repere, l.structure, l.article, l.quantite, l.unite, l.fourniture, l.reperes) for l in n.lignes[len(avant.lignes):]] == [
        ("", "", CABLE, 30, "m", True, []), ("", "", PG, 12, None, True, [])]
    assert n.totaux()[PG] == 12 and not n.constats
    assert n.lignes[-1].prix == 1.2 and n.lignes[-1].montant == 14.4 and n.lignes[-1].en_dict()["reperes"] == ""
    # Nomenclature d'une structure, ou d'appareils choisis : pas de fourniture (elles tiennent au projet entier).
    assert not any(l.fourniture for l in calculer(session, projet, structure="+S01").lignes)
    assert not any(l.fourniture for l in calculer(session, projet, appareils=list(projet.appareils)).lignes)


def test_nomenclature_regroupee_et_ensemble(session, projet):
    # Le même article sur un appareil et en fourniture : une seule ligne regroupée, quantités additionnées.
    ajouter_appareil(session, projet, identifiant="-K2", structure=S01, article="volta:RL-24-1W")
    dfo.ajouter_fourniture(session, projet, "volta:RL-24-1W", 2)
    dfo.ajouter_fourniture(session, projet, PG, 5)
    g = {l.article: l for l in calculer(session, projet, regrouper=True).lignes}
    assert (g["volta:RL-24-1W"].quantite, g["volta:RL-24-1W"].reperes, g["volta:RL-24-1W"].fourniture) == (
        4, ["=A1+S01-K1", "=A1+S01-K2"], False)
    assert (g[PG].quantite, g[PG].reperes, g[PG].fourniture) == (5, [], True)
    # Un ensemble en fourniture sort avec ses composants, quantités multipliées.
    dfo.ajouter_fourniture(session, projet, KIT, 2)
    kit = [l for l in calculer(session, projet).lignes if l.fourniture and l.nb_lignes_position > 1]
    assert kit[0].article == KIT and kit[0].type == "article" and {l.type for l in kit[1:]} == {"composant"}
    assert all(l.quantite % 2 == 0 for l in kit[1:])


def test_positions_et_rapport(session, projet):
    from tableau.exports.contexte import contexte_nomenclature

    dfo.ajouter_fourniture(session, projet, PG, 12)
    dfo.ajouter_fourniture(session, projet, KIT, 1)
    n = calculer(session, projet)
    numeros = [l.numero_position for l in n.lignes]
    assert all(isinstance(x, int) for x in numeros)
    # Numérotation enregistrée, un numéro par position : chaque fourniture a sa clé (`|article`).
    r = numeroter_positions(session, projet, None, "tout")
    assert any(p["article"] == PG for p in r.positions)
    c = contexte_nomenclature(session, projet)
    fournies = [l for l in c["lignes"] if l["fourniture"]]
    assert [l["article"] for l in fournies if l["premiere"]] == [KIT, PG] and all(l["repere"] == "" for l in fournies)
    sans = contexte_nomenclature(session, projet, structure="+S01")
    assert c["totaux"]["positions"] == sans["totaux"]["positions"] + 2 and c["totaux"]["articles"][PG] == 12


# --- structure de rattachement, unicité par structure, remarque --------------------------------------------------------


def test_structure_et_remarque(session, projet):
    f = dfo.ajouter_fourniture(session, projet, PG, 12, "+S01", "  à livrer\n en vrac ")
    assert (f.structure, f.remarque) == ("+S01", "à livrer en vrac")
    # La structure s'écrit dans l'ordre des aspects ; vide (ou absente) : le projet entier.
    g = dfo.ajouter_fourniture(session, projet, KIT, 1, " +S01=A1 ")
    h = dfo.ajouter_fourniture(session, projet, CABLE, 5)
    assert (g.structure, h.structure, h.remarque) == ("=A1+S01", "", "")
    assert [(x["article"], x["structure"], x["remarque"]) for x in dfo.lire_fournitures(session, projet)] == [
        (CABLE, "", ""), (KIT, "=A1+S01", ""), (PG, "+S01", "à livrer en vrac")]
    # Refus : mal formée (lecteur des structures), type de document (réservé aux pages), repère inconnu du projet.
    for mauvaise, motif in (("S01", "illisible"), ("+S01+S02", "répété"), ("+S 01?", "code de structure invalide"), ("&EFS", "non admis"),
                            ("+S99", "n'existe pas"), ("=A9+S01", "n'existe pas"), ("+S0", "n'existe pas")):
        with pytest.raises(ErreurDepot, match=motif):
            dfo.ajouter_fourniture(session, projet, "volta:PK-3P-12", 1, mauvaise)
        with pytest.raises(ErreurDepot, match=motif):
            dfo.modifier_fourniture(session, f, structure=mauvaise)
    assert f.structure == "+S01"
    # Modification : structure (vide : projet entier), remarque (vide : effacée) ; un refus ne change rien.
    dfo.modifier_fourniture(session, f, structure="=A1+S01", remarque="pour le montage")
    assert (f.structure, f.remarque, f.quantite) == ("=A1+S01", "pour le montage", 12)
    with pytest.raises(ErreurDepot, match="quantité positive"):
        dfo.modifier_fourniture(session, f, quantite=0, structure="", remarque="perdue")
    assert (f.structure, f.remarque) == ("=A1+S01", "pour le montage")
    dfo.modifier_fourniture(session, f, structure="", remarque="")
    assert (f.structure, f.remarque) == ("", "")
    with pytest.raises(ErreurDepot, match="remarque trop longue"):
        dfo.modifier_fourniture(session, f, remarque="x" * 2001)
    # Un niveau supérieur d'un repère du projet est admis (`+S01` quand seul `+S01.R1` existe), comme pour les rôles.
    from tableau.db.depot_projets import repere_structure

    repere_structure(session, projet, "+", "S02.R1")
    dfo.modifier_fourniture(session, f, structure="+S02")
    assert f.structure == "+S02"


def test_unicite_par_structure(session, projet):
    entier = dfo.ajouter_fourniture(session, projet, PG, 2)
    lieu = dfo.ajouter_fourniture(session, projet, PG, 3, "+S01")  # le même article, une fois par structure
    complet = dfo.ajouter_fourniture(session, projet, PG, 4, "=A1+S01")  # `=A1+S01` et `+S01` : deux structures
    assert [(x["article"], x["structure"], x["quantite"]) for x in dfo.lire_fournitures(session, projet)] == [
        (PG, "", 2), (PG, "+S01", 3), (PG, "=A1+S01", 4)]
    with pytest.raises(ErreurDepot, match="déjà une fourniture du projet entier"):
        dfo.ajouter_fourniture(session, projet, PG, 1)
    with pytest.raises(ErreurDepot, match=r"déjà une fourniture de la structure \+S01"):
        dfo.ajouter_fourniture(session, projet, "PG-M20", 1, "+S01")
    with pytest.raises(ErreurDepot, match=r"déjà une fourniture de la structure =A1\+S01"):
        dfo.ajouter_fourniture(session, projet, PG, 1, "+S01=A1")
    # Changer de structure ou d'article ne crée pas de doublon non plus.
    with pytest.raises(ErreurDepot, match="déjà une fourniture du projet entier"):
        dfo.modifier_fourniture(session, lieu, structure="")
    autre = dfo.ajouter_fourniture(session, projet, KIT, 1, "+S01")
    with pytest.raises(ErreurDepot, match=r"déjà une fourniture de la structure \+S01"):
        dfo.modifier_fourniture(session, autre, article=PG)
    assert (autre.article.cle, autre.structure) == (KIT, "+S01")
    # Désignation : article et structure ; l'article seul ne suffit que s'il n'est fourniture qu'une fois.
    with pytest.raises(ErreurDepot, match=r"plusieurs structures \(projet entier, \+S01, =A1\+S01\)"):
        dfo.fourniture_par_article(session, projet, PG)
    assert dfo.fourniture_par_article(session, projet, PG, "") is entier
    assert dfo.fourniture_par_article(session, projet, "PG-M20", "+S01") is lieu
    assert dfo.fourniture_par_article(session, projet, PG, "+S01=A1") is complet
    assert dfo.fourniture_par_article(session, projet, KIT) is autre
    with pytest.raises(ErreurDepot, match=r"aucune fourniture ne porte l'article acme:KIT-X10 \(projet entier\)"):
        dfo.fourniture_par_article(session, projet, KIT, "")
    with pytest.raises(ErreurDepot, match="illisible"):
        dfo.fourniture_par_article(session, projet, PG, "S01")
    # La base tient la règle elle-même (contrainte d'unicité sur projet, article, structure).
    from sqlalchemy.exc import IntegrityError

    from tableau.db.schemas import Fourniture

    with pytest.raises(IntegrityError), session.begin_nested():
        session.add(Fourniture(projet=projet, article=entier.article, quantite=1, structure="+S01"))
        session.flush()


def test_ajout_multiple_tout_ou_rien(session, projet):
    # Structure et remarque communes, reprises par les articles qui ne donnent pas les leurs.
    ajoutees = dfo.ajouter_fournitures(session, projet, [PG, {"article": KIT, "quantite": "2", "remarque": "kit"},
                                                         {"article": CABLE, "quantite": "7,5", "structure": ""}], "+S01", "en vrac")
    assert [(f.article.cle, f.quantite, f.structure, f.remarque) for f in ajoutees] == [
        (PG, 1, "+S01", "en vrac"), (KIT, 2, "+S01", "kit"), (CABLE, 7.5, "", "en vrac")]
    # Un refus au milieu (article déjà fourniture de la structure, structure inconnue) : la transaction défaite, rien n'entre.
    for demandes, structure in (([RAIL, PG, GOULOTTE], "+S01"), ([RAIL, {"article": GOULOTTE, "structure": "+S99"}], None),
                                ([RAIL, RAIL], None)):
        with pytest.raises(ErreurDepot), session.begin_nested():
            dfo.ajouter_fournitures(session, projet, demandes, structure)
        session.expire_all()
        assert [x["article"] for x in dfo.lire_fournitures(session, projet)] == [CABLE, KIT, PG]


def test_structure_renommee_ou_supprimee(session, projet):
    from tableau.db.depot_organiser import compter_usages_reperes, supprimer_repere_structure, usages_repere
    from tableau.db.depot_projets import modifier_repere_structure, repere_structure

    r = repere_structure(session, projet, "+", "S07")
    f = dfo.ajouter_fourniture(session, projet, PG, 2, "=A1+S07")
    g = dfo.ajouter_fourniture(session, projet, KIT, 1, "+S01")
    # Le repère cité par une fourniture est utilisé : il ne se supprime pas.
    assert usages_repere(session, r) == {"fourniture": 1} and compter_usages_reperes(session, projet)[r.id] == 1
    with pytest.raises(ErreurDepot, match="fournitures 1"):
        supprimer_repere_structure(session, projet, "+", "S07")
    # Renommé, il est suivi (la fourniture le désigne par son texte) ; les autres fournitures ne bougent pas.
    modifier_repere_structure(session, projet, "+", "S07", "S08")
    assert (f.structure, g.structure) == ("=A1+S08", "+S01")
    assert [l.structure for l in calculer(session, projet, structure="+S08").lignes] == ["=A1+S08"]
    dfo.supprimer_fourniture(session, f)
    supprimer_repere_structure(session, projet, "+", "S08")


def test_nomenclature_par_structure(session, projet):
    from tableau.db.depot_projets import repere_structure
    from tableau.exports.contexte import contexte_nomenclature

    repere_structure(session, projet, "+", "S01.R1")
    repere_structure(session, projet, "+", "S010")
    dfo.ajouter_fourniture(session, projet, PG, 12, "+S01", "à livrer en vrac")
    dfo.ajouter_fourniture(session, projet, PG, 3)
    dfo.ajouter_fourniture(session, projet, KIT, 1, "=A1+S01.R1")
    dfo.ajouter_fourniture(session, projet, CABLE, 30, "+S010")
    fournies = lambda **k: [(l.article, l.structure, l.quantite, l.remarque) for l in calculer(session, projet, **k).lignes  # noqa: E731
                            if l.fourniture and l.rang == 1]
    # Projet entier : toutes, chacune avec sa structure (colonne structure de la ligne) et sa remarque.
    assert fournies() == [(CABLE, "+S010", 30, None), (KIT, "=A1+S01.R1", 1, None), (PG, "", 3, None), (PG, "+S01", 12, "à livrer en vrac")]
    # Structure : celles qui y sont rattachées, niveaux inférieurs compris (`+S01.R1`, pas `+S010`), comme les appareils.
    assert fournies(structure="+S01") == [(KIT, "=A1+S01.R1", 1, None), (PG, "+S01", 12, "à livrer en vrac")]
    assert fournies(structure="+S01.R1") == [(KIT, "=A1+S01.R1", 1, None)]
    assert fournies(structure="+S010") == [(CABLE, "+S010", 30, None)]
    # `=A1+S01` : la fourniture rattachée à `+S01` seul en est, le lieu S01 n'existant que sous l'installation A1.
    assert fournies(structure="=A1+S01") == [(KIT, "=A1+S01.R1", 1, None), (PG, "+S01", 12, "à livrer en vrac")] == fournies(
        structure="=A1")
    assert fournies(structure="=A2") == []
    assert fournies(appareils=list(projet.appareils)) == []
    n = calculer(session, projet, structure="+S01")
    assert [l.repere for l in n.lignes if l.fourniture] and all(l.repere == "" for l in n.lignes if l.fourniture)
    assert any(not l.fourniture for l in n.lignes)  # avec les appareils du lieu
    # Regroupée : quantités additionnées, remarques réunies ; la ligne en dictionnaire (rapports) porte la remarque.
    g = {l.article: l for l in calculer(session, projet, regrouper=True).lignes}
    assert (g[PG].quantite, g[PG].remarque, g[PG].fourniture) == (15, "à livrer en vrac", True)
    c = contexte_nomenclature(session, projet, structure="+S01")
    assert [(l["article"], l["structure"], l["remarque"]) for l in c["lignes"] if l["fourniture"] and l["premiere"]] == [
        (KIT, "=A1+S01.R1", None), (PG, "+S01", "à livrer en vrac")]
    # Positions : deux fournitures du même article dans deux structures sont deux positions.
    tout = contexte_nomenclature(session, projet)
    sans = len({l["repere"] for l in tout["lignes"] if not l["fourniture"]})
    assert tout["totaux"]["positions"] == sans + 4 and tout["totaux"]["articles"][PG] == 15
    # Numérotation enregistrée, un numéro par position : chaque fourniture a sa clé (structure et article).
    from tableau.db.nomenclature import ReglagePositions

    r = numeroter_positions(session, projet, ReglagePositions(identiques=False), "tout")
    assert {p["cle"] for p in r.positions if p["article"] == PG} == {f"|{PG}", f"+S01|{PG}"}


# --- unité : mètres pour le câble, le rail, la goulotte et la barre ------------------------------------------------------


def test_rail_goulotte_barre_au_metre(session, projet):
    from tableau.db.depot import profil_par_code
    from tableau.db.depot_bibliotheque import article_par_cle

    profil = profil_par_code(session, "demo")
    unite = lambda cle: dfo.unite_fourniture(article_par_cle(session, profil, cle))  # noqa: E731
    assert [unite(c) for c in (RAIL, GOULOTTE, BARRE, CABLE, "acme:TS35-7.5-KIT")] == ["m"] * 5
    # Les autres articles mécaniques (plaque, presse-étoupe, support de barres) et le reste : à la pièce.
    assert [unite(c) for c in (PG, KIT, "acme:MP-600x800", "acme:SV-TR-60-3P", "volta:RL-24-1W")] == [None] * 5
    assert dfo.CATEGORIES_AU_METRE == ("mecanique/rail", "mecanique/goulotte", "mecanique/barre")
    a = article_par_cle(session, profil, PG)
    a.categorie = "mecanique/rail/din35"  # une sous-catégorie en est ; un nom qui commence pareil, non
    assert dfo.unite_fourniture(a) == "m"
    a.categorie = "mecanique/railing"
    assert dfo.unite_fourniture(a) is None
    session.expire(a)
    # Quantité décimale, en mètres dans la liste, la nomenclature et le navigateur.
    dfo.ajouter_fourniture(session, projet, RAIL, "2,5")
    dfo.ajouter_fourniture(session, projet, GOULOTTE, 4, "+S01")
    dfo.ajouter_fourniture(session, projet, BARRE, 0.6)
    dfo.ajouter_fourniture(session, projet, PG, 2)
    assert _fournitures(session, projet) == [(BARRE, 0.6, "m"), (GOULOTTE, 4, "m"), (PG, 2, None), (RAIL, 2.5, "m")]
    lignes = [(l.article, l.quantite, l.unite) for l in calculer(session, projet).lignes if l.fourniture]
    assert lignes == [(BARRE, 0.6, "m"), (GOULOTTE, 4, "m"), (PG, 2, None), (RAIL, 2.5, "m")]
    g = {l.article: l for l in calculer(session, projet, regrouper=True).lignes}
    assert (g[RAIL].quantite, g[RAIL].unite, g[RAIL].montant) == (2.5, "m", 16.0)
    d = dfo.lire_navigateur(session, projet)
    assert {a["article"]: a["quantites"] for a in d["articles"] if a["article"] in (RAIL, GOULOTTE, BARRE, PG)} == {
        RAIL: {"m": 2.5}, GOULOTTE: {"m": 4}, BARRE: {"m": 0.6}, PG: {"": 2}}
    # Le rail livré avec ses butées : le rail en mètres, ses accessoires à la pièce, une fois quelle que soit la longueur
    # (comme un rail posé en implantation).
    dfo.ajouter_fourniture(session, projet, "acme:TS35-7.5-KIT", 2)
    kit = [(l.type, l.quantite, l.unite) for l in calculer(session, projet).lignes if l.fourniture and l.nb_lignes_position > 1]
    assert kit == [("article", 2, "m"), ("accessoire", 2, None)]


# --- contrôles -------------------------------------------------------------------------------------------------------


def test_controle_article_abandonne(session, projet):
    f = dfo.ajouter_fourniture(session, projet, PG, 4)
    regles = lambda: [(c.regle, c.objet, c.gravite.value) for c in controler_schema(session, projet)  # noqa: E731
                      if c.regle.startswith("fourniture.")]
    assert regles() == []
    f.article.abandonne = True
    session.flush()
    assert regles() == [("fourniture.article_abandonne", PG, "avertissement")]
    f.article.remplacant = KIT
    session.flush()
    c = dfo.controler_fournitures(session, projet)
    assert len(c) == 1 and KIT in str(c[0].message)
    from tableau.regles import CATALOGUE

    assert set(CATALOGUE["fourniture.article_abandonne"].libelle) == {"fr", "de", "en"}


def test_article_employe_par_le_projet(session, projet):
    from tableau.db.depot_bibliotheque import projets_employant

    f = dfo.ajouter_fourniture(session, projet, PG, 4)
    assert projets_employant(session, f.article) == ["P1"]
    dfo.supprimer_fourniture(session, f)
    from tableau.db.depot import profil_par_code
    from tableau.db.depot_bibliotheque import article_par_cle

    assert projets_employant(session, article_par_cle(session, profil_par_code(session, "demo"), PG)) == []


# --- échange XML et instantané ----------------------------------------------------------------------------------------


def test_xml_aller_retour_et_instantane(session, projet):
    from tableau.db.depot import profil_par_code
    from tableau.db.depot_projets import projet_par_code
    from tableau.db.depot_xml import fusionner_xml, importer_xml
    from tableau.db.instantane import comparer, instantane, lignes_diff
    from tableau.exports.xml_projet import exporter_xml

    sans = exporter_xml(session, projet)
    assert b"<fournitures" not in sans and "fournitures" not in instantane(session, projet)
    vide = instantane(session, projet)
    dfo.ajouter_fourniture(session, projet, PG, 12)
    dfo.ajouter_fourniture(session, projet, CABLE, 2.5)
    xml = exporter_xml(session, projet)
    assert b'<fourniture article="acme:PG-M20" quantite="12"' in xml and b'<fourniture article="acme:CBL-5G1.5" quantite="2.5"' in xml
    assert exporter_xml(session, projet) == xml
    r = importer_xml(session, xml, "COPIE")
    copie = projet_par_code(session, profil_par_code(session, "demo"), "COPIE")
    assert r["comptes"]["fourniture"] == 2 and _fournitures(session, copie) == [(CABLE, 2.5, "m"), (PG, 12, None)]
    assert exporter_xml(session, copie).replace(b'code="COPIE"', b'code="P1"', 1) == xml
    # Instantané : les fournitures y figurent, la comparaison dit ce qui entre, change et sort.
    avant = instantane(session, projet)
    assert avant["fournitures"] == {PG: {"quantite": 12}, CABLE: {"quantite": 2.5}} == instantane(session, copie)["fournitures"]
    assert [d["objet"] for d in comparer(vide, avant)["ajoutes"]] == [f"fourniture {CABLE}", f"fourniture {PG}"]
    dfo.modifier_fourniture(session, dfo.fourniture_par_article(session, projet, PG), quantite=20)
    dfo.supprimer_fourniture(session, dfo.fourniture_par_article(session, projet, CABLE))
    ecart = comparer(avant, instantane(session, projet))
    assert ecart["modifies"] == [{"objet": f"fourniture {PG}", "champs": {"quantite": [12, 20]}}]
    assert ecart["supprimes"] == [{"objet": f"fourniture {CABLE}"}]
    assert {(l["famille"], l["nature"], l["objet"]) for l in lignes_diff(ecart)} == {
        ("fourniture", "modifie", f"fourniture {PG}"), ("fourniture", "supprime", f"fourniture {CABLE}")}
    # Fusion dans un projet qui a déjà la fourniture : la sienne reste, les autres entrent.
    r = fusionner_xml(session, projet, xml)
    assert _fournitures(session, projet) == [(CABLE, 2.5, "m"), (PG, 20, None)] and r["comptes"].get("fourniture") == 1


def test_xml_article_absent_ou_quantite_illisible(session, projet):
    from tableau.db.depot import profil_par_code
    from tableau.db.depot_projets import projet_par_code
    from tableau.db.depot_xml import importer_xml
    from tableau.exports.xml_projet import exporter_xml

    dfo.ajouter_fourniture(session, projet, PG, 12)
    dfo.ajouter_fourniture(session, projet, KIT, 3)
    xml = exporter_xml(session, projet)
    # Article inconnu du profil cible : la fourniture est laissée de côté et signalée ; quantité absente : 1.
    modifie = xml.replace(b'article="acme:PG-M20" quantite="12"', b'article="acme:PLUS-LA" quantite="12"').replace(
        b'article="acme:KIT-X10" quantite="3"', b'article="acme:KIT-X10"')
    assert modifie != xml
    r = importer_xml(session, modifie, "COPIE")
    copie = projet_par_code(session, profil_par_code(session, "demo"), "COPIE")
    assert _fournitures(session, copie) == [(KIT, 1, None)]
    assert [c for c in r["constats"] if "acme:PLUS-LA" in str(c)]
    with pytest.raises(ErreurDepot):
        importer_xml(session, xml.replace(b'quantite="12"', b'quantite="douze"'), "COPIE2")


def test_xml_structure_et_remarque(session, projet):
    from tableau.db.depot import profil_par_code
    from tableau.db.depot_projets import projet_par_code
    from tableau.db.depot_xml import fusionner_xml, importer_xml
    from tableau.db.instantane import comparer, instantane
    from tableau.exports.xml_projet import exporter_xml

    dfo.ajouter_fourniture(session, projet, PG, 12, "+S01", "à livrer en vrac")
    dfo.ajouter_fourniture(session, projet, PG, 3)
    dfo.ajouter_fourniture(session, projet, RAIL, 2.5, "=A1+S01")
    xml = exporter_xml(session, projet)
    # Structure et remarque : des attributs, absents quand ils sont vides (un fichier d'avant se relit tel quel).
    assert b'<fourniture article="acme:PG-M20" quantite="3" />' in xml
    assert '<fourniture article="acme:PG-M20" quantite="12" structure="+S01" remarque="à livrer en vrac" />'.encode() in xml
    assert b'<fourniture article="acme:TS35-7.5" quantite="2.5" structure="=A1+S01" />' in xml
    r = importer_xml(session, xml, "COPIE")
    copie = projet_par_code(session, profil_par_code(session, "demo"), "COPIE")
    decrit = lambda p: [(x["article"], x["quantite"], x["unite"], x["structure"], x["remarque"])  # noqa: E731
                        for x in dfo.lire_fournitures(session, p)]
    assert r["comptes"]["fourniture"] == 3 and decrit(copie) == decrit(projet) == [
        (PG, 3, None, "", ""), (PG, 12, None, "+S01", "à livrer en vrac"), (RAIL, 2.5, "m", "=A1+S01", "")]
    assert exporter_xml(session, copie).replace(b'code="COPIE"', b'code="P1"', 1) == xml
    # Instantané : la clé porte la structure, la remarque n'y figure que renseignée.
    avant = instantane(session, projet)
    assert avant["fournitures"] == {PG: {"quantite": 3}, f"{PG} +S01": {"quantite": 12, "remarque": "à livrer en vrac"},
                                    f"{RAIL} =A1+S01": {"quantite": 2.5}} == instantane(session, copie)["fournitures"]
    dfo.modifier_fourniture(session, dfo.fourniture_par_article(session, projet, PG, "+S01"), remarque="sur palette")
    assert comparer(avant, instantane(session, projet))["modifies"] == [
        {"objet": f"fourniture {PG} +S01", "champs": {"remarque": ["à livrer en vrac", "sur palette"]}}]
    # Fusion : la fourniture de même article et de même structure reste, celle d'une autre structure entre.
    dfo.supprimer_fourniture(session, dfo.fourniture_par_article(session, projet, PG, ""))
    r = fusionner_xml(session, projet, xml)
    assert r["comptes"].get("fourniture") == 1 and decrit(projet) == [
        (PG, 3, None, "", ""), (PG, 12, None, "+S01", "sur palette"), (RAIL, 2.5, "m", "=A1+S01", "")]
    # Structure mal formée dans le fichier : refus ; l'ordre des aspects est rétabli à la lecture.
    with pytest.raises(ErreurDepot, match="illisible"):
        importer_xml(session, xml.replace(b'structure="+S01"', b'structure="S01"'), "COPIE2")
    importer_xml(session, xml.replace(b'structure="=A1+S01"', b'structure="+S01=A1"'), "COPIE3")
    copie3 = projet_par_code(session, profil_par_code(session, "demo"), "COPIE3")
    assert [x[3] for x in decrit(copie3)] == ["", "+S01", "=A1+S01"]


def test_migration_0086(tmp_path):
    """Révision 0086 : structure et remarque vides pour les fournitures existantes, unicité par structure ; la descente
    ne garde qu'une fourniture par article (celle du projet entier) et rend l'unicité d'avant."""
    from alembic import command
    from sqlalchemy import inspect, text

    from tableau.db.base import creer_moteur, fabrique_sessions, ouvrir_session
    from tableau.db.migrer import config_alembic

    from .conftest import migrer_modele

    url = f"sqlite:///{tmp_path / 'migration.db'}"  # SQLite seul : descente et remontée sur une base à part
    migrer_modele(url)
    with ouvrir_session(fabrique_sessions(creer_moteur(url)), "test") as se:
        p = projet_demo(se)
        dfo.ajouter_fourniture(se, p, PG, 12, "+S01", "à livrer en vrac")
        dfo.ajouter_fourniture(se, p, PG, 3)
        dfo.ajouter_fourniture(se, p, KIT, 2, "=A1+S01")
        se.commit()

    def lire(colonnes):
        moteur = creer_moteur(url)
        with moteur.begin() as cx:
            lu = sorted(tuple(r) for r in cx.execute(text(
                f"SELECT a.reference, {colonnes} FROM fourniture f JOIN article a ON a.id = f.article_id")))
            uniques = sorted((u["name"], tuple(u["column_names"])) for u in inspect(cx).get_unique_constraints("fourniture"))
        moteur.dispose()
        return lu, uniques

    command.downgrade(config_alembic(url), "0085")
    assert lire("f.quantite") == ([("KIT-X10", 2.0), ("PG-M20", 3.0)], [("uq_fourniture_article", ("projet_id", "article_id"))])
    command.upgrade(config_alembic(url), "0086")
    assert lire("f.quantite, f.structure, f.remarque") == (
        [("KIT-X10", 2.0, "", ""), ("PG-M20", 3.0, "", "")],
        [("uq_fourniture_article_structure", ("projet_id", "article_id", "structure"))])
    with ouvrir_session(fabrique_sessions(creer_moteur(url)), "test") as se:
        from tableau.db.depot import profil_par_code
        from tableau.db.depot_projets import projet_par_code

        p = projet_par_code(se, profil_par_code(se, "demo"), "P1")
        dfo.ajouter_fourniture(se, p, PG, 1, "+S01")
        assert [(x["article"], x["structure"]) for x in dfo.lire_fournitures(se, p)] == [(KIT, ""), (PG, ""), (PG, "+S01")]


# --- navigateur de nomenclature --------------------------------------------------------------------------------------


def test_navigateur(session, projet):
    ajouter_appareil(session, projet, identifiant="-K2", structure=S01, article="volta:RL-24-1W")
    ajouter_appareil(session, projet, identifiant="-K9", structure=S01)  # sans article
    ajouter_article(session, _fonction(projet, "-K2", None), PG, 2)
    dfo.ajouter_fourniture(session, projet, PG, 12)
    dfo.ajouter_fourniture(session, projet, KIT, 1)
    d = dfo.lire_navigateur(session, projet)
    lignes = {l["cle"]: l for l in d["lignes"]}
    assert len(lignes) == len(d["lignes"]) == len(calculer(session, projet).lignes)
    # Vue arbre : un nœud par article, quantité totale par unité, ses emplois (appareils et fournitures).
    articles = {a["article"]: a for a in d["articles"]}
    assert articles[PG]["quantites"] == {"": 14}
    emplois = [lignes[c] for c in articles[PG]["emplois"]]
    assert [(e["repere"], e["genre"], e["quantite"], e["fourniture"]) for e in emplois] == [
        ("=A1+S01-K2", "appareil", 2, False), ("", "fourniture", 12, True)]
    assert emplois[1]["id"] == str(dfo.fourniture_par_article(session, projet, PG).id) and emplois[1]["appareil"] is None
    k2 = next(a for a in projet.appareils if a.identifiant == "-K2")
    assert emplois[0]["appareil"] == str(k2.id)
    assert emplois[0]["id"] == str(next(af.id for af in k2.principales[0].articles if af.article.cle == PG))
    assert [lignes[c]["repere"] for c in articles["volta:RL-24-1W"]["emplois"]] == ["=A1+S01-K1", "=A1+S01-K2"]
    assert [a["article"] for a in d["articles"]] == sorted(articles, key=lambda c: tuple(c.split(":", 1)))
    # Composants de l'ensemble fourni : lecture seule ; l'ensemble lui-même : la fourniture.
    kit = [l for l in d["lignes"] if l["fourniture"] and l["article"] != PG]
    assert [(l["type"], l["genre"]) for l in kit][0] == ("article", "fourniture")
    assert {(l["type"], l["genre"]) for l in kit[1:]} == {("composant", "calcule")}
    # Vue liste : appareils sans article à part (« Betriebsmittel ohne Artikel » d'EPLAN).
    assert [x["repere"] for x in d["sans_article"]] == ["=A1+S01-K9"]
    # Édition en place de la quantité d'un article d'appareil.
    af = next(af for af in k2.principales[0].articles if af.article.cle == PG)
    dfo.regler_quantite_article(session, af, "3")
    assert {a["article"]: a for a in dfo.lire_navigateur(session, projet)["articles"]}[PG]["quantites"] == {"": 15}
    with pytest.raises(ErreurDepot, match="quantité positive"):
        dfo.regler_quantite_article(session, af, 0)


def test_navigateur_structure_et_remarque(session, projet):
    lieu = dfo.ajouter_fourniture(session, projet, PG, 12, "+S01", "à livrer en vrac")
    entier = dfo.ajouter_fourniture(session, projet, PG, 3)
    d = dfo.lire_navigateur(session, projet)
    lignes = {l["cle"]: l for l in d["lignes"]}
    # Vue liste : la colonne structure et la remarque de chaque fourniture, son identifiant (article et structure).
    fournies = [(l["repere"], l["structure"], l["remarque"], l["genre"], l["id"], l["quantite"]) for l in d["lignes"] if l["fourniture"]]
    assert fournies == [("", "", None, "fourniture", str(entier.id), 3), ("", "+S01", "à livrer en vrac", "fourniture", str(lieu.id), 12)]
    assert all(l["remarque"] is None and l["structure"] == "=A1+S01" for l in d["lignes"] if not l["fourniture"])
    # Vue arbre : un nœud pour l'article, ses deux emplois (les mêmes lignes), la quantité totale.
    a = next(a for a in d["articles"] if a["article"] == PG)
    assert a["quantites"] == {"": 15}
    assert [(lignes[c]["structure"], lignes[c]["remarque"]) for c in a["emplois"]] == [("", None), ("+S01", "à livrer en vrac")]


def test_navigateur_cable_en_metres(session, projet):
    from tableau.db.depot_cables import creer_cable

    creer_cable(session, projet, CABLE, identifiant="-W1", structure=S01, longueur=8)
    dfo.ajouter_fourniture(session, projet, CABLE, 50)
    d = dfo.lire_navigateur(session, projet)
    a = next(a for a in d["articles"] if a["article"] == CABLE)
    assert a["quantites"] == {"m": 58}
    lignes = {l["cle"]: l for l in d["lignes"]}
    # Le câble du schéma se règle par sa longueur (lecture seule ici) ; la fourniture, par sa quantité.
    assert [(lignes[c]["genre"], lignes[c]["unite"], lignes[c]["quantite"]) for c in a["emplois"]] == [
        ("calcule", "m", 8), ("fourniture", "m", 50)]


# --- API et annulation ------------------------------------------------------------------------------------------------


def test_api_et_annulation(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session

    with ouvrir_session(fabrique, "test") as s:
        p = projet_demo(s)
        s.commit()
        projet = str(p.id)
        k1 = next(a for a in p.appareils if a.identifiant == "-K1")
        af_k1 = str(k1.principales[0].articles[0].id)
    c = TestClient(creer_app(url_base, acteur="DR", ecriture=True))
    c.headers.update({"X-Tableau-Annulable": "1"})
    lire = lambda: [(x["article"], x["quantite"]) for x in c.get(f"/projets/{projet}/fournitures").json()]  # noqa: E731
    assert lire() == []
    # Ajout d'un article, puis de plusieurs (tout ou rien).
    r = c.post(f"/projets/{projet}/fournitures", json={"article": PG, "quantite": 12})
    assert r.status_code == 200 and [(x["article"], x["quantite"], x["unite"]) for x in r.json()] == [(PG, 12, None)]
    pg = r.json()[0]["id"]
    r = c.post(f"/projets/{projet}/fournitures", json={"articles": [KIT, {"article": CABLE, "quantite": "2,5"}]})
    assert r.status_code == 200 and [(x["article"], x["quantite"], x["unite"]) for x in r.json()] == [(KIT, 1, None), (CABLE, 2.5, "m")]
    assert c.post(f"/projets/{projet}/fournitures", json={"articles": ["volta:PK-3P-12", "acme:INCONNU"]}).status_code == 422
    assert lire() == [(CABLE, 2.5), (KIT, 1), (PG, 12)]
    for corps in ({"article": PG}, {"article": "acme:INCONNU"}, {"article": "volta:PK-3P-12", "quantite": 0}, {"articles": "x"}, {}):
        assert c.post(f"/projets/{projet}/fournitures", json=corps).status_code == 422, corps
    # Quantité et échange d'article, annulés puis rétablis.
    assert c.patch(f"/fournitures/{pg}", json={"quantite": 20}).json()["quantite"] == 20
    assert c.patch(f"/fournitures/{pg}", json={"quantite": "-3"}).status_code == 422
    assert c.patch(f"/fournitures/{pg}", json={"article": KIT}).status_code == 422
    r = c.patch(f"/fournitures/{pg}", json={"article": "acme:SV-AD-63"})
    assert r.status_code == 200 and (r.json()["article"], r.json()["quantite"]) == ("acme:SV-AD-63", 20)
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    assert (PG, 20) in lire()
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    assert (PG, 12) in lire()
    assert c.post(f"/projets/{projet}/retablir").status_code == 200
    assert (PG, 20) in lire()
    # Suppression annulée : la fourniture revient avec le même identifiant.
    assert c.delete(f"/fournitures/{pg}").json() == {"supprime": True}
    assert PG not in [a for a, _ in lire()] and c.delete(f"/fournitures/{pg}").status_code == 404
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    assert [x["id"] for x in c.get(f"/projets/{projet}/fournitures").json() if x["article"] == PG] == [pg]
    # Structure et remarque : à l'ajout, à la modification ; le même article une fois par structure.
    r = c.post(f"/projets/{projet}/fournitures", json={"article": PG, "quantite": 4, "structure": "+S01=A1", "remarque": "en vrac"})
    assert r.status_code == 200 and [(x["article"], x["structure"], x["remarque"], x["quantite"]) for x in r.json()] == [
        (PG, "=A1+S01", "en vrac", 4)]
    pg_lieu = r.json()[0]["id"]
    for corps in ({"article": PG, "structure": "=A1+S01"}, {"article": KIT, "structure": "S01"}, {"article": KIT, "structure": "+S99"},
                  {"article": KIT, "structure": "&EFS"}, {"article": KIT, "remarque": "x" * 2001}):
        assert c.post(f"/projets/{projet}/fournitures", json=corps).status_code == 422, corps
    assert "=A1+S01" in c.post(f"/projets/{projet}/fournitures", json={"article": PG, "structure": "=A1+S01"}).json()["detail"]
    assert c.patch(f"/fournitures/{pg_lieu}", json={"structure": ""}).status_code == 422  # déjà fourniture du projet entier
    r = c.patch(f"/fournitures/{pg_lieu}", json={"structure": "+S01", "remarque": "sur palette"})
    assert r.status_code == 200 and (r.json()["structure"], r.json()["remarque"], r.json()["quantite"]) == ("+S01", "sur palette", 4)
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    lu = {x["id"]: x for x in c.get(f"/projets/{projet}/fournitures").json()}
    assert (lu[pg_lieu]["structure"], lu[pg_lieu]["remarque"]) == ("=A1+S01", "en vrac")
    # Plusieurs articles d'un coup (le dialogue de l'éditeur) : structure commune, quantité et remarque par article, tout
    # ou rien, une seule entrée dans la pile d'annulation.
    avant = [(x["article"], x["structure"]) for x in c.get(f"/projets/{projet}/fournitures").json()]
    lot = {"structure": "+S01", "articles": [{"article": RAIL, "quantite": "2,5", "remarque": "à couper"},
                                             {"article": GOULOTTE, "quantite": 4, "remarque": ""},
                                             {"article": "volta:PK-3P-12", "quantite": 1}]}
    refuse = {**lot, "articles": [*lot["articles"], {"article": PG, "quantite": 1, "structure": "=A1+S01"}]}
    assert c.post(f"/projets/{projet}/fournitures", json=refuse).status_code == 422
    assert [(x["article"], x["structure"]) for x in c.get(f"/projets/{projet}/fournitures").json()] == avant
    r = c.post(f"/projets/{projet}/fournitures", json=lot)
    assert r.status_code == 200 and [(x["article"], x["quantite"], x["unite"], x["structure"], x["remarque"]) for x in r.json()] == [
        (RAIL, 2.5, "m", "+S01", "à couper"), (GOULOTTE, 4, "m", "+S01", ""), ("volta:PK-3P-12", 1, None, "+S01", "")]
    assert len(c.get(f"/projets/{projet}/fournitures").json()) == len(avant) + 3
    n = c.get("/profils/demo/projets/P1/nomenclature", params={"structure": "+S01"}).json()
    assert [(l["article"], l["structure"], l["unite"], l["remarque"]) for l in n["lignes"] if l["fourniture"]] == [
        (GOULOTTE, "+S01", "m", None), (PG, "=A1+S01", None, "en vrac"), (RAIL, "+S01", "m", "à couper"),
        ("volta:PK-3P-12", "+S01", None, None)]
    assert c.post(f"/projets/{projet}/annuler").status_code == 200  # une annulation retire les trois
    assert [(x["article"], x["structure"]) for x in c.get(f"/projets/{projet}/fournitures").json()] == avant
    assert c.delete(f"/fournitures/{pg_lieu}").json() == {"supprime": True}
    # Navigateur de nomenclature : lignes, arbre par article, quantité d'un article d'appareil.
    d = c.get(f"/projets/{projet}/navigateur_nomenclature").json()
    assert set(d) == {"lignes", "articles", "sans_article", "constats"}
    ligne = next(l for l in d["lignes"] if l["repere"] == "=A1+S01-K1")
    assert (ligne["genre"], ligne["id"], ligne["quantite"]) == ("appareil", af_k1, 1)
    assert next(l for l in d["lignes"] if l["article"] == PG)["genre"] == "fourniture"
    r = c.patch(f"/articles_fonction/{af_k1}", json={"quantite": 2})
    assert r.status_code == 200 and (r.json()["quantite"], r.json()["repere"]) == (2, "=A1+S01-K1")
    assert c.patch(f"/articles_fonction/{af_k1}", json={"quantite": "zéro"}).status_code == 422
    assert c.patch(f"/articles_fonction/{af_k1}", json={}).status_code == 422
    d = c.get(f"/projets/{projet}/navigateur_nomenclature").json()
    assert next(a for a in d["articles"] if a["article"] == "volta:RL-24-1W")["quantites"] == {"": 2}
    assert c.post(f"/projets/{projet}/annuler").status_code == 200
    d = c.get(f"/projets/{projet}/navigateur_nomenclature").json()
    assert next(a for a in d["articles"] if a["article"] == "volta:RL-24-1W")["quantites"] == {"": 1}
    # La nomenclature de l'API compte les fournitures.
    n = c.get("/profils/demo/projets/P1/nomenclature").json()
    assert [l["article"] for l in n["lignes"] if l["fourniture"] and l["premiere"]] == [CABLE, KIT, PG]
    # Lecture seule : lire oui, écrire non.
    lecture = TestClient(creer_app(url_base))
    assert lecture.get(f"/projets/{projet}/fournitures").status_code == 200
    assert lecture.get(f"/projets/{projet}/navigateur_nomenclature").status_code == 200
    assert lecture.post(f"/projets/{projet}/fournitures", json={"article": "volta:PK-3P-12"}).status_code == 403
    assert lecture.delete(f"/fournitures/{pg}").status_code == 403


# --- ligne de commande ------------------------------------------------------------------------------------------------


def test_cli(fabrique, url_base, capsys):
    from tableau.cli import main
    from tableau.db.base import ouvrir_session

    with ouvrir_session(fabrique, "test") as s:
        projet_demo(s)
        s.commit()
    base = ["--db", url_base, "--acteur", "DR"]
    capsys.readouterr()
    assert main([*base, "fourniture", "lister", "demo", "P1"]) == 0
    assert "aucune fourniture" in capsys.readouterr().out
    assert main([*base, "fourniture", "ajouter", "demo", "P1", PG, "KIT-X10", "--quantite", "4"]) == 0
    sortie = capsys.readouterr().out
    assert f"{PG}  × 4" in sortie and f"{KIT}  × 4" in sortie
    assert main([*base, "fourniture", "ajouter", "demo", "P1", CABLE, "--quantite", "12,5"]) == 0
    assert f"{CABLE}  × 12,5 m" in capsys.readouterr().out
    # Refus : déjà fourniture, article inconnu, quantité invalide, fourniture inconnue.
    assert main([*base, "fourniture", "ajouter", "demo", "P1", PG]) == 1
    assert "déjà une fourniture" in capsys.readouterr().err
    assert main([*base, "fourniture", "ajouter", "demo", "P1", "acme:INCONNU"]) == 1
    assert main([*base, "fourniture", "ajouter", "demo", "P1", "volta:PK-3P-12", "--quantite", "0"]) == 1
    assert main([*base, "fourniture", "modifier", "demo", "P1", "volta:PK-3P-12", "--quantite", "2"]) == 1
    capsys.readouterr()
    assert main([*base, "fourniture", "modifier", "demo", "P1", PG, "--quantite", "20"]) == 0
    assert f"{PG}  × 20" in capsys.readouterr().out
    assert main([*base, "fourniture", "modifier", "demo", "P1", "KIT-X10", "--article", "acme:SV-AD-63"]) == 0
    assert "acme:SV-AD-63  × 4" in capsys.readouterr().out
    # La nomenclature les compte, sans repère ; pas celle d'une structure.
    assert main([*base, "nomenclature", "demo", "P1"]) == 0
    sortie = capsys.readouterr().out
    assert sortie.count("(fourniture)") == 3 and PG in sortie
    assert main([*base, "nomenclature", "demo", "P1", "--structure", "+S01"]) == 0
    assert "(fourniture)" not in capsys.readouterr().out
    # Structure de rattachement et remarque ; rail au mètre ; le même article dans deux structures se désigne par `--dans`.
    assert main([*base, "fourniture", "ajouter", "demo", "P1", PG, "TS35-7.5", "--quantite", "2,5", "--structure", "+S01",
                 "--remarque", "à livrer en vrac"]) == 0
    sortie = capsys.readouterr().out
    assert f"{PG}  × 2,5  +S01  " in sortie and "acme:TS35-7.5  × 2,5 m  +S01  " in sortie and sortie.count("(à livrer en vrac)") == 2
    assert main([*base, "fourniture", "ajouter", "demo", "P1", PG, "--structure", "+S01"]) == 1
    assert "déjà une fourniture de la structure +S01" in capsys.readouterr().err
    assert main([*base, "fourniture", "ajouter", "demo", "P1", "volta:PK-3P-12", "--structure", "S01"]) == 1
    assert main([*base, "fourniture", "ajouter", "demo", "P1", "volta:PK-3P-12", "--structure", "+S99"]) == 1
    assert "n'existe pas" in capsys.readouterr().err
    assert main([*base, "fourniture", "modifier", "demo", "P1", PG, "--quantite", "9"]) == 1
    assert "plusieurs structures (projet entier, +S01)" in capsys.readouterr().err
    assert main([*base, "fourniture", "modifier", "demo", "P1", PG, "--dans", "+S01", "--quantite", "9", "--remarque", ""]) == 0
    sortie = capsys.readouterr().out
    assert f"{PG}  × 9  +S01  " in sortie and "vrac" not in sortie
    assert main([*base, "fourniture", "modifier", "demo", "P1", PG, "--dans", "", "--remarque", "pour la porte"]) == 0
    assert f"{PG}  × 20  " in (sortie := capsys.readouterr().out) and "(pour la porte)" in sortie and "+S01" not in sortie
    assert main([*base, "fourniture", "modifier", "demo", "P1", "TS35-7.5", "--structure", ""]) == 0
    assert "+S01" not in capsys.readouterr().out
    assert main([*base, "fourniture", "lister", "demo", "P1"]) == 0
    sortie = capsys.readouterr().out
    assert sortie.count(PG) == 2 and sortie.count("+S01") == 1
    # La nomenclature de la structure compte ses fournitures, avec leur structure ; celle du projet les compte toutes.
    assert main([*base, "nomenclature", "demo", "P1", "--structure", "+S01"]) == 0
    sortie = capsys.readouterr().out
    assert sortie.count("(fourniture)") == 1 and "+S01 (fourniture)" in sortie
    assert main([*base, "nomenclature", "demo", "P1"]) == 0
    sortie = capsys.readouterr().out
    assert sortie.count("(fourniture)") == 5 and "(pour la porte)" in sortie and "2,5 m" in sortie
    assert main([*base, "fourniture", "supprimer", "demo", "P1", PG, "--dans", "+S01"]) == 0
    assert f"fourniture {PG} +S01 retirée" in capsys.readouterr().out
    assert main([*base, "fourniture", "supprimer", "demo", "P1", "TS35-7.5"]) == 0
    capsys.readouterr()
    # Annulable comme toute commande d'écriture.
    assert main([*base, "fourniture", "supprimer", "demo", "P1", PG]) == 0
    assert f"fourniture {PG} retirée" in capsys.readouterr().out
    assert main([*base, "annuler", "demo", "P1"]) == 0
    capsys.readouterr()
    assert main([*base, "--langue", "de", "fourniture", "lister", "demo", "P1"]) == 0
    sortie = capsys.readouterr().out
    assert PG in sortie and CABLE in sortie
    assert main([*base, "--langue", "de", "fourniture", "supprimer", "demo", "P1", "acme:INCONNU"]) == 1
    assert "Kein Projektartikel" in capsys.readouterr().err


def test_aide_cli_traduite(capsys):
    from tableau.cli import main

    for langue, mot in (("fr", "retirer une fourniture du projet"), ("de", "Projektartikel"), ("en", "project part")):
        with pytest.raises(SystemExit):
            main(["--langue", langue, "fourniture", "--help"])
        assert mot in capsys.readouterr().out
    for langue, mots in (("fr", ("structure de rattachement", "remarque libre")), ("de", ("gesamte Projekt", "freie Bemerkung")),
                         ("en", ("whole project", "free remark"))):
        with pytest.raises(SystemExit):
            main(["--langue", langue, "fourniture", "ajouter", "--help"])
        sortie = " ".join(capsys.readouterr().out.split())
        assert all(m in sortie for m in mots) and "--structure" in sortie and "--remarque" in sortie
        with pytest.raises(SystemExit):
            main(["--langue", langue, "fourniture", "modifier", "--help"])
        assert "--dans" in capsys.readouterr().out


def test_textes_en_trois_langues():
    from tableau.constats import catalogue

    cles = ("refus.fournitures.existe", "refus.fournitures.existe_structure", "refus.fournitures.inconnue_structure",
            "refus.fournitures.ambigue", "refus.fournitures.structure_inconnue", "refus.fournitures.remarque",
            "fournitures.projet_entier", "organiser.usage.fourniture")
    for langue in ("fr", "de", "en"):
        assert all(catalogue(langue).get(c) for c in cles), langue
    # Le refus se traduit avec ce qu'il nomme (« projet entier »).
    from tableau.constats import msg

    refus = msg("refus.fournitures.inconnue_structure", article=PG, structure=dfo.ou_fourniture(""))
    assert "gesamtes Projekt" in refus.texte("de") and "whole project" in refus.texte("en")


# --- éditeur ---------------------------------------------------------------------------------------------------------


def test_editeur_navigateur_de_nomenclature():
    """Fenêtre › Navigateurs › Navigateur de nomenclature : section du volet, vues arbre et liste, actions du registre
    (menu contextuel de la ligne : supprimer en dernier, seul dans son groupe), textes en trois langues."""
    import re

    js = (EDITEUR / "editeur.js").read_text(encoding="utf-8")
    html = (EDITEUR / "index.html").read_text(encoding="utf-8")
    assert '<details id="nav-nomenclature" class="navigateur">' in html
    assert '<span class="vues" data-nav="nomenclature">' in html and 'id="nomenclature-arbre"' in html and 'id="nomenclature-liste"' in html
    assert '"nav_appareils", "nav_implantation", "nav_nomenclature"' in js
    assert '{ details: "#nav-nomenclature", charger: () => afficherNomenclature() }' in js
    menu = re.search(r"ligne_nomenclature: \(\) => \[(.*?)\],\n", js, flags=re.S).group(1)
    assert re.findall(r'"([^"]+)"', menu) == ["nomenclature_quantite", "nomenclature_article", "fourniture_proprietes", "|",
                                              "nomenclature_aller", "fourniture_ajouter", "|", "fourniture_supprimer"]
    for chemin in ("/navigateur_nomenclature`", "/fournitures`", "`/fournitures/${l.id}`", "`/articles_fonction/${l.id}`"):
        assert chemin in js, chemin
    cles = ("navigateur_nomenclature", "nm_fourniture", "nm_sans_article", "a_nomenclature_quantite", "a_nomenclature_article",
            "a_nomenclature_aller", "a_fourniture_ajouter", "a_fourniture_supprimer", "r_nomenclature_calculee",
            "confirmer_supprimer_fourniture", "fourniture_ajoutee", "fourniture_supprimee", "a_fourniture_proprietes",
            "fourniture_proprietes_titre", "fournitures_ajoutees", "nm_articles", "fourniture_structure_aide")
    for cle in cles:
        assert len(re.findall(rf"\b{cle}: \"", js)) == 3, cle
    assert 'navigateur_nomenclature: "Stücklisten-Navigator"' in js and 'nm_fourniture: "Projektartikel"' in js
    assert 'a_fourniture_ajouter: "Add project parts…"' in js


def test_editeur_ajout_de_plusieurs_fournitures():
    """« Ajouter des fournitures… » : un champ de saisie à lignes (article avec recherche, quantité, remarque), la
    structure commune, un seul appel à l'API (donc une seule entrée d'annulation), le refus gardé dans la fenêtre ;
    « Structure et remarque… » sur une fourniture."""
    import re

    js = (EDITEUR / "editeur.js").read_text(encoding="utf-8")
    css = (EDITEUR / "editeur.css").read_text(encoding="utf-8")
    ajout = re.search(r"async function ajouterFourniture\(\) \{(.*?)\n\}\n", js, flags=re.S).group(1)
    assert '{ nom: "articles", libelle: t("nm_articles"), type: "articles", requis: true }' in ajout
    assert "champStructureFourniture()" in ajout and "envoyer: async (x) =>" in ajout
    # Un seul appel, par `api` (qui pose X-Tableau-Annulable sur toute écriture) : la liste entière, tout ou rien.
    assert len(re.findall(r"\bapi\(", ajout)) == 1 and "ecrire(" not in ajout
    assert "body: { articles: x.articles.map(" in ajout and "structure: x.structure" in ajout
    assert 'entetes: { "X-Tableau-Annulable": operation.cle || "1"' in js
    # Le champ « articles » de `saisir` : lignes avec la recherche d'articles, une ligne vide toujours en dernier.
    champ = re.search(r"function champArticles\(c\) \{(.*?)\n\}\n", js, flags=re.S).group(1)
    assert "rechercherArticles(article.value.trim(), garnir)" in champ and "ligne === g.lastElementChild) ajouter()" in champ
    assert 'c.type === "articles" ? lignesArticles(entrees[c.nom])' in js
    for classe in (".articles-lignes", ".articles-ligne input.article", ".articles-ligne input.quantite", ".articles-ligne input.remarque"):
        assert classe in css, classe
    # Action du registre pour la structure et la remarque d'une fourniture, visible sur une fourniture seulement.
    assert re.search(r'fourniture_proprietes: ctx\("a_fourniture_proprietes", \{ ecriture: true, visible: \(o\) => '
                     r'o\?\.ligne\?\.genre === "fourniture"', js)
    modif = re.search(r"async function modifierFourniture\(l\) \{(.*?)\n\}\n", js, flags=re.S).group(1)
    assert "corps.structure = v.structure" in modif and "corps.remarque = v.remarque" in modif and '"PATCH", corps' in modif
    # Les deux vues montrent la structure et la remarque d'une fourniture.
    assert "const quoiNomenclature = (l) => l.repere || [l.fourniture ? l.structure : \"\", t(\"nm_fourniture\")]" in js
    assert 'colonne("remarque", t("col_remarque"), (l) => l.remarque, { defaut: false })' in js
    assert '${l.remarque ? `  — ${l.remarque}` : ""}' in js


def test_structure_completee_si_unique(session, projet):
    """`+S01` vaut `=A1+S01` tant que le lieu S01 n'existe que sous A1 ; présent sous deux installations, il reste
    sans installation et la fourniture ne sort pas dans un filtre qui en demande une."""
    dfo.ajouter_fourniture(session, projet, PG, 2, "+S01")
    fournies = lambda s: [l.article for l in calculer(session, projet, structure=s).lignes if l.fourniture]  # noqa: E731
    assert fournies("=A1+S01") == [PG] == fournies("=A1")
    ajouter_appareil(session, projet, identifiant="-K9", structure="=A2+S01")
    assert fournies("=A1+S01") == [] == fournies("=A2+S01")
    assert fournies("+S01") == [PG]
