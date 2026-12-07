"""Fiches (connecteurs), comme dans EPLAN : définition de fiche et broches depuis l'article, broches
mâles, femelles et paires, potentiel traversant, contrôles, éditeur de fiche, plan de fiche, nomenclature,
API et ligne de commande (SQLite et PostgreSQL)."""

from __future__ import annotations

import pytest

from tableau.bibliotheque.controle import verifier_bibliotheque
from tableau.bibliotheque.lecture import lire_bibliotheque
from tableau.constats import Gravite
from tableau.db.depot import ErreurDepot
from tableau.db.depot_fiches import (
    ajouter_broches,
    broche_par_repere,
    broches_de,
    creer_fiche,
    definition_de_fiche,
    est_fiche,
    lire_fiche,
)
from tableau.db.depot_projets import (
    ajouter_appareil,
    ajouter_bornes,
    ajouter_fonction,
    creer_bornier,
    creer_projet,
    supprimer_appareil,
)
from tableau.db.depot_rapports import ajouter_rapport, generer
from tableau.db.depot_schemas import calculer_schema, controler_schema, creer_page, placer
from tableau.db.nomenclature import calculer

from .test_bibliotheque import _modifier
from .test_projets import charger_demo

S01 = "=A1+S01"


def _broche(ap, designation, type_=None):
    return next(f for f in broches_de(ap) if f.designation == designation and (type_ is None or f.type == type_))


def _borne(x1, designation):
    return next(f for f in x1.fonctions if f.type == "borne" and f.designation == designation)


def _scene(session):
    """Bornier -X1 (bornes 1 à 4) en haut et en bas de la page ; fiche industrielle -X2 (paires broche
    mâle/femelle) entre les deux : X1:1 (bas en (60, 70)) → X2:1 (haut (60, 100), bas (60, 115)) → X1:3
    (haut en (60, 140)). Fiche M12 -X3 sans article, broche mâle 1 et broche femelle 1 dessinées séparément :
    X1:2 (bas en (80, 70)) → X3:1 mâle (haut (80, 100)) ; X3:1 femelle (bas (100, 110)) → X1:4 (haut (100, 140))."""
    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet un")
    x1 = creer_bornier(session, p, "-X1", S01)
    ajouter_bornes(session, x1, "acme:TB-2.5-GR", 4)
    x2 = creer_fiche(session, p, "acme:CON-HD-6PE", "-X2", S01)
    x3 = creer_fiche(session, p, identifiant="-X3", structure=S01)
    ajouter_broches(session, x3, "male", 2)
    ajouter_broches(session, x3, "femelle", 2, debut=1)
    page = creer_page(session, p, "1", "Fiches", S01)
    placer(session, page, _borne(x1, "1"), 57.5, 60)
    placer(session, page, _broche(x2, "1"), 57.5, 100)
    placer(session, page, _borne(x1, "3"), 57.5, 140)
    placer(session, page, _borne(x1, "2"), 77.5, 60)
    placer(session, page, _broche(x3, "1", "broche_male"), 77.5, 100)
    placer(session, page, _broche(x3, "1", "broche_femelle"), 97.5, 100)
    placer(session, page, _borne(x1, "4"), 97.5, 140)
    return {"projet": p, "page": page, "x1": x1, "x2": x2, "x3": x3}


@pytest.fixture
def scene(session):
    return _scene(session)


def _regles(constats, prefixe="fiche."):
    return sorted((c.regle, c.objet, c.message) for c in constats if c.regle.startswith(prefixe))


# --- fiche et broches -------------------------------------------------------------------------------


def test_broches_depuis_l_article(session):
    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet un")
    x1 = creer_fiche(session, p, "acme:CON-M12-4M", structure=S01)
    assert x1.repere == "=A1+S01-X1" and est_fiche(x1)  # repère proposé par la lettre de l'article (X)
    d = definition_de_fiche(x1)
    assert d.est_principale and d.type == "definition_fiche" and [a.article.cle for a in d.articles] == ["acme:CON-M12-4M"]
    assert [(f.designation, f.type, f.est_principale, [pt.marquage for pt in f.points]) for f in broches_de(x1)] == [
        (str(i), "broche_male", False, [str(i)]) for i in range(1, 5)]
    assert _broche(x1, "3").repere == "=A1+S01-X1:3" and broche_par_repere(p, "-X1:3") is _broche(x1, "3")
    x2 = creer_fiche(session, p, "acme:CON-HD-6PE", structure=S01)
    assert x2.identifiant == "-X2"
    assert [(f.designation, f.type, [pt.point_logique for pt in f.points]) for f in broches_de(x2)][-1] == (
        "PE", "broche_paire", ["male", "femelle"])
    with pytest.raises(ErreurDepot, match="n'est pas une fiche"):
        creer_fiche(session, p, "acme:TB-2.5-GR")
    # La nomenclature compte la définition de fiche (une fois par fiche) ; les broches ne portent pas d'article.
    lignes = [(l.repere, l.article, l.quantite) for l in calculer(session, p).lignes if l.article and l.article.startswith("acme:CON")]
    assert lignes == [("=A1+S01-X1", "acme:CON-M12-4M", 1), ("=A1+S01-X2", "acme:CON-HD-6PE", 1)]
    assert not [c for c in _regles(controler_schema(session, p))]


def test_fiche_sans_article_et_broches_ajoutees(session):
    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet un")
    x = creer_fiche(session, p, structure=S01)
    assert x.identifiant == "-X1" and [(f.type, f.est_principale) for f in x.fonctions] == [("definition_fiche", True)]
    assert [f.designation for f in ajouter_broches(session, x, "male", 3)] == ["1", "2", "3"]
    assert [f.designation for f in ajouter_broches(session, x, "femelle", 3, debut=1)] == ["1", "2", "3"]  # paires mâle/femelle
    assert [f.designation for f in ajouter_broches(session, x, "paire", 1)] == ["4"]
    with pytest.raises(ErreurDepot, match="déjà présente"):
        ajouter_broches(session, x, "male", 1, debut=2)
    with pytest.raises(ErreurDepot, match="déjà présente"):
        ajouter_broches(session, x, "femelle", 1, debut=4)  # 4 est une paire
    with pytest.raises(ErreurDepot, match="type de broche"):
        ajouter_broches(session, x, "douille", 1)
    with pytest.raises(ErreurDepot, match="préciser le type"):
        broche_par_repere(p, "-X1:1")
    assert broche_par_repere(p, "-X1:1", "femelle").type == "broche_femelle"
    with pytest.raises(ErreurDepot, match="broche inconnue"):
        broche_par_repere(p, "-X1:9")
    # Un appareil vide devient une fiche : sa fonction « appareil » devient la définition de fiche.
    y = ajouter_appareil(session, p, "-X5", S01)
    ajouter_broches(session, y, "paire", 2)
    assert [(f.nom, f.type) for f in y.fonctions][0] == ("definition_fiche", "definition_fiche")
    k1 = ajouter_appareil(session, p, structure=S01, article="volta:RL-24-1W")
    with pytest.raises(ErreurDepot, match="n'est pas une fiche"):
        ajouter_broches(session, k1, "male", 1)
    supprimer_appareil(session, x)
    assert not any(a.identifiant == "-X1" for a in p.appareils)


def test_controle_des_articles_de_fiche(copie_demo, moteur):
    def casser(d):
        m12 = next(a for a in d["articles"] if a["reference"] == "CON-M12-4M")
        m12["fonctions"][0]["principale"] = False
        m12["fonctions"][1]["principale"] = True
        m12["fonctions"][2].pop("designation")
        m12["fonctions"][4]["designation"] = "3"  # deux broches mâles 3
        hd = next(a for a in d["articles"] if a["reference"] == "CON-HD-6PE")
        hd["fonctions"][2] = {"definition": "broche_male", "nom": "1m", "designation": "1"}  # paire 1 et mâle 1

    _modifier(copie_demo, "articles/fiches.yaml", casser)
    erreurs = [c.message for c in verifier_bibliotheque(lire_bibliotheque(copie_demo).bibliotheque, moteur) if c.gravite is Gravite.ERREUR]
    assert "la définition de fiche est la fonction principale de la fiche" in erreurs
    assert "broche 2 sans désignation" in erreurs
    assert erreurs.count("broche 3 en double") == 1 and "broche 1 en double" in erreurs


# --- potentiel et connexions --------------------------------------------------------------------------


def test_paire_traversante_et_moities(scene, session):
    p = scene["projet"]
    sc = calculer_schema(session, p)
    cles = {c.cle for c in sc.resultat.connexions}
    # La paire : deux connexions, un seul potentiel (comme une borne de passage) ; désignation -X2:1.
    assert {("=A1+S01-X1:1", "=A1+S01-X2:1"), ("=A1+S01-X2:1", "=A1+S01-X1:3")} <= cles
    pot = {b.designation: sc.potentiel_point(b.id).numero for b in sc.bornes.values()}
    assert pot["=A1+S01-X1:1"] == pot["=A1+S01-X2:1"] == pot["=A1+S01-X1:3"]
    # Broche mâle et broche femelle de même désignation : les deux moitiés d'une paire, même potentiel.
    assert {("=A1+S01-X1:2", "=A1+S01-X3:1"), ("=A1+S01-X3:1", "=A1+S01-X1:4")} <= cles
    assert pot["=A1+S01-X1:2"] == pot["=A1+S01-X1:4"] != pot["=A1+S01-X1:1"]
    # Pas d'image des contacts ni de renvois pour une fiche.
    assert not sc.miroirs and not sc.renvois_placement
    assert not [c for c in controler_schema(session, p) if c.regle == "schema.non_raccorde"]


def test_editeur_de_fiche(scene, session):
    x2 = lire_fiche(session, scene["x2"])
    assert (x2["repere"], x2["article"], x2["reference"]) == ("=A1+S01-X2", "acme:CON-HD-6PE", "CON-HD-6PE")
    b1 = x2["broches"][0]
    assert (b1["broche"], b1["type"], b1["exterieur"], b1["interieur"], b1["representations"]) == (
        "1", "paire", ["=A1+S01-X1:1"], ["=A1+S01-X1:3"], 1)
    assert [b["broche"] for b in x2["broches"]] == ["1", "2", "3", "4", "5", "6", "PE"]
    x3 = lire_fiche(session, scene["x3"])
    assert [(b["broche"], b["type"], b["exterieur"], b["interieur"], b["representations"]) for b in x3["broches"]] == [
        ("1", "paire", ["=A1+S01-X1:2"], ["=A1+S01-X1:4"], 2), ("2", "paire", [], [], 0)]
    assert lire_fiche(session, scene["x3"])["broches"][0]["potentiel"]


# --- contrôles ------------------------------------------------------------------------------------------


def test_constats(scene, session):
    p, page, x2 = scene["projet"], scene["page"], scene["x2"]
    regles = _regles(controler_schema(session, p))
    assert [(r, o) for r, o, _ in regles] == [("fiche.non_placee", "=A1+S01-X2"), ("fiche.non_placee", "=A1+S01-X3")]
    assert "6 broche(s) non placée(s) : 2 (paire)" in regles[0][2]
    # Représentée deux fois.
    placer(session, page, _broche(x2, "2"), 157.5, 100)
    placer(session, page, _broche(x2, "2"), 177.5, 100)
    assert ("fiche.represente_plusieurs_fois", "=A1+S01-X2:2", "broche paire représentée 2 fois") in _regles(controler_schema(session, p))
    # Broche en double (saisie à la main) et broches sans définition de fiche.
    ajouter_fonction(session, x2, "broche_male", designation="3")
    k1 = ajouter_appareil(session, p, "-K1", S01, "volta:RL-24-1W")
    ajouter_fonction(session, k1, "broche_male", designation="1")
    regles = _regles(controler_schema(session, p))
    assert ("fiche.doublon", "=A1+S01-X2", "broche 3 en double") in regles
    assert ("fiche.sans_definition", "=A1+S01-K1", "broches sans définition de fiche") in regles


def test_page_de_rapport_non_modifiable(scene, session):
    r = ajouter_rapport(session, scene["projet"], "plan-fiche", "500", structure="=A1&RAP")
    pages = generer(session, r)
    with pytest.raises(ErreurDepot, match="page de rapport"):
        placer(session, pages[0], _broche(scene["x2"], "2"), 50, 50)


# --- rapports -----------------------------------------------------------------------------------------


def test_rapports_plan_de_fiche(scene, session, tmp_path):
    import openpyxl

    from tableau.db.depot_projets import moteur_projet
    from tableau.exports.contexte import contexte_schema
    from tableau.exports.moteur import exporter
    from tableau.schemas.rendu import rendre_page

    p = scene["projet"]
    ctx = contexte_schema(session, p)
    assert [(f["fiche"], f["reference"], f["nb_broches"], f["broches_placees"], f["broches_raccordees"]) for f in ctx["fiches"]] == [
        ("=A1+S01-X2", "CON-HD-6PE", 7, 1, 1), ("=A1+S01-X3", None, 2, 1, 1)]
    assert ctx["fiches"][0]["designation"] == "Connecteur industriel 6 pôles + PE"
    b = ctx["broches"][0]
    assert (b["fiche"], b["broche"], b["type"], b["exterieur"], b["interieur"], b["represente"]) == (
        "=A1+S01-X2", "1", "paire", "=A1+S01-X1:1", "=A1+S01-X1:3", True)
    assert contexte_schema(session, p, "+S02")["fiches"] == []
    # Formulaire « plan de fiche » : une page par fiche.
    r = ajouter_rapport(session, p, "plan-fiche", "500", structure="=A1&RAP")
    pages = generer(session, r)
    assert len(pages) == 2
    svg = rendre_page(pages[0], calculer_schema(session, p))
    assert "Plan de fiche" in svg and "=A1+S01-X2" in svg and "=A1+S01-X1:3" in svg
    # Gabarit d'export.
    gabarit = next(g for g in moteur_projet(p).standard.exports if g.code == "plan-de-fiche")
    nom, contenu = exporter(gabarit, ctx, "xlsx")
    (tmp_path / nom).write_bytes(contenu)
    classeur = openpyxl.load_workbook(tmp_path / nom)
    assert nom == "Plan_fiche_P1.xlsx"
    assert [c.value for c in classeur["Broches"][2]][:5] == ["=A1+S01-X2", "1", "paire", "=A1+S01-X1:1", "=A1+S01-X1:3"]
    assert [c.value for c in classeur["Fiches"][2]][:4] == ["=A1+S01-X2", "CON-HD-6PE", "Connecteur industriel 6 pôles + PE", 7]


def test_instantane_garde_les_broches(scene, session):
    from tableau.db.instantane import instantane

    x2 = next(a for a in instantane(session, scene["projet"])["appareils"] if a["repere"] == "=A1+S01-X2")
    assert [(f["nom"], f["designation"], f["points"]) for f in x2["fonctions"]][:2] == [("fiche", None, []), ("1", "1", ["1", "1"])]


# --- API et ligne de commande --------------------------------------------------------------------------


def test_api_des_fiches(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session
    
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        sc = _scene(s)
        s.commit()
        projet, x1 = str(sc["projet"].id), str(sc["x1"].id)
    lecture = TestClient(creer_app(url))
    assert lecture.post(f"/projets/{projet}/fiches", json={}).status_code == 403
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    assert c.post(f"/projets/{projet}/fiches", json={"article": "acme:TB-2.5-GR"}).status_code == 422
    x4 = c.post(f"/projets/{projet}/fiches", json={"article": "acme:CON-M12-4F", "identifiant": "-X4", "structure": S01}).json()["id"]
    x5 = c.post(f"/projets/{projet}/fiches", json={"structure": S01}).json()["id"]
    assert len(c.post(f"/appareils/{x5}/broches", json={"type": "paire", "nombre": 3}).json()["ids"]) == 3
    assert c.post(f"/appareils/{x5}/broches", json={"type": "paire", "debut": 2}).status_code == 422
    assert c.post(f"/appareils/{x5}/broches", json={"type": "male", "nombre": "?"}).status_code == 422
    schema = c.get(f"/projets/{projet}/schema").json()
    ap = next(a for a in schema["appareils"] if a["id"] == x4)
    assert ap["fiche"] and [f["type"] for f in ap["fonctions"]] == ["definition_fiche"] + ["broche_femelle"] * 4
    assert [s["code"] for s in ap["fonctions"][1]["symboles"]] == ["broche-femelle"]
    assert not next(a for a in schema["appareils"] if a["id"] == x1)["fiche"]
    f = c.get(f"/appareils/{x4}/fiche").json()
    assert (f["repere"], [b["type"] for b in f["broches"]]) == ("=A1+S01-X4", ["femelle"] * 4)
    assert c.get(f"/appareils/{x1}/fiche").status_code == 422
    # Navigateur de fiches : repère, nombre de broches, broches non placées et pages de la fiche.
    liste = c.get(f"/projets/{projet}/fiches").json()
    assert [x["repere"] for x in liste] == ["=A1+S01-X2", "=A1+S01-X3", "=A1+S01-X4", "=A1+S01-X5"]
    x2 = next(x for x in liste if x["repere"] == "=A1+S01-X2")
    assert x2["nb_broches"] == len(x2["broches"]) and x2["nb_libres"] <= x2["nb_broches"]
    assert all("nom_page" in pg for pg in x2["pages"])
    assert next(x for x in liste if x["repere"] == "=A1+S01-X5")["pages"] == []  # fiche sans broche posée


def test_cli_des_fiches(tmp_path, capsys):
    from tableau.cli import main

    from .conftest import PROFIL_DEMO

    db = ["--db", f"sqlite:///{tmp_path / 'cli.db'}", "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    assert main([*db, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    capsys.readouterr()
    assert main([*db, "fiche", "ajouter", "demo", "P1", "acme:CON-M12-4M", "--structure", S01]) == 0
    assert "fiche =A1+S01-X1 (acme:CON-M12-4M) : broches 1 2 3 4" in capsys.readouterr().out
    assert main([*db, "fiche", "ajouter", "demo", "P1", "acme:TB-2.5-GR"]) == 1
    assert main([*db, "fiche", "ajouter", "demo", "P1", "--structure", S01, "--identifiant=-X2"]) == 0
    assert main([*db, "fiche", "broches", "demo", "P1", "--type", "paire", "--", "-X2", "3"]) == 0
    assert "=A1+S01-X2 : broches paires 1 à 3 ajoutées" in capsys.readouterr().out
    assert main([*db, "fiche", "broches", "demo", "P1", "--type", "paire", "--debut", "1", "--", "-X2", "1"]) == 1
    capsys.readouterr()
    assert main([*db, "fiche", "montrer", "demo", "P1", "--", "-X1"]) == 0
    sortie = capsys.readouterr().out
    assert "fiche =A1+S01-X1  CON-M12-4M" in sortie and "[non placée]" in sortie
    assert main([*db, "fiche", "montrer", "demo", "P1"]) == 0
    assert "fiche =A1+S01-X2" in capsys.readouterr().out
    assert main([*db, "nomenclature", "demo", "P1"]) == 0
    assert "acme:CON-M12-4M" in capsys.readouterr().out


# --- fiche et câble ---------------------------------------------------------------------------------------


def _scene_cable(session):
    """Scène des fiches, plus la broche PE de -X2 (bas en (40, 115)) reliée à la borne -X1:5 (haut en (40, 140)),
    et le câble numéroté -W2 tracé en travers, de (30, 125) à (110, 125) : il coupe X2:PE → X1:5, X2:1 → X1:3 et
    X3:1 (femelle) → X1:4."""
    from tableau.db.depot_cables import creer_cable, poser_cable

    sc = _scene(session)
    ajouter_bornes(session, sc["x1"], "acme:TB-2.5-GR", 1)
    placer(session, sc["page"], _broche(sc["x2"], "PE"), 37.5, 100)
    placer(session, sc["page"], _borne(sc["x1"], "5"), 37.5, 140)
    w2 = creer_cable(session, sc["projet"], "acme:CBL-7G0.75-NR", "-W2", S01)
    poser_cable(session, sc["page"], w2, 30, 125, 110, 125)
    return {**sc, "w2": w2}


def test_cable_raccorde_aux_broches(session):
    from tableau.db.depot_cables import affecter_conducteurs, lire_cable

    sc = _scene_cable(session)
    p, w2 = sc["projet"], sc["w2"]
    # Les connexions qui aboutissent aux broches sont coupées par le trait, comme celles vers des bornes.
    assert [(c.a.designation, c.b.designation) for c in calculer_schema(session, p).cables[w2.id].coupees] == [
        ("=A1+S01-X2:PE", "=A1+S01-X1:5"), ("=A1+S01-X2:1", "=A1+S01-X1:3"), ("=A1+S01-X3:1", "=A1+S01-X1:4")]
    # Affectation : la broche PE prend le vert-jaune ; le conducteur de même numéro que la broche d'abord (X2:1 → 1),
    # puis le premier libre dans l'ordre du trait (X3:1 → 2, le 1 étant pris).
    poses = affecter_conducteurs(session, w2)
    assert sorted((a.conducteur.designation, a.texte) for a in poses) == [
        ("1", "=A1+S01-X2:1 → =A1+S01-X1:3"), ("2", "=A1+S01-X3:1 → =A1+S01-X1:4"), ("GNYE", "=A1+S01-X2:PE → =A1+S01-X1:5")]
    x = lire_cable(session, w2)
    assert x["source"] == ["=A1+S01-X2", "=A1+S01-X3"] and x["cible"] == ["=A1+S01-X1"]
    c1 = next(c for c in x["conducteurs"] if c["designation"] == "1")["connexion"]
    assert (c1["de_fiche"], c1["de_broche"], c1["vers_fiche"], c1["vers_broche"]) == ("=A1+S01-X2", "1", None, None)
    assert not [c for c in controler_schema(session, p) if c.regle.startswith("cable.")]
    # Éditeur de fiche : câble et conducteur de chaque côté de la broche.
    b1 = lire_fiche(session, sc["x2"])["broches"][0]
    assert b1["cables"] == ["=A1+S01-W2"] and b1["raccords"] == [
        {"cote": "exterieur", "vers": "=A1+S01-X1:1", "cable": None, "conducteur": None},
        {"cote": "interieur", "vers": "=A1+S01-X1:3", "cable": "=A1+S01-W2", "conducteur": "1"}]


def test_rapports_fiche_et_cable(session, tmp_path):
    import openpyxl

    from tableau.db.depot_cables import affecter_conducteurs
    from tableau.db.depot_projets import moteur_projet
    from tableau.exports.contexte import contexte_schema
    from tableau.exports.moteur import exporter
    from tableau.schemas.rendu import rendre_page

    sc = _scene_cable(session)
    p = sc["projet"]
    affecter_conducteurs(session, sc["w2"])
    ctx = contexte_schema(session, p)
    b = next(b for b in ctx["broches"] if b["designation"] == "=A1+S01-X3:1")
    assert (b["cable"], b["conducteur"], b["cable_exterieur"], b["cable_interieur"], b["conducteur_interieur"]) == (
        "=A1+S01-W2", "=A1+S01-W2:2", None, "=A1+S01-W2", "2")
    c = next(c for c in ctx["conducteurs"] if c["conducteur"] == "GNYE")
    assert (c["de"], c["de_fiche"], c["de_broche"], c["vers"], c["vers_broche"]) == (
        "=A1+S01-X2:PE", "=A1+S01-X2", "PE", "=A1+S01-X1:5", None)
    # Plan de fiche : colonne câble ; plan de câble : colonne fiche.
    pages = generer(session, ajouter_rapport(session, p, "plan-fiche", "500", structure="=A1&RAP"))
    svg = rendre_page(pages[0], calculer_schema(session, p))
    assert "Câble" in svg and "=A1+S01-W2:1" in svg
    pages = generer(session, ajouter_rapport(session, p, "plan-cable", "510", structure="=A1&RAP"))
    svg = rendre_page(pages[0], calculer_schema(session, p))
    assert "Fiche" in svg and "=A1+S01-X2" in svg
    gabarit = next(g for g in moteur_projet(p).standard.exports if g.code == "plan-de-fiche")
    nom, contenu = exporter(gabarit, ctx, "xlsx")
    (tmp_path / nom).write_bytes(contenu)
    feuille = openpyxl.load_workbook(tmp_path / nom)["Broches"]
    entetes = [c.value for c in feuille[1]]
    ligne = next([c.value for c in r] for r in feuille.iter_rows(min_row=2) if r[0].value == "=A1+S01-X2" and r[1].value == "1")
    assert ligne[entetes.index("Câble intérieur")] == "=A1+S01-W2:1" and ligne[entetes.index("Câble extérieur")] is None
    gabarit = next(g for g in moteur_projet(p).standard.exports if g.code == "plan-de-cable")
    nom, contenu = exporter(gabarit, ctx, "xlsx")
    (tmp_path / nom).write_bytes(contenu)
    feuille = openpyxl.load_workbook(tmp_path / nom)["Conducteurs"]
    entetes = [c.value for c in feuille[1]]
    ligne = next([c.value for c in r] for r in feuille.iter_rows(min_row=2) if r[2].value == "GNYE")
    assert ligne[entetes.index("Fiche de")] == "=A1+S01-X2:PE"


def test_controles_fiche_et_cable(session):
    from tableau.db.depot_cables import affecter_conducteur, affecter_conducteurs, conducteur_par_designation, conducteurs_de

    sc = _scene_cable(session)
    p, w2 = sc["projet"], sc["w2"]
    affecter_conducteurs(session, w2)
    # Broche PE sur un conducteur qui n'est pas vert-jaune : erreur, comme une connexion PE.
    affecter_conducteur(session, conducteur_par_designation(w2, "5"), "-X2:PE", "-X1:5")
    constats = controler_schema(session, p)
    assert ("cable.pe", "=A1+S01-X2:PE → =A1+S01-X1:5") in [(c.regle, c.objet) for c in constats]
    assert next(c for c in constats if c.regle == "cable.pe").gravite is Gravite.ERREUR
    # Moins de conducteurs que de broches raccordées par le câble à une même fiche.
    for f in conducteurs_de(w2)[1:]:
        w2.fonctions.remove(f)
    session.flush()
    regles = _regles(controler_schema(session, p))
    assert ("fiche.cable_conducteurs", "=A1+S01-X2", "2 broche(s) raccordée(s) par =A1+S01-W2, qui n'a que 1 conducteur(s)") in regles
    assert not [r for r in regles if r[0] == "fiche.cable_conducteurs" and r[1] == "=A1+S01-X3"]


def test_api_et_cli_fiche_et_cable(fabrique, url_base, capsys):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.cli import main
    from tableau.db.base import ouvrir_session
    from tableau.db.depot_cables import affecter_conducteurs
    
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        sc = _scene_cable(s)
        affecter_conducteurs(s, sc["w2"])
        s.commit()
        x2 = str(sc["x2"].id)
    f = TestClient(creer_app(url)).get(f"/appareils/{x2}/fiche").json()
    assert f["broches"][0]["raccords"][1] == {"cote": "interieur", "vers": "=A1+S01-X1:3", "cable": "=A1+S01-W2", "conducteur": "1"}
    assert main(["--db", url, "fiche", "montrer", "demo", "P1", "--", "-X2"]) == 0
    assert "=A1+S01-W2:1" in capsys.readouterr().out
