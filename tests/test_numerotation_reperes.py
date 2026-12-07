"""Numérotation automatique des repères d'appareil (« Betriebsmittel nummerieren » d'EPLAN) et
navigateurs des câbles, des fiches et des potentiels."""

from __future__ import annotations

import copy

import pytest

from tableau.db.depot import ErreurDepot
from tableau.db.depot_projets import ajouter_appareil, modifier_appareil
from tableau.db.depot_reperes import numeroter_reperes, ordre_de_lecture
from tableau.db.depot_schemas import placer, potentiels_du_projet
from tableau.standard.moteur import verifier_profil

from .test_schemas import S01, _fonction, _schema, projet_demo


@pytest.fixture
def projet(session):
    return projet_demo(session)


def _regle(projet, **numerotation):
    """Change en mémoire la règle de numérotation du standard (publié, donc figé en base)."""
    from sqlalchemy.orm.attributes import set_committed_value

    vs = projet.version_standard
    contenu = copy.deepcopy(vs.contenu)
    contenu["standard"].setdefault("numerotation_reperes", {}).update(numerotation)
    set_committed_value(vs, "contenu", contenu)


def _syntaxe(projet, syntaxe):
    from sqlalchemy.orm.attributes import set_committed_value

    vs = projet.version_standard
    contenu = copy.deepcopy(vs.contenu)
    contenu["standard"]["reperage"]["syntaxe_produit"] = syntaxe
    contenu["standard"]["reperage"]["exemples_valides"] = []
    contenu["standard"]["reperage"]["exemples_invalides"] = []
    set_committed_value(vs, "contenu", contenu)


def _automatiques(projet):
    """Tous les repères deviennent automatiques (comme posés par une macro ou proposés)."""
    for ap in projet.appareils:
        ap.repere_manuel = False


# --- marque « posé à la main » ------------------------------------------------------------


def test_repere_saisi_est_manuel_propose_ne_l_est_pas(session, projet):
    saisi = ajouter_appareil(session, projet, identifiant="-K9", structure=S01, article="volta:RL-24-1W")
    propose = ajouter_appareil(session, projet, structure=S01, article="volta:RL-24-1W")
    assert saisi.repere_manuel is True and propose.repere_manuel is False
    modifier_appareil(session, propose, identifiant="-K8")
    assert propose.repere_manuel is True


def test_les_repere_manuels_sont_conserves(session, projet):
    _schema(session, projet)
    r = numeroter_reperes(session, projet, mode="tout", simuler=True)
    assert r.changements == [] and sorted(r.conserves) == ["=A1+S01-G1", "=A1+S01-K1", "=A1+S01-X1"]


# --- ordre de lecture ---------------------------------------------------------------------


def test_ordre_de_lecture_suit_les_pages_puis_y_puis_x(session, projet):
    s = _schema(session, projet)
    ordre = ordre_de_lecture(session, projet)
    cles = {ap.identifiant: ordre[ap.id] for ap in projet.appareils}
    assert cles["-G1"] == (0, 40.0, 30.0) and cles["-K1"] == (0, 80.0, 30.0) and cles["-X1"] == (0, 80.0, 97.5)
    assert s["p21"] is not None


def test_numerotation_dans_l_ordre_de_lecture(session, projet):
    _schema(session, projet)
    _automatiques(projet)
    r = numeroter_reperes(session, projet, mode="tout")
    # -G1 est au-dessus : il garde G1 ; -K1 puis -X1 reçoivent K1 et X1, chacun dans sa lettre.
    assert [(c.avant, c.apres) for c in r.changements] == []
    assert sorted(a.repere for a in projet.appareils) == ["=A1+S01-G1", "=A1+S01-K1", "=A1+S01-X1"]

    # Un second relais placé plus haut que -K1 prend K1, et -K1 devient K2.
    k = ajouter_appareil(session, projet, identifiant="-K7", structure=S01, article="volta:RL-24-1W", manuel=False)
    placer(session, s_p21(session, projet), _fonction(projet, "-K7", "bobine"), 60, 20)
    r = numeroter_reperes(session, projet, mode="tout")
    assert {c.avant: c.apres for c in r.changements} == {"=A1+S01-K7": "=A1+S01-K1", "=A1+S01-K1": "=A1+S01-K2"}
    assert k.identifiant == "-K1" and k.repere_manuel is False


def s_p21(session, projet):
    from tableau.db.depot_schemas import page_par_nom

    return page_par_nom(session, projet, "21")


# --- modes, portée et conservation ---------------------------------------------------------


def test_mode_manquants_ne_touche_que_les_repères_a_attribuer(session, projet):
    _schema(session, projet)
    _automatiques(projet)
    # Un repère hors syntaxe, comme en laisse une reprise (la saisie, elle, le refuse).
    hors = ajouter_appareil(session, projet, identifiant="-K9", structure=S01, manuel=False, article="volta:RL-24-1W")
    hors.identifiant = "-K"
    session.flush()
    r = numeroter_reperes(session, projet, mode="manquants")
    assert [(c.avant, c.apres) for c in r.changements] == [("=A1+S01-K", "=A1+S01-K2")]
    assert hors.identifiant == "-K2"
    # Les autres n'ont pas bougé : le mode « manquants » est idempotent.
    assert numeroter_reperes(session, projet, mode="manquants").changements == []


def test_mode_manquants_defait_les_doublons(session, projet):
    _schema(session, projet)
    _automatiques(projet)
    double = ajouter_appareil(session, projet, identifiant="-K9", structure=S01, manuel=False, article="volta:RL-24-1W")
    double.identifiant = "-K1"  # doublon, comme après un copier-coller
    session.flush()
    r = numeroter_reperes(session, projet, mode="manquants")
    assert [c.apres for c in r.changements] == ["=A1+S01-K2"]
    assert sorted(a.repere for a in projet.appareils) == ["=A1+S01-G1", "=A1+S01-K1", "=A1+S01-K2", "=A1+S01-X1"]


def test_compteur_par_structure_et_portee(session, projet):
    _schema(session, projet)
    _automatiques(projet)
    a = ajouter_appareil(session, projet, identifiant="-K5", structure="=A1+S02", article="volta:RL-24-1W", manuel=False)
    numeroter_reperes(session, projet, mode="tout")
    # Compteur par structure : le relais de +S02 repart à 1, sans gêner celui de +S01.
    assert a.repere == "=A1+S02-K1"


def test_filtre_de_structure(session, projet):
    _schema(session, projet)
    _automatiques(projet)
    a = ajouter_appareil(session, projet, identifiant="-K5", structure="=A1+S02", article="volta:RL-24-1W", manuel=False)
    r = numeroter_reperes(session, projet, structure="+S01", mode="tout")
    assert a.identifiant == "-K5" and r.structure == "+S01"
    assert all(c.structure == "=A1+S01" for c in r.changements)


def test_lettre_exclue_et_conserver_manuels(session, projet):
    _schema(session, projet)
    _automatiques(projet)
    _regle(projet, exclure_lettres=["X"])
    ajouter_appareil(session, projet, identifiant="-X7", structure=S01, manuel=False)
    r = numeroter_reperes(session, projet, mode="tout")
    assert "=A1+S01-X7" in r.conserves and all("X" not in c.apres for c in r.changements)

    _regle(projet, exclure_lettres=[], conserver_manuels=False)
    ap = next(a for a in projet.appareils if a.identifiant == "-X7")
    ap.repere_manuel = True
    r = numeroter_reperes(session, projet, mode="tout")
    assert ("=A1+S01-X7", "=A1+S01-X2") in [(c.avant, c.apres) for c in r.changements]


def test_ordre_lecture_un_seul_compteur_sur_le_projet(session, projet):
    _schema(session, projet)
    _automatiques(projet)
    _regle(projet, ordre="lecture")
    ajouter_appareil(session, projet, identifiant="-K5", structure="=A1+S02", article="volta:RL-24-1W", manuel=False)
    numeroter_reperes(session, projet, mode="tout")
    assert sorted(a.repere for a in projet.appareils) == ["=A1+S01-G1", "=A1+S01-K1", "=A1+S01-X1", "=A1+S02-K2"]


def test_ordre_page_avec_folio_dans_la_syntaxe(session, projet):
    s = _schema(session, projet)
    _automatiques(projet)
    _syntaxe(projet, "-{blatt}{lettre}{n}")
    _regle(projet, ordre="page")
    placer(session, s["p22"], _fonction(projet, "-X1", designation="2"), 60, 40)
    numeroter_reperes(session, projet, mode="tout")
    # Chaque repère porte le folio de sa première page ; le compteur repart par page.
    assert sorted(a.repere for a in projet.appareils) == ["=A1+S01-21G1", "=A1+S01-21K1", "=A1+S01-21X1"]


# --- simulation, rapport et répercussion ----------------------------------------------------


def test_simulation_n_ecrit_rien(session, projet):
    _schema(session, projet)
    _automatiques(projet)
    ajouter_appareil(session, projet, identifiant="-K7", structure=S01, article="volta:RL-24-1W", manuel=False)
    r = numeroter_reperes(session, projet, mode="tout", simuler=True)
    assert r.simulation and r.changements
    assert {a.identifiant for a in projet.appareils} == {"-G1", "-K1", "-X1", "-K7"}
    applique = numeroter_reperes(session, projet, mode="tout")
    assert [(c.avant, c.apres) for c in applique.changements] == [(c.avant, c.apres) for c in r.changements]


def test_le_repere_des_fonctions_suit(session, projet):
    """Le repère d'une borne est calculé depuis celui de son bornier : il suit la renumérotation."""
    s = _schema(session, projet)
    _automatiques(projet)
    autre = ajouter_appareil(session, projet, identifiant="-X9", structure=S01, manuel=False,
                             definition="definition_bornier")
    placer(session, s["p21"], autre.fonctions[0], 60, 20)  # plus haut que -X1 : il prend X1
    numeroter_reperes(session, projet, mode="tout")
    x1 = next(a for a in projet.appareils if any(f.type == "borne" for f in a.fonctions))
    assert autre.identifiant == "-X1" and x1.identifiant == "-X2"
    assert [f.repere for f in x1.fonctions if f.type == "borne"] == [f"=A1+S01-X2:{i}" for i in range(1, 5)]


def test_mode_inconnu_refuse(session, projet):
    with pytest.raises(ErreurDepot):
        numeroter_reperes(session, projet, mode="autre")


def test_rapport_en_dict(session, projet):
    _schema(session, projet)
    _automatiques(projet)
    d = numeroter_reperes(session, projet, mode="tout", simuler=True).en_dict()
    assert d["mode"] == "tout" and d["ordre"] == "structure" and d["simulation"] is True
    assert isinstance(d["changements"], list) and isinstance(d["conserves"], list)


def test_le_standard_controle_la_regle(profil_demo):
    assert [c for c in verifier_profil(profil_demo.profil) if c.regle.startswith("numerotation_reperes")] == []
    profil = profil_demo.profil.model_copy(deep=True)
    standard = profil.standard.model_copy(update={
        "numerotation_reperes": profil.standard.numerotation_reperes.model_copy(update={"ordre": "page", "exclure_lettres": ["ZZ"]})})
    constats = verifier_profil(profil.model_copy(update={"standard": standard}))
    regles = {c.regle for c in constats}
    assert "numerotation_reperes.ordre" in regles and "numerotation_reperes.lettre" in regles


# --- navigateur des potentiels ---------------------------------------------------------------


def test_navigateur_des_potentiels(session, projet):
    from tableau.db.depot_schemas import definir_potentiel

    s = _schema(session, projet)
    definir_potentiel(session, s["p21"], 35, 60, tension="+24VDC", nature="DC", role="plus", section=1)
    potentiels = potentiels_du_projet(session, projet)
    plus = next(p for p in potentiels if "+24VDC" in (p["nom"] or ""))
    assert [b["designation"] for b in plus["bornes"]] == ["=A1+S01-G1:+", "=A1+S01-K1:A1", "=A1+S01-X1:1", "=A1+S01-K1:11"]
    # Le potentiel traverse l'interruption : ses deux pages sont listées, dans l'ordre du projet.
    assert [x["nom_page"] for x in plus["pages"]] == ["=A1+S01&EFS/21", "=A1+S01&EFS/22"]
    assert [d["nom_page"] for d in plus["definitions"]] == ["=A1+S01&EFS/21"]
    assert plus["nature"] == "DC" and plus["role"] == "plus" and plus["section"] == 1
    assert all(b["page"] for b in plus["bornes"])


# --- cohérence avec les macros insérées --------------------------------------------------------


def test_les_macros_inserees_suivent_la_renumerotation(session):
    """Un repère posé par une macro n'est pas « posé à la main » : la numérotation le reprend, et le
    lien de l'insertion garde le bon repère (il désigne l'appareil par son identifiant dans la macro)."""
    from tableau.db.depot_macros import (
        actualiser_insertion,
        etat_insertion,
        inserer_macro,
        insertions,
    )
    from tableau.db.depot_projets import creer_projet
    from tableau.db.depot_schemas import creer_page

    from .test_projets import charger_demo


    charger_demo(session)
    projet = creer_projet(session, "demo", "P1", "Projet un")
    page = creer_page(session, projet, "1", "Départs", S01)
    inserer_macro(session, page, "depart-relais", 50, 40)
    assert all(ap.repere_manuel is False for ap in projet.appareils)

    # Un relais saisi à la main porte déjà -K1 : il le garde, celui de la macro devient -K2.
    k = ajouter_appareil(session, projet, identifiant="-K1", structure=S01, article="volta:RL-24-1W")
    placer(session, page, next(f for f in k.fonctions if f.nom == "bobine"), 50, 10)
    r = numeroter_reperes(session, projet, mode="tout")
    assert ("=A1+S01-K1", "=A1+S01-K2") in [(c.avant, c.apres) for c in r.changements]
    assert k.identifiant == "-K1" and k.repere_manuel is True  # saisi : conservé

    ins = insertions(session, projet)[0]
    assert sorted(e["repere"] for e in ins.appareils) == sorted(
        a.repere for a in projet.appareils if a is not k)
    # L'insertion reste à jour et s'actualise sans perdre les repères renumérotés.
    assert etat_insertion(session, ins) == "a_jour"
    rapport = actualiser_insertion(session, ins, forcer=True)
    assert "=A1+S01-K2" in rapport.conserves


# --- API et ligne de commande -------------------------------------------------------------------


@pytest.fixture
def base(fabrique, url_base):
    """Base SQLite avec le projet de démonstration et son schéma, pour l'API et la CLI."""
    from tableau.db.base import ouvrir_session
    
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        p = projet_demo(s)
        _schema(s, p)
        _automatiques(p)
        s.commit()
        return url, str(p.id)


def test_api_numeroter_reperes_et_navigateurs(base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app

    url, projet = base
    lecture = TestClient(creer_app(url))
    assert lecture.post(f"/projets/{projet}/numeroter-reperes", json={}).status_code == 403

    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    # Aperçu : rien n'est écrit.
    apercu = c.post(f"/projets/{projet}/numeroter-reperes", json={"mode": "tout", "simuler": True}).json()
    assert apercu["simulation"] is True and apercu["ordre"] == "structure"
    assert c.post(f"/projets/{projet}/numeroter-reperes", json={"mode": "rien"}).status_code == 422
    applique = c.post(f"/projets/{projet}/numeroter-reperes", json={"mode": "tout"}).json()
    assert applique["simulation"] is False and applique["changements"] == apercu["changements"]

    # Navigateur des potentiels.
    potentiels = c.get(f"/projets/{projet}/potentiels").json()
    assert [p["nom"] for p in potentiels] and all("bornes" in p and "pages" in p for p in potentiels)
    assert any(p["pages"] for p in potentiels)
    # Navigateurs de câbles et de fiches (projet sans câble ni fiche : listes vides, mais servies).
    assert c.get(f"/projets/{projet}/cables").json() == [] and c.get(f"/projets/{projet}/fiches").json() == []
    assert c.get("/projets/inconnu/potentiels").status_code == 404


def test_cli_appareil_numeroter(base, capsys):
    from tableau.cli import main

    url, _ = base
    db = ["--db", url, "--acteur", "DR"]
    assert main([*db, "appareil", "numeroter", "demo", "P1", "--simuler"]) == 0
    sortie = capsys.readouterr().out
    assert "simulation" in sortie and "conservé(s)" in sortie
    assert main([*db, "appareil", "numeroter", "demo", "P1", "--manquants"]) == 0
    assert "appliqué" in capsys.readouterr().out
