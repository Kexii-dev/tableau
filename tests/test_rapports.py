"""Rapports en pages, comme dans EPLAN : formulaires du standard, rapports du projet, pages générées,
saut de page par groupe et par capacité, sommaire, pages non modifiables, rendu, PDF, ligne de commande et API."""

from __future__ import annotations

import pytest

from tableau.db.depot import ErreurDepot
from tableau.db.depot_projets import ajouter_bornes, creer_bornier, nouvelle_revision
from tableau.db.depot_rapports import (
    actualiser,
    ajouter_rapport,
    calculer,
    capacite,
    formulaire,
    generer,
    numero_suivant,
    rapports,
    supprimer_rapport,
)
from tableau.db.depot_schemas import ajouter_objet, calculer_schema, creer_page, nom_page, pages, placer
from tableau.schemas.rendu import rendre_page
from tableau.standard.moteur import verifier_profil
from tableau.standard.schema import ColonneFormulaire, Formulaire

from .test_cables import S01, _fonction, _scene

RAP = "=A1&RAP"


@pytest.fixture
def scene(session):
    return _scene(session)


def _noms(session, projet, rapport=None):
    liste = rapport.pages if rapport is not None else pages(session, projet)
    return [nom_page(p) for p in sorted(liste, key=lambda p: p.ordre)] if rapport is not None else [nom_page(p) for p in liste]


# --- formulaires du standard -------------------------------------------------------------------


def test_formulaires_du_profil_demo(profil_demo):
    assert not [c for c in verifier_profil(profil_demo.profil) if c.regle.startswith("formulaire.")]
    codes = [f.code for f in profil_demo.profil.standard.formulaires if f.usage == "rapport"]
    assert codes == ["sommaire", "nomenclature", "liste-liaisons", "plan-bornier", "vue-borniers", "plan-cable", "plan-fiche", "liste-es", "revisions",
                     "revisions-pages",
                     "comparaison", "liste-implantation", "rails-goulottes", "accessoires-rail", "legende-armoire", "bilan-thermique", "fils-routes",
                     "plan-percage"]
    assert [f.code for f in profil_demo.profil.standard.formulaires if f.usage == "garde"] == ["garde"]


def test_formulaire_controle(profil_demo):
    p = profil_demo.profil
    faux = [
        Formulaire(code="a", type="inconnu", source="x", colonnes=[ColonneFormulaire(entete="A", texte="x")]),
        Formulaire(code="b", type="schema", source="pas_la", colonnes=[ColonneFormulaire(entete="A", texte="x")]),
        Formulaire(code="c", type="schema", source="bornes", cartouche="absent",
                   colonnes=[ColonneFormulaire(entete="A", valeur="ligne.borne +")]),
        Formulaire(code="c", type="schema", source="bornes", groupe="inconnu.x",
                   colonnes=[ColonneFormulaire(entete="A", valeur="ligne.borne")]),
    ]
    p = p.model_copy(update={"standard": p.standard.model_copy(update={"formulaires": faux})})
    regles = {(c.regle, c.objet) for c in verifier_profil(p)}
    assert ("formulaire.type", "a") in regles
    assert ("formulaire.source", "b") in regles
    assert ("formulaire.cartouche", "c") in regles
    assert ("formulaire.expression", "c") in regles
    assert ("standard.doublon", "c") in regles


def test_numero_suivant():
    assert [numero_suivant("1", k) for k in range(3)] == ["1", "2", "3"]
    assert numero_suivant("R09", 1) == "R10"
    assert numero_suivant("A", 2) == "A.2"


# --- génération ---------------------------------------------------------------------------------


def test_plan_de_bornier_une_page_par_bornier(scene, session):
    p = scene["projet"]
    x2 = creer_bornier(session, p, "-X2", S01)
    ajouter_bornes(session, x2, "acme:TB-2.5-GR", 2)
    r = ajouter_rapport(session, p, "plan-bornier", "300", structure=RAP)
    assert r.pages == []  # rien avant la génération
    generees = generer(session, r)
    assert [nom_page(x) for x in generees] == ["=A1&RAP/300", "=A1&RAP/301"]
    assert all(x.type == "rapport" and x.rapport is r for x in generees)
    c1, c2 = (x.contenu for x in generees)
    assert c1["titre"] == "Plan de bornier =A1+S01-X1" and c1["entete"] == [["Bornier", "=A1+S01-X1"]]
    assert [l[1] for l in c1["lignes"]] == ["1", "2", "3", "4", "5"]
    # Côté intérieur : le capteur de terrain ; potentiel PE sur la borne de terre.
    assert c1["lignes"][0][3] == "=A1+FELD-B1:1" and c1["lignes"][4][4] == "PE"
    assert c2["groupe"] == "=A1+S01-X2" and len(c2["lignes"]) == 2
    assert r.genere_le is not None


def test_saut_de_page_par_capacite(scene, session):
    p = scene["projet"]
    f = formulaire(p, "plan-bornier")
    c = calculer_schema(session, p).pages[0]
    from tableau.db.depot_schemas import cadre

    n = capacite(f, cadre(c).y_cartouche - cadre(c).y0)
    ajouter_bornes(session, scene["x1"], "acme:TB-2.5-GR", n)  # 5 + n bornes
    r = ajouter_rapport(session, p, "plan-bornier", "300", structure=RAP)
    contenus = calculer(session, r)
    assert [len(x["lignes"]) for x in contenus] == [n, 5]
    assert [x["suite"] for x in contenus] == [[1, 2], [2, 2]]
    generer(session, r)
    assert "(2/2)" in rendre_page(r.pages[1], calculer_schema(session, p))


def test_regenerer_remplace_les_pages(scene, session):
    p = scene["projet"]
    r = ajouter_rapport(session, p, "plan-bornier", "300", structure=RAP)
    avant = {x.id for x in generer(session, r)}
    ajouter_bornes(session, scene["x1"], "acme:TB-2.5-GR", 1)
    # Entre deux générations, la page garde son contenu (comme EPLAN : « actualiser »).
    assert len(r.pages[0].contenu["lignes"]) == 5
    apres = generer(session, r)
    assert {x.id for x in apres}.isdisjoint(avant)
    assert len(apres[0].contenu["lignes"]) == 6
    assert len(pages(session, p)) == 2


def test_numero_deja_pris(scene, session):
    p = scene["projet"]
    creer_page(session, p, "300", "Autre", RAP)
    r = ajouter_rapport(session, p, "plan-bornier", "300", structure=RAP)
    with pytest.raises(ErreurDepot, match="déjà présente"):
        generer(session, r)


def test_ajout_refuse_un_formulaire_inconnu(scene, session):
    with pytest.raises(ErreurDepot, match="formulaire 'absent'"):
        ajouter_rapport(session, scene["projet"], "absent", "1")


def test_filtre_de_structure(scene, session):
    p = scene["projet"]
    r = ajouter_rapport(session, p, "nomenclature", "100", structure=RAP, filtre="+FELD")
    (c,) = calculer(session, r)
    assert [l[0] for l in c["lignes"]] == ["=A1+FELD-B1"]
    assert c["entete"][1] == ["Structure", "+FELD"]


def test_sommaire_se_liste_lui_meme_et_actualiser(scene, session):
    p = scene["projet"]
    s = ajouter_rapport(session, p, "sommaire", "1", structure=RAP)
    ajouter_rapport(session, p, "plan-bornier", "300", structure=RAP)
    ajouter_rapport(session, p, "liste-liaisons", "200", structure=RAP)
    nombre = actualiser(session, p)
    assert nombre == {"2:plan-bornier": 1, "3:liste-liaisons": 1, "1:sommaire": 1}
    lignes = s.pages[0].contenu["lignes"]
    assert [l[0] for l in lignes] == ["=A1&RAP/1", "=A1&RAP/200", "=A1&RAP/300", "=A1+S01/1"]
    assert lignes[2][1] == "Plan de bornier =A1+S01-X1" and lignes[3][2] == "Schéma multipolaire"  # type nommé (type_libelle)
    # Une seconde actualisation ne change rien.
    actualiser(session, p)
    assert s.pages[0].contenu["lignes"] == lignes


def test_ligne_de_nomenclature_d_un_appareil(scene, session, capsys):
    """Aller à la ligne de nomenclature : chaque ligne garde ses repères ; la page de rapport les retrouve, la ligne
    est repérable dans le dessin (`data-ligne`) ; CLI `rapport lignes`."""
    from tableau.cli_projets import _rapport_lignes
    from tableau.db.depot_rapports import lignes_de_l_appareil

    p = scene["projet"]
    ajouter_rapport(session, p, "liste-liaisons", "200", structure=RAP)
    r = ajouter_rapport(session, p, "nomenclature", "100", structure=RAP)
    actualiser(session, p)
    page = r.pages[0]
    c = page.contenu
    assert len(c["reperes"]) == len(c["lignes"]) and c["reperes"][0] == ["=A1+S01-X1:1", "=A1+S01-X1:2", "=A1+S01-X1:3", "=A1+S01-X1:4"]
    assert lignes_de_l_appareil(session, p, "=A1+S01-X1")[0]["ligne"] == 0  # par ses bornes
    i = next(k for k, l in enumerate(c["lignes"]) if l[0] == "=A1+FELD-B1")
    trouves = lignes_de_l_appareil(session, p, "=A1+FELD-B1")
    assert trouves[0] == {"page": str(page.id), "nom": nom_page(page), "titre": c["titre"], "formulaire": "nomenclature", "ligne": i}
    assert lignes_de_l_appareil(session, p, "=A1+S01-K99") == []
    svg = rendre_page(page, calculer_schema(session, p))
    assert f'<g class="ligne-rapport" data-ligne="{i}"><rect class="fond-ligne" fill="none"' in svg

    class A:
        profil, projet, repere = p.profil.code, p.code, "=A1+FELD-B1"

    assert _rapport_lignes(session, A) == 0
    assert "=A1&RAP/100" in capsys.readouterr().out
    # page générée avant le lien des lignes : lue à ses cellules
    page.contenu = {k: v for k, v in c.items() if k != "reperes"}
    assert lignes_de_l_appareil(session, p, "=A1+FELD-B1")[0]["ligne"] == i


def test_liste_des_revisions(scene, session):
    p = scene["projet"]
    nouvelle_revision(session, p, "Première émission")
    r = ajouter_rapport(session, p, "revisions", "500", structure=RAP)
    (page,) = generer(session, r)
    assert page.contenu["lignes"][0][2] == "Première émission"


def test_liste_vide_sans_page(scene, session):
    r = ajouter_rapport(session, scene["projet"], "revisions", "500", structure=RAP)
    assert generer(session, r) == []


def test_supprimer_rapport(scene, session):
    p = scene["projet"]
    r = ajouter_rapport(session, p, "plan-bornier", "300", structure=RAP)
    generer(session, r)
    supprimer_rapport(session, r)
    assert rapports(session, p) == []
    assert _noms(session, p) == ["=A1+S01/1"]


def test_page_de_rapport_non_modifiable(scene, session):
    p = scene["projet"]
    r = ajouter_rapport(session, p, "plan-bornier", "300", structure=RAP)
    (page,) = generer(session, r)
    with pytest.raises(ErreurDepot, match="page de rapport"):
        ajouter_objet(session, page, "texte", 10, 10, "x")
    with pytest.raises(ErreurDepot, match="page de rapport"):
        placer(session, page, _fonction(scene["x1"], "etage", "1"), 50, 50)


def test_rendu_de_la_page_de_rapport(scene, session):
    p = scene["projet"]
    r = ajouter_rapport(session, p, "plan-cable", "400", structure=RAP)
    from tableau.db.depot_cables import affecter_conducteurs, creer_cable, poser_cable

    w1 = creer_cable(session, p, "acme:CBL-5G1.5", structure="=A1")
    poser_cable(session, scene["page"], w1, 50, 115, 110, 105)
    affecter_conducteurs(session, w1)
    (page,) = generer(session, r)
    svg = rendre_page(page, calculer_schema(session, p))
    assert 'class="rapport"' in svg and "Plan de câble =A1-W1" in svg
    assert "=A1+S01-X1:1" in svg and "=A1+FELD-B1:1" in svg
    assert ">400<" in svg  # cartouche : numéro de page


# --- PDF ----------------------------------------------------------------------------------------


def test_pdf(scene, session):
    pypdf = pytest.importorskip("pypdf")
    try:
        import cairosvg  # noqa: F401
    except (ImportError, OSError):
        pytest.skip("cairo absent")
    import io

    from tableau.exports.pdf import exporter_pdf, nom_fichier_pdf

    p = scene["projet"]
    generer(session, ajouter_rapport(session, p, "plan-bornier", "300", structure=RAP))
    lecteur = pypdf.PdfReader(io.BytesIO(exporter_pdf(session, p, signets="plat")))
    assert len(lecteur.pages) == 2
    assert [round(float(x)) for x in lecteur.pages[0].mediabox[2:]] == [1191, 842]  # A3 paysage
    assert [o.title for o in lecteur.outline] == ["=A1&RAP/300 Plan de bornier =A1+S01-X1", "=A1+S01/1 Capteur"]
    assert "Plan de bornier" in lecteur.pages[0].extract_text()
    assert len(pypdf.PdfReader(io.BytesIO(exporter_pdf(session, p, structure="+S01"))).pages) == 1
    assert len(pypdf.PdfReader(io.BytesIO(exporter_pdf(session, p, noms=["=A1&RAP/300"]))).pages) == 1
    with pytest.raises(ErreurDepot, match="aucune page"):
        exporter_pdf(session, p, structure="+AUTRE")
    assert nom_fichier_pdf(p, "+S01") == "P1_S01.pdf"


def _liens(page_pdf, lecteur) -> list[tuple[int, tuple[float, float, float, float]]]:
    """Liens internes de la page : (rang de la page visée, rectangle en points)."""
    liens = []
    for a in page_pdf.get("/Annots") or []:
        o = a.get_object()
        if o.get("/Subtype") != "/Link":
            continue
        cible = o["/Dest"][0] if "/Dest" in o else o["/A"]["/D"][0]
        liens.append((lecteur.get_page_number(cible.get_object()), tuple(round(float(v), 1) for v in o["/Rect"])))
    return liens


def test_pdf_navigable(scene, session):
    """PDF navigable, comme l'export PDF d'EPLAN : lignes du sommaire et renvois d'interruption cliquables,
    chacun vers la page visée (les renvois de la vue d'ensemble automate : `test_automates`)."""
    pypdf = pytest.importorskip("pypdf")
    try:
        import cairosvg  # noqa: F401
    except (ImportError, OSError):
        pytest.skip("cairo absent")
    import io

    from tableau.db.depot_schemas import ajouter_interruption
    from tableau.exports.pdf import exporter_pdf, liens_du_svg

    p = scene["projet"]
    page2 = creer_page(session, p, "2", "Suite", "=A1+S01")
    ajouter_interruption(session, scene["page"], "L1", 150, 100, "droite")
    ajouter_interruption(session, page2, "L1", 60, 100, "gauche")
    generer(session, ajouter_rapport(session, p, "sommaire", "1", structure=RAP))
    # Le SVG porte la page visée et la boîte du texte, en mm.
    sc = calculer_schema(session, p)
    svg = rendre_page(scene["page"], sc)
    assert [nom for nom, _ in liens_du_svg(svg)] == ["=A1+S01/2"]
    (_nom, boite) = liens_du_svg(svg)[0]
    assert boite[0] > 150 and 95 < boite[1] < 105  # à droite de l'interruption, à sa hauteur

    lecteur = pypdf.PdfReader(io.BytesIO(exporter_pdf(session, p, signets="plat")))
    assert [o.title.split()[0] for o in lecteur.outline] == ["=A1&RAP/1", "=A1+S01/1", "=A1+S01/2"]
    hauteur = float(lecteur.pages[0].mediabox.height)
    sommaire = _liens(lecteur.pages[0], lecteur)
    assert [rang for rang, _ in sommaire] == [1, 2]  # une ligne par page listée (sauf le sommaire lui-même)
    assert all(r[0] < 100 for _rang, r in sommaire)  # première colonne
    assert sommaire[0][1][1] > sommaire[1][1][1]  # dans l'ordre des pages, de haut en bas (origine en bas)
    # Renvois d'interruption : chaque page renvoie à l'autre.
    assert [rang for rang, _ in _liens(lecteur.pages[1], lecteur)] == [2]
    assert [rang for rang, _ in _liens(lecteur.pages[2], lecteur)] == [1]
    # Info-bulle de la zone de saut (EPLAN 2027) : le nom de la page visée.
    assert [str(a.get_object()["/Contents"]) for a in lecteur.pages[1]["/Annots"]] == ["=A1+S01/2"]
    rect = _liens(lecteur.pages[1], lecteur)[0][1]
    assert rect[0] > 430 and hauteur - rect[3] < 290  # repère PDF : en points, origine en bas à gauche
    # Sans liens, et vers une page absente de l'export : aucune annotation.
    sans = pypdf.PdfReader(io.BytesIO(exporter_pdf(session, p, liens=False)))
    assert not any(_liens(x, sans) for x in sans.pages)
    seule = pypdf.PdfReader(io.BytesIO(exporter_pdf(session, p, noms=["=A1+S01/1"])))
    assert not _liens(seule.pages[0], seule)


# --- ligne de commande et API --------------------------------------------------------------------


def test_cli_des_rapports(tmp_path, capsys):
    from tableau.cli import main

    from .conftest import PROFIL_DEMO

    db = ["--db", f"sqlite:///{tmp_path / 'cli.db'}", "--acteur", "DR"]
    assert main([*db, "db", "migrer"]) == 0
    assert main([*db, "profil", "charger", str(PROFIL_DEMO), "--publier"]) == 0
    assert main([*db, "projet", "creer", "demo", "P1", "Projet un"]) == 0
    assert main([*db, "bornier", "bornes", "demo", "P1", "--", "=A1+S01-X1", "acme:TB-2.5-GR", "3"]) == 0
    assert main([*db, "page", "ajouter", "demo", "P1", "1", "--structure", "=A1+S01"]) == 0
    assert main([*db, "rapport", "ajouter", "demo", "P1", "plan-bornier", "300", "--structure", RAP]) == 0
    assert main([*db, "rapport", "ajouter", "demo", "P1", "sommaire", "1", "--structure", RAP]) == 0
    assert main([*db, "rapport", "ajouter", "demo", "P1", "absent", "1"]) == 1
    capsys.readouterr()
    assert main([*db, "rapport", "generer", "demo", "P1"]) == 0
    assert "plan-bornier : 1 page(s)" in capsys.readouterr().out
    assert main([*db, "rapport", "lister", "demo", "P1"]) == 0
    sortie = capsys.readouterr().out
    assert "plan-bornier" in sortie and "=A1&RAP/300" in sortie and "sommaire" in sortie
    assert main([*db, "rapport", "generer", "demo", "P1", "1"]) == 0
    assert main([*db, "rapport", "generer", "demo", "P1", "9"]) == 1
    assert main([*db, "page", "lister", "demo", "P1"]) == 0
    assert "=A1&RAP/300" in capsys.readouterr().out
    try:
        import cairosvg  # noqa: F401
    except (ImportError, OSError):
        pass
    else:
        assert main([*db, "pdf", "demo", "P1", "--sortie", str(tmp_path)]) == 0
        assert (tmp_path / "P1.pdf").read_bytes().startswith(b"%PDF")
    assert main([*db, "rapport", "supprimer", "demo", "P1", "1"]) == 0
    capsys.readouterr()
    assert main([*db, "rapport", "lister", "demo", "P1"]) == 0
    assert "plan-bornier" not in capsys.readouterr().out


def test_api_des_rapports(fabrique, url_base):
    from fastapi.testclient import TestClient

    from tableau.api import creer_app
    from tableau.db.base import ouvrir_session
    
    url = url_base  # SQLite et PostgreSQL, sans rejouer les migrations (revue du 21/11 b, n° 32)
    with ouvrir_session(fabrique, "test") as s:
        ident = str(_scene(s)["projet"].id)
        s.commit()
    c = TestClient(creer_app(url, acteur="DR", ecriture=True))
    schema = c.get(f"/projets/{ident}/schema").json()
    assert "plan-bornier" in [f["code"] for f in schema["projet"]["formulaires"]] and schema["rapports"] == []
    r = c.post(f"/projets/{ident}/rapports", json={"formulaire": "plan-bornier", "numero": "300", "structure": RAP}).json()
    assert [x["nom_complet"] for x in r["pages"]] == ["=A1&RAP/300"] and r["genere_le"]
    page = r["pages"][0]["id"]
    assert c.post(f"/pages/{page}/objets", json={"type": "texte", "x": 10, "y": 10, "contenu": "x"}).status_code == 422
    assert "Plan de bornier" in c.get(f"/pages/{page}.svg").text
    schema = c.get(f"/projets/{ident}/schema").json()
    assert next(x for x in schema["pages"] if x["id"] == page)["rapport"] == r["id"]
    assert len(c.post(f"/projets/{ident}/rapports/actualiser", json={}).json()) == 1
    assert c.post(f"/rapports/{r['id']}/generer", json={}).json()["pages"][0]["nom_complet"] == "=A1&RAP/300"
    assert c.post(f"/projets/{ident}/rapports", json={"formulaire": "absent", "numero": "1"}).status_code == 422
    try:
        import cairosvg  # noqa: F401
    except (ImportError, OSError):
        pass
    else:
        reponse = c.get(f"/projets/{ident}/pdf")
        assert reponse.status_code == 200 and reponse.headers["content-type"] == "application/pdf"
    assert c.delete(f"/rapports/{r['id']}").status_code == 200
    assert c.get(f"/projets/{ident}/rapports").json() == []
    assert c.get(f"/projets/{ident}/rapports").status_code == 200
    lecture = TestClient(creer_app(url))
    assert lecture.post(f"/projets/{ident}/rapports/actualiser", json={}).status_code in (403, 405)
