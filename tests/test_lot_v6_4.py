"""Lot V6-4 : mode de couleur du PDF et des pages SVG (couleur, noir et blanc, gris), statistiques du projet, usage
des repères de structure (nombre, « * »), retrait d'une traduction ; noyau, ligne de commande et API, SQLite et
PostgreSQL."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from tableau.api import creer_app
from tableau.cli import main
from tableau.db.base import ouvrir_session
from tableau.db.depot import ErreurDepot
from tableau.db.depot_organiser import compter_usages_reperes, reperes_utilises, sous_reperes_utilises
from tableau.db.depot_projets import ajouter_appareil, creer_projet, repere_structure
from tableau.db.depot_rapports import ajouter_rapport, figer_rapport, generer
from tableau.db.depot_schemas import ajouter_objet, creer_page
from tableau.db.resume_projets import statistiques_projet
from tableau.db.traduction import retirer_traduction, textes_du_projet
from tableau.exports.couleurs import MODES_COULEUR, convertir_couleur, convertir_svg

from .test_projets import charger_demo


def _projet(session):
    charger_demo(session)
    p = creer_projet(session, "demo", "P1", "Projet un")
    repere_structure(session, p, "=", "A1", {"fr": "Installation", "de": "Anlage", "en": "Plant"})
    repere_structure(session, p, "+", "S01", "Coffret")
    return p


# --- mode de couleur ----------------------------------------------------------------------------------


def test_convertir_couleur():
    assert MODES_COULEUR == ("couleur", "noir_blanc", "gris")
    assert convertir_couleur("#c8102e", "couleur") == "#c8102e"
    assert convertir_couleur("#c8102e", "noir_blanc") == "#000"
    assert convertir_couleur("#f7f6f2", "noir_blanc") == "#fff"  # presque blanc : fond, reste blanc
    assert convertir_couleur("#fff", "noir_blanc") == "#fff"
    assert convertir_couleur("rgba(125,60,200,.06)", "noir_blanc") == "none"  # translucide : disparaît
    assert convertir_couleur("red", "noir_blanc") == "#000"
    assert convertir_couleur("#000", "gris") == "#000000"
    assert convertir_couleur("#ff0000", "gris") == "#363636"  # luminance Rec. 709 du rouge : 0,2126
    assert convertir_couleur("rgba(255,255,255,0.5)", "gris") == "rgba(255,255,255,0.5)"
    for v in ("none", "transparent", "currentColor"):
        assert convertir_couleur(v, "gris") == v


def test_convertir_svg_ne_touche_ni_textes_ni_images():
    svg = ('<svg viewBox="0 0 10 10"><style>.a{stroke:#c0392b}.b{fill:url(#h)}</style>'
           '<line stroke="#00488c" fill="none"/><rect style="fill:#ececec;stroke:#1e8449"/>'
           '<image href="data:image/png;base64,AAAA" fill="#c8102e"/><text fill="#c8102e">fill="#c8102e" stroke:#123456</text></svg>')
    nb = convertir_svg(svg, "noir_blanc")
    assert ".a{stroke:#000}" in nb and ".b{fill:url(#h)}" in nb
    assert '<line stroke="#000" fill="none"/>' in nb and 'style="fill:#fff;stroke:#000"' in nb
    assert '<image href="data:image/png;base64,AAAA" fill="#c8102e"/>' in nb  # image : ses couleurs
    assert '<text fill="#000">fill="#c8102e" stroke:#123456</text>' in nb  # le texte dessiné ne change pas
    assert convertir_svg(svg, "couleur") == svg and convertir_svg(svg, None) == svg
    with pytest.raises(ErreurDepot, match="mode de couleur"):
        convertir_svg(svg, "sepia")


def _pdf_possible() -> bool:
    try:
        import cairosvg  # noqa: F401
        import pypdf  # noqa: F401
    except (ImportError, OSError):
        return False
    return True


def test_pdf_en_noir_et_blanc(session):
    if not _pdf_possible():
        pytest.skip("cairo absent")
    from tableau.exports.pdf import exporter_pdf

    p = _projet(session)
    page = creer_page(session, p, "1", "Commande", "=A1+S01")
    ajouter_objet(session, page, "rectangle", 20, 20, largeur=30, hauteur=20)
    couleur = exporter_pdf(session, p)
    nb = exporter_pdf(session, p, couleur="noir_blanc")
    gris = exporter_pdf(session, p, couleur="gris")
    assert nb.startswith(b"%PDF") and gris.startswith(b"%PDF") and nb != couleur
    with pytest.raises(ErreurDepot):
        exporter_pdf(session, p, couleur="sepia")


# --- statistiques du projet ---------------------------------------------------------------------------


def test_statistiques_du_projet(session):
    from .test_cables import _scene
    from tableau.db.depot_projets import ajouter_bornes, creer_bornier

    sc = _scene(session)
    p = sc["projet"]
    creer_page(session, p, "50", "Armoire", "=A1+S01", type_="implantation")
    creer_page(session, p, "51", "Porte", "=A1+S01", type_="implantation", vue="porte")
    x2 = creer_bornier(session, p, "-X2", "=A1+S01")
    ajouter_bornes(session, x2, "acme:TB-2.5-GR", 2)
    r = ajouter_rapport(session, p, "plan-bornier", "300", structure="=A1&RAP")
    generees = generer(session, r)
    figer_rapport(session, r)
    session.flush()
    st = statistiques_projet(session, p)
    par_type = {x["type"]: x for x in st["types"]}
    assert list(par_type) == ["multipolaire", "unifilaire", "vue_ensemble", "graphique", "implantation", "topologie", "garde", "rapport"]
    assert par_type["implantation"]["pages"] == 2 and par_type["implantation"]["modifie_le"]
    assert par_type["garde"] == {"type": "garde", "pages": 0, "modifie_le": None, "figees": 0}
    assert par_type["rapport"]["pages"] == len(generees) and par_type["rapport"]["figees"] == len(generees)
    assert st["pages_rapport"] == len(generees) and st["total"] == st["pages_creees"] + st["pages_rapport"]
    assert st["espaces_montage"] == 1  # un lieu (+S01) : un espace de montage
    assert st["appareils"] == len(p.appareils)


# --- usage des repères de structure ------------------------------------------------------------------


def test_usages_des_reperes(session):
    p = _projet(session)
    repere_structure(session, p, "+", "S02")
    repere_structure(session, p, "+", "S02.T1")
    repere_structure(session, p, "+", "S03")
    creer_page(session, p, "1", "Commande", "=A1+S01")
    creer_page(session, p, "2", "Suite", "=A1+S01")
    ajouter_appareil(session, p, "-K1", "=A1+S02.T1", "volta:RL-24-1W")
    session.flush()
    usages = compter_usages_reperes(session, p)
    par_texte = {r.texte: usages[r.id] for r in p.structures}
    assert par_texte["+S01"] == 2 and par_texte["=A1"] >= 3 and par_texte["+S02.T1"] >= 1
    assert par_texte["+S02"] == 0 and par_texte["+S03"] == 0
    sous = {r.texte for r in p.structures if r.id in sous_reperes_utilises(p, usages)}
    assert sous == {"+S02"}  # inutilisé, mais un sous-repère l'est (« * » d'EPLAN)
    assert reperes_utilises(session, p) == {i for i, n in usages.items() if n}


# --- retirer une traduction --------------------------------------------------------------------------


def test_retirer_une_traduction(session):
    p = _projet(session)
    page = creer_page(session, p, "1", {"fr": "Commande", "de": "Steuerung", "en": "Control"}, "=A1+S01")
    ajouter_appareil(session, p, "-K1", "=A1+S01", "volta:RL-24-1W", libelle={"fr": "Relais", "de": "Relais"})
    o = ajouter_objet(session, page, "texte", 50, 40, "Arrêt d'urgence", textes={"de": "Not-Halt", "en": "Emergency stop"})
    session.flush()
    with pytest.raises(ErreurDepot, match="langue du projet"):
        retirer_traduction(session, p, [p.langue])
    with pytest.raises(ErreurDepot):
        retirer_traduction(session, p, [])
    apercu = retirer_traduction(session, p, ["de"], simuler=True)
    assert {(x[1], x[2]) for x in apercu} == {("de", "Anlage"), ("de", "Steuerung"), ("de", "Relais"), ("de", "Not-Halt")}
    assert page.nom["de"] == "Steuerung"  # simulation : rien d'écrit
    retires = retirer_traduction(session, p, ["de", "en"])
    assert len(retires) == 7
    assert page.nom == {"fr": "Commande"} and o.textes == {} and o.contenu == "Arrêt d'urgence"
    assert all(set(t.textes) <= {"fr"} for t in textes_du_projet(session, p))


# --- ligne de commande et API ------------------------------------------------------------------------


def test_cli_et_api(fabrique, url_base, capsys, tmp_path):
    with ouvrir_session(fabrique, "test") as s:
        p = _projet(s)
        repere_structure(s, p, "+", "S09")
        page = creer_page(s, p, "1", {"fr": "Commande", "de": "Steuerung"}, "=A1+S01")
        creer_page(s, p, "2", "Armoire", "=A1+S01", type_="implantation")
        ajouter_objet(s, page, "rectangle", 20, 20, largeur=30, hauteur=20)
        ids = {"projet": str(p.id), "page": str(page.id)}
        s.commit()
    db = ["--db", url_base, "--acteur", "DR"]
    assert main([*db, "projet", "statistiques", "demo", "P1"]) == 0
    sortie = capsys.readouterr().out
    assert "implantation" in sortie and "pages créées : 2 ; pages de rapport générées : 0 ; total : 2" in sortie
    assert main([*db, "structure", "lister", "demo", "P1"]) == 0
    sortie = capsys.readouterr().out
    assert "+S09" in sortie and "(inutilisé)" in sortie and "usage(s)" in sortie
    assert main([*db, "projet", "retirer-traduction", "demo", "P1", "--langue", "de", "--simuler"]) == 0
    assert "simulation : 2 traduction(s) retirée(s)" in capsys.readouterr().out
    assert main([*db, "projet", "retirer-traduction", "demo", "P1", "--langue", "fr"]) != 0
    capsys.readouterr()

    c = TestClient(creer_app(url_base, acteur="moi", ecriture=True))
    st = c.get(f"/projets/{ids['projet']}/statistiques").json()
    assert st["total"] == 2 and st["espaces_montage"] == 1
    structures = {x["texte"]: x for x in c.get(f"/projets/{ids['projet']}/schema").json()["structures"]}
    assert structures["+S09"]["usages"] == 0 and not structures["+S09"]["utilise"]
    assert structures["+S01"]["usages"] == 2 and structures["+S01"]["utilise"]
    assert "sous_reperes_utilises" in structures["+S01"]
    svg = c.get(f"/pages/{ids['page']}.svg?couleur=noir_blanc")
    assert svg.status_code == 200 and "#00488c" not in svg.text
    assert c.get(f"/pages/{ids['page']}.svg?couleur=sepia").status_code == 422
    r = c.post(f"/projets/{ids['projet']}/traduction-retirer", json={"langues": ["de"]},
               headers={"X-Tableau-Annulable": "1"})
    assert r.status_code == 200 and {x["texte"] for x in r.json()["retires"]} == {"Anlage", "Steuerung"}
    assert c.post(f"/projets/{ids['projet']}/traduction-retirer", json={"langues": ["fr"]}).status_code == 422
    pages = c.get(f"/projets/{ids['projet']}/schema?langue=de").json()["pages"]
    assert next(x for x in pages if x["id"] == ids["page"])["nom"] != "Steuerung"
    if _pdf_possible():
        assert c.get(f"/projets/{ids['projet']}/pdf?couleur=gris").status_code == 200
        assert c.get(f"/projets/{ids['projet']}/pdf?couleur=sepia").status_code == 422
        assert main([*db, "pdf", "demo", "P1", "--sortie", str(tmp_path), "--couleur", "noir_blanc"]) == 0
