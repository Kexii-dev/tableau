"""Renvois, PDF et révisions, comme EPLAN : affichage des renvois croisés d'une représentation
(« Querverweisanzeige »), renvoi de paire d'une fonction d'un autre repère (« BMK (Anzeige) »), signets du PDF
rangés par structure ou par type de page, hyperliens vers un site, un courriel ou un document (textes et valeurs de
propriété), vérifié / validé saisis dans les propriétés de la page sans révision figée ; XML, instantané, macros,
ligne de commande et API."""

from __future__ import annotations

import io
from datetime import date

import pytest

from tableau.cli import main
from tableau.db.depot import ErreurDepot
from tableau.db.depot_projets import (
    ajouter_appareil,
    creer_projet,
    figer_revision,
    nouvelle_revision,
    projet_par_code,
    repere_structure,
)
from tableau.db.depot_schemas import (
    ajouter_objet,
    calculer_schema,
    creer_page,
    lire_lien,
    nom_page,
    placer,
    regler_lien,
    type_representation,
)
from tableau.db.depot_schemas import pages as lister_pages
from tableau.db.depot_vues_ensemble import rattacher_paire, regler_affichage_renvois
from tableau.db.instantane import instantane
from tableau.db.revisions_pages import INCHANGE, historique_page, regler_verification_page, verification_page
from tableau.schemas.rendu import lien_detecte, rendre_page, valeurs_cartouche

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
    """Relais -K1 et -K2 (même article), deux pages multipolaires."""
    p = _projet(session)
    return {"projet": p, "k1": ajouter_appareil(session, p, "-K1", S01, "volta:RL-24-1W"),
            "k2": ajouter_appareil(session, p, "-K2", S01, "volta:RL-24-1W"),
            "p1": creer_page(session, p, "1", "Commande", S01), "p2": creer_page(session, p, "2", "Signalisation", S01)}


def _pdf():
    pypdf = pytest.importorskip("pypdf")
    try:
        import cairosvg  # noqa: F401
    except (ImportError, OSError):
        pytest.skip("cairo absent")
    return pypdf


# --- renvois -----------------------------------------------------------------------------------------


def test_affichage_des_renvois(scene, session):
    """« Querverweisanzeige » : jamais masque les renvois écrits à côté de la représentation (pas l'image des
    contacts) ; automatique (défaut) et toujours les montrent."""
    k1, p1, p2 = scene["k1"], scene["p1"], scene["p2"]
    placer(session, p1, _fonction(k1, "bobine"), 50, 50)
    paire = placer(session, p2, _fonction(k1, "bobine"), 150, 50, type_representation="paire")
    sc = calculer_schema(session, scene["projet"])
    texte = sc.renvois_paire[paire.id][0].texte
    assert f">{texte}<" in rendre_page(p2, sc)
    regler_affichage_renvois(session, paire, "jamais")
    svg = rendre_page(p2, calculer_schema(session, scene["projet"]))
    assert f">{texte}<" not in svg and 'data-renvois="jamais"' in svg
    regler_affichage_renvois(session, paire, "toujours")
    assert f">{texte}<" in rendre_page(p2, calculer_schema(session, scene["projet"]))
    regler_affichage_renvois(session, paire, "")
    assert paire.affichage_renvois is None
    with pytest.raises(ErreurDepot, match="inconnu"):
        regler_affichage_renvois(session, paire, "parfois")


def test_renvoi_de_paire_d_un_autre_repere(scene, session):
    """Le symbole de -K2 reçoit le repère affiché -K1 : il devient le renvoi de paire de la bobine de -K1 (même
    définition, mêmes désignations de points) ; la bobine de -K2 n'est plus placée."""
    k1, k2, p1, p2 = scene["k1"], scene["k2"], scene["p1"], scene["p2"]
    principale = placer(session, p1, _fonction(k1, "bobine"), 50, 50)
    symbole = placer(session, p2, _fonction(k2, "bobine"), 150, 50)
    f = rattacher_paire(session, symbole, k1)
    assert f is _fonction(k1, "bobine") and symbole.fonction is f and type_representation(symbole) == "paire"
    assert not symbole.principal and principale.principal and not _fonction(k2, "bobine").placements
    sc = calculer_schema(session, scene["projet"])
    assert [r.page for r in sc.renvois_paire[symbole.id]] == [nom_page(p1)]
    assert [r.page for r in sc.renvois_paire[principale.id]] == [nom_page(p2)]
    assert "=A1+S01-K1" in rendre_page(p2, sc) or ">-K1<" in rendre_page(p2, sc)
    # Pas la même définition : refusé ; ni sur une page unifilaire ; fonction choisie par son nom.
    contact = placer(session, p2, _fonction(k2, "contact"), 150, 100)
    with pytest.raises(ErreurDepot, match="même définition"):
        rattacher_paire(session, contact, ajouter_appareil(session, scene["projet"], "-F1", S01, "volta:MCB-C16-3P"))
    assert rattacher_paire(session, contact, k1, "contact") is _fonction(k1, "contact")
    with pytest.raises(ErreurDepot, match="pas de fonction"):
        rattacher_paire(session, placer(session, p2, _fonction(k2, "contact"), 150, 150), k1, "bobine")


def test_renvoi_de_paire_d_une_boite_noire_vers_un_autre_repere(scene, session):
    """Une boîte noire de -K2 (bobine et contact) reçoit le repère affiché -K1 : elle devient le renvoi de paire de la
    bobine de -K1, ses points (ceux du contact aussi) représentent les points de même désignation de -K1."""
    from tableau.db.depot_boites_noires import poser_boite_noire

    k1, k2, p1, p2 = scene["k1"], scene["k2"], scene["p1"], scene["p2"]
    principale = placer(session, p1, _fonction(k1, "bobine"), 50, 50)
    boite = poser_boite_noire(session, p2, _fonction(k2, "bobine"), 100, 50, fonctions=[_fonction(k2, "contact")])
    avant = {pa.point.marquage for pa in boite.points}
    f = rattacher_paire(session, boite, k1)
    assert f is _fonction(k1, "bobine") and boite.fonction is f and boite.type_representation == "paire" and not boite.principal
    assert {pa.point.marquage for pa in boite.points} == avant
    assert {pa.point.fonction.appareil.identifiant for pa in boite.points} == {"-K1"}
    assert principale.principal
    sc = calculer_schema(session, scene["projet"])
    assert [r.page for r in sc.renvois_paire[boite.id]] == [nom_page(p1)]
    # sans correspondant : refusé, rien ne change
    f1 = ajouter_appareil(session, scene["projet"], "-K9", S01)
    autre = poser_boite_noire(session, p2, _fonction(k2, "bobine"), 200, 50)
    with pytest.raises(ErreurDepot):
        rattacher_paire(session, autre, f1)
    assert autre.fonction is _fonction(k2, "bobine")


def test_symbole_de_vue_d_ensemble(scene, session):
    """Symbole de vue d'ensemble de la bibliothèque (`representation: vue_ensemble`) : choisi d'abord sur une page de
    vue d'ensemble, refusé ailleurs ; le symbole multipolaire reste posable en vue d'ensemble."""
    p = scene["projet"]
    vue = creer_page(session, p, "3", "Vue", S01, type_="vue_ensemble")
    bobine = _fonction(scene["k1"], "bobine")
    assert placer(session, vue, bobine, 50, 50).symbole.code == "bobine-vue-ensemble"
    assert placer(session, vue, _fonction(scene["k2"], "bobine"), 50, 100, "bobine").symbole.code == "bobine"
    assert placer(session, scene["p1"], bobine, 50, 50).symbole.code == "bobine"
    with pytest.raises(ErreurDepot, match="vue_ensemble"):
        placer(session, scene["p2"], bobine, 50, 50, "bobine-vue-ensemble", type_representation="paire")
    sc = calculer_schema(session, p)
    assert sc.renvois_vue_ensemble  # renvois croisés vue d'ensemble ↔ multipolaire, comme avec un symbole multipolaire


# --- hyperliens --------------------------------------------------------------------------------------


def test_lire_lien():
    assert lire_lien("www.eplan.help") == "https://www.eplan.help"
    assert lire_lien("support@exemple.ch") == "mailto:support@exemple.ch"
    assert lire_lien(" https://exemple.ch/a ") == "https://exemple.ch/a"
    assert lire_lien("doc/notice.pdf") == "doc/notice.pdf"
    assert lire_lien("C:\\docs\\notice.pdf") == "C:\\docs\\notice.pdf"  # lettre de lecteur : un document
    assert lire_lien("") is None and lire_lien(None) is None
    for mauvais in ("javascript:alert(1)", "data:text/html,x", "a\nb", "x" * 501):
        with pytest.raises(ErreurDepot):
            lire_lien(mauvais)
    assert lien_detecte("https://exemple.ch") == "https://exemple.ch" and lien_detecte("www.a.ch") == "https://www.a.ch"
    assert lien_detecte("voir https://exemple.ch") is None and lien_detecte("") is None


def test_hyperlien_d_un_texte(scene, session):
    p1 = scene["p1"]
    o = ajouter_objet(session, p1, "texte", 40, 40, "Notice du relais", lien="https://exemple.ch/notice")
    seul = ajouter_objet(session, p1, "texte", 40, 60, lien="www.exemple.ch")  # sans texte : le lien s'affiche
    auto = ajouter_objet(session, p1, "note", 40, 80, "https://exemple.ch/auto")  # texte qui est un lien
    assert seul.contenu == "https://www.exemple.ch"
    svg = rendre_page(p1, calculer_schema(session, scene["projet"]))
    assert 'data-lien-url="https://exemple.ch/notice"' in svg and 'data-lien="https://exemple.ch/notice"' in svg
    assert 'data-lien-url="https://exemple.ch/auto"' in svg
    with pytest.raises(ErreurDepot, match="ne porte pas d'hyperlien"):
        ajouter_objet(session, p1, "ligne", 0, 0, x2=10, y2=0, lien="https://a.ch")
    regler_lien(session, o, "")
    assert o.lien is None and auto.lien is None


def test_hyperlien_d_une_valeur_de_propriete(scene, session):
    """Une valeur de propriété qui est un hyperlien (cartouche) est cliquable, comme dans EPLAN."""
    p = scene["projet"]
    p.titre = "https://exemple.ch/projet"
    svg = rendre_page(scene["p1"], calculer_schema(session, p))
    assert 'data-lien-url="https://exemple.ch/projet"' in svg


def test_pdf_hyperliens(scene, session):
    pypdf = _pdf()
    from tableau.exports.pdf import exporter_pdf, hyperliens_du_svg

    p1 = scene["p1"]
    ajouter_objet(session, p1, "texte", 40, 40, "Notice", lien="https://exemple.ch/notice")
    ajouter_objet(session, p1, "texte", 40, 60, "Plan", lien="docs/plan.pdf")
    assert [c for c, _ in hyperliens_du_svg(rendre_page(p1, calculer_schema(session, scene["projet"])))] == [
        "https://exemple.ch/notice", "docs/plan.pdf"]
    lecteur = pypdf.PdfReader(io.BytesIO(exporter_pdf(session, scene["projet"], noms=["=A1+S01/1"])))
    actions = [a.get_object()["/A"] for a in lecteur.pages[0].get("/Annots") or []]
    assert {(str(a["/S"]), str(a.get("/URI") or a.get("/F"))) for a in actions} == {
        ("/URI", "https://exemple.ch/notice"), ("/Launch", "docs/plan.pdf")}
    sans = pypdf.PdfReader(io.BytesIO(exporter_pdf(session, scene["projet"], noms=["=A1+S01/1"], liens=False)))
    assert not sans.pages[0].get("/Annots")


# --- signets -----------------------------------------------------------------------------------------


def _arbre(lecteur, liste=None):
    out = []
    for o in lecteur.outline if liste is None else liste:
        if isinstance(o, list):
            out[-1] = (out[-1], _arbre(lecteur, o))
        else:
            out.append(o.title)
    return out


def test_signets_par_structure_et_par_type(scene, session):
    pypdf = _pdf()
    from tableau.exports.pdf import exporter_pdf

    p = scene["projet"]
    repere_structure(session, p, "+", "S02", "Pupitre")
    creer_page(session, p, "5", "Vue", "=A1+S02", type_="vue_ensemble")
    lecteur = pypdf.PdfReader(io.BytesIO(exporter_pdf(session, p)))
    assert _arbre(lecteur) == [("=A1 Installation", [("+S01 Coffret", ["1 Commande", "2 Signalisation"]),
                                                     ("+S02 Pupitre", ["5 Vue"])])]
    par_type = pypdf.PdfReader(io.BytesIO(exporter_pdf(session, p, signets="type")))
    assert _arbre(par_type) == [("Schéma multipolaire", ["=A1+S01/1 Commande", "=A1+S01/2 Signalisation"]),
                                ("Vue d'ensemble", ["=A1+S02/5 Vue"])]
    assert _arbre(pypdf.PdfReader(io.BytesIO(exporter_pdf(session, p, signets="plat")))) == [
        "=A1+S01/1 Commande", "=A1+S01/2 Signalisation", "=A1+S02/5 Vue"]
    with pytest.raises(ErreurDepot, match="signets"):
        exporter_pdf(session, p, signets="arbre")


# --- vérifié / validé de la page -------------------------------------------------------------------


def test_verification_de_la_page_sans_revision(scene, session):
    """Vérifié / validé saisis dans les propriétés de la page à tout moment (pas de révision figée), sans ordre
    imposé, effacés ; repris par la révision de la page au figeage."""
    p1 = scene["p1"]
    v = regler_verification_page(session, p1, valide_par="DR", valide_le="2026-11-10")
    assert v == {"verifie_par": None, "verifie_le": None, "valide_par": "DR", "valide_le": "2026-11-10"}
    regler_verification_page(session, p1, verifie_par="AB")
    assert p1.verifie_le is not None  # date du jour par défaut
    valeurs = valeurs_cartouche(p1, calculer_schema(session, scene["projet"]))
    assert valeurs["page.valide"] == "DR 2026-11-10" and valeurs["page.verifie_par"] == "AB"
    with pytest.raises(ErreurDepot, match="AAAA-MM-JJ"):
        regler_verification_page(session, p1, verifie_le="hier")
    # Au figeage, la révision de la page reprend ce qui est saisi.
    figer_revision(session, nouvelle_revision(session, scene["projet"], "première", "brouillon"))
    (e,) = historique_page(session, p1)
    assert (e.verifie_par, e.valide_par, e.valide_le) == ("AB", "DR", date(2026, 11, 10))
    regler_verification_page(session, p1, verifie_par="", valide_par=INCHANGE)
    assert verification_page(p1)["verifie_par"] is None and p1.verifie_le is None and p1.valide_par == "DR"
    # Pas une modification de la page : pas de nuage de révision.
    from tableau.db.nuages import nuages_du_projet

    assert p1.id not in nuages_du_projet(session, scene["projet"])


# --- échange XML, instantané, macro -----------------------------------------------------------------


def test_xml_et_instantane(scene, session):
    from tableau.db.depot_xml import importer_xml
    from tableau.exports.xml_projet import exporter_xml

    k1, p1, p2 = scene["k1"], scene["p1"], scene["p2"]
    placer(session, p1, _fonction(k1, "bobine"), 50, 50)
    paire = placer(session, p2, _fonction(k1, "bobine"), 150, 50, type_representation="paire")
    avant = instantane(session, scene["projet"])
    regler_affichage_renvois(session, paire, "jamais")
    ajouter_objet(session, p1, "texte", 40, 40, "Notice", lien="https://exemple.ch/notice")
    regler_verification_page(session, p1, verifie_par="AB", verifie_le="2026-11-12")
    apres = instantane(session, scene["projet"])
    assert avant["pages"][nom_page(p2)]["placements_rendu"] != apres["pages"][nom_page(p2)]["placements_rendu"]
    assert any("<https://exemple.ch/notice>" in o for o in apres["pages"][nom_page(p1)]["objets"])
    donnees = exporter_xml(session, scene["projet"])
    assert b'affichage-renvois="jamais"' in donnees and b'lien="https://exemple.ch/notice"' in donnees
    assert b'verifie-par="AB"' in donnees
    copie = projet_par_code(session, scene["projet"].profil, importer_xml(session, donnees, "P2")["projet"])
    pages = {nom_page(x): x for x in lister_pages(session, copie)}
    assert pages[nom_page(p1)].verifie_par == "AB" and pages[nom_page(p1)].verifie_le == date(2026, 11, 12)
    assert [o.lien for o in pages[nom_page(p1)].objets] == ["https://exemple.ch/notice"]
    assert [x.affichage_renvois for x in pages[nom_page(p2)].placements if x.type_representation == "paire"] == ["jamais"]


# --- ligne de commande et API --------------------------------------------------------------------


def test_cli(tmp_path, capsys):
    from .conftest import PROFIL_DEMO

    db = ["--db", f"sqlite:///{tmp_path / 'c.db'}", "--acteur", "moi"]
    assert main([*db, "db", "migrer"]) == 0
    assert main([*db, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    for s in ("=A1", "+S01"):
        assert main([*db, "structure", "ajouter", "demo", "P1", s]) == 0
    for k in ("-K1", "-K2"):
        assert main([*db, "appareil", "ajouter", "demo", "P1", "--structure", S01, f"--identifiant={k}", "--article", "volta:RL-24-1W"]) == 0
    for numero in ("1", "2"):
        assert main([*db, "page", "ajouter", "demo", "P1", numero, "--structure", S01]) == 0
    assert main([*db, "symbole", "placer", "demo", "P1", "=A1+S01/1", "50", "50", "--fonction", "bobine", "--", "-K1"]) == 0
    assert main([*db, "symbole", "placer", "demo", "P1", "=A1+S01/2", "50", "50", "--fonction", "bobine", "--", "-K2"]) == 0
    capsys.readouterr()
    assert main([*db, "symbole", "representation", "demo", "P1", "=A1+S01/2", "paire", "--fonction", "bobine",
                 "--repere-affiche=-K1", "--", "-K2"]) == 0
    sortie = capsys.readouterr().out
    assert "renvoi de paire de =A1+S01-K1 (bobine)" in sortie and "ne représente plus =A1+S01-K2" in sortie
    assert main([*db, "symbole", "renvois", "demo", "P1", "=A1+S01/2", "jamais", "--fonction", "bobine", "--", "-K1"]) == 0
    assert "renvois croisés jamais" in capsys.readouterr().out
    assert main([*db, "page", "dessin", "demo", "P1", "=A1+S01/1", "texte", "40", "40", "--texte", "Notice",
                 "--lien", "www.exemple.ch"]) == 0
    assert "hyperlien https://www.exemple.ch" in capsys.readouterr().out
    assert main([*db, "page", "verification", "demo", "P1", "=A1+S01/1", "--verifie-par", "AB", "--verifie-le", "2026-11-12"]) == 0
    assert "vérifiée AB 2026-11-12 ; validée —" in capsys.readouterr().out
    assert main([*db, "page", "verification", "demo", "P1", "=A1+S01/1"]) == 0
    assert "vérifiée AB 2026-11-12" in capsys.readouterr().out
    if _pdf_possible():
        assert main([*db, "pdf", "demo", "P1", "--sortie", str(tmp_path), "--signets", "type"]) == 0


def _pdf_possible() -> bool:
    try:
        import cairosvg  # noqa: F401
        import pypdf  # noqa: F401
    except (ImportError, OSError):
        return False
    return True


def test_api(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session
    
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        p = _projet(s)
        k1 = ajouter_appareil(s, p, "-K1", S01, "volta:RL-24-1W")
        k2 = ajouter_appareil(s, p, "-K2", S01, "volta:RL-24-1W")
        p1 = creer_page(s, p, "1", "Commande", S01)
        p2 = creer_page(s, p, "2", "Signalisation", S01)
        placer(s, p1, _fonction(k1, "bobine"), 50, 50)
        sy = placer(s, p2, _fonction(k2, "bobine"), 50, 50)
        ids = {"projet": str(p.id), "p1": str(p1.id), "p2": str(p2.id), "sy": str(sy.id), "k1": str(k1.id)}
        s.commit()
    c = TestClient(creer_app(url, acteur="moi", ecriture=True))
    assert c.patch(f"/placements/{ids['sy']}", json={"repere_affiche": "-K1", "affichage_renvois": "jamais"}).status_code == 200
    svg = c.get(f"/pages/{ids['p2']}.svg").text
    assert 'data-representation="paire"' in svg and 'data-renvois="jamais"' in svg
    assert c.patch(f"/placements/{ids['sy']}", json={"repere_affiche": "-K9"}).status_code == 422
    o = c.post(f"/pages/{ids['p1']}/objets", json={"type": "texte", "x": 40, "y": 40, "contenu": "Notice",
                                                  "lien": "https://exemple.ch"})
    assert o.status_code == 200
    assert 'data-lien-url="https://exemple.ch"' in c.get(f"/pages/{ids['p1']}.svg").text
    assert c.patch(f"/objets/{o.json()['id']}", json={"lien": "javascript:x"}).status_code == 422
    assert c.patch(f"/objets/{o.json()['id']}", json={"lien": ""}).status_code == 200
    r = c.patch(f"/pages/{ids['p1']}/verification", json={"valide_par": "DR", "valide_le": "2026-11-10"})
    assert r.status_code == 200 and r.json()["valide_par"] == "DR"
    assert c.get(f"/pages/{ids['p1']}/verification").json()["valide_le"] == "2026-11-10"
    schema = c.get(f"/projets/{ids['projet']}/schema").json()
    page = next(x for x in schema["pages"] if x["id"] == ids["p1"])
    assert page["verification"]["valide_par"] == "DR"
    if _pdf_possible():
        assert c.get(f"/projets/{ids['projet']}/pdf?signets=type").status_code == 200
        assert c.get(f"/projets/{ids['projet']}/pdf?signets=x").status_code == 422
