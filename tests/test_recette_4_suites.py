"""Suites de la recette n° 4 (docs/recette-2026-11-17-n4.md) : décisions appliquées — alignement des textes du dessin
libre (gauche, centre, droite, comme EPLAN ; inversé par le miroir d'une macro : « Départ » de « Départ relais »
retournée ne chevauche plus le disjoncteur), calques du DXF choisis dans la fenêtre d'import de l'éditeur — et
remarques mineures corrigées : fenêtre E d'un texte (hauteur par défaut, virgule décimale, format à la création),
macros nommées, insertion retournée dite, export DXF réimporté sans doubler cadre et cartouche, remarques du rapport
DXF dites, description d'un bord renommé, réglages de la reprise du repère gardés, symboles nommés, adresse suivie,
refus de l'import XML au catalogue FR/DE/EN. SQLite et PostgreSQL."""

from __future__ import annotations

import pytest
import yaml

from tableau.bibliotheque.macros import transformer_variante
from tableau.bibliotheque.schema import VarianteMacro
from tableau.constats import LANGUE, catalogue, msg, texte_erreur
from tableau.db.depot import ErreurDepot
from tableau.db.depot_dxf import importer_dxf, lire_dxf
from tableau.db.depot_macros import creer_macro_depuis_bords, inserer_macro, modifier_bord_macro
from tableau.db.depot_projets import creer_projet
from tableau.db.depot_schemas import ajouter_objet, calculer_schema, creer_page, regler_format
from tableau.db.depot_xml import importer_xml
from tableau.db.instantane import instantane
from tableau.exports.dxf import exporter_dxf_page
from tableau.exports.xml_projet import exporter_xml
from tableau.schemas.rendu import rendre_page

from .test_projets import charger_demo
from .test_recette_2_suites import _fonction_js, _js
from .test_xml_projet import _projet, demo  # noqa: F401  (fixture de la base de démonstration)

S01 = "=A1+S01"


@pytest.fixture
def projet(session):
    charger_demo(session)
    return creer_projet(session, "demo", "P1", "Projet un")


# --- décision 1 : alignement des textes -----------------------------------------------------------------------


def test_alignement_saisi_rendu_et_refuse_hors_texte(session, projet):
    """Un texte s'aligne sur son point (EPLAN : gauche, centre, droite) : ancre du texte SVG, reprise par le PDF et le
    DXF. Gauche est le défaut (rien d'écrit) ; une forme ne porte pas d'alignement."""
    page = creer_page(session, projet, "1", "Textes", S01)
    droite = ajouter_objet(session, page, "texte", 100, 50, "Droite", alignement="droite")
    gauche = ajouter_objet(session, page, "texte", 100, 60, "Gauche", alignement="gauche")
    assert droite.alignement == "droite" and gauche.alignement is None
    with pytest.raises(ErreurDepot, match="gauche, centre ou droite"):
        ajouter_objet(session, page, "texte", 100, 70, "X", alignement="haut")
    with pytest.raises(ErreurDepot, match="alignement de texte"):
        ajouter_objet(session, page, "rectangle", 10, 10, alignement="centre")
    regler_format(session, gauche, alignement="centre")
    assert gauche.alignement == "centre"
    regler_format(session, gauche, taille_texte=5)  # l'alignement reste
    assert gauche.alignement == "centre"
    svg = rendre_page(page, calculer_schema(session, projet))
    assert 'data-alignement="droite"' in svg and 'text-anchor="end"' in svg and 'text-anchor="middle"' in svg
    # Export DXF : TEXT aligné à droite, au point du texte ; réimporté : le même alignement au même point.
    doc = lire_dxf(exporter_dxf_page(session, page))
    textes = {t.dxf.text: t for t in doc.modelspace().query("TEXT")}
    assert textes["Droite"].dxf.halign == 2
    autre = creer_page(session, projet, "2", "Retour", S01)
    importer_dxf(session, autre, exporter_dxf_page(session, page), 0, 297, calques=["DESSIN"])
    retour = next(o for o in autre.objets if o.contenu == "Droite")
    assert (retour.alignement, retour.x, retour.y) == ("droite", 100, 50)
    assert "/droite" in " ".join(instantane(session, projet)["pages"][f"{S01}/1"]["objets"])


def test_alignement_xml_macro_et_api(session, projet):
    """XML (`alignement`), macro créée depuis la page (et sa lecture) : l'alignement suit."""
    page = creer_page(session, projet, "1", "Textes", S01)
    ajouter_objet(session, page, "texte", 50, 50, "Centré", alignement="centre")
    xml = exporter_xml(session, projet)
    assert b'alignement="centre"' in xml
    importer_xml(session, xml, "COPIE", "demo")
    from tableau.db.depot_schemas import page_par_nom

    q = _projet(session, "COPIE")
    assert page_par_nom(session, q, f"{S01}/1").objets[0].alignement == "centre"
    with pytest.raises(ErreurDepot) as exc:
        importer_xml(session, xml.replace(b'alignement="centre"', b'alignement="haut"'), "COPIE2", "demo")
    assert "alignement 'haut' inconnu" in str(exc.value)


def test_miroir_inverse_l_alignement():
    """Retournée, une macro inverse l'alignement de ses textes (gauche ↔ droite), comme EPLAN : le texte reste lisible
    et du même côté de son point."""
    v = VarianteMacro.model_validate({"code": "A", "objets": [
        {"type": "texte", "x": 10, "y": 0, "contenu": "Départ"},
        {"type": "texte", "x": 10, "y": 5, "contenu": "D", "alignement": "droite"},
        {"type": "note", "x": 10, "y": 9, "contenu": "C", "alignement": "centre"},
        {"type": "ligne", "x": 0, "y": 0, "x2": 5, "y2": 0}]})
    m = transformer_variante(v, miroir=True)
    assert [(o.x, o.alignement) for o in m.objets[:3]] == [(-10, "droite"), (-10, None), (-10, "centre")]
    assert transformer_variante(v, rotation=90).objets[0].alignement is None  # tournée seulement : inchangé


def test_depart_relais_retournee_ne_chevauche_plus(session, projet):
    """Recette n° 4, décision 1 : « Départ » de la macro retournée finit à gauche du point (x = −10 du point
    d'insertion), loin du trait du disjoncteur et de son numéro « 1 »."""
    page = creer_page(session, projet, "1", "Départs", S01)
    inserer_macro(session, page, "depart-relais", 100, 40, miroir=True)
    texte = next(o for o in page.objets if o.type == "texte")
    assert (texte.x, texte.alignement) == (90, "droite")
    svg = rendre_page(page, calculer_schema(session, projet))
    assert 'text-anchor="end"' in svg.split(f'data-id="{texte.id}"')[1].split("</g>")[0]


def test_api_et_cli_alignement(demo, fabrique):  # noqa: F811
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session
    from tableau.db.depot_schemas import page_par_nom

    url = fabrique.kw["bind"].url.render_as_string(hide_password=False)
    page = str(page_par_nom(demo, _projet(demo), "=A1+S01/1").id)
    demo.commit()
    c = TestClient(creer_app(url, acteur="demo", ecriture=True))
    r = c.post(f"/pages/{page}/objets", json={"type": "texte", "x": 20, "y": 20, "contenu": "API", "alignement": "droite"})
    assert r.status_code == 200, r.text
    ident = r.json()["id"]
    assert c.patch(f"/objets/{ident}", json={"angle": 30}).status_code == 200  # l'alignement reste
    assert c.patch(f"/objets/{ident}", json={"alignement": "centre"}).status_code == 200
    rep = c.patch(f"/objets/{ident}", json={"alignement": "haut"}, headers={"Accept-Language": "de"})
    assert rep.status_code == 422 and "links, zentriert oder rechts" in rep.json()["detail"]
    with ouvrir_session(fabrique, "demo") as s:
        from tableau.db.schemas import ObjetGraphique

        o = s.get(ObjetGraphique, __import__("uuid").UUID(ident))
        assert (o.alignement, o.angle) == ("centre", 30)
    from tableau.cli import construire_parseur

    a = construire_parseur().parse_args(["page", "dessin", "demo", "DEMO", "=A1+S01/1", "texte", "10", "10",
                                         "--texte", "T", "--alignement", "centre"])
    assert a.alignement == "centre"


def test_editeur_fenetre_e_et_creation_d_un_texte():
    """Fenêtre E : la hauteur par défaut (3,5) affichée, les nombres en virgule décimale ; alignement ; la fenêtre de
    création d'un texte propose aussi hauteur, angle et alignement (onglet « Format » d'EPLAN)."""
    js = _js()
    champs = _fonction_js(js, "champsFormatTexte")
    assert "TAILLE_TEXTE_DEFAUT[type]" in champs and '"gauche", "centre", "droite"' in champs
    assert 'etat.langue === "en" ? String(v) : String(v).replace(".", ",")' in js
    corps = _fonction_js(js, "corpsFormatTexte")
    assert 'alignement: v.alignement && v.alignement !== "gauche" ? v.alignement : null' in corps
    assert '...champsFormatTexte("texte")' in js and 'champsFormatTexte(el.dataset.objet, el.dataset.taille' in js
    for cle in ("alignement_texte", "alignement_gauche", "alignement_centre", "alignement_droite"):
        assert js.count(f"{cle}:") == 3


# --- décision 2 : calques du DXF dans l'éditeur ; remarque 4 ---------------------------------------------------


def test_rapport_dxf_donne_les_calques_et_signale_cadre_et_cartouche(session, projet):
    """Le rapport liste les calques du fichier ; un export de tableau réimporté entier double le cadre et le cartouche :
    le rapport le dit, et sans ces calques la page ne reçoit que le dessin."""
    page = creer_page(session, projet, "1", "Plan", S01)
    ajouter_objet(session, page, "texte", 50, 60, "Commande")
    contenu = exporter_dxf_page(session, page)
    tout = importer_dxf(session, creer_page(session, projet, "2", "Tout", S01), contenu, 0, 297, ecrire=False)
    assert {"CADRE", "CARTOUCHE", "DESSIN"} <= set(tout["calques"]) and tout["calques_page"] == ["CADRE", "CARTOUCHE"]
    assert any("doublés" in r for r in tout["remarques"]) and "ilots" in tout
    sans = importer_dxf(session, creer_page(session, projet, "3", "Dessin", S01), contenu, 0, 297,
                        calques=[c for c in tout["calques"] if c not in ("CADRE", "CARTOUCHE")], ecrire=False)
    assert sans["calques_page"] == [] and sans["objets"] < tout["objets"] and sans["calques"] == tout["calques"]


def test_editeur_fenetre_d_import_dxf_propose_les_calques():
    js = _js()
    corps = _fonction_js(js, "importerDxf")
    assert "/dxf?simuler=true" in corps and "Object.entries(lu.calques || {})" in corps
    assert "valeur: !CALQUES_PAGE_DXF.includes(c)" in corps and 'q.append("calque", c)' in corps
    for cle in ("dxf_cotes", "dxf_hachures", "dxf_ilots", "dxf_non_gerees", "dxf_calques_page"):
        assert f't("{cle}"' in corps and js.count(f"{cle}:") == 3
    assert 'const CALQUES_PAGE_DXF = ["CADRE", "CARTOUCHE"];' in js


# --- remarques mineures ------------------------------------------------------------------------------------------


def test_macros_nommees_et_insertion_retournee_dite():
    """Remarque 3 : « Macros insérées » dit une insertion retournée (ou tournée) ; les messages nomment la macro."""
    js = _js()
    assert 'i.miroir ? t("insertion_retournee")' in _fonction_js(js, "afficherInsertions")
    assert "${nomMacro(i.macro)} ${i.variante}" in _fonction_js(js, "afficherInsertions")
    assert 't("macro_inseree", { m: nomMacro(r.macro)' in js and js.count("insertion_retournee:") == 3


def test_message_sans_bord_nomme_la_macro_dans_chaque_langue(session, projet):
    page = creer_page(session, projet, "1", "Fiches", S01)
    r = inserer_macro(session, page, "fiche-m12", 100, 40, bord=True)
    assert r.avertissements[0].texte("en").startswith('macro "M12 connector wiring" (fiche-m12)')
    jeton = LANGUE.set("de")
    try:
        assert r.en_dict()["avertissements"][0].startswith("Makro «Anschluss über M12-Stecker»")
    finally:
        LANGUE.reset(jeton)


def test_bord_renomme_perd_la_description_de_la_macro_d_origine(session, projet):
    """Remarque 7 : un bord inséré porte le nom de la macro d'origine ; renommé, il le perd (la macro créée ne s'appelle
    plus « Départ relais »), sauf description saisie. La fenêtre E du bord la montre."""
    page = creer_page(session, projet, "1", "Départs", S01)
    inserer_macro(session, page, "depart-relais", 100, 40, bord=True)
    b = page.bords_macro[0]
    assert b.description.get("fr") == "Départ relais"
    modifier_bord_macro(session, b, nom="depart-r4", usage="definissant")
    assert b.description == {} and creer_macro_depuis_bords(session, projet, "depart-r4")["nom"] == {"fr": "Départs"}  # la page
    modifier_bord_macro(session, b, description="Départ R4")
    assert creer_macro_depuis_bords(session, projet, "depart-r4")["nom"] == {"fr": "Départ R4"}
    modifier_bord_macro(session, b, variante="B")  # sans renommage : la description reste
    assert b.description == {"fr": "Départ R4"}
    assert 'data-description="Départ R4"' in rendre_page(page, calculer_schema(session, projet), editeur=True)
    js = _js()
    assert '{ nom: "description", libelle: t("description_macro"), valeur: description }' in js


def test_reprise_du_repere_garde_ses_reglages_et_liste_les_symboles():
    """Remarque 8 : la fenêtre ne revient plus à chaque clic ; sens et « boîtes seulement » retenus ; liste des symboles
    du profil (par leur nom)."""
    js = _js()
    assert "const v = etat.reprise || await saisirReprise();" in js
    saisie = _fonction_js(js, "saisirReprise")
    assert 'lireMemo("tableau.sens_reprise")' in saisie and 'lireMemo("tableau.boites_reprise") === "1"' in saisie
    assert "suggestions: symboles.map((sy) => ({ valeur: sy.code, libelle: libelleSymbole(sy) }))" in saisie
    assert "etat.reprise = null;" in _fonction_js(js, "choisirOutil")


def test_symboles_nommes(demo, fabrique):  # noqa: F811
    """Remarque 9 : la sélection de symboles nomme les symboles (le schéma de l'API donne leur nom) ;
    `GET /profils/{code}/symboles` liste ceux du profil."""
    from fastapi.testclient import TestClient

    from tableau.api import creer_app

    url = fabrique.kw["bind"].url.render_as_string(hide_password=False)
    ident = str(_projet(demo).id)
    demo.commit()
    c = TestClient(creer_app(url, acteur="demo", ecriture=True))
    liste = c.get("/profils/demo/symboles").json()
    assert liste and all({"code", "nom", "representation"} <= set(s) for s in liste)
    assert any(s["nom"] for s in liste)
    sch = c.get(f"/projets/{ident}/schema").json()
    assert all("nom" in sy for ap in sch["appareils"] for f in ap["fonctions"] for sy in f["symboles"])
    assert "libelle: libelleSymbole(sy)" in _fonction_js(_js(), "armerPlacement")


def test_adresse_suivie_sans_rechargement():
    """Remarque 10 : `#projet=…&page=…` changée dans la barre d'adresse est suivie (`hashchange`)."""
    js = _js()
    assert 'window.addEventListener("hashchange", suivreAdresse);' in js
    corps = _fonction_js(js, "suivreAdresse")
    assert "await choisirProjet(page)" in corps and "await choisirPage(page)" in corps


def test_refus_de_l_import_xml_traduits(demo):  # noqa: F811
    """Remarque 11 : les refus de l'import XML (`_Refus`) sont au catalogue, en français, allemand et anglais."""
    xml = exporter_xml(demo, _projet(demo))
    fichier = xml.replace(b'type="multipolaire"', b'type="inconnu"', 1)
    with pytest.raises(ErreurDepot) as exc:
        importer_xml(demo, fichier, "AUTRE", "demo")
    assert "type 'inconnu' inconnu" in str(exc.value)
    assert "unbekannter Typ 'inconnu'" in texte_erreur(exc.value, "de")
    assert "unknown type 'inconnu'" in texte_erreur(exc.value, "en")
    for langue in ("fr", "de", "en"):
        cles = [k for k in catalogue(langue) if k.startswith("refus.xml.")]
        assert len(cles) > 40
    assert "_Refus(f\"" not in open("src/tableau/db/depot_xml.py", encoding="utf-8").read()
    de = yaml.safe_load(open("src/tableau/textes_controles/de.yaml", encoding="utf-8"))
    assert not any("ß" in v or " :" in v for k, v in de.items() if k.startswith("refus.xml."))
    assert msg("refus.xml.identifiant_double", ident="x").texte("en") == "identifier 'x' duplicated"
