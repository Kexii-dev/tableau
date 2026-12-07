"""Révisions, comme dans EPLAN : indices, instantané (zones comprises), nuages de révision et marques de
modification, comparaison de deux révisions figées ou de deux projets, rapport en page, CLI et API."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from tableau.api import creer_app
from tableau.cli import main
from tableau.db.base import ouvrir_session
from tableau.db.depot import ErreurDepot
from tableau.db.depot_projets import (
    ajouter_bornes,
    figer_revision,
    modifier_appareil,
    nouvelle_revision,
    revision_par_indice,
)
from tableau.db.depot_schemas import ajouter_objet, calculer_schema, creer_page, deplacer, nom_page, placer, supprimer
from tableau.db.instantane import FORMAT, comparer, etat, instantane, lignes_diff, resume_diff
from tableau.db.nuages import fusionner, indice_en_cours, nuages_du_projet, zones_modifiees
from tableau.schemas.rendu import rendre_page, valeurs_cartouche
from tableau.standard.revision import ErreurIndice

from .conftest import PROFIL_DEMO
from .test_cables import S01, _fonction, _scene


@pytest.fixture
def scene(session):
    return _scene(session)


def _figer(session, projet, description="édition", evenement="brouillon"):
    r = nouvelle_revision(session, projet, description, evenement)
    figer_revision(session, r)
    return r


def _nuages(session, projet):
    return nuages_du_projet(session, projet)


# --- indices ---------------------------------------------------------------------------------------


def test_cycle(moteur):
    i = moteur.indices
    assert i.suivant([], "brouillon") == "0.1"
    assert i.suivant(["0.1", "0.2"], "brouillon") == "0.3"
    assert i.suivant(["0.1", "0.2"], "validation") == "1.0"
    assert i.suivant(["0.1", "1.0"], "validation") == "1.1"
    assert i.suivant(["1.0", "1.1"], "brouillon") is None
    assert i.suivant(["1.0", "1.9"], "validation") == "1.10"
    assert i.suivant(["1.0", "1.10", "1.9"], "validation") == "1.11"
    assert i.suivant(["1.3"], "refonte") == "2.0"


def test_erreurs(moteur):
    with pytest.raises(ErreurIndice):
        moteur.indices.suivant(["0.2"], "refonte")
    with pytest.raises(ErreurIndice):
        moteur.indices.lire("v1")


# --- instantané : zones et compatibilité des formats --------------------------------------------------


def test_instantane_garde_les_zones_de_chaque_page(scene, session):
    p, page = scene["projet"], scene["page"]
    etat_projet = instantane(session, p)
    assert etat_projet["format"] == FORMAT
    zones = etat_projet["pages"][nom_page(page)]["zones"]
    cles = {z.rsplit("@", 1)[0] for z in zones}
    assert f"placement|{scene['x1'].repere}|etage" in cles          # le premier étage placé
    assert f"boite_noire|{scene['b1'].repere}|capteur" in cles
    assert any(c.startswith("definition|") for c in cles)           # point de définition de potentiel
    boite = next(z for z in zones if z.startswith("boite_noire|")).rsplit("@", 1)[1]
    assert [float(v) for v in boite.split(",")][:2] == [50.0, 150.0]


def test_les_zones_ne_sont_pas_un_ecart(scene, session):
    """Les zones localisent les modifications ; elles ne sont jamais listées comme une différence."""
    p = scene["projet"]
    avant = instantane(session, p)
    deplacer(session, scene["page"].placements[0], 100, 200)
    session.flush()
    diff = comparer(avant, instantane(session, p))
    champs = [c for d in diff["modifies"] for c in d.get("champs", {})]
    assert "zones" not in champs and "placements" in champs


def test_format_plus_ancien_ne_fait_pas_de_faux_ecart(scene, session):
    """Un instantané figé d'un format antérieur n'est comparé que sur ses clés communes."""
    p = scene["projet"]
    courant = instantane(session, p)
    ancien = {**courant, "format": 5}
    ancien["pages"] = {nom: {k: v for k, v in page.items() if k not in ("zones", "cartouche", "interruptions_position")}
                       for nom, page in courant["pages"].items()}
    diff = comparer(ancien, courant)
    assert diff["modifies"] == [] and diff["ajoutes"] == [] and diff["supprimes"] == []


# --- nuages de révision -------------------------------------------------------------------------------


def test_aucun_nuage_sans_revision_figee(scene, session):
    assert _nuages(session, scene["projet"]) == {}
    nouvelle_revision(session, scene["projet"], "en cours")
    assert _nuages(session, scene["projet"]) == {}


def test_nuage_autour_d_un_objet_ajoute(scene, session):
    p, page = scene["projet"], scene["page"]
    _figer(session, p, "première", "validation")
    assert _nuages(session, p) == {}  # fraîchement figée : rien n'a bougé
    nouvelle_revision(session, p, "ajout d'un texte", "validation")
    ajouter_objet(session, page, "texte", 150, 40, "à câbler")
    session.flush()
    n = _nuages(session, p)
    assert list(n) == [page.id]
    assert n[page.id]["indice"] == "1.1" and n[page.id]["champs"] == ["objets"]
    (x0, y0, x1, y1), = n[page.id]["zones"]
    assert x0 <= 150 <= x1 and y0 <= 40 <= y1


def test_nuage_autour_d_un_objet_deplace_couvre_les_deux_positions(scene, session):
    p, page = scene["projet"], scene["page"]
    _figer(session, p)
    deplacer(session, page.placements[0], 160, 40)
    session.flush()
    (x0, y0, x1, y1), = _nuages(session, p)[page.id]["zones"]
    assert x0 < 60 and x1 > 160 and y0 < 60 and y1 > 40   # l'ancienne et la nouvelle place


def test_nuage_a_la_place_d_un_objet_supprime(scene, session):
    p, page = scene["projet"], scene["page"]
    _figer(session, p)
    supprimer(session, page.placements[-1])
    session.flush()
    (x0, _y0, x1, _y1), = _nuages(session, p)[page.id]["zones"]
    assert x0 <= 100 <= x1


def test_nuage_autour_des_representations_d_un_appareil_modifie(scene, session):
    """Une propriété d'appareil changée nuage chacune de ses représentations, comme EPLAN."""
    p, page = scene["projet"], scene["page"]
    _figer(session, p)
    modifier_appareil(session, scene["b1"], libelle="Capteur de position inductif")
    session.flush()
    n = _nuages(session, p)
    (x0, y0, _x1, _y1), = n[page.id]["zones"]
    assert (x0, y0) < (55, 155) and n[page.id]["champs"] == []  # la page elle-même n'a pas changé


def test_les_nuages_disparaissent_a_l_indice_suivant(scene, session):
    p, page = scene["projet"], scene["page"]
    _figer(session, p)
    ajouter_objet(session, page, "texte", 150, 40, "à câbler")
    session.flush()
    assert _nuages(session, p)
    _figer(session, p, "deuxième")
    assert _nuages(session, p) == {}


def test_page_ajoutee_entierement_nuagee(scene, session):
    p = scene["projet"]
    _figer(session, p)
    page2 = creer_page(session, p, "2", "Commande", S01)
    placer(session, page2, _fonction(scene["x1"], "etage", "1"), 57.5, 60)
    session.flush()
    n = _nuages(session, p)
    assert n[page2.id]["champs"] == ["page"] and len(n[page2.id]["zones"]) == 1


def test_zones_voisines_fusionnees():
    assert fusionner([(0, 0, 10, 10), (12, 0, 20, 10)]) == [(0, 0, 20, 10)]       # moins de 12 mm
    assert fusionner([(0, 0, 10, 10), (60, 0, 70, 10)]) == [(0, 0, 10, 10), (60, 0, 70, 10)]


def test_zones_sans_localisation_sur_un_instantane_ancien():
    assert zones_modifiees({"placements": []}, {"zones": ["a@0,0,1,1"]}) == []


def test_indice_en_cours(scene, session):
    p = scene["projet"]
    _figer(session, p, "première", "validation")
    assert indice_en_cours(p) == "*"        # modifié hors révision ouverte
    nouvelle_revision(session, p, "suite")  # brouillon sans indice publié (règle du standard)
    assert indice_en_cours(p) == "(1.0)"
    figer_revision(session, revision_par_indice(p))
    nouvelle_revision(session, p, "suite", "validation")
    assert indice_en_cours(p) == "1.1"


# --- rendu : nuages dans le SVG et marque de modification ---------------------------------------------


def test_nuages_dans_le_svg_et_marque_de_modification(scene, session):
    p, page = scene["projet"], scene["page"]
    _figer(session, p, "première", "validation")
    nouvelle_revision(session, p, "ajout", "validation")
    ajouter_objet(session, page, "texte", 150, 40, "à câbler")
    session.flush()
    sc = calculer_schema(session, p)
    svg = rendre_page(page, sc)
    assert 'data-type="nuage"' in svg and 'data-indice="1.1"' in svg and "<path" in svg
    assert valeurs_cartouche(page, sc)["page.modification"] == "1.1"
    assert valeurs_cartouche(page, sc)["page.modifiee"] == "oui"


def test_nuages_masques_par_le_reglage_du_projet(scene, session):
    p, page = scene["projet"], scene["page"]
    _figer(session, p)
    ajouter_objet(session, page, "texte", 150, 40, "à câbler")
    p.nuages_revision = False
    session.flush()
    sc = calculer_schema(session, p)
    assert sc.nuages == {} and 'data-type="nuage"' not in rendre_page(page, sc)
    assert valeurs_cartouche(page, sc)["page.modification"] == ""
    assert calculer_schema(session, p, nuages=True).nuages  # forcé malgré le réglage


# --- comparaison de deux états -------------------------------------------------------------------------


def test_comparer_deux_revisions_figees(scene, session):
    p = scene["projet"]
    r1 = _figer(session, p, "première", "validation")
    ajouter_bornes(session, scene["x1"], "acme:TB-2.5-GR", 2)
    session.flush()
    r2 = _figer(session, p, "deuxième", "validation")
    a, titre_a = etat(session, p, r1.indice)
    b, titre_b = etat(session, p, r2.indice)
    assert (titre_a, titre_b) == (f"P1 {r1.indice}", f"P1 {r2.indice}")
    diff = comparer(a, b)
    assert resume_diff(diff) == "0 ajout(s), 1 modification(s), 0 suppression(s)"
    ligne, = lignes_diff(diff)
    assert ligne["nature"] == "modifie" and ligne["famille"] == "appareil"
    assert ligne["objet"] == scene["x1"].repere and ligne["champ"] == "fonctions"
    assert "etage/6" in ligne["apres"] and ligne["avant"] == ""


def test_comparer_avec_l_etat_courant(scene, session):
    p = scene["projet"]
    r1 = _figer(session, p)
    ajouter_objet(session, scene["page"], "texte", 150, 40, "à câbler")
    session.flush()
    avant, _ = etat(session, p, r1.indice)
    apres, titre = etat(session, p)
    assert titre == "P1 (état courant)"
    assert [l["champ"] for l in lignes_diff(comparer(avant, apres))] == ["objets"]


def test_comparer_deux_projets(scene, session):
    from tableau.db.depot_projets import creer_projet

    p = scene["projet"]
    autre = creer_projet(session, "demo", "P2", "Projet deux")
    session.flush()
    diff = comparer(instantane(session, p), instantane(session, autre))
    objets = {d["objet"] for d in diff["supprimes"]}
    assert scene["x1"].repere in objets and f"page {nom_page(scene['page'])}" in objets
    assert any(d["objet"] == "projet" for d in diff["modifies"])


def test_etat_d_une_revision_non_figee_refuse(scene, session):
    p = scene["projet"]
    r = nouvelle_revision(session, p, "en cours")
    with pytest.raises(ErreurDepot):
        etat(session, p, r.indice)


def test_premiere_revision(scene, session):
    r = _figer(session, scene["projet"])
    assert r.diff["premiere"] and resume_diff(r.diff) == "première révision figée"
    assert lignes_diff(r.diff) == []


# --- rapport en page ------------------------------------------------------------------------------------


def test_rapport_de_comparaison(scene, session):
    from tableau.db.depot_rapports import ajouter_rapport, generer

    p = scene["projet"]
    r1 = _figer(session, p, "première", "validation")
    ajouter_objet(session, scene["page"], "texte", 150, 40, "à câbler")
    session.flush()
    rapport = ajouter_rapport(session, p, "comparaison", "900", structure="=A1&RAP")
    page, = generer(session, rapport)
    assert page.contenu["entete"] == [["Depuis la révision", r1.indice]]
    lignes = page.contenu["lignes"]
    assert any(l[0] == "modifie" and l[1] == "page" and l[3] == "objets" for l in lignes), lignes


# --- ligne de commande et API ------------------------------------------------------------------------


@pytest.fixture
def base_cli(tmp_path):
    url = f"sqlite:///{tmp_path / 'rev.db'}"
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    assert main([*db, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    assert main([*db, "structure", "ajouter", "demo", "P1", "=A1+S01"]) == 0
    assert main([*db, "appareil", "ajouter", "demo", "P1", "--structure", "=A1+S01", "--article", "volta:RL-24-1W"]) == 0
    assert main([*db, "page", "ajouter", "demo", "P1", "1", "--structure", "=A1+S01"]) == 0
    return url, db


def test_cli_nuages_et_comparaison(base_cli, capsys):
    url, db = base_cli
    assert main([*db, "revision", "creer", "demo", "P1", "Première édition", "--evenement", "validation"]) == 0
    assert main([*db, "revision", "figer", "demo", "P1"]) == 0
    capsys.readouterr()
    assert main([*db, "revision", "nuages", "demo", "P1"]) == 0
    assert "aucun nuage de révision (affichés)" in capsys.readouterr().out
    assert main([*db, "appareil", "ajouter", "demo", "P1", "--structure", "=A1+S01", "--article", "volta:PS-24-5"]) == 0
    assert main([*db, "page", "ajouter", "demo", "P1", "2", "--structure", "=A1+S01"]) == 0
    capsys.readouterr()
    assert main([*db, "revision", "nuages", "demo", "P1"]) == 0
    sortie = capsys.readouterr().out
    assert "nuage(s) de révision" in sortie and "=A1+S01/2" in sortie
    assert main([*db, "revision", "nuages", "demo", "P1", "--masquer"]) == 0
    assert "masqués" in capsys.readouterr().out
    assert main([*db, "revision", "comparer", "demo", "P1", "--de", "1.0"]) == 0
    sortie = capsys.readouterr().out
    assert "P1 1.0 → P1 (état courant)" in sortie and "ajoute    page =A1+S01/2" in sortie


def test_api_nuages_et_comparaison(fabrique, url_base):
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    from tableau.db.depot_projets import creer_projet

    with ouvrir_session(fabrique, "test") as s:
        from .test_projets import charger_demo

        charger_demo(s)
        p = creer_projet(s, "demo", "P1", "Projet un")
        page = creer_page(s, p, "1", "Alimentation", S01)
        _figer(s, p, "première", "validation")
        ajouter_objet(s, page, "texte", 150, 40, "à câbler")
        s.commit()
        projet, page_id = str(p.id), str(page.id)

    c = TestClient(creer_app(url, acteur="api", ecriture=True))
    n = c.get(f"/projets/{projet}/nuages").json()
    assert n["afficher"] and n["indice"] == "*" and n["total"] == 1
    assert n["pages"][0]["page"] == page_id and n["pages"][0]["champs"] == ["objets"]
    assert c.get(f"/projets/{projet}/schema").json()["nuages"]["total"] == 1
    assert 'data-type="nuage"' in c.get(f"/pages/{page_id}.svg").text
    assert c.post(f"/projets/{projet}/nuages", json={"afficher": False}).json()["afficher"] is False
    assert 'data-type="nuage"' not in c.get(f"/pages/{page_id}.svg").text

    r = c.get(f"/projets/{projet}/comparaison", params={"de": "1.0"}).json()
    assert r["de"] == "P1 1.0" and r["a"] == "P1 (état courant)"
    assert r["totaux"] == {"ajoutes": 0, "modifies": 1, "supprimes": 0}
    assert r["lignes"][0]["champ"] == "objets" and "à câbler" in r["lignes"][0]["apres"]
    assert c.get(f"/projets/{projet}/comparaison", params={"de": "9.9"}).status_code == 422
