"""Suites de la recette n° 3 (docs/recette-2026-11-17-n3.md) : décisions appliquées — variantes miroir E à H dérivées
de A à D comme les bibliothèques d'EPLAN, bord gardé par la macro de démonstration et « insérer aussi le bord » dit
quand il n'y en a pas, textes du serveur (cible d'un verrou, objet d'un constat de bord) au catalogue FR/DE/EN avec
accord, typographie des deux-points par langue — et points mineurs corrigés : affectation manuelle d'un bord gardée
par la mise à jour d'une macro, position d'une définition de liaison vérifiée avant la saisie, panneau Utilisateurs
(saisie gardée sur refus, « Retirer » confirmé), câble (message après ⇄, conducteur réaffecté compté une fois),
profil rechargé à côté signalé à l'éditeur ouvert."""

from __future__ import annotations

import re

import pytest

from tableau.constats import LANGUE, Constat, Gravite, deux_points, msg, traduit
from tableau.db import evenements
from tableau.db.depot_cables import affecter_conducteurs, changer_article_cable, creer_cable, poser_cable
from tableau.db.depot_macros import (
    actualiser_insertion,
    affecter_objets_bord,
    controler_bords_macro,
    inserer_macro,
    poser_bord_macro,
)
from tableau.db.depot_projets import creer_projet
from tableau.db.depot_schemas import creer_page
from tableau.db.verrous import feminin, nom_cible
from tableau.schemas.geometrie import LETTRES_VARIANTES, variantes_admises
from tableau.schemas.rendu import _contenu_miroir

from .test_cables_appareils import scene  # noqa: F401 (fixture)
from .test_macros import _modifier_macro, _recharger
from .test_projets import charger_demo
from .test_recette_2_suites import _fonction_js, _js

S01 = "=A1+S01"


@pytest.fixture
def projet(session, copie_demo):
    charger_demo(session, copie_demo)
    return creer_projet(session, "demo", "P1", "Projet un")


# --- décision 1 : variantes miroir dérivées -------------------------------------------------------------------


def test_variantes_miroir_derivees_de_a_a_d():
    """Comme EPLAN, tout symbole a ses huit variantes : sans E à H déclarées, elles sont celles de A à D en miroir ;
    une variante miroir déclarée explicitement l'emporte (la déclaration vaut telle quelle)."""
    assert variantes_admises([]) == LETTRES_VARIANTES
    assert variantes_admises(["A", "B"]) == ("A", "B", "E", "F")
    assert variantes_admises(["A", "H"]) == ("A", "H")


def test_miroir_de_la_macro_de_demonstration(session, projet):
    """La recette refusait le miroir de « Départ relais » : le disjoncteur n'admettait pas la variante E."""
    page = creer_page(session, projet, "1", "Départs", S01)
    r = inserer_macro(session, page, "depart-relais", 100, 40, miroir=True)
    assert r.miroir and len(r.appareils) == 3
    assert page.placements and all(p.miroir for p in page.placements)


def test_textes_du_symbole_gardes_lisibles_en_miroir():
    """Un texte du dessin d'un symbole retourné est retourné une seconde fois autour de son ancrage (il se lit à
    l'endroit), son alignement inversé ; le reste du dessin est retourné tel quel."""
    svg = '<svg viewBox="0 0 20 15"><line x1="0" y1="0" x2="5" y2="5"/><text x="4" y="6" font-size="3">~</text></svg>'
    contenu = _contenu_miroir(svg)
    assert '<line x1="0" y1="0" x2="5" y2="5"/>' in contenu
    assert '<text x="4" y="6" font-size="3" text-anchor="end" transform="matrix(-1 0 0 1 8 0)">~</text>' in contenu
    deja = _contenu_miroir('<svg viewBox="0 0 9 9"><text x="1" y="2" text-anchor="end" transform="rotate(90)">a</text></svg>')
    assert deja == '<g transform="matrix(-1 0 0 1 2 0)"><text x="1" y="2" text-anchor="start" transform="rotate(90)">a</text></g>'


# --- décision 2 : bord de macro -----------------------------------------------------------------------------------


def test_bord_de_la_macro_de_demonstration_et_macro_sans_bord(session, projet):
    page = creer_page(session, projet, "1", "Départs", S01)
    r = inserer_macro(session, page, "depart-relais", 100, 40, bord=True)
    (b,) = page.bords_macro
    assert (b.nom, b.variante, b.usage) == ("depart-relais", "A", "referencant") and not r.avertissements
    # Une macro sans bord gardé : la case n'est pas ignorée en silence.
    page2 = creer_page(session, projet, "2", "Fiche", S01)
    r = inserer_macro(session, page2, "fiche-m12", 100, 40, bord=True)
    assert page2.bords_macro == []
    assert r.avertissements == ["macro « Raccordement par fiche M12 » (fiche-m12) sans bord gardé : aucun bord de macro inséré"]
    assert r.avertissements[0].texte("de") == ("Makro «Anschluss über M12-Stecker» (fiche-m12) ohne gespeicherten Makrokasten: "
                                               "kein Makrokasten eingefügt")
    assert "sans bord gardé" in r.resume() and r.en_dict()["avertissements"] == r.avertissements
    jeton = LANGUE.set("en")
    try:
        assert r.en_dict()["avertissements"] == ['macro "M12 connector wiring" (fiche-m12) has no stored macro box: no macro box inserted']
    finally:
        LANGUE.reset(jeton)


# --- décision 3 : textes du serveur au catalogue ---------------------------------------------------------------


def test_cible_d_un_verrou_traduite_et_accordee(session, projet):
    from tableau.db.verrous import _texte

    page = creer_page(session, projet, "1", "Départs", S01)
    quoi = nom_cible(session, "page", page.id)
    assert quoi == "page =A1+S01/1" and feminin(quoi)
    assert quoi.texte("de") == "Seite =A1+S01/1" and quoi.texte("en") == "page =A1+S01/1"
    projet_ = nom_cible(session, "projet", projet.id)
    assert projet_.texte("de") == "Projekt P1" and not feminin(projet_)

    class V:  # verrou minimal
        detenteur = "ad"
        from datetime import datetime
        pris_le = datetime(2026, 11, 17, 20, 0)

    assert str(_texte(V, quoi)) == "page =A1+S01/1 verrouillée par ad depuis 2026-11-17 20:00 (UTC)"
    assert _texte(V, quoi).texte("de") == "Seite =A1+S01/1 gesperrt von ad seit 2026-11-17 20:00 (UTC)"
    assert str(_texte(V, projet_)) == "projet P1 verrouillé par ad depuis 2026-11-17 20:00 (UTC)"


def test_objet_d_un_constat_de_bord_traduit(session, projet):
    page = creer_page(session, projet, "1", "Bords", S01)
    poser_bord_macro(session, page, 40, 40, 30, 40, "vide")
    (c,) = [c for c in controler_bords_macro(page) if c.regle == "macro.bord_vide"]
    assert c.objet == "=A1+S01/1 bord de macro vide (A)"
    donnees = c.en_donnees("de")
    assert donnees["objet"] == "=A1+S01/1 Makrokasten vide (A)" and donnees["texte"] == "Makrokasten vide (A) leer"
    assert c.ligne("de") == "avertissement: macro.bord_vide [=A1+S01/1 Makrokasten vide (A)]: Makrokasten vide (A) leer"


# --- décision 4 : typographie des deux-points ----------------------------------------------------------------


def test_deux_points_selon_la_langue():
    assert (deux_points("fr"), deux_points("de"), deux_points("en")) == (" : ", ": ", ": ")
    c = Constat(Gravite.INFO, "projet.vide", msg("projet.vide"), "P1")
    assert c.ligne("fr") == "info: projet.vide [P1] : projet sans appareil"
    assert c.ligne("en").endswith("[P1]: " + traduit(msg("projet.vide"), "en"))


def test_editeur_sans_deux_points_francais_hors_des_textes_francais():
    """Dans le code de l'éditeur (hors du bloc français des textes), un séparateur « : » s'écrit `dp()` : « objet :
    texte » en français, « Objekt: Text » en allemand et en anglais."""
    js = _js()
    code = js[js.index("\n};\n", js.index("const T = {")):]
    lignes = [ligne for ligne in code.splitlines() if not ligne.strip().startswith(("//", "*", "/**"))]
    fautes = [ligne for ligne in lignes if re.search(r'\+ " : "|" : " \+|, " : "\)|` : \$\{|\} : \$\{',ligne.split(" // ")[0])]
    assert fautes == []
    assert 'const dp = () => (etat.langue === "fr" ? " : " : ": ");' in js


# --- points mineurs -------------------------------------------------------------------------------------------


def test_mise_a_jour_garde_l_affectation_manuelle_d_un_bord(session, copie_demo):
    """Le bord dessiné autour d'une macro insérée, affecté à la main à ses objets, restait vide après la mise à jour
    de la macro (son contenu refait a de nouveaux objets) : l'affectation suit les objets reposés, le rapport le dit."""
    profil = charger_demo(session, copie_demo)
    p = creer_projet(session, "demo", "P1", "Projet un")
    page = creer_page(session, p, "1", "Départs", S01)
    r = inserer_macro(session, page, "depart-relais", 100, 40)
    bord = poser_bord_macro(session, page, 80, 30, 50, 110, "depart-test")
    vises = [q for q in page.placements if q.fonction.appareil.identifiant != "-K1"]
    affecter_objets_bord(session, bord, vises)
    assert len(bord.objets) == len(vises) == 3
    _modifier_macro(copie_demo, "depart-relais.yaml",
                    ('libelle: "Protection {libelle}"', 'libelle: "Protection de {libelle}"'))
    _recharger(session, profil, copie_demo)
    rapport = actualiser_insertion(session, r.insertion)
    session.expire(page)
    assert rapport.bords_reaffectes == ["depart-test (A)"] and rapport.bords_perdus == []
    assert "affectation manuelle reprise : depart-test (A)" in rapport.resume()
    from tableau.db.depot_macros import objets_affectes

    restants = objets_affectes(session, bord)
    assert len(restants) == 3 and {q.fonction.appareil.identifiant for q in restants} == {"-F1", "-X1"}
    assert not [c for c in controler_bords_macro(page) if c.regle == "macro.bord_vide"]


def test_definition_de_liaison_verifie_la_position_avant_la_saisie():
    corps = _fonction_js(_js(), "cliquerPage") if "function cliquerPage(" in _js() else _js()
    for outil in ("definition_liaison", "potentiel"):
        cas = corps[corps.index(f'    case "{outil}": {{'):]
        assert cas.index("surUneLiaison(x, y)") < cas.index("await saisir(")
    assert "function surUneLiaison(" in _js()


def test_panneau_utilisateurs_saisie_gardee_et_retrait_confirme():
    js = _js()
    saisir = _fonction_js(js, "saisir")
    assert "envoyer = null" in saisir and "const refus = await envoyer(valeurs());" in saisir
    assert "if (refus) { $(\"#saisie-erreur\").textContent = refus; return; }" in saisir
    assert "envoyer: async (x) =>" in _fonction_js(js, "affecterRole")
    retirer = _fonction_js(js, "retirerAffectation")
    assert retirer.index("await confirmer(") < retirer.index('method: "DELETE"')


def test_cable_message_apres_echange_et_reaffectes_comptes_une_fois(scene, session):  # noqa: F811
    assert 't("conducteurs_echanges", { a: x.designation' in _js()
    p, page = scene["projet"], scene["page"]
    w = creer_cable(session, p, "acme:CBL-5G1.5", "-W9", "=A1")
    poser_cable(session, page, w, 50, 115, 110, 105)
    affecter_conducteurs(session, w)
    r = changer_article_cable(session, w, "acme:CBL-7G0.75-NR", correspondances={"BN": "1"})
    assert r["renommes"] == ["BN → 1"] and "1" not in r["repris"] and "GNYE" in r["repris"]


def test_profil_recharge_signale_aux_projets(session, copie_demo, monkeypatch):
    """Une écriture de la bibliothèque du profil (profil rechargé à côté) donne un événement `profil` à chaque projet
    de ce profil : l'éditeur ouvert relit ses macros (état « périmée » des macros insérées)."""
    profil = charger_demo(session, copie_demo)
    p = creer_projet(session, "demo", "P1", "Projet un")
    session.commit()
    publies: list = []
    monkeypatch.setattr(evenements.DIFFUSEUR, "publier", publies.append)
    _modifier_macro(copie_demo, "depart-relais.yaml",
                    ('libelle: "Protection {libelle}"', 'libelle: "Protection de {libelle}"'))
    _recharger(session, profil, copie_demo)
    session.commit()
    assert [(e["type"], e["projet"], e["profil"]) for e in publies if e["type"] == "profil"] == [
        ("profil", str(p.id), str(profil.id))]
    js = _js()
    assert 'flux.addEventListener("profil", lire(recevoirProfil));' in js
    assert "chargerMacros().then(" in _fonction_js(js, "recevoirProfil")
