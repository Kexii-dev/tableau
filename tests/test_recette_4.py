"""Recette n° 4 (docs/recette-2026-11-17-n4.md) : défauts trouvés dans le navigateur et corrigés — plan DXF importé
au-dessus de la feuille (point d'insertion par défaut), refus de « créer la macro » laissé dans la console, points de
suspension dans le titre des fenêtres, S d'une boîte noire pris pour l'outil Sélection, symbole proposé d'office pas
présélectionné, points libres demandés pour une boîte d'automate, système de bus affiché par son code, textes du
serveur (Makrorand, page en double à la fusion XML) restés en français ou dans l'ancien terme."""

from __future__ import annotations

import pytest

from tableau.constats import LANGUE, texte_erreur
from tableau.db.depot import ErreurDepot
from tableau.db.depot_dxf import importer_dxf
from tableau.db.depot_projets import ajouter_appareil, creer_projet
from tableau.db.depot_schemas import ajouter_objet, creer_page, symboles_proposes
from tableau.db.depot_xml import fusionner_xml
from tableau.exports.dxf import exporter_dxf_page
from tableau.exports.xml_projet import exporter_xml

from .test_projets import charger_demo
from .test_recette_2_suites import _fonction_js, _js
from .test_schemas import S01
from .test_xml_projet import _projet, demo  # noqa: F401  (fixture de la base de démonstration)

# --- 1. import DXF : le plan revient sur la feuille ----------------------------------------------------------------


def test_import_dxf_signale_le_hors_feuille_et_editeur_part_du_bas_de_la_feuille(session):
    """Exporté par tableau puis réimporté par « Importer DXF… » avec le point d'insertion proposé (0, 0), tout le plan
    tombait au-dessus de la feuille (y du DXF vers le haut) sans que l'éditeur le dise. L'éditeur propose désormais le
    coin bas gauche de la feuille (sa hauteur), comme l'origine d'une page d'EPLAN, et dit combien d'objets sont hors
    de la feuille (`hors_feuille` du rapport)."""
    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Plan")
    page = creer_page(session, p, "1", "Plan", S01)
    ajouter_objet(session, page, "texte", 50, 60, "Commande")
    contenu = exporter_dxf_page(session, page)
    dessus = importer_dxf(session, creer_page(session, p, "2", "Dessus", S01), contenu, 0, 0, ecrire=False)
    assert dessus["hors_feuille"] == dessus["objets"] > 0
    juste = importer_dxf(session, creer_page(session, p, "3", "Juste", S01), contenu, 0, 297)
    assert juste["hors_feuille"] == 0
    corps = _fonction_js(_js(), "importerDxf")
    assert "svg()?.viewBox.baseVal.height" in corps and "valeur: String(hauteur)" in corps
    assert '...(r.hors_feuille ? [t("dxf_hors", { n: r.hors_feuille })] : [])' in corps


def test_case_miroir_suit_la_touche_m():
    """M pendant la pose d'une macro : l'aide disait « miroir oui », la case « Miroir (macro retournée) » restait
    décochée."""
    assert '$("#ma-miroir").checked = etat.macro.miroir;' in _fonction_js(_js(), "clavier")


# --- 2. créer la macro d'un bord : le refus est dit ----------------------------------------------------------------


def test_refus_de_creer_la_macro_affiche():
    """Entrée sur un bord référençant : « aucun bord de macro définissant … » n'apparaissait que dans la console
    (promesse rejetée), l'éditeur ne disait rien."""
    corps = _fonction_js(_js(), "montrerMacroCreee")
    assert "try { r = await api(chemin); } catch (e) { message(e.message, true); return; }" in corps


# --- 3. titres des fenêtres sans points de suspension ----------------------------------------------------------


def test_titre_de_saisie_sans_points_de_suspension():
    """« Créer l'article… =A1+S01-W5 », « Réglages… -W1 » : le titre reprenait le texte du bouton."""
    assert '$("#saisie-titre").textContent = titre.replace(/…/g, "");' in _fonction_js(_js(), "saisir")


# --- 4. S d'une boîte noire sélectionnée ---------------------------------------------------------------------------


def test_s_d_une_boite_noire_pose_un_symbole_dedans():
    """L'aide annonçait « boîte noire : S symbole dans la boîte », mais S, raccourci de l'outil Sélection, était lu
    avant la sélection : la fenêtre ne s'ouvrait jamais."""
    corps = _fonction_js(_js(), "clavier")
    garde = 'const symboleDansBoite = k === "s" && sel?.type === "boite_noire" && etat.outil === "selection";'
    assert garde in corps
    assert corps.index(garde) < corps.index("if (TOUCHES[k] && !symboleDansBoite)")


# --- 5. symbole proposé d'office présélectionné ---------------------------------------------------------------------


def test_symbole_propose_en_tete(session):
    """L'alimentation à deux « + » : le serveur choisissait bien `alimentation-dc-2x` quand l'éditeur n'envoyait pas
    de symbole, mais la sélection de symboles de l'éditeur présélectionnait le premier par ordre alphabétique
    (`alimentation-dc`). Le symbole proposé d'office vient en tête de la liste des symboles de la fonction."""
    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet")
    g1 = ajouter_appareil(session, p, identifiant="-G1", structure=S01, article="volta:PS-24-5")
    g2 = ajouter_appareil(session, p, identifiant="-G2", structure=S01, article="volta:PS-24-10-2X")
    codes = lambda ap: [sy.code for sy in symboles_proposes(session, ap.fonctions[0])]  # noqa: E731
    assert codes(g2)[0] == "alimentation-dc-2x" and codes(g1)[0] == "alimentation-dc"
    assert set(codes(g2)) == {"alimentation-dc", "alimentation-dc-2x", "alimentation-dc-unifilaire"}


# --- 6. boîte d'automate : pas de points libres demandés -----------------------------------------------------------


def test_boite_d_automate_sans_points_libres_demandes():
    """La pose d'une boîte d'automate demandait des « points de connexion libres » : le test `type !== "boite_automate"`
    lisait `etat.fonction`, qui ne portait pas le type de la fonction."""
    assert "type: f.type," in _fonction_js(_js(), "armerPlacement")


# --- 7. navigateur de bus : libellé du système ---------------------------------------------------------------------


def test_systeme_de_bus_affiche_par_son_libelle():
    """La colonne « Système de bus » montrait le code (`profinet`), la saisie le libellé (`PROFINET`)."""
    js = _js()
    assert 'colonne("systeme", t("systeme_bus"), (l) => libelleSystemeBus(l.systeme))' in js
    assert "texteLangue(x.libelle)" in _fonction_js(js, "libelleSystemeBus")


# --- 8. textes du serveur ------------------------------------------------------------------------------------------


def test_makrokasten_partout_en_allemand():
    """Décision 3 de la recette n° 3 : « Makrokasten », le terme d'EPLAN ; des refus disaient encore « Makrorand »,
    et « macro border » en anglais (« macro box » ailleurs)."""
    from pathlib import Path

    import tableau

    dossier = Path(tableau.__file__).parent / "textes_controles"
    assert "Makrorand" not in (dossier / "de.yaml").read_text(encoding="utf-8")
    assert "macro border" not in (dossier / "en.yaml").read_text(encoding="utf-8")


def test_page_en_double_a_la_fusion_traduite(demo):  # noqa: F811
    """« XML-Zusammenführung abgelehnt, nichts geschrieben: page =A1+S01/1 en double (déjà dans le projet) »."""
    p = _projet(demo)
    xml = exporter_xml(demo, p)
    jeton = LANGUE.set("de")
    try:
        with pytest.raises(ErreurDepot) as e:
            fusionner_xml(demo, p, xml)
        assert "doppelt (bereits im Projekt)" in texte_erreur(e.value) and "en double" not in texte_erreur(e.value)
    finally:
        LANGUE.reset(jeton)
