"""Mode d'insertion des repères au collage (fenêtre « Einfügemodus » d'EPLAN) : ne pas modifier, numéroter, numéroter
avec marque « ? », types numérotés (« Nummerierungsformat ») et préfixe (« Bevorzugt Vorziffern nummerieren »)."""

from __future__ import annotations

import pytest

from tableau.db.depot import ErreurDepot
from tableau.db.depot_presse_papiers import coller, extraire
from tableau.db.depot_projets import ajouter_appareil, creer_projet
from tableau.db.depot_reperes import numeroter_reperes
from tableau.db.depot_schemas import creer_page, placer

from .test_numerotation_reperes import _syntaxe
from .test_schemas import DOC, S01, _fonction, _schema, projet_demo


@pytest.fixture
def projet(session):
    return projet_demo(session)


def _extrait_k1(session, projet):
    s = _schema(session, projet)
    return extraire(session, s["p21"], [s["k1"].id])


def _reperes(projet, lettre="K"):
    return sorted(a.repere for a in projet.appareils if a.identifiant.lstrip("-?").startswith(lettre))


def test_ne_pas_modifier_reprend_le_meme_appareil_dans_le_projet(session, projet):
    e = _extrait_k1(session, projet)
    autre = creer_page(session, projet, "23", "Copie", DOC)
    r = coller(session, autre, e, 30, 80, "inchanges")
    # même repère complet = même appareil (comme EPLAN) : rien n'est créé, la bobine est représentée deux fois
    assert r.appareils == [] and r.renumerotations == [] and _reperes(projet) == ["=A1+S01-K1"]
    assert len(_fonction(projet, "-K1", "bobine").placements) == 2


def test_ne_pas_modifier_dans_un_autre_projet_garde_le_repere_meme_pris(session, projet):
    e = _extrait_k1(session, projet)
    p2 = creer_projet(session, "demo", "P2", "Projet deux")
    ajouter_appareil(session, p2, identifiant="-K1", structure=S01, article="volta:RL-24-1W")
    page = creer_page(session, p2, "1", "Copie", DOC)
    r = coller(session, page, e, 30, 80, "inchanges")
    assert r.renumerotations == [] and _reperes(p2) == ["=A1+S01-K1", "=A1+S01-K1"]  # doublon, signalé par le contrôle
    # sans repère de structure propre, l'appareil prend la structure de la page
    nue = creer_page(session, p2, "2", "Sans structure", None)
    coller(session, nue, e, 30, 80, "inchanges")
    assert "-K1" in _reperes(p2)


def test_numeroter_prend_le_premier_compteur_libre(session, projet):
    e = _extrait_k1(session, projet)
    p2 = creer_projet(session, "demo", "P2", "Projet deux")
    ajouter_appareil(session, p2, identifiant="-K2", structure=S01, article="volta:RL-24-1W")
    page = creer_page(session, p2, "1", "Copie", DOC)
    # « nouveaux » garde -K1, libre ; « numeroter » le renumérote quand même, au premier compteur libre
    r = coller(session, page, e, 30, 80, "numeroter")
    assert r.renumerotations == [] and _reperes(p2) == ["=A1+S01-K1", "=A1+S01-K2"]
    r = coller(session, page, e, 60, 80, "numeroter")
    assert r.renumerotations == [("=A1+S01-K1", "=A1+S01-K3")]
    # dans le projet d'origine : -K1 pris → -K2
    r = coller(session, creer_page(session, projet, "23", "Copie", DOC), e, 30, 80, "numeroter")
    assert r.renumerotations == [("=A1+S01-K1", "=A1+S01-K2")]


def test_numeroter_avec_marque_puis_numerotation_d_ensemble(session, projet):
    e = _extrait_k1(session, projet)
    page = creer_page(session, projet, "23", "Copie", DOC)
    r = coller(session, page, e, 30, 80, "marquer")
    assert r.renumerotations == [("=A1+S01-K1", "=A1+S01-?K2")]
    marque = next(a for a in projet.appareils if a.identifiant == "-?K2")
    from tableau.db.depot_projets import moteur_projet

    lu = moteur_projet(projet).reperage.lire("-?K2")
    assert lu is not None and lu.marque and lu.lettre == "K" and lu.n == 2
    assert [c.regle for c in moteur_projet(projet).reperage.verifier("-?K2")] == ["reperage.marque"]
    # le compteur saute le repère marqué
    r = coller(session, page, e, 60, 80, "marquer")
    assert r.renumerotations == [("=A1+S01-K1", "=A1+S01-?K3")]
    # « Numéroter les repères », mode manquants : les repères marqués sont repris, la marque tombe
    n = numeroter_reperes(session, projet, mode="manquants")
    assert sorted(c.avant for c in n.changements) == ["=A1+S01-?K2", "=A1+S01-?K3"]
    assert "?" not in marque.identifiant and all("?" not in a.identifiant for a in projet.appareils)


def test_types_numerotes_et_refus(session, projet):
    e = _extrait_k1(session, projet)
    page = creer_page(session, projet, "23", "Copie", DOC)
    r = coller(session, page, e, 30, 80, "numeroter", types=["borniers", "cables"])
    assert r.renumerotations == [] and _reperes(projet) == ["=A1+S01-K1", "=A1+S01-K1"]  # appareil général : non numéroté
    with pytest.raises(ErreurDepot, match="types"):
        coller(session, page, e, 30, 80, "numeroter", types=["moteurs"])
    with pytest.raises(ErreurDepot, match="inchanges"):
        coller(session, page, e, 30, 80, "renumeroter")


def test_numeroter_le_prefixe(session, projet):
    _syntaxe(projet, "-{blatt}{lettre}{n}")
    k = ajouter_appareil(session, projet, identifiant="-3K1", structure=S01, article="volta:RL-24-1W")
    page = creer_page(session, projet, "3", "Source", DOC)
    pl = placer(session, page, next(f for f in k.fonctions if f.nom == "bobine"), 30, 80)
    e = extraire(session, page, [pl.id])
    cible = creer_page(session, projet, "4", "Copie", DOC)
    assert coller(session, cible, e, 30, 80, "numeroter", prefixe=True).renumerotations == [("=A1+S01-3K1", "=A1+S01-4K1")]
    assert coller(session, cible, e, 60, 80, "numeroter", prefixe=True).renumerotations == [("=A1+S01-3K1", "=A1+S01-5K1")]
    assert coller(session, cible, e, 90, 80, "numeroter").renumerotations == [("=A1+S01-3K1", "=A1+S01-3K2")]


def test_syntaxe_avec_folio_repere_propose_au_folio_de_la_page(session, projet):
    """Revue du 21/11 (n° 7) : avec une syntaxe qui porte le folio, un repère proposé prend celui de la page de pose
    (compteur par folio) ; sans page, refus clair (`ErreurDepot`), pas une erreur interne."""
    from tableau.db.depot_cables import creer_cable

    _syntaxe(projet, "-{blatt}{lettre}{n}")
    k = ajouter_appareil(session, projet, identifiant="-3K1", structure=S01, article="volta:RL-24-1W")
    page = creer_page(session, projet, "3", "Source", DOC)
    pl = placer(session, page, next(f for f in k.fonctions if f.nom == "bobine"), 30, 80)
    e = extraire(session, page, [pl.id])
    # collage (repère pris) : renuméroté au folio de la page de pose
    cible = creer_page(session, projet, "4", "Copie", DOC)
    assert coller(session, cible, e, 30, 80).renumerotations == [("=A1+S01-3K1", "=A1+S01-4K1")]
    assert coller(session, page, e, 60, 80).renumerotations == [("=A1+S01-3K1", "=A1+S01-3K2")]
    # création avec la page de pose : son folio ; sans page : le repère est à donner
    assert ajouter_appareil(session, projet, structure=S01, article="volta:RL-24-1W", page=cible).identifiant == "-4K2"
    with pytest.raises(ErreurDepot, match="blatt"):
        ajouter_appareil(session, projet, structure=S01, article="volta:RL-24-1W")
    with pytest.raises(ErreurDepot, match="blatt"):
        creer_cable(session, projet, "acme:CBL-5G1.5", None, S01)
