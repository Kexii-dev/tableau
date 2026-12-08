"""Câbles, comme dans EPLAN : définition de câble et conducteurs depuis l'article, trait de définition de
câble en travers des liaisons, affectation des conducteurs (Adern zuordnen), contrôles, rapports,
nomenclature en mètres, API, ligne de commande et rendu."""

from __future__ import annotations

import pytest

from tableau.bibliotheque.controle import verifier_bibliotheque
from tableau.bibliotheque.lecture import lire_bibliotheque
from tableau.constats import Gravite
from tableau.db.depot import ErreurDepot
from tableau.db.depot_boites_noires import poser_boite_noire
from tableau.db.depot_cables import (
    affecter_conducteur,
    affecter_conducteurs,
    conducteur_par_designation,
    conducteurs_de,
    creer_cable,
    definition_de_cable,
    deplacer_trait,
    desaffecter,
    lire_cable,
    poser_cable,
)
from tableau.db.depot_projets import (
    ajouter_appareil,
    ajouter_bornes,
    creer_bornier,
    creer_projet,
    modifier_appareil,
    repere_structure,
)
from tableau.db.depot_schemas import (
    ajouter_interruption,
    calculer_schema,
    controler_schema,
    creer_page,
    definir_liaison,
    definir_potentiel,
    placer,
    supprimer,
)

from .test_bibliotheque import _modifier
from .test_projets import charger_demo

S01 = "=A1+S01"
X = [f"=A1+S01-X1:{i}" for i in range(1, 6)]
B = [f"=A1+FELD-B1:{m}" for m in ("1", "2", "3", "4", "PE")]


def _fonction(ap, nom, designation=None):
    return next(f for f in ap.fonctions if f.nom == nom and (designation is None or f.designation == designation))


def _scene(session):
    """Bornier -X1 (bornes 1 à 4, borne de terre 5) en haut de la page 1, capteur de terrain -B1 (`+FELD`)
    en boîte noire en bas : cinq liaisons verticales en x = 60…100, la quatrième au potentiel N, la dernière au PE."""
    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet un")
    repere_structure(session, p, "+", "FELD", "Terrain")
    x1 = creer_bornier(session, p, "-X1", S01)
    ajouter_bornes(session, x1, "acme:TB-2.5-GR", 4)
    ajouter_bornes(session, x1, "acme:TB-2.5-PE", 1)
    b1 = ajouter_appareil(session, p, "-B1", "=A1+FELD", "acme:SNS-PNP-M18")
    page = creer_page(session, p, "1", "Capteur", S01)
    for i in range(5):
        placer(session, page, _fonction(x1, "etage", str(i + 1)), 57.5 + 10 * i, 60)  # bas en (60 + 10 i, 70)
    poser_boite_noire(session, page, _fonction(b1, "capteur"), 50, 150, pas=10)       # haut en (60…100, 150)
    definir_potentiel(session, page, 90, 100, nom="N", nature="AC", role="N")
    definir_potentiel(session, page, 100, 100, nom="PE", nature="AC", role="PE")
    return {"projet": p, "page": page, "x1": x1, "b1": b1}


@pytest.fixture
def scene(session):
    return _scene(session)


def _coupees(session, projet, cable):
    return [(c.a.designation, c.b.designation) for c in calculer_schema(session, projet).cables[cable.id].coupees]


def _affectations(session, projet) -> dict[tuple[str, str], tuple[str | None, str | None]]:
    return {c.cle: (c.cable, c.conducteur) for c in calculer_schema(session, projet).resultat.connexions}


def _regles(constats, prefixe="cable."):
    return sorted((c.regle, c.objet) for c in constats if c.regle.startswith(prefixe))


# --- câble et conducteurs ---------------------------------------------------------------------------


def test_conducteurs_depuis_l_article(scene, session):
    p = scene["projet"]
    w1 = creer_cable(session, p, "acme:CBL-5G1.5", structure="=A1", longueur="12,5")
    assert w1.repere == "=A1-W1" and w1.proprietes == {"longueur": 12.5}  # repère proposé par la lettre de l'article
    d = definition_de_cable(w1)
    assert d.est_principale and d.type == "definition_cable" and [a.article.cle for a in d.articles] == ["acme:CBL-5G1.5"]
    assert [(f.designation, f.type, f.proprietes["section"], f.est_principale) for f in conducteurs_de(w1)] == [
        ("BK", "conducteur", 1.5, False), ("BN", "conducteur", 1.5, False), ("GY", "conducteur", 1.5, False),
        ("BU", "conducteur", 1.5, False), ("GNYE", "conducteur", 1.5, False)]
    assert conducteur_par_designation(w1, "GNYE").repere == "=A1-W1:GNYE"
    w2 = creer_cable(session, p, "acme:CBL-7G0.75-NR", structure="=A1")
    assert w2.identifiant == "-W2" and [f.designation for f in conducteurs_de(w2)] == ["1", "2", "3", "4", "5", "6", "GNYE"]
    w3 = creer_cable(session, p, "acme:CBL-4X0.5-CY", "-W3", "=A1")
    assert [(f.designation, f.type) for f in conducteurs_de(w3)][-1] == ("SH", "blindage")
    assert "section" not in conducteur_par_designation(w3, "SH").proprietes
    with pytest.raises(ErreurDepot, match="n'est pas un câble"):
        creer_cable(session, p, "acme:TB-2.5-GR")
    with pytest.raises(ErreurDepot, match="longueur"):
        creer_cable(session, p, "acme:CBL-5G1.5", longueur="douze")
    with pytest.raises(ErreurDepot, match="conducteur"):
        conducteur_par_designation(w1, "RD")
    # Un câble n'a ni désignation en double ni appareil non représenté tant qu'il n'est pas tracé : info seulement.
    assert ("schema.non_represente", "=A1-W1") in [(c.regle, c.objet) for c in controler_schema(session, p)]


def test_controle_des_articles_de_cable(copie_demo, moteur):
    def casser(d):
        cable = next(a for a in d["articles"] if a["reference"] == "CBL-5G1.5")
        cable["fonctions"][1].pop("designation")
        cable["fonctions"][3]["designation"] = "BN"
        cable["fonctions"][0]["principale"] = False
        cable["fonctions"][1]["principale"] = True

    _modifier(copie_demo, "articles/cables.yaml", casser)
    erreurs = [c.message for c in verifier_bibliotheque(lire_bibliotheque(copie_demo).bibliotheque, moteur) if c.gravite is Gravite.ERREUR]
    assert "la définition de câble est la fonction principale du câble" in erreurs
    assert "conducteur BK sans désignation (couleur ou numéro)" in erreurs
    assert "article acme:CBL-5G1.5 : conducteurs : en double" in erreurs  # BN deux fois


# --- trait de définition de câble -----------------------------------------------------------------


def test_trait_coupe_les_liaisons(scene, session):
    p, page = scene["projet"], scene["page"]
    w1 = creer_cable(session, p, "acme:CBL-5G1.5", "-W1", "=A1")
    d = poser_cable(session, page, w1, 110, 105, 50, 115)  # tracé de droite à gauche : l'ordre reste de gauche à droite
    assert (d.x1, d.y1, d.x2, d.y2) == (110, 105, 50, 115)
    assert _coupees(session, p, w1) == list(zip(X, B))
    sc = calculer_schema(session, p)
    assert [(x.x, round(x.y, 2)) for x in sc.croisements[d.id]] == [(60, 113.33), (70, 111.67), (80, 110), (90, 108.33), (100, 106.67)]
    cc = sc.cables[w1.id]
    assert cc.appareils("source") == ["=A1+S01-X1"] and cc.appareils("cible") == ["=A1+FELD-B1"]  # source : en haut du trait
    assert {c.cable for c in sc.resultat.connexions} == {"=A1-W1"} and not any(c.conducteur for c in sc.resultat.connexions)
    assert len([c for c in sc.constats if c.regle == "cable.non_affecte"]) == 5
    assert not [c for c in controler_schema(session, p) if c.regle == "schema.non_represente" and c.objet == "=A1-W1"]
    # Un trait qui ne coupe que deux liaisons ; un trait hors liaison ; un trait sans longueur.
    deplacer_trait(session, d, x1=75, y1=110)
    assert _coupees(session, p, w1) == list(zip(X[:2], B[:2]))
    deplacer_trait(session, d, 120, 20, 140, 30)
    assert _coupees(session, p, w1) == [] and _regles(calculer_schema(session, p).constats) == [("cable.trait", "=A1+S01/1.3")]
    with pytest.raises(ErreurDepot, match="deux points"):
        poser_cable(session, page, w1, 50, 50, 50.5, 50)
    with pytest.raises(ErreurDepot, match="n'est pas un câble"):
        poser_cable(session, page, scene["b1"], 50, 115, 110, 105)
    supprimer(session, d)
    assert calculer_schema(session, p).cables[w1.id].coupees == [] and definition_de_cable(w1).definitions_cable == []


def test_geometrie_du_trait():
    """Croisement avec un segment de liaison (pas à ses extrémités) ; côté source : en haut d'un trait plutôt
    horizontal, à gauche d'un trait plutôt vertical, quel que soit le sens du tracé."""
    from tableau.db.depot_cables import _cote, _intersection
    from tableau.db.schemas import DefinitionCable
    from tableau.schemas.autoconnexion import Segment

    vertical = Segment("a", "b", 60, 70, 60, 150)
    oblique = DefinitionCable(x1=50, y1=115, x2=110, y2=105)
    assert _intersection(oblique, vertical) == (60, 113.3333)
    assert _intersection(DefinitionCable(x1=50, y1=150, x2=70, y2=150), vertical) is None  # à l'extrémité du segment
    assert _intersection(DefinitionCable(x1=60, y1=80, x2=60, y2=90), vertical) is None    # parallèle
    assert _intersection(DefinitionCable(x1=70, y1=115, x2=110, y2=105), vertical) is None  # trop court
    for d in (oblique, DefinitionCable(x1=110, y1=105, x2=50, y2=115)):
        assert _cote(d, 60, 70) and not _cote(d, 60, 150)
    horizontal = Segment("a", "b", 20, 40, 120, 40)
    for d in (DefinitionCable(x1=50, y1=30, x2=55, y2=50), DefinitionCable(x1=55, y1=50, x2=50, y2=30)):
        assert _intersection(d, horizontal) == (52.5, 40)
        assert _cote(d, 20, 40) and not _cote(d, 120, 40)


def test_connexion_coupee_de_part_et_d_autre_d_un_renvoi(scene, session):
    """Un câble qui traverse un renvoi de page : la connexion coupée sur les deux pages reste unique."""
    p, x1, b1 = scene["projet"], scene["x1"], scene["b1"]
    ajouter_bornes(session, x1, "acme:TB-2.5-GR", 1)  # -X1:6
    page2 = creer_page(session, p, "2", "Suite", S01)
    page3 = creer_page(session, p, "3", "Suite", S01)
    placer(session, page2, _fonction(x1, "etage", "6"), 57.5, 60)                  # bas en (60, 70)
    ajouter_interruption(session, page2, "S1", 60, 120, "haut")
    ajouter_interruption(session, page3, "S1", 60, 40, "bas")
    b2 = ajouter_appareil(session, p, "-B2", "=A1+FELD", "acme:SNS-PNP-M18")
    b = poser_boite_noire(session, page3, _fonction(b2, "capteur"), 50, 150, pas=10, points=False, designations=["1"])
    w1 = creer_cable(session, p, "acme:CBL-5G1.5", "-W1", "=A1")
    poser_cable(session, page2, w1, 50, 100, 70, 95)
    poser_cable(session, page3, w1, 50, 100, 70, 95)
    sc = calculer_schema(session, p)
    coupees = sc.cables[w1.id].coupees
    assert [(c.a.designation, c.b.designation) for c in coupees] == [("=A1+S01-X1:6", "=A1+FELD-B2:1")]
    assert sc.cables[w1.id].appareils("source") == ["=A1+S01-X1"]
    assert affecter_conducteurs(session, w1)[0].conducteur.designation == "BK"
    assert b.fonction is _fonction(b2, "capteur") and b1 is not b2


# --- affectation des conducteurs ------------------------------------------------------------------


def test_affectation_automatique(scene, session):
    p, page = scene["projet"], scene["page"]
    w2 = creer_cable(session, p, "acme:CBL-7G0.75-NR", "-W2", "=A1")
    poser_cable(session, page, w2, 50, 115, 110, 105)
    poses = affecter_conducteurs(session, w2)
    # Dans l'ordre du trait ; la connexion au potentiel PE prend le vert-jaune, pas le conducteur 5.
    assert [(a.conducteur.designation, a.texte, a.automatique) for a in poses] == [
        ("1", f"{X[0]} → {B[0]}", True), ("2", f"{X[1]} → {B[1]}", True), ("3", f"{X[2]} → {B[2]}", True),
        ("4", f"{X[3]} → {B[3]}", True), ("GNYE", f"{X[4]} → {B[4]}", True)]
    sc = calculer_schema(session, p)
    c = next(c for c in sc.resultat.connexions if c.cle == (X[0], B[0]))
    assert (c.cable, c.conducteur, c.couleur, c.section) == ("=A1-W2", "1", "1", 0.75)  # « couleur/numéro » du conducteur
    assert _regles(sc.constats) == []
    assert affecter_conducteurs(session, w2) == []  # idempotent
    # `tout` retire les affectations automatiques et recommence ; une affectation manuelle reste.
    affecter_conducteur(session, conducteur_par_designation(w2, "6"), X[0], B[0])
    poses = affecter_conducteurs(session, w2, "tout")
    assert [(a.conducteur.designation, a.texte.split(" → ")[0]) for a in poses] == [("1", X[1]), ("2", X[2]), ("3", X[3]), ("GNYE", X[4])]
    assert _affectations(session, p)[(X[0], B[0])] == ("=A1-W2", "6")
    with pytest.raises(ErreurDepot, match="mode"):
        affecter_conducteurs(session, w2, "quelques")


def test_affectation_manuelle(scene, session):
    p, page = scene["projet"], scene["page"]
    w1 = creer_cable(session, p, "acme:CBL-5G1.5", "-W1", "=A1")
    poser_cable(session, page, w1, 65, 112.5, 110, 105)  # coupe -X1:2 à -X1:5
    bk, bu = conducteur_par_designation(w1, "BK"), conducteur_par_designation(w1, "BU")
    a = affecter_conducteur(session, bu, "-X1:2", "-B1:2")  # désignations courtes, dans un sens ou l'autre
    assert (a.texte, a.automatique) == (f"{X[1]} → {B[1]}", False)
    affecter_conducteur(session, bk, B[1], X[1])  # la connexion passe à BK, BU redevient libre
    assert bu.affectation is None and _affectations(session, p)[(X[1], B[1])] == ("=A1-W1", "BK")
    affecter_conducteur(session, bk, X[2], B[2])  # BK quitte sa connexion précédente
    aff = _affectations(session, p)
    assert aff[(X[1], B[1])] == ("=A1-W1", None) and aff[(X[2], B[2])] == ("=A1-W1", "BK")
    with pytest.raises(ErreurDepot, match="n'est pas coupée"):
        affecter_conducteur(session, bu, X[0], B[0])
    with pytest.raises(ErreurDepot, match="connexion inconnue"):
        affecter_conducteur(session, bu, X[0], B[1])
    with pytest.raises(ErreurDepot, match="n'est pas un conducteur"):
        affecter_conducteur(session, definition_de_cable(w1), X[1], B[1])
    desaffecter(session, bk)
    assert _affectations(session, p)[(X[2], B[2])] == ("=A1-W1", None)
    with pytest.raises(ErreurDepot, match="aucune connexion"):
        desaffecter(session, bk)
    # Le blindage s'affecte à la main, ici à la connexion vers le PE (point de blindage relié au potentiel).
    w3 = creer_cable(session, p, "acme:CBL-4X0.5-CY", "-W3", "=A1")
    poser_cable(session, page, w3, 95, 130, 105, 130)
    assert ("cable.double", f"{X[4]} → {B[4]}") in _regles(calculer_schema(session, p).constats)  # coupée par -W1 et -W3
    supprimer(session, definition_de_cable(w1).definitions_cable[0])
    affecter_conducteur(session, conducteur_par_designation(w3, "SH"), X[4], B[4])
    sc = calculer_schema(session, p)
    assert _affectations(session, p)[(X[4], B[4])] == ("=A1-W3", "SH")
    assert not [c for c in sc.constats if c.regle == "cable.pe"]  # le blindage n'est pas un conducteur PE


# --- contrôles ------------------------------------------------------------------------------------


def test_constats(scene, session):
    p, page, b1 = scene["projet"], scene["page"], scene["b1"]
    # Câble blindé à 4 conducteurs sans vert-jaune : la connexion PE n'en trouve pas.
    w3 = creer_cable(session, p, "acme:CBL-4X0.5-CY", "-W3", "=A1")
    poser_cable(session, page, w3, 50, 115, 110, 105)
    assert [a.conducteur.designation for a in affecter_conducteurs(session, w3)] == ["BN", "WH", "GN", "YE"]
    assert _regles(calculer_schema(session, p).constats) == [("cable.conducteur_manquant", f"{X[4]} → {B[4]}")]
    # Section du conducteur inférieure à celle du point de définition de liaison.
    definir_liaison(session, page, 60, 90, section=1.5)
    sc = calculer_schema(session, p)
    c = next(c for c in sc.resultat.connexions if c.cle == (X[0], B[0]))
    assert (c.section, c.section_demandee) == (0.5, 1.5)
    assert ("cable.section", f"{X[0]} → {B[0]}") in _regles(sc.constats)
    # PE sur un conducteur qui n'est pas vert-jaune : erreur ; vert-jaune hors PE : avertissement.
    w2 = creer_cable(session, p, "acme:CBL-7G0.75-NR", "-W2", "=A1")
    supprimer(session, w3.fonctions[0].definitions_cable[0])
    poser_cable(session, page, w2, 50, 115, 110, 105)
    affecter_conducteur(session, conducteur_par_designation(w2, "1"), X[4], B[4])
    affecter_conducteur(session, conducteur_par_designation(w2, "GNYE"), X[0], B[0])
    gravites = {(c.regle, c.objet): c.gravite for c in calculer_schema(session, p).constats}
    assert gravites[("cable.pe", f"{X[4]} → {B[4]}")] is Gravite.ERREUR
    assert gravites[("cable.pe", f"{X[0]} → {B[0]}")] is Gravite.AVERTISSEMENT
    # -W3 garde ses affectations alors que son trait est supprimé : conducteurs hors câble.
    assert ("cable.hors_cable", f"{X[1]} → {B[1]}") in gravites
    # Renommer un appareil ne casse pas l'affectation (points de connexion) ; supprimer la boîte noire, si.
    modifier_appareil(session, b1, identifiant="-B7")
    assert _affectations(session, p)[(X[1], "=A1+FELD-B7:2")] == ("=A1-W3", "WH")
    supprimer(session, b1.fonctions[0].boites_noires[0])
    regles = _regles(calculer_schema(session, p).constats)
    assert ("cable.orpheline", "=A1-W3") in regles and ("cable.orpheline", "=A1-W2") in regles
    x = lire_cable(session, w3)
    assert x["conducteurs"][0]["orpheline"] and x["conducteurs"][0]["texte"] == f"{X[0]} → {B[0]}"


# --- rapports et nomenclature ----------------------------------------------------------------------


def _cablee(scene, session):
    p, page = scene["projet"], scene["page"]
    w1 = creer_cable(session, p, "acme:CBL-5G1.5", "-W1", "=A1", longueur=12, libelle="Câble du capteur")
    poser_cable(session, page, w1, 50, 115, 110, 105)
    affecter_conducteurs(session, w1)
    return w1


def test_rapports_plan_et_liste_de_cables(scene, session, tmp_path):
    import openpyxl

    from tableau.db.depot_projets import moteur_projet
    from tableau.exports.contexte import contexte_schema
    from tableau.exports.moteur import exporter

    p = scene["projet"]
    _cablee(scene, session)
    ctx = contexte_schema(session, p)
    assert ctx["cables"] == [{
        "cable": "=A1-W1", "identifiant": "-W1", "type": "CBL-5G1.5", "article": "acme:CBL-5G1.5", "structure": "=A1",
        "libelle": "Câble du capteur", "proprietes": {"longueur": 12.0}, "designation": "Câble 5G1,5 mm², conducteurs de couleur",
        "longueur": 12.0, "section": 1.5, "nb_conducteurs": 5, "diametre": 9.8, "section_alternative": None, "automatique": False, "source": "=A1+S01-X1", "cible": "=A1+FELD-B1",
        "source_lieu": "=A1+S01", "cible_lieu": "=A1+FELD", "conducteurs_utilises": 5, "conducteurs_libres": 0}]
    assert [(c["conducteur"], c["couleur_libelle"], c["de"], c["vers"], c["potentiel"]) for c in ctx["conducteurs"]][-1] == (
        "GNYE", "vert-jaune", X[4], B[4], "PE")
    pe = next(c for c in ctx["connexions"] if c["de"] == X[4])
    assert (pe["cable"], pe["conducteur"], pe["couleur"], pe["section"]) == ("=A1-W1", "GNYE", "GNYE", 1.5)
    assert contexte_schema(session, p, "+FELD")["cables"][0]["cable"] == "=A1-W1"  # gardé par un appareil à son bout
    gabarits = {g.code: g for g in moteur_projet(p).standard.exports}
    nom, contenu = exporter(gabarits["plan-de-cable"], ctx, "xlsx")
    (tmp_path / nom).write_bytes(contenu)
    lignes = [[c.value for c in r] for r in openpyxl.load_workbook(tmp_path / nom)["Conducteurs"].iter_rows(values_only=False)]
    assert nom == "Plan_cable_P1.xlsx" and lignes[0][:3] == ["Câble", "Type", "Conducteur"]
    assert lignes[1][:7] == ["=A1-W1", "CBL-5G1.5", "BK", "noir", 1.5, X[0], B[0]]
    nom, contenu = exporter(gabarits["liste-de-cables"], ctx, "xlsx")
    (tmp_path / nom).write_bytes(contenu)
    ligne = [c.value for c in openpyxl.load_workbook(tmp_path / nom)["Câbles"][2]]
    assert ligne[:2] == ["=A1-W1", "CBL-5G1.5"] and ligne[6:9] == [12, "=A1+S01-X1", "=A1+S01"]


def test_nomenclature_en_metres(scene, session):
    from tableau.db.nomenclature import calculer

    p = scene["projet"]
    w1 = _cablee(scene, session)
    n = calculer(session, p)
    ligne = next(x for x in n.lignes if x.article == "acme:CBL-5G1.5")
    assert (ligne.repere, ligne.quantite, ligne.unite, ligne.montant) == ("=A1-W1", 12, "m", 25.2)
    assert next(x for x in n.lignes if x.article == "acme:TB-2.5-GR").unite is None
    modifier_appareil(session, w1, proprietes={"longueur": None})
    n = calculer(session, p)
    assert next(x for x in n.lignes if x.article == "acme:CBL-5G1.5").quantite == 1
    assert [(c.regle, c.objet) for c in n.constats] == [("nomenclature.longueur", "=A1-W1")]


def test_rendu_du_trait_et_des_conducteurs(scene, session):
    from tableau.schemas.rendu import rendre_page

    p, page = scene["projet"], scene["page"]
    w1 = _cablee(scene, session)
    svg = rendre_page(page, calculer_schema(session, p), editeur=True)
    trait = definition_de_cable(w1).definitions_cable[0]
    assert f'data-type="definition_cable" data-id="{trait.id}" data-x="50" data-y="115" data-x2="110" data-y2="105"' in svg
    assert '<line class="cable" x1="50" y1="115" x2="110" y2="105"/>' in svg
    assert ">=A1-W1</text>" in svg and ">CBL-5G1.5</text>" in svg  # structure du câble ≠ celle de la page : repère complet
    for conducteur in ("BK", "BN", "GY", "BU", "GNYE"):
        assert f'data-conducteur="{conducteur}"' in svg


def test_instantane_garde_les_cables(scene, session):
    from tableau.db.instantane import instantane

    w1 = _cablee(scene, session)
    i = instantane(session, scene["projet"])
    assert i["pages"]["=A1+S01/1"]["definitions_cable"] == ["=A1-W1@50,115/110,105"]
    assert next(a for a in i["appareils"] if a["repere"] == w1.repere)["affectations"][0] == f"BK={X[0]} → {B[0]}"


# --- API et ligne de commande --------------------------------------------------------------------------


def test_api_des_cables(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session
    
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        sc = _scene(s)
        s.commit()
        projet, page = str(sc["projet"].id), str(sc["page"].id)
    lecture = TestClient(creer_app(url))
    assert lecture.post(f"/projets/{projet}/cables", json={"article": "acme:CBL-5G1.5"}).status_code == 403
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    assert c.post(f"/projets/{projet}/cables", json={"article": "acme:TB-2.5-GR"}).status_code == 422
    w1 = c.post(f"/projets/{projet}/cables", json={"article": "acme:CBL-5G1.5", "identifiant": "-W1", "structure": "=A1",
                                                   "longueur": 8}).json()["id"]
    schema = c.get(f"/projets/{projet}/schema").json()
    ap = next(a for a in schema["appareils"] if a["id"] == w1)
    assert ap["cable"] and [f["type"] for f in ap["fonctions"]] == ["definition_cable"] + ["conducteur"] * 5
    trait = c.post(f"/pages/{page}/definitions_cable", json={"cable": w1, "x1": 50, "y1": 115, "x2": 110, "y2": 105}).json()["id"]
    assert c.post(f"/pages/{page}/definitions_cable", json={"cable": w1, "x1": 50, "y1": 115, "x2": "?", "y2": 0}).status_code == 422
    r = c.post(f"/appareils/{w1}/affecter", json={}).json()
    assert [x["conducteur"] for x in r["affectations"]] == ["BK", "BN", "GY", "BU", "GNYE"]
    cable = c.get(f"/appareils/{w1}/cable").json()
    assert (cable["repere"], cable["longueur"], cable["source"], cable["cible"]) == ("=A1-W1", 8, ["=A1+S01-X1"], ["=A1+FELD-B1"])
    bk = cable["conducteurs"][0]
    assert (bk["designation"], bk["connexion"]["de"], bk["automatique"]) == ("BK", X[0], True)
    assert c.delete(f"/conducteurs/{bk['id']}/affectation").json() == {"id": bk["id"]}
    assert c.delete(f"/conducteurs/{bk['id']}/affectation").status_code == 422
    k = next(x for x in c.get(f"/appareils/{w1}/cable").json()["coupees"] if not x["conducteur"])
    assert c.post(f"/conducteurs/{bk['id']}/affectation", json={"a": k["a"], "b": k["b"]}).status_code == 200
    assert c.post(f"/conducteurs/{bk['id']}/affectation", json={"de": "-X1:1", "vers": "-B1:1"}).status_code == 200
    assert c.post(f"/conducteurs/{bk['id']}/affectation", json={}).status_code == 422
    connexions = c.get(f"/projets/{projet}/connexions").json()
    assert {(x["de"], x["cable"], x["conducteur"]) for x in connexions} >= {(X[0], "=A1-W1", "BK"), (X[4], "=A1-W1", "GNYE")}
    # Navigateur de câbles : les bouts, la longueur, les conducteurs libres et la page du trait.
    liste = c.get(f"/projets/{projet}/cables").json()
    assert [x["repere"] for x in liste] == ["=A1-W1"]
    w = liste[0]
    assert w["longueur"] == 8 and w["source"] == ["=A1+S01-X1"] and w["cible"] == ["=A1+FELD-B1"]
    assert [t["nom_page"] for t in w["traits"]] == ["=A1+S01/1"]
    assert sum(1 for x in w["conducteurs"] if x["affecte"]) == 5
    # Le trait se déplace (extrémités, ou en entier par son début) et se supprime.
    assert c.patch(f"/definitions_cable/{trait}", json={"x1": 75, "y1": 110}).status_code == 200
    assert len(c.get(f"/appareils/{w1}/cable").json()["coupees"]) == 3
    assert c.patch(f"/definitions_cable/{trait}", json={"x": 45, "y": 115}).status_code == 200
    assert c.get(f"/appareils/{w1}/cable").json()["traits"][0] | {"id": None, "page": None} == {
        "id": None, "page": None, "nom_page": "=A1+S01/1", "x1": 45, "y1": 115, "x2": 80, "y2": 110}
    assert 'data-type="definition_cable"' in c.get(f"/pages/{page}.svg", params={"editeur": True}).text
    assert c.delete(f"/pages/{page}").status_code == 422
    assert c.delete(f"/definitions_cable/{trait}").json() == {"id": trait}
    assert c.get(f"/appareils/{w1}/cable").json()["traits"] == []
    assert c.get(f"/appareils/{schema['appareils'][0]['id']}/cable").status_code in (404, 422)


def test_cli_des_cables(tmp_path, capsys):
    from tableau.cli import main

    from .conftest import PROFIL_DEMO

    db = ["--db", f"sqlite:///{tmp_path / 'cli.db'}", "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    assert main([*db, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    assert main([*db, "bornier", "bornes", "demo", "P1", "--", "=A1+S01-X1", "acme:TB-2.5-GR", "2"]) == 0
    assert main([*db, "appareil", "ajouter", "demo", "P1", "--structure", "=A1+FELD", "--article", "acme:SNS-PNP-M18"]) == 0
    assert main([*db, "page", "ajouter", "demo", "P1", "1", "--structure", "=A1+S01"]) == 0
    assert main([*db, "boite-noire", "poser", "demo", "P1", "1", "50", "150", "--pas", "10", "--", "=A1+FELD-B1"]) == 0
    capsys.readouterr()
    assert main([*db, "cable", "ajouter", "demo", "P1", "acme:CBL-5G1.5", "--structure", "=A1", "--longueur", "15"]) == 0
    assert "câble =A1-W1 (acme:CBL-5G1.5, 15 m) : conducteurs BK BN GY BU GNYE" in capsys.readouterr().out
    assert main([*db, "cable", "ajouter", "demo", "P1", "acme:TB-2.5-GR"]) == 1
    # Sans bornes placées, le trait ne coupe rien ; on place les bornes par l'API de dépôt.
    from tableau.db.base import creer_moteur, fabrique_sessions, ouvrir_session
    from tableau.db.depot import profil_par_code
    from tableau.db.depot_projets import appareil_par_repere, projet_par_code
    from tableau.db.depot_schemas import page_par_nom

    with ouvrir_session(fabrique_sessions(creer_moteur(db[1])), "DR") as s:
        p = projet_par_code(s, profil_par_code(s, "demo"), "P1")
        x1 = appareil_par_repere(p, "-X1")
        for i in (1, 2):
            placer(s, page_par_nom(s, p, "1"), _fonction(x1, "etage", str(i)), 47.5 + 10 * i, 60)
        s.commit()
    capsys.readouterr()
    assert main([*db, "cable", "poser", "demo", "P1", "1", "50", "115", "80", "110", "--", "-W1"]) == 0
    assert "2 connexion(s) coupée(s)" in capsys.readouterr().out
    assert main([*db, "cable", "affecter", "demo", "P1", "--", "-W1"]) == 0
    assert "2 conducteur(s) affecté(s)" in capsys.readouterr().out
    assert main([*db, "cable", "affecter", "demo", "P1", "--conducteur", "GY", "--", "-W1", "-X1:2", "-B1:2"]) == 0
    assert main([*db, "cable", "affecter", "demo", "P1", "--conducteur", "GY", "--", "-W1", "-X1:2"]) == 1
    capsys.readouterr()
    assert main([*db, "cable", "montrer", "demo", "P1", "--", "-W1"]) == 0
    sortie = capsys.readouterr().out
    assert "câble =A1-W1  CBL-5G1.5  15 m  =A1+S01-X1 → =A1+FELD-B1" in sortie
    assert "=A1+S01-X1:2 → =A1+FELD-B1:2 (manuel)" in sortie and "BN" in sortie and "libre" in sortie
    assert main([*db, "cable", "affecter", "demo", "P1", "--conducteur", "GY", "--retirer", "--", "-W1"]) == 0
    assert main([*db, "cable", "montrer", "demo", "P1"]) == 0
    assert "sans conducteur" in capsys.readouterr().out
    assert main([*db, "nomenclature", "demo", "P1"]) == 0
    assert "15 m  acme:CBL-5G1.5" in capsys.readouterr().out
    assert main([*db, "exporter", "demo", "P1", "plan-de-cable", "--sortie", str(tmp_path)]) == 0
    assert (tmp_path / "Plan_cable_P1.xlsx").exists()
