"""Vues d'ensemble, renvois de paires et fiches appariées, comme EPLAN : type de représentation (principale,
renvoi de paire, vue d'ensemble), vue d'ensemble de tout appareil (boîte avec les points de toutes ses
fonctions, vue « Stecker » d'ensemble d'une fiche), renvois croisés dans les deux sens, contrôles, fiches mâle
et femelle de repères différents appariées ; CLI, API, XML, instantané et macros."""

from __future__ import annotations

import pytest

from tableau.cli import main
from tableau.db.depot import ErreurDepot
from tableau.db.depot_automates import creer_carte
from tableau.db.depot_boites_noires import poser_boite_noire
from tableau.db.depot_fiches import (
    apparier_fiches,
    broches_de,
    contre_fiche,
    controler_appariement,
    creer_fiche,
    desapparier_fiche,
    lire_fiche,
    role_appariement,
)
from tableau.db.depot_projets import ajouter_appareil, ajouter_bornes, creer_bornier, creer_projet, repere_structure
from tableau.db.depot_schemas import (
    calculer_schema,
    creer_page,
    est_cablee,
    nom_page,
    placer,
    regler_representation,
    supprimer,
    type_representation,
)
from tableau.db.depot_vues_ensemble import lire_representations, points_vue_ensemble, poser_vue_ensemble
from tableau.db.en_ligne import constats_locaux
from tableau.db.instantane import instantane
from tableau.db.nomenclature import calculer
from tableau.schemas.rendu import rendre_page

from .test_cables import S01, _fonction
from .test_projets import charger_demo


def _projet(session):
    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet un")
    repere_structure(session, p, "=", "A1", "Installation")
    repere_structure(session, p, "+", "S01", "Coffret")
    return p


@pytest.fixture
def scene(session):
    """Relais -K1 (bobine A1-A2, contact 11-12-14), deux pages multipolaires et une page de vue d'ensemble."""
    p = _projet(session)
    k1 = ajouter_appareil(session, p, "-K1", S01, "volta:RL-24-1W", libelle="Relais")
    return {"projet": p, "k1": k1, "p1": creer_page(session, p, "1", "Commande", S01),
            "p2": creer_page(session, p, "2", "Signalisation", S01),
            "vue": creer_page(session, p, "3", "Vue d'ensemble", S01, type_="vue_ensemble")}


def _regles(constats, prefixe="schema."):
    return sorted((c.regle, c.objet) for c in constats if c.regle.startswith(prefixe))


# --- type de représentation ------------------------------------------------------------------------


def test_type_de_representation(scene, session):
    bobine = _fonction(scene["k1"], "bobine")
    principale = placer(session, scene["p1"], bobine, 50, 50)
    paire = placer(session, scene["p2"], bobine, 50, 50, type_representation="paire")
    vue = placer(session, scene["vue"], bobine, 50, 50)
    assert [(type_representation(r), r.principal, est_cablee(r)) for r in (principale, paire, vue)] == [
        ("principale", True, True), ("paire", False, False), ("vue_ensemble", False, False)]
    with pytest.raises(ErreurDepot, match="page de vue d'ensemble"):
        placer(session, scene["vue"], bobine, 80, 50, type_representation="paire")
    with pytest.raises(ErreurDepot, match="type vue_ensemble"):
        placer(session, scene["p1"], bobine, 80, 50, type_representation="vue_ensemble")
    with pytest.raises(ErreurDepot, match="inconnu"):
        placer(session, scene["p1"], bobine, 80, 50, type_representation="fantome")
    # Pas de renvoi de paire vers une représentation unifilaire (EPLAN).
    f3 = ajouter_appareil(session, scene["projet"], "-F3", S01, "volta:MCB-C16-3P")
    uni = creer_page(session, scene["projet"], "9", "Unifilaire", S01, type_="unifilaire")
    with pytest.raises(ErreurDepot, match="page multipolaire"):
        placer(session, uni, _fonction(f3, "pole-1"), 50, 50, type_representation="paire")


def test_principale_reattribuee(scene, session):
    bobine = _fonction(scene["k1"], "bobine")
    a = placer(session, scene["p1"], bobine, 50, 50)
    b = placer(session, scene["p2"], bobine, 50, 50, type_representation="paire")
    regler_representation(session, a, "paire")  # plus de représentation câblée : plus de principale
    assert not a.principal and not b.principal
    regler_representation(session, b, "principale")
    assert b.principal and not a.principal and b.type_representation == "principale"
    supprimer(session, b)  # le renvoi de paire restant ne devient pas principal
    assert not a.principal
    with pytest.raises(ErreurDepot, match="vue d'ensemble"):
        regler_representation(session, placer(session, scene["vue"], bobine, 50, 50), "paire")


# --- renvois de paires ------------------------------------------------------------------------------


def test_renvois_de_paire(scene, session):
    """La bobine dessinée deux fois : le renvoi de paire renvoie à la bobine câblée, qui lui renvoie ; pas de
    renvoi vers la fonction principale, ni connexion, ni seconde ligne de nomenclature ou d'image des contacts."""
    k1, p1, p2 = scene["k1"], scene["p1"], scene["p2"]
    bobine = placer(session, p1, _fonction(k1, "bobine"), 50, 50)
    contact = placer(session, p2, _fonction(k1, "contact"), 50, 50)
    paire = placer(session, p2, _fonction(k1, "bobine"), 150, 50, type_representation="paire")
    paire_contact = placer(session, p1, _fonction(k1, "contact"), 150, 50, type_representation="paire")
    sc = calculer_schema(session, scene["projet"])
    assert [r.page for r in sc.renvois_paire[paire.id]] == [nom_page(p1)]
    assert [r.page for r in sc.renvois_paire[bobine.id]] == [nom_page(p2)]
    assert [r.page for r in sc.renvois_paire[paire_contact.id]] == [nom_page(p2)]
    # Le renvoi de paire d'un contact ne renvoie pas à la bobine ; le contact câblé, si.
    assert paire_contact.id not in sc.renvois_placement and [r.page for r in sc.renvois_placement[contact.id]] == [nom_page(p1)]
    # Image des contacts : une seule entrée pour le contact, qui renvoie à sa représentation câblée.
    assert [(e.fonction, e.renvoi.page) for e in sc.miroirs[bobine.id]] == [("contact", nom_page(p2))]
    assert paire.id not in sc.miroirs
    # Ni borne ni port : le renvoi de paire n'est que dessiné.
    ports = {x for v in sc.ports_du_point.values() for x in v}
    assert not any(x[1] in (paire.id, paire_contact.id) for x in ports)
    svg = rendre_page(p2, sc)
    from tableau.exports.pdf import liens_du_svg

    assert nom_page(p1) in {cible for cible, _ in liens_du_svg(svg)}  # cliquable dans le PDF
    assert 'data-representation="paire"' in svg and f'data-lien-page="{nom_page(p1)}"' in svg
    assert f'data-lien-page="{nom_page(p2)}"' in rendre_page(p1, sc)
    lignes = [(l.repere, l.quantite) for l in calculer(session, scene["projet"]).lignes if l.article == "volta:RL-24-1W"]
    assert lignes == [("=A1+S01-K1", 1)]
    assert not _regles(sc.constats, "schema.representation") and not _regles(sc.constats, "schema.paire")


def test_controles_de_representation(scene, session):
    k1, p1, p2 = scene["k1"], scene["p1"], scene["p2"]
    bobine = _fonction(k1, "bobine")
    seule = placer(session, p2, bobine, 50, 50, type_representation="paire")
    assert ("schema.paire_seule", "=A1+S01-K1 (bobine)") in _regles(calculer_schema(session, scene["projet"]).constats)
    placer(session, p1, bobine, 50, 50)
    regler_representation(session, seule, "principale")  # deux représentations principales : erreur, en ligne aussi
    attendu = ("schema.representation_doublon", "=A1+S01-K1 (bobine)")
    assert attendu in _regles(calculer_schema(session, scene["projet"]).constats)
    assert attendu in _regles(constats_locaux(session, scene["projet"], [k1], []))
    regler_representation(session, seule, "paire")
    assert attendu not in _regles(calculer_schema(session, scene["projet"]).constats)


def test_boite_noire_en_renvoi_de_paire(scene, session):
    bobine = _fonction(scene["k1"], "bobine")
    placer(session, scene["p1"], bobine, 50, 50)
    b = poser_boite_noire(session, scene["p2"], bobine, 100, 50, type_representation="paire")
    assert (b.type_representation, b.principal) == ("paire", False)
    sc = calculer_schema(session, scene["projet"])
    assert [r.page for r in sc.renvois_paire[b.id]] == [nom_page(scene["p1"])]
    assert 'data-representation="paire"' in rendre_page(scene["p2"], sc)


# --- vue d'ensemble de tout appareil --------------------------------------------------------------------


def test_vue_ensemble_d_un_appareil(scene, session):
    """La boîte de vue d'ensemble montre bobine et contact ; chaque fonction renvoie à son multipolaire."""
    k1, p1, p2, page = scene["k1"], scene["p1"], scene["p2"], scene["vue"]
    with pytest.raises(ErreurDepot, match="type vue_ensemble"):
        poser_vue_ensemble(session, k1, p1)
    vue = poser_vue_ensemble(session, k1, page, 40, 60, pas=10)
    assert [pa.designation for pa in vue.points] == ["A1", "A2", "11", "12", "14"]
    assert (vue.fonction.nom, type_representation(vue), vue.principal) == ("bobine", "vue_ensemble", False)
    # Seulement en vue d'ensemble : un avertissement, aucun « non raccordé ».
    constats = calculer_schema(session, scene["projet"]).constats
    assert ("schema.vue_ensemble_seule", "=A1+S01-K1 (bobine)") in _regles(constats)
    assert not [c for c in constats if c.regle == "schema.non_raccorde"]
    bobine = placer(session, p1, _fonction(k1, "bobine"), 50, 50)
    contact = placer(session, p2, _fonction(k1, "contact"), 50, 50)
    sc = calculer_schema(session, scene["projet"])
    pa = {pa.designation: pa for pa in vue.points}
    assert [r.page for r in sc.renvois_vue_ensemble[vue.id]] == [nom_page(p1)]       # la bobine, fonction de la boîte
    assert [r.page for r in sc.renvois_vue_ensemble[pa["11"].id]] == [nom_page(p2)]  # premier point du contact
    assert pa["12"].id not in sc.renvois_vue_ensemble
    assert [r.page for r in sc.renvois_vue_ensemble[bobine.id]] == [nom_page(page)]
    assert [r.page for r in sc.renvois_vue_ensemble[contact.id]] == [nom_page(page)]
    assert bobine.principal and not _regles(sc.constats, "schema.vue")
    svg = rendre_page(page, sc)
    from tableau.exports.pdf import liens_du_svg

    assert {nom_page(p1), nom_page(p2)} <= {cible for cible, _ in liens_du_svg(svg)}  # cliquables dans le PDF
    assert 'data-vue-ensemble="true"' in svg and f'data-lien-page="{nom_page(p1)}"' in svg and f'data-lien-page="{nom_page(p2)}"' in svg
    assert f'data-lien-page="{nom_page(page)}"' in rendre_page(p2, sc)
    # Une seconde vue d'ensemble de la même fonction : erreur.
    placer(session, page, _fonction(k1, "contact"), 200, 60)
    assert ("schema.vue_ensemble_doublon", "=A1+S01-K1 (contact)") in _regles(calculer_schema(session, scene["projet"]).constats)
    x = lire_representations(session, k1)
    contact_reps = next(f for f in x["fonctions"] if f["nom"] == "contact")["representations"]
    assert sorted(r["representation"] for r in contact_reps) == ["principale", "vue_ensemble", "vue_ensemble"]


def test_vue_ensemble_sans_connexion(scene, session):
    """Les liaisons dessinées sur une page de vue d'ensemble ne sont pas évaluées."""
    k1, k2 = scene["k1"], ajouter_appareil(session, scene["projet"], "-K2", S01, "volta:RL-24-1W")
    placer(session, scene["vue"], _fonction(k1, "bobine"), 47.5, 50, "bobine")   # multipolaire : A2 en (50, 70)
    placer(session, scene["vue"], _fonction(k2, "bobine"), 47.5, 90, "bobine")   # A1 en (50, 90), face à face
    sc = calculer_schema(session, scene["projet"])
    assert sc.segments[scene["vue"].id] and not sc.resultat.connexions


def test_vue_ensemble_d_une_fiche_et_d_une_carte(scene, session):
    p = scene["projet"]
    x2 = creer_fiche(session, p, "acme:CON-HD-6PE", "-X2", S01)
    vue = poser_vue_ensemble(session, x2, scene["vue"], 40, 60)
    assert vue.fonction.type == "definition_fiche"
    # Une broche par désignation (une paire mâle/femelle n'en montre qu'une), PE comprise.
    assert [pa.designation for pa in vue.points] == [f.designation for f in broches_de(x2)]
    assert [pa.designation for pa in vue.points] == [pt.marquage for pt in points_vue_ensemble(x2)]
    broche = placer(session, scene["p1"], _fonction(x2, "1", "1"), 50, 50)
    sc = calculer_schema(session, p)
    pa1 = vue.points[0]
    assert [r.page for r in sc.renvois_vue_ensemble[pa1.id]] == [nom_page(scene["p1"])]
    assert [r.page for r in sc.renvois_vue_ensemble[broche.id]] == [nom_page(scene["vue"])]
    assert not [c for c in sc.constats if c.regle == "fiche.represente_plusieurs_fois"]
    # Une carte d'automate reçoit sa vue d'ensemble automate.
    a1 = creer_carte(session, p, "acme:CPU-4E2S", "-A1", S01)
    b = poser_vue_ensemble(session, a1, scene["vue"], 40, 150)
    assert b.fonction.type == "boite_automate" and len(b.points) == 8  # L+, M, I0 à I3, Q0, Q1
    vide = ajouter_appareil(session, p, "-M1", S01, lettre="M")
    with pytest.raises(ErreurDepot, match="aucun point"):
        poser_vue_ensemble(session, vide, scene["vue"], 200, 200)


# --- fiches appariées -----------------------------------------------------------------------------------


@pytest.fixture
def fiches(session):
    """Fiche mâle -X2 (M12 4 broches) et fiche femelle -X3 (M12 4 broches), comme les deux moitiés d'une paire
    dessinées séparément : -X1:1 (bas en (60, 70)) → -X2:1 mâle (haut (60, 100)) ; -X3:1 femelle (bas (80, 110))
    → -X1:3 (haut (80, 140))."""
    p = _projet(session)
    x1 = creer_bornier(session, p, "-X1", S01)
    ajouter_bornes(session, x1, "acme:TB-2.5-GR", 4)
    x2 = creer_fiche(session, p, "acme:CON-M12-4M", "-X2", S01)
    x3 = creer_fiche(session, p, "acme:CON-M12-4F", "-X3", S01)
    page = creer_page(session, p, "1", "Fiches", S01)
    placer(session, page, _fonction(x1, "etage", "1"), 57.5, 60)
    placer(session, page, _fonction(x2, "1", "1"), 57.5, 100)
    placer(session, page, _fonction(x3, "1", "1"), 77.5, 100)
    placer(session, page, _fonction(x1, "etage", "3"), 77.5, 140)
    return {"projet": p, "x1": x1, "x2": x2, "x3": x3, "page": page}


def _potentiel(sc, x1, borne):
    p = sc.potentiel_point(_fonction(x1, "etage", borne).points[0].id)
    return p.numero if p else None


def test_fiches_appariees(fiches, session):
    p, x1, x2, x3 = fiches["projet"], fiches["x1"], fiches["x2"], fiches["x3"]
    sc = calculer_schema(session, p)
    assert _potentiel(sc, x1, "1") != _potentiel(sc, x1, "3")
    with pytest.raises(ErreurDepot, match="n'est pas une fiche femelle"):
        apparier_fiches(session, x3, x2)
    with pytest.raises(ErreurDepot, match="elle-même"):
        apparier_fiches(session, x2, x2)
    with pytest.raises(ErreurDepot, match="n'est pas une fiche"):
        apparier_fiches(session, x2, x1)
    apparier_fiches(session, x2, x3)
    assert (contre_fiche(x2), contre_fiche(x3), role_appariement(x2), role_appariement(x3)) == (x3, x2, "male", "femelle")
    sc = calculer_schema(session, p)
    assert _potentiel(sc, x1, "1") == _potentiel(sc, x1, "3")  # broches de même numéro : même potentiel
    assert not [c for c in sc.constats if c.regle.startswith("fiche.appariement")]
    # Le plan de fiche les montre ensemble : côté extérieur la fiche mâle, côté intérieur la fiche femelle.
    for fiche in (x2, x3):
        x = lire_fiche(session, fiche, sc)
        assert x["nb_broches"] == 4 and x["broches"][0]["designations"] == ["=A1+S01-X2:1", "=A1+S01-X3:1"]
        assert x["broches"][0]["type"] == "paire" and x["broches"][0]["exterieur"] == ["=A1+S01-X1:1"]
        assert x["broches"][0]["interieur"] == ["=A1+S01-X1:3"]
    assert lire_fiche(session, x2, sc)["appariee"]["repere"] == "=A1+S01-X3"
    # Une fiche femelle ne s'apparie qu'à une fiche mâle.
    x4 = creer_fiche(session, p, "acme:CON-M12-4M", "-X4", S01)
    with pytest.raises(ErreurDepot, match="déjà appariée"):
        apparier_fiches(session, x4, x3)
    assert desapparier_fiche(session, x3) is x2 and x2.fiche_appariee is None
    assert _potentiel(calculer_schema(session, p), x1, "1") != _potentiel(calculer_schema(session, p), x1, "3")


def test_controles_d_appariement(fiches, session):
    p, x2 = fiches["projet"], fiches["x2"]
    x5 = creer_fiche(session, p, identifiant="-X5", structure=S01)
    from tableau.db.depot_fiches import ajouter_broches

    ajouter_broches(session, x5, "femelle", 2)
    apparier_fiches(session, x2, x5)
    c = controler_appariement(x2)
    assert [(x.regle, x.objet) for x in c] == [("fiche.appariement_incomplet", "=A1+S01-X2")]
    assert "=A1+S01-X2:3" in c[0].message and "=A1+S01-X2:4" in c[0].message
    # Une broche mâle ajoutée à la fiche femelle rend l'appariement invalide (erreur, vérifiable en ligne).
    ajouter_broches(session, x5, "male", 1, debut=9)
    regles = [x.regle for x in constats_locaux(session, p, [x2], [])]
    assert "fiche.appariement" in regles


def test_plan_de_fiche_des_fiches_appariees(fiches, session):
    from tableau.exports.contexte import contexte

    apparier_fiches(session, fiches["x2"], fiches["x3"])
    ctx = contexte(session, fiches["projet"], "schema")
    assert {f["fiche"]: f["fiche_appariee"] for f in ctx["fiches"]} == {"=A1+S01-X2": "=A1+S01-X3", "=A1+S01-X3": "=A1+S01-X2"}
    broches = [b for b in ctx["broches"]]
    assert {b["fiche"] for b in broches} == {"=A1+S01-X2"} and len(broches) == 4  # la femelle sous la mâle
    assert broches[0]["designations"] == "=A1+S01-X2:1, =A1+S01-X3:1" and broches[0]["interieur"] == "=A1+S01-X1:3"


# --- instantané, XML, macros --------------------------------------------------------------------------


def test_instantane_et_xml(fiches, session):
    from tableau.db.depot_xml import importer_xml
    from tableau.exports.xml_projet import exporter_xml

    p, x2, x3 = fiches["projet"], fiches["x2"], fiches["x3"]
    k1 = ajouter_appareil(session, p, "-K1", S01, "volta:RL-24-1W")
    page2 = creer_page(session, p, "2", "Relais", S01)
    vue = creer_page(session, p, "3", "Vue", S01, type_="vue_ensemble")
    placer(session, fiches["page"], _fonction(k1, "bobine"), 150, 50)
    placer(session, page2, _fonction(k1, "bobine"), 150, 50, type_representation="paire")
    poser_vue_ensemble(session, k1, vue)
    avant = instantane(session, p)
    apparier_fiches(session, x2, x3)
    apres = instantane(session, p)
    def appareil(i, repere):
        return next(a for a in i["appareils"] if a["repere"] == repere)

    assert "fiche_appariee" not in appareil(avant, "=A1+S01-X2")
    assert appareil(apres, "=A1+S01-X2")["fiche_appariee"] == "=A1+S01-X3"
    assert any(x.endswith("/paire") for x in apres["pages"]["=A1+S01/2"]["placements_rendu"])

    xml = exporter_xml(session, p).decode("utf-8")
    assert 'type-representation="paire"' in xml and 'type-representation="vue_ensemble"' in xml and "fiche-appariee=" in xml
    assert importer_xml(session, xml, "COPIE")["ecrit"]
    from tableau.db.depot import profil_par_code
    from tableau.db.depot_projets import projet_par_code

    q = projet_par_code(session, profil_par_code(session, "demo"), "COPIE")
    ap = {a.identifiant: a for a in q.appareils}
    assert ap["-X2"].fiche_appariee is ap["-X3"]
    reps = sorted(type_representation(r) for r in _fonction(ap["-K1"], "bobine").representations)
    assert reps == ["paire", "principale", "vue_ensemble"]
    assert exporter_xml(session, q).decode("utf-8").count("type-representation") == xml.count("type-representation")


def test_macro_renvoi_de_paire_et_fiches_appariees(session, copie_demo):
    from tableau.db.depot_macros import creer_macro, ecrire_macro, inserer_macro

    from .test_macros import _recharger

    profil = charger_demo(session, copie_demo)
    p = creer_projet(session, "demo", "P1", "Projet un")
    page = creer_page(session, p, "1", "Source", S01)
    k1 = ajouter_appareil(session, p, "-K1", S01, "volta:RL-24-1W")
    placer(session, page, _fonction(k1, "bobine"), 50, 50)
    placer(session, page, _fonction(k1, "bobine"), 80, 50, type_representation="paire")
    x2 = creer_fiche(session, p, "acme:CON-M12-4M", "-X2", S01)
    x3 = creer_fiche(session, p, "acme:CON-M12-4F", "-X3", S01)
    apparier_fiches(session, x2, x3)
    placer(session, page, _fonction(x2, "1", "1"), 110, 50)
    placer(session, page, _fonction(x3, "1", "1"), 110, 70)
    m = creer_macro(session, page, "paire-fiches", (40, 40, 130, 100))
    v = m["variantes"][0]
    assert [x.get("paire", False) for x in v["placements"] if x["appareil"] == "-K1"] == [False, True]
    assert next(a for a in m["appareils"] if a["identifiant"] == "-X2")["fiche_appariee"] == "-X3"
    ecrire_macro(copie_demo / "bibliotheque" / "macros" / "copies.yaml", m)
    _recharger(session, profil, copie_demo)
    p2 = creer_page(session, p, "2", "Copie", S01)
    r = inserer_macro(session, p2, "paire-fiches", 40, 40)
    nouveaux = {a.identifiant: a for a in r.appareils}
    k = next(a for a in r.appareils if a.identifiant.startswith("-K"))
    assert sorted(type_representation(x) for x in _fonction(k, "bobine").representations) == ["paire", "principale"]
    males = [a for a in nouveaux.values() if a.fiche_appariee is not None]
    assert len(males) == 1 and males[0].fiche_appariee in nouveaux.values()


# --- CLI et API -------------------------------------------------------------------------------------


def test_cli(tmp_path, capsys):
    from .conftest import PROFIL_DEMO

    db = ["--db", f"sqlite:///{tmp_path / 'c.db'}", "--acteur", "moi"]
    assert main([*db, "db", "migrer"]) == 0
    assert main([*db, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    for s in ("=A1", "+S01"):
        assert main([*db, "structure", "ajouter", "demo", "P1", s]) == 0
    assert main([*db, "appareil", "ajouter", "demo", "P1", "--structure", S01, "--identifiant=-K1", "--article", "volta:RL-24-1W"]) == 0
    for numero, type_ in (("1", "multipolaire"), ("2", "multipolaire"), ("3", "vue_ensemble")):
        assert main([*db, "page", "ajouter", "demo", "P1", numero, "--structure", S01, "--type", type_]) == 0
    assert main([*db, "symbole", "placer", "demo", "P1", "=A1+S01/1", "50", "50", "--fonction", "bobine", "--", "-K1"]) == 0
    assert main([*db, "symbole", "placer", "demo", "P1", "=A1+S01/2", "50", "50", "--fonction", "bobine", "--paire", "--", "-K1"]) == 0
    assert "renvoi de paire" in capsys.readouterr().out
    assert main([*db, "appareil", "vue-ensemble", "demo", "P1", "=A1+S01/3", "--pas", "10", "--", "-K1"]) == 0
    assert "A1 A2 11 12 14" in capsys.readouterr().out
    assert main([*db, "appareil", "representations", "demo", "P1", "--", "-K1"]) == 0
    sortie = capsys.readouterr().out
    assert "renvoi de paire" in sortie and "vue d'ensemble" in sortie and "/1." in sortie
    assert main([*db, "symbole", "representation", "demo", "P1", "=A1+S01/2", "principale", "--fonction", "bobine", "--", "-K1"]) == 0
    assert "représentation principale" in capsys.readouterr().out
    # Deux représentations principales : refusé à la saisie par le schéma « etude » (vérification en ligne).
    assert main([*db, "projet", "schema-controle", "demo", "P1", "etude"]) == 0
    assert main([*db, "symbole", "representation", "demo", "P1", "=A1+S01/2", "paire", "--fonction", "bobine", "--", "-K1"]) == 0
    assert main([*db, "symbole", "placer", "demo", "P1", "=A1+S01/2", "100", "50", "--fonction", "bobine", "--", "-K1"]) == 1
    sortie = capsys.readouterr()
    assert "2 fois en représentation principale" in sortie.out + sortie.err
    assert main([*db, "fiche", "ajouter", "demo", "P1", "acme:CON-M12-4M", "--structure", S01, "--identifiant=-X2"]) == 0
    assert main([*db, "fiche", "ajouter", "demo", "P1", "acme:CON-M12-4F", "--structure", S01, "--identifiant=-X3"]) == 0
    assert main([*db, "fiche", "apparier", "demo", "P1", "--", "-X2", "-X3"]) == 0
    assert main([*db, "fiche", "montrer", "demo", "P1", "--", "-X3"]) == 0
    assert "appariée (femelle) à =A1+S01-X2" in capsys.readouterr().out
    assert main([*db, "fiche", "apparier", "demo", "P1", "--retirer", "--", "-X3"]) == 0
    assert "plus appariée à =A1+S01-X2" in capsys.readouterr().out


def test_api(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session
    
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        p = _projet(s)
        k1 = ajouter_appareil(s, p, "-K1", S01, "volta:RL-24-1W")
        x2 = creer_fiche(s, p, "acme:CON-M12-4M", "-X2", S01)
        x3 = creer_fiche(s, p, "acme:CON-M12-4F", "-X3", S01)
        p1 = creer_page(s, p, "1", "Commande", S01)
        p2 = creer_page(s, p, "2", "Signalisation", S01)
        vue = creer_page(s, p, "3", "Vue", S01, type_="vue_ensemble")
        ids = {k: str(v.id) for k, v in {"projet": p, "k1": k1, "bobine": _fonction(k1, "bobine"), "x2": x2, "x3": x3,
                                          "p1": p1, "p2": p2, "vue": vue}.items()}
        s.commit()
    c = TestClient(creer_app(url, acteur="moi", ecriture=True))
    assert c.post(f"/pages/{ids['p1']}/placements", json={"fonction": ids["bobine"], "x": 50, "y": 50}).status_code == 200
    r = c.post(f"/pages/{ids['p2']}/placements", json={"fonction": ids["bobine"], "x": 50, "y": 50, "type_representation": "paire"})
    assert r.status_code == 200
    paire = r.json()["id"]
    assert c.post(f"/pages/{ids['vue']}/placements", json={"fonction": ids["bobine"], "x": 50, "y": 50,
                                                           "type_representation": "paire"}).status_code == 422
    b = c.post(f"/pages/{ids['vue']}/vue_ensemble", json={"appareil": ids["k1"], "x": 40, "y": 100})
    assert b.status_code == 200
    x = c.get(f"/appareils/{ids['k1']}/representations").json()
    bobine = next(f for f in x["fonctions"] if f["nom"] == "bobine")
    assert sorted(r["representation"] for r in bobine["representations"]) == ["paire", "principale", "vue_ensemble"]
    assert next(r for r in bobine["representations"] if r["representation"] == "paire")["renvois"]
    schema = c.get(f"/projets/{ids['projet']}/schema").json()
    placements = [pl for ap in schema["appareils"] for f in ap["fonctions"] for pl in f["placements"]]
    assert {pl.get("representation") for pl in placements} == {None, "paire", "vue_ensemble"}
    assert c.patch(f"/placements/{paire}", json={"type_representation": "principale"}).status_code == 200
    assert c.patch(f"/placements/{paire}", json={"type_representation": "paire"}).status_code == 200
    assert 'data-representation="paire"' in c.get(f"/pages/{ids['p2']}.svg").text
    assert c.post(f"/appareils/{ids['x3']}/apparier", json={"femelle": ids["x2"]}).status_code == 422
    assert c.post(f"/appareils/{ids['x2']}/apparier", json={"femelle": ids["x3"]}).status_code == 200
    assert c.get(f"/appareils/{ids['x3']}/fiche").json()["appariee"]["id"] == ids["x2"]
    assert c.delete(f"/appareils/{ids['x2']}/apparier").status_code == 200
    assert c.get(f"/appareils/{ids['x3']}/fiche").json()["appariee"] is None
