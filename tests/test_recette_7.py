"""Recette n° 7 (docs/recette-2026-12-09-n7.md) : corrections relevées au navigateur."""

from __future__ import annotations

from pathlib import Path

EDITEUR = Path(__file__).resolve().parents[1] / "src" / "tableau" / "editeur" / "editeur.js"


def test_langue_memorisee_inconnue_retombe_sur_le_francais():
    # une valeur inconnue de `tableau.langue` laissait l'éditeur vide (T[langue] indéfini)
    assert 'langue: T[lireMemo("tableau.langue")] ? lireMemo("tableau.langue") : "fr"' in EDITEUR.read_text(encoding="utf-8")


def test_titre_de_vue_d_implantation_traduit():
    from tableau.constats import msg

    for langue, attendu in (("fr", "Vue : porte"), ("de", "Ansicht: Tür"), ("en", "View: door")):
        assert msg("implantation.titre_vue", vue=msg("implantation.nom_vue.porte")).texte(langue) == attendu


def test_titres_calcules_dans_chaque_langue(session):
    """Recette n° 7 : un groupe (ou un titre, une valeur d'en-tête) calculé par une expression du profil peut être donné
    par langue ; il est calculé dans la langue de sortie du PDF, et les pages générées sont nommées dans chaque langue
    du projet (arbre de l'éditeur)."""
    from tableau.db.depot_rapports import ajouter_rapport, calculer, generer
    from tableau.db.projets import LANGUE_SORTIE

    from .test_automates import _scene

    scene = _scene(session)
    p = scene["projet"]
    r = ajouter_rapport(session, p, "liste-es", "600", structure="=A1&RAP")
    pages = generer(session, r)
    noms = pages[0].nom
    assert "emplacement 0.1" in noms["fr"] and "Steckplatz 0.1" in noms["de"] and "slot 0.1" in noms["en"]
    jeton = LANGUE_SORTIE.set("de")
    try:
        assert "Steckplatz 0.1" in calculer(session, r)[0]["titre"]
    finally:
        LANGUE_SORTIE.reset(jeton)
    # Valeur d'en-tête par langue : « tout le projet » de la nomenclature.
    nomenclature = ajouter_rapport(session, p, "nomenclature", "90")
    jeton = LANGUE_SORTIE.set("en")
    try:
        assert calculer(session, nomenclature)[0]["entete"][1] == ["Structure", "entire project"]
    finally:
        LANGUE_SORTIE.reset(jeton)
    assert calculer(session, nomenclature)[0]["entete"][1] == ["Structure", "tout le projet"]


def test_expression_par_langue_controlee():
    from tableau.standard.schema import Formulaire

    f = Formulaire.model_validate({"code": "x", "type": "schema", "source": "appareils", "groupe": {"fr": "ligne.repere", "de": "ligne.identifiant"},
                                   "colonnes": [{"entete": "R", "valeur": {"fr": "ligne.repere"}}]})
    assert isinstance(f.groupe, dict) and f.colonnes[0].valeur == {"fr": "ligne.repere"}


def test_trier_par_a_un_nom_accessible():
    index = (EDITEUR.parent / "index.html").read_text(encoding="utf-8")
    assert '<select id="re-tri" data-t-label="resultats_tri">' in index


def test_refus_d_ecriture_ne_laisse_pas_non_enregistre():
    # Le serveur a répondu (refus) : « Écriture refusée » un moment, puis l'état réel ; « Non enregistré » est réservé
    # à une écriture restée sans réponse.
    js = EDITEUR.read_text(encoding="utf-8")
    assert "if (e.statut) {" in js and "enregistrement.refus = e.message;" in js
    assert 'texte = t("etat_refuse")' in js
    for texte in ('etat_refuse: "Écriture refusée"', 'etat_refuse: "Schreiben abgelehnt"', 'etat_refuse: "Write refused"'):
        assert texte in js


def test_aide_du_poids_traduite():
    from tableau.constats import msg

    js = EDITEUR.read_text(encoding="utf-8")
    assert "attribut poids" not in js and "Attributs poids" not in js and "poids attribute" not in js
    for langue in ("de", "en"):
        assert "poids" not in msg("cli.implantation.poids.sans_valeur", liste="-K1").texte(langue)
