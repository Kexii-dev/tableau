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
